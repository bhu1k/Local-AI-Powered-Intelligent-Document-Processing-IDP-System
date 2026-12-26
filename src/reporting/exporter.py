
import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "data" / "output"

BASE_COLUMNS = [
    "document_id",
    "original_filename",
    "document_type",
    "extraction_status",
    "extraction_method",
    "classification_confidence",
    "classification_status",
    "classification_score_margin",
    "classification_review_reason",
    "extraction_engine",
    "field_extraction_status",
    "validation_status",
    "validation_errors",
    "validation_warnings",
    "quality_status",
    "source_match_percentage",
    "supported_fields",
    "needs_review_fields",
    "not_provided_fields",
    "derived_fields",
]


def load_pipeline_results(output_dir: Path) -> tuple[list[dict], list[str]]:
    """
    Load complete IDP pipeline JSON files.

    Older standalone extraction JSON files are skipped because
    they do not contain the complete pipeline result structure.
    """

    records = []
    skipped_files = []

    for path in sorted(output_dir.glob("*_extraction.json")):

        try:
            data = json.loads(path.read_text(encoding="utf-8"))

        except (json.JSONDecodeError, OSError):
            skipped_files.append(path.name)
            continue

        required_keys = {
            "document_id",
            "original_filename",
            "extraction",
            "classification",
            "field_extraction",
            "validation",
        }

        if not isinstance(data, dict) or not required_keys.issubset(data):
            skipped_files.append(path.name)
            continue

        records.append(data)

    return records, skipped_files


def json_cell(value):
    """Convert nested values into readable JSON for CSV and Excel."""

    if value is None:
        return ""

    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)

    return value


def build_report_rows(records: list[dict]) -> tuple[list[str], list[dict]]:
    """
    Build one consolidated row per document.

    Nested structures are preserved as JSON strings in the
    main Documents report.
    """

    field_names = set()

    for record in records:

        field_extraction = record.get("field_extraction") or {}
        fields = field_extraction.get("fields") or {}

        if isinstance(fields, dict):
            field_names.update(
                key for key in fields
                if key != "document_type"
            )

    columns = BASE_COLUMNS + sorted(field_names)

    rows = []

    for record in records:

        extraction = record.get("extraction") or {}
        classification = record.get("classification") or {}
        field_extraction = record.get("field_extraction") or {}
        validation = record.get("validation") or {}
        quality_assessment = record.get("quality_assessment") or {}
        quality_summary = quality_assessment.get("summary") or {}
        fields = field_extraction.get("fields") or {}

        if not isinstance(fields, dict):
            fields = {}

        row = {
            "document_id": record.get("document_id"),
            "original_filename": record.get("original_filename"),
            "document_type": (
                classification.get("document_type")
                or field_extraction.get("document_type")
                or ""
            ),
            "extraction_status": extraction.get("status", ""),
            "extraction_method": extraction.get("extraction_method", ""),
            "classification_confidence": classification.get("confidence", ""),
            "classification_status": classification.get("classification_status", ""),
            "classification_score_margin": classification.get("score_margin", ""),
            "classification_review_reason": field_extraction.get("reason", ""),
            "extraction_engine": field_extraction.get("extraction_engine", ""),
            "field_extraction_status": field_extraction.get("status", ""),
            "validation_status": validation.get("status", ""),
            "validation_errors": json_cell(validation.get("errors", [])),
            "validation_warnings": json_cell(validation.get("warnings", [])),
            "quality_status": quality_assessment.get("status", ""),
            "source_match_percentage": (
                quality_summary.get("match_percentage")
                if quality_summary.get("match_percentage") is not None
                else ""
            ),
            "supported_fields": quality_summary.get("supported_fields", ""),
            "needs_review_fields": quality_summary.get("fields_needing_review", ""),
            "not_provided_fields": quality_summary.get("not_provided_fields", ""),
            "derived_fields": quality_summary.get("derived_fields", ""),
        }

        for key, value in fields.items():
            if key != "document_type":
                row[key] = json_cell(value)

        rows.append(row)

    return columns, rows


def export_csv(records: list[dict], output_dir: Path) -> Path:
    """Export one row per document to CSV."""

    columns, rows = build_report_rows(records)

    output_path = output_dir / "idp_report.csv"

    with output_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(rows)

    return output_path


def style_worksheet(worksheet):
    """Apply basic formatting to an Excel worksheet."""

    worksheet.freeze_panes = "A2"
    worksheet.auto_filter.ref = worksheet.dimensions

    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78"
        )

    for column_cells in worksheet.columns:

        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)

        for cell in column_cells:

            value = str(cell.value) if cell.value is not None else ""
            max_length = max(max_length, len(value))

        worksheet.column_dimensions[column_letter].width = min(
            max(max_length + 2, 12),
            45
        )


def append_sheet(workbook, title: str, columns: list[str], rows: list[dict]):
    """Create and populate an Excel worksheet."""

    worksheet = workbook.create_sheet(title=title)

    worksheet.append(columns)

    for row in rows:
        worksheet.append([
            row.get(column, "")
            for column in columns
        ])

    style_worksheet(worksheet)

    return worksheet


def export_excel(records: list[dict], output_dir: Path) -> Path:
    """
    Export an Excel workbook.

    Sheets:
        Documents
        Delivery Items
        Purchase Order Items
        Invoice Items
        Vendors
    """

    workbook = Workbook()

    # -------------------------------------------------
    # SHEET 1: DOCUMENTS
    # -------------------------------------------------

    columns, document_rows = build_report_rows(records)

    documents_sheet = workbook.active
    documents_sheet.title = "Documents"

    documents_sheet.append(columns)

    for row in document_rows:
        documents_sheet.append([
            row.get(column, "")
            for column in columns
        ])

    style_worksheet(documents_sheet)

    # -------------------------------------------------
    # SHEET 2: DELIVERY ITEMS
    # -------------------------------------------------

    delivery_rows = []

    for record in records:

        fields = (
            (record.get("field_extraction") or {}).get("fields") or {}
        )

        for item in fields.get("items", []) or []:

            if isinstance(item, dict):

                delivery_rows.append({
                    "document_id": record.get("document_id"),
                    "original_filename": record.get("original_filename"),
                    "document_number": fields.get("document_number"),
                    "description": item.get("description"),
                    "ordered_quantity": item.get("ordered_quantity"),
                    "delivered_quantity": item.get("delivered_quantity"),
                    "quantity_difference": item.get("quantity_difference"),
                    "status": item.get("status"),
                })

    append_sheet(
        workbook,
        "Delivery Items",
        [
            "document_id",
            "original_filename",
            "document_number",
            "description",
            "ordered_quantity",
            "delivered_quantity",
            "quantity_difference",
            "status",
        ],
        delivery_rows,
    )

    # -------------------------------------------------
    # SHEET 3: PURCHASE ORDER ITEMS
    # -------------------------------------------------

    purchase_order_rows = []

    for record in records:

        fields = (
            (record.get("field_extraction") or {}).get("fields") or {}
        )

        if fields.get("document_type") != "purchase_order":
            continue

        for item in fields.get("line_items", []) or []:

            if isinstance(item, dict):

                purchase_order_rows.append({
                    "document_id": record.get("document_id"),
                    "original_filename": record.get("original_filename"),
                    "document_number": fields.get("document_number"),
                    **item,
                })

    po_columns = [
        "document_id",
        "original_filename",
        "document_number",
    ]

    po_item_columns = sorted({
        key
        for row in purchase_order_rows
        for key in row
        if key not in po_columns
    })

    append_sheet(
        workbook,
        "Purchase Order Items",
        po_columns + po_item_columns,
        purchase_order_rows,
    )

    # -------------------------------------------------
    # SHEET 4: INVOICE ITEMS
    # -------------------------------------------------

    invoice_rows = []

    for record in records:

        fields = (
            (record.get("field_extraction") or {}).get("fields") or {}
        )

        if fields.get("document_type") != "invoice":
            continue

        for item in fields.get("line_items", []) or []:

            if isinstance(item, dict):

                invoice_rows.append({
                    "document_id": record.get("document_id"),
                    "original_filename": record.get("original_filename"),
                    "document_number": fields.get("document_number"),
                    **item,
                })

    invoice_columns = [
        "document_id",
        "original_filename",
        "document_number",
    ]

    invoice_item_columns = sorted({
        key
        for row in invoice_rows
        for key in row
        if key not in invoice_columns
    })

    append_sheet(
        workbook,
        "Invoice Items",
        invoice_columns + invoice_item_columns,
        invoice_rows,
    )

    # -------------------------------------------------
    # SHEET 5: VENDORS
    # -------------------------------------------------

    vendor_rows = []

    for record in records:

        fields = (
            (record.get("field_extraction") or {}).get("fields") or {}
        )

        if fields.get("document_type") != "vendor_register":
            continue

        for vendor in fields.get("vendors", []) or []:

            if isinstance(vendor, dict):

                vendor_rows.append({
                    "document_id": record.get("document_id"),
                    "original_filename": record.get("original_filename"),
                    **vendor,
                })

    vendor_columns = [
        "document_id",
        "original_filename",
    ]

    vendor_item_columns = sorted({
        key
        for row in vendor_rows
        for key in row
        if key not in vendor_columns
    })

    append_sheet(
        workbook,
        "Vendors",
        vendor_columns + vendor_item_columns,
        vendor_rows,
    )

    # -------------------------------------------------
    # SAVE WORKBOOK
    # -------------------------------------------------

    output_path = output_dir / "idp_report.xlsx"

    workbook.save(output_path)

    return output_path


def export_reports(output_dir: Path = DEFAULT_OUTPUT_DIR) -> dict:
    """
    Generate consolidated CSV and Excel reports.

    Returns paths, number of exported documents,
    and names of skipped files.
    """

    output_dir.mkdir(parents=True, exist_ok=True)

    records, skipped_files = load_pipeline_results(output_dir)

    csv_path = export_csv(records, output_dir)
    excel_path = export_excel(records, output_dir)

    return {
        "status": "success",
        "documents_exported": len(records),
        "skipped_files": skipped_files,
        "csv_path": str(csv_path),
        "excel_path": str(excel_path),
    }
