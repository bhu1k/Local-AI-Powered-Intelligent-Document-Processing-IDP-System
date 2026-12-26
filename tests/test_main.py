
import json
from pathlib import Path

import pytest

import src.main as pipeline


@pytest.fixture
def setup_pipeline(tmp_path, monkeypatch):
    """
    Prepare an isolated pipeline environment.

    All files are created inside pytest's temporary directory.
    Real project data and Ollama are not used.
    """

    input_dir = tmp_path / "data" / "input"
    input_dir.mkdir(parents=True)

    input_file = input_dir / "sample_invoice.pdf"
    input_file.write_text("test document")

    stored_path = (
        tmp_path
        / "data"
        / "processed"
        / "ingested"
        / "doc-001"
        / "original.pdf"
    )
    stored_path.parent.mkdir(parents=True)
    stored_path.write_text("stored test document")

    output_dir = tmp_path / "data" / "output"

    monkeypatch.setattr(pipeline, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(pipeline, "INPUT_DIR", input_dir)
    monkeypatch.setattr(pipeline, "OUTPUT_DIR", output_dir)

    monkeypatch.setattr(
        pipeline,
        "update_manifest",
        lambda result: None
    )

    return {
        "tmp_path": tmp_path,
        "input_dir": input_dir,
        "input_file": input_file,
        "stored_path": stored_path,
        "output_dir": output_dir,
    }


def configure_pipeline(
    monkeypatch,
    setup,
    *,
    ingestion_status="success",
    extraction_status="success",
    llm_status="success",
    rule_status="success",
    llm_validation_status="passed",
    rule_validation_status="passed",
    classification_status="classified",
    duplicate_file_exists=True,
    save_error=None,
):
    """Configure mocked dependencies for main() tests."""

    stored_path = setup["stored_path"]

    if not duplicate_file_exists and stored_path.exists():
        stored_path.unlink()

    if ingestion_status == "duplicate":
        ingestion_result = {
            "filename": "sample_invoice.pdf",
            "status": "duplicate",
            "existing_document_id": "doc-001",
        }

    elif ingestion_status == "success":
        ingestion_result = {
            "filename": "sample_invoice.pdf",
            "status": "success",
            "document_id": "doc-001",
            "stored_path": str(stored_path),
        }

    else:
        ingestion_result = {
            "filename": "sample_invoice.pdf",
            "status": ingestion_status,
            "reason": "Test ingestion failure",
        }

    monkeypatch.setattr(
        pipeline,
        "ingest_multiple_documents",
        lambda paths: [ingestion_result]
    )

    extraction_result = {
        "status": extraction_status,
        "extraction_method": "pymupdf",
        "document_type": "pdf",
        "data": {
            "pages": [
                {"page_number": 1, "text": "Invoice INV-001"}
            ]
        },
    }

    if extraction_status != "success":
        extraction_result["reason"] = "Test extraction failure"

    monkeypatch.setattr(
        pipeline,
        "extract_document",
        lambda path: extraction_result
    )

    document_type = (
        "unknown"
        if classification_status == "unknown"
        else "invoice"
    )

    monkeypatch.setattr(
        pipeline,
        "classify_document",
        lambda text: {
            "status": "success",
            "document_type": document_type,
            "confidence": 0.99,
            "classification_status": classification_status,
            "score_margin": 8,
            "scores": {"invoice": 10, "receipt": 2},
            "matched_keywords": {
                "invoice": ["invoice number"],
                "receipt": [],
            },
        }
    )

    llm_result = {
        "status": llm_status,
        "fields": {"document_number": "INV-001"},
    }

    if llm_status != "success":
        llm_result["reason"] = "Test LLM failure"

    monkeypatch.setattr(
        pipeline,
        "extract_fields_with_LLM",
        lambda **kwargs: llm_result.copy()
    )

    rule_result = {
        "status": rule_status,
        "fields": {"document_number": "INV-001"},
    }

    if rule_status != "success":
        rule_result["reason"] = "Test rule-based failure"

    monkeypatch.setattr(
        pipeline,
        "extract_fields",
        lambda text, document_type: rule_result.copy()
    )

    validation_calls = []

    def fake_validate(document_type, fields):
        validation_calls.append(fields)

        if fields.get("source") == "rule":
            status = rule_validation_status
        else:
            status = llm_validation_status

        return (
            fields,
            {
                "status": status,
                "errors": (
                    ["Test validation error"]
                    if status == "failed"
                    else []
                ),
                "warnings": [],
            },
        )

    monkeypatch.setattr(
        pipeline,
        "validate_extracted_fields",
        fake_validate
    )

    # Give the rule-based result a marker so the mock can
    # distinguish its validation from LLM validation.
    original_extract_fields = pipeline.extract_fields

    def marked_rule_extraction(text, document_type):
        result = original_extract_fields(text, document_type)
        result["fields"]["source"] = "rule"
        return result

    monkeypatch.setattr(
        pipeline,
        "extract_fields",
        marked_rule_extraction
    )

    if save_error is not None:

        def failing_save(*args, **kwargs):
            raise save_error

        monkeypatch.setattr(
            pipeline,
            "save_extraction_result",
            failing_save
        )

    return validation_calls


# --------------------------------------------------
# Helper function tests
# --------------------------------------------------

def test_get_extracted_text_from_pdf():
    result = {
        "document_type": "pdf",
        "data": {
            "pages": [
                {"text": "First page"},
                {"text": "Second page"},
            ]
        },
    }

    assert pipeline.get_extracted_text(result) == (
        "First page\nSecond page"
    )


def test_get_extracted_text_from_non_pdf():
    result = {
        "document_type": "docx",
        "data": {"text": "Word document content"},
    }

    assert pipeline.get_extracted_text(result) == (
        "Word document content"
    )


def test_get_extracted_text_returns_empty_string_when_text_missing():
    result = {
        "document_type": "txt",
        "data": {},
    }

    assert pipeline.get_extracted_text(result) == ""


def test_validate_extracted_fields_success(monkeypatch):
    fields = {"document_number": "INV-001"}

    monkeypatch.setattr(
        pipeline,
        "validate_document_schema",
        lambda document_type, fields: fields
    )

    monkeypatch.setattr(
        pipeline,
        "validate_fields",
        lambda fields: {
            "status": "passed",
            "errors": [],
            "warnings": [],
        }
    )

    validated_fields, validation = (
        pipeline.validate_extracted_fields("invoice", fields)
    )

    assert validated_fields == fields
    assert validation["status"] == "passed"


def test_validate_extracted_fields_schema_failure(monkeypatch):
    def raise_schema_error(document_type, fields):
        raise ValueError("Invalid schema")

    monkeypatch.setattr(
        pipeline,
        "validate_document_schema",
        raise_schema_error
    )

    validated_fields, validation = (
        pipeline.validate_extracted_fields(
            "invoice",
            {"document_number": "INV-001"}
        )
    )

    assert validated_fields is None
    assert validation["status"] == "failed"
    assert "Pydantic schema validation failed" in (
        validation["errors"][0]
    )


def test_save_extraction_result(setup_pipeline):
    result_path = pipeline.save_extraction_result(
        document_id="doc-001",
        filename="invoice.pdf",
        extraction_result={"status": "success"},
        classification_result={"document_type": "invoice"},
        field_extraction_result={"status": "success"},
        validation_result={"status": "passed"},
    )

    assert result_path.exists()

    saved_data = json.loads(
        result_path.read_text(encoding="utf-8")
    )

    assert saved_data["document_id"] == "doc-001"
    assert saved_data["original_filename"] == "invoice.pdf"
    assert saved_data["classification"]["document_type"] == "invoice"


# --------------------------------------------------
# Main pipeline tests
# --------------------------------------------------

def test_main_input_folder_does_not_exist(setup_pipeline, monkeypatch):
    monkeypatch.setattr(
        pipeline,
        "INPUT_DIR",
        setup_pipeline["tmp_path"] / "missing"
    )

    pipeline.main()


def test_main_no_documents_found(setup_pipeline):
    setup_pipeline["input_file"].unlink()

    pipeline.main()


def test_main_handles_failed_ingestion(setup_pipeline, monkeypatch):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        ingestion_status="failed"
    )

    pipeline.main()

    assert not setup_pipeline["output_dir"].exists()


def test_main_skips_duplicate_when_stored_file_missing(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        ingestion_status="duplicate",
        duplicate_file_exists=False
    )

    pipeline.main()

    assert not setup_pipeline["output_dir"].exists()


def test_main_successful_llm_extraction(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    assert output_file.exists()

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["field_extraction"]["status"] == "success"
    assert saved_data["field_extraction"]["extraction_engine"] == "ollama"
    assert saved_data["validation"]["status"] == "passed"
    assert (setup_pipeline["output_dir"] / "idp_report.csv").exists()
    assert (setup_pipeline["output_dir"] / "idp_report.xlsx").exists()


def test_main_skips_extraction_when_classification_needs_review(
    setup_pipeline,
    monkeypatch
):
    validation_calls = configure_pipeline(
        monkeypatch,
        setup_pipeline,
        classification_status="needs_review"
    )

    def unexpected_llm_call(**kwargs):
        pytest.fail("LLM extraction should not run for needs_review")

    def unexpected_rule_call(text, document_type):
        pytest.fail("Rule-based extraction should not run for needs_review")

    monkeypatch.setattr(
        pipeline,
        "extract_fields_with_LLM",
        unexpected_llm_call
    )

    monkeypatch.setattr(
        pipeline,
        "extract_fields",
        unexpected_rule_call
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    assert output_file.exists()

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["classification"]["classification_status"] == "needs_review"
    assert saved_data["field_extraction"]["status"] == "skipped"
    assert saved_data["field_extraction"]["extraction_engine"] == "none"
    assert saved_data["validation"] is None
    assert saved_data["quality_assessment"] is None
    assert validation_calls == []


def test_main_skips_extraction_when_classification_is_unknown(
    setup_pipeline,
    monkeypatch
):
    validation_calls = configure_pipeline(
        monkeypatch,
        setup_pipeline,
        classification_status="unknown"
    )

    def unexpected_llm_call(**kwargs):
        pytest.fail("LLM extraction should not run for unknown documents")

    def unexpected_rule_call(text, document_type):
        pytest.fail("Rule-based extraction should not run for unknown documents")

    monkeypatch.setattr(
        pipeline,
        "extract_fields_with_LLM",
        unexpected_llm_call
    )

    monkeypatch.setattr(
        pipeline,
        "extract_fields",
        unexpected_rule_call
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    assert output_file.exists()

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["classification"]["document_type"] == "unknown"
    assert saved_data["classification"]["classification_status"] == "unknown"
    assert saved_data["field_extraction"]["status"] == "skipped"
    assert saved_data["field_extraction"]["extraction_engine"] == "none"
    assert saved_data["validation"] is None
    assert saved_data["quality_assessment"] is None
    assert validation_calls == []


def test_main_handles_duplicate_document(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        ingestion_status="duplicate"
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    assert output_file.exists()


def test_main_handles_document_extraction_failure(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        extraction_status="failed"
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["extraction"]["status"] == "failed"
    assert saved_data["classification"] is None
    assert saved_data["field_extraction"] is None


def test_main_uses_rule_based_fallback_when_llm_validation_fails(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        llm_validation_status="failed"
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["field_extraction"]["status"] == "success"
    assert saved_data["field_extraction"]["extraction_engine"] == "rule_based"
    assert saved_data["validation"]["status"] == "passed"


def test_main_uses_rule_based_fallback_when_llm_extraction_fails(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        llm_status="failed"
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["field_extraction"]["status"] == "success"
    assert saved_data["field_extraction"]["extraction_engine"] == "rule_based"


def test_main_handles_both_extraction_methods_failing(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        llm_validation_status="failed",
        rule_validation_status="failed"
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["field_extraction"]["status"] == "failed"
    assert saved_data["field_extraction"]["extraction_engine"] == "none"


def test_main_handles_rule_based_extraction_failure(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        llm_status="failed",
        rule_status="failed"
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["field_extraction"]["status"] == "failed"


def test_main_handles_output_save_error(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline,
        save_error=OSError("Test disk error")
    )

    pipeline.main()


def test_main_preserves_json_when_report_generation_fails(
    setup_pipeline,
    monkeypatch
):
    configure_pipeline(
        monkeypatch,
        setup_pipeline
    )

    def failing_report_generation(output_dir):
        raise OSError("Test report generation error")

    monkeypatch.setattr(
        pipeline,
        "export_reports",
        failing_report_generation
    )

    pipeline.main()

    output_file = (
        setup_pipeline["output_dir"]
        / "doc-001_extraction.json"
    )

    assert output_file.exists()

    saved_data = json.loads(
        output_file.read_text(encoding="utf-8")
    )

    assert saved_data["field_extraction"]["status"] == "success"
    assert saved_data["validation"]["status"] == "passed"

