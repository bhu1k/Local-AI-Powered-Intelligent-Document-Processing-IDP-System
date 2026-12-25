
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
