
import csv
import json

from openpyxl import load_workbook

from src.reporting.exporter import (
    load_pipeline_results,
    build_report_rows,
    export_csv,
    export_excel,
    export_reports,
)


def make_record():
    return {
        "document_id": "doc-001",
        "original_filename": "delivery_note.pdf",
        "extraction": {
            "status": "success",
            "document_type": "pdf",
            "extraction_method": "pymupdf",
        },

        "classification": {
        "status": "success",
        "document_type": "delivery_note",
        "confidence": 1.0,
        "classification_status": "classified",
        "score_margin": 8,
        },

        "field_extraction": {
            "status": "success",
            "document_type": "delivery_note",
            "extraction_engine": "ollama",
            "fields": {
                "document_type": "delivery_note",
                "document_number": "DN-001",
                "supplier": "Northstar Trading",
                "items": [
                    {
                        "description": "Safety gloves",
                        "ordered_quantity": 10,
                        "delivered_quantity": 8,
                        "quantity_difference": 2,
                        "status": "short_delivery",
                    }
                ],
            },
        },
        "validation": {
            "status": "passed",
            "errors": [],
            "warnings": [],
        },
        "quality_assessment": {
            "status": "passed",
            "summary": {
                "supported_fields": 8,
                "fields_needing_review": 1,
                "not_provided_fields": 2,
                "derived_fields": 1,
                "assessable_fields": 9,
                "match_percentage": 88.89,
            },
        },
        
    }


def test_load_pipeline_results(tmp_path):
    record = make_record()

    valid_file = tmp_path / "doc-001_extraction.json"
    valid_file.write_text(json.dumps(record), encoding="utf-8")

    legacy_file = tmp_path / "old_unified_extraction.json"
    legacy_file.write_text(
        json.dumps({
            "status": "success",
            "document_type": "pdf",
            "data": {},
        }),
        encoding="utf-8",
    )

    records, skipped = load_pipeline_results(tmp_path)

    assert len(records) == 1
    assert records[0]["document_id"] == "doc-001"
    assert "old_unified_extraction.json" in skipped


def test_load_pipeline_results_skips_invalid_json(tmp_path):
    invalid_file = tmp_path / "invalid_extraction.json"
    invalid_file.write_text("{invalid json", encoding="utf-8")

    records, skipped = load_pipeline_results(tmp_path)

    assert records == []
    assert "invalid_extraction.json" in skipped


def test_build_report_rows_preserves_nested_fields():
    records = [make_record()]

    columns, rows = build_report_rows(records)

    assert "document_id" in columns
    assert "document_number" in columns
    assert rows[0]["document_type"] == "delivery_note"

    items = json.loads(rows[0]["items"])

    assert items[0]["description"] == "Safety gloves"
    assert items[0]["quantity_difference"] == 2
    assert rows[0]["classification_status"] == "classified"
    assert rows[0]["classification_score_margin"] == 8
    assert rows[0]["classification_review_reason"] == ""


def test_export_csv(tmp_path):
    records = [make_record()]

    output_path = export_csv(records, tmp_path)

    assert output_path.exists()

    with output_path.open(
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["document_id"] == "doc-001"
    assert rows[0]["document_type"] == "delivery_note"
    assert rows[0]["validation_status"] == "passed"
    assert rows[0]["quality_status"] == "passed"
    assert rows[0]["source_match_percentage"] == "88.89"
    assert rows[0]["supported_fields"] == "8"
    assert rows[0]["needs_review_fields"] == "1"
    assert rows[0]["not_provided_fields"] == "2"
    assert rows[0]["derived_fields"] == "1"


def test_export_excel_creates_all_sheets(tmp_path):
    records = [make_record()]

    output_path = export_excel(records, tmp_path)

    assert output_path.exists()

    workbook = load_workbook(output_path)

    assert workbook.sheetnames == [
        "Documents",
        "Delivery Items",
        "Purchase Order Items",
        "Invoice Items",
        "Vendors",
    ]

    documents = workbook["Documents"]

    assert documents["A2"].value == "doc-001"
    document_headers = {
        cell.value: cell.column
        for cell in documents[1]
    }

    assert documents.cell(
        row=2, column=document_headers["quality_status"]
    ).value == "passed"

    assert documents.cell(
        row=2, column=document_headers["source_match_percentage"]
    ).value == 88.89

    assert documents.cell(
        row=2, column=document_headers["supported_fields"]
    ).value == 8

    assert documents.cell(
        row=2, column=document_headers["needs_review_fields"]
    ).value == 1

    assert documents.cell(
        row=2, column=document_headers["not_provided_fields"]
    ).value == 2

    assert documents.cell(
        row=2, column=document_headers["derived_fields"]
    ).value == 1

    delivery_items = workbook["Delivery Items"]

    assert delivery_items.max_row == 2
    assert delivery_items["D2"].value == "Safety gloves"
    assert delivery_items["G2"].value == 2
    assert delivery_items["H2"].value == "short_delivery"


def test_export_reports(tmp_path):
    record = make_record()

    file_path = tmp_path / "doc-001_extraction.json"
    file_path.write_text(json.dumps(record), encoding="utf-8")

    result = export_reports(tmp_path)

    assert result["status"] == "success"
    assert result["documents_exported"] == 1
    assert result["skipped_files"] == []

    assert (tmp_path / "idp_report.csv").exists()
    assert (tmp_path / "idp_report.xlsx").exists()


def test_export_reports_with_no_documents(tmp_path):
    result = export_reports(tmp_path)

    assert result["status"] == "success"
    assert result["documents_exported"] == 0
    assert (tmp_path / "idp_report.csv").exists()
    assert (tmp_path / "idp_report.xlsx").exists()

def test_build_report_rows_includes_classification_review_reason():

    record = make_record()

    record["classification"]["classification_status"] = "needs_review"
    record["classification"]["score_margin"] = 3

    record["field_extraction"] = {
        "status": "skipped",
        "extraction_engine": "none",
        "reason": "Classification requires human review.",
    }

    columns, rows = build_report_rows([record])

    assert "classification_status" in columns
    assert "classification_score_margin" in columns
    assert "classification_review_reason" in columns

    assert rows[0]["classification_status"] == "needs_review"
    assert rows[0]["classification_score_margin"] == 3

    assert (
        rows[0]["classification_review_reason"]
        == "Classification requires human review."
    )

    assert rows[0]["field_extraction_status"] == "skipped"
    assert rows[0]["extraction_engine"] == "none"

def test_build_report_rows_includes_quality_metrics():

    record = make_record()

    columns, rows = build_report_rows([record])

    assert "quality_status" in columns
    assert "source_match_percentage" in columns
    assert "supported_fields" in columns
    assert "needs_review_fields" in columns
    assert "not_provided_fields" in columns
    assert "derived_fields" in columns

    assert rows[0]["quality_status"] == "passed"
    assert rows[0]["source_match_percentage"] == 88.89
    assert rows[0]["supported_fields"] == 8
    assert rows[0]["needs_review_fields"] == 1
    assert rows[0]["not_provided_fields"] == 2
    assert rows[0]["derived_fields"] == 1


def test_build_report_rows_handles_missing_quality_assessment():

    record = make_record()
    record["quality_assessment"] = None

    columns, rows = build_report_rows([record])

    assert rows[0]["quality_status"] == ""
    assert rows[0]["source_match_percentage"] == ""
    assert rows[0]["supported_fields"] == ""
    assert rows[0]["needs_review_fields"] == ""
    assert rows[0]["not_provided_fields"] == ""
    assert rows[0]["derived_fields"] == ""
