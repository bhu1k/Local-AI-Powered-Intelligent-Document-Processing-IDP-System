
import pytest

from src.extraction.field_extractor import (
    find_value,
    find_labeled_value,
    normalize_amount,
    find_amount,
    extract_vendor_records,
    extract_delivery_items,
    extract_fields,
)


# --------------------------------------------------
# Helper function tests
# --------------------------------------------------

def test_find_value_returns_matching_value():
    result = find_value(
        r"Invoice Number:\s*([A-Z0-9-]+)",
        "Invoice Number: INV-001"
    )

    assert result == "INV-001"


def test_find_value_returns_none_when_no_match():
    result = find_value(
        r"Invoice Number:\s*([A-Z0-9-]+)",
        "No invoice number here"
    )

    assert result is None


def test_find_labeled_value():
    result = find_labeled_value(
        "Asset",
        "Asset: Forklift FL-009"
    )

    assert result == "Forklift FL-009"


def test_find_labeled_value_returns_none():
    result = find_labeled_value(
        "Asset",
        "Equipment: Forklift"
    )

    assert result is None


@pytest.mark.parametrize(
    "value, expected",
    [
        ("94,50", 94.50),
        ("1,234.50", 1234.50),
        ("450.00", 450.00),
        ("1 234.50", 1234.50),
        (None, None),
        ("invalid", None),
    ]
)
def test_normalize_amount(value, expected):
    assert normalize_amount(value) == expected


def test_find_amount_with_aed():
    result = find_amount(
        r"\bTotal\b",
        "Total: AED 472.50"
    )

    assert result == 472.50


def test_find_amount_returns_none_when_missing():
    result = find_amount(
        r"\bTotal\b",
        "No total amount"
    )

    assert result is None


# --------------------------------------------------
# Vendor record extraction tests
# --------------------------------------------------

def test_extract_vendor_records():
    text = """
    vendor_id | vendor_name | country | email | status
    V-001 | Northstar Trading | UAE | northstar@example.com | active
    V-002 | Cedar Bay Supplies | India | cedar@example.com | active
    """

    vendors = extract_vendor_records(text)

    assert len(vendors) == 2

    assert vendors[0] == {
        "vendor_id": "V-001",
        "vendor_name": "Northstar Trading",
        "country": "UAE",
        "contact_email": "northstar@example.com",
        "status": "active"
    }

    assert vendors[1]["vendor_id"] == "V-002"


def test_extract_vendor_records_skips_invalid_rows():
    text = """
    vendor_id | vendor_name | country | email | status
    INVALID | Wrong Vendor | UAE | wrong@example.com | active
    V-003 | Valid Vendor | UAE | valid@example.com | active
    V-004 | Missing Columns
    """

    vendors = extract_vendor_records(text)

    assert len(vendors) == 1
    assert vendors[0]["vendor_id"] == "V-003"


def test_extract_vendor_records_empty_text():
    assert extract_vendor_records("") == []


# --------------------------------------------------
# Delivery item extraction tests
# --------------------------------------------------

def test_extract_delivery_items():
    text = """
    Item 1
    Safety Gloves | Ordered 100 | Delivered 100

    Item 2
    Safety Shoes | Ordered 50 | Delivered 40

    Item 3
    Helmets | Ordered 20 | Delivered 25
    """

    items = extract_delivery_items(text)

    assert len(items) == 3

    assert items[0]["status"] == "complete"
    assert items[0]["quantity_difference"] == 0

    assert items[1]["status"] == "short_delivery"
    assert items[1]["quantity_difference"] == 10

    assert items[2]["status"] == "over_delivery"
    assert items[2]["quantity_difference"] == -5


def test_extract_delivery_items_empty_text():
    assert extract_delivery_items("") == []


# --------------------------------------------------
# Invoice extraction
# --------------------------------------------------

def test_extract_invoice_fields():
    text = """
    Invoice Number: INV-001
    Invoice Date: 24 December 2026
    Vendor: Northstar Trading
    Customer: Cedar Bay
    Currency: AED
    Subtotal: 450.00
    VAT (5%): 22.50
    Total: AED 472.50
    Payment terms: 30 days
    """

    result = extract_fields(text, "invoice")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["document_type"] == "invoice"
    assert fields["document_number"] == "INV-001"
    assert fields["date"] == "24 December 2026"
    assert fields["vendor"] == "Northstar Trading"
    assert fields["customer"] == "Cedar Bay"
    assert fields["currency"] == "AED"
    assert fields["subtotal"] == 450.00
    assert fields["vat"] == 22.50
    assert fields["total"] == 472.50
    assert fields["payment_terms"] == "30 days"


# --------------------------------------------------
# Receipt extraction
# --------------------------------------------------

def test_extract_receipt_fields():
    text = """
    Receipt Number: RCP-001
    Date: 2026-12-24
    Vendor: Cedar Bay Supplies
    Customer: Northstar Trading
    Currency: AED
    Safety gloves 2 x 25.00 50.00
    Protective goggles 1 x 40.00 40.00
    Payment method: Card (demo)
    Subtotal: 100.00
    VAT: 5.00
    Total: 105.00
    """

    result = extract_fields(text, "receipt")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["document_number"] == "RCP-001"
    assert fields["date"] == "2026-12-24"
    assert fields["vendor"] == "Cedar Bay Supplies"
    assert fields["customer"] == "Northstar Trading"
    assert fields["subtotal"] == 100.00
    assert fields["vat"] == 5.00
    assert fields["total"] == 105.00

    assert fields["payment_method"] == "Card"

    assert len(fields["line_items"]) == 2

    assert fields["line_items"][0] == {
        "item_code": None,
        "description": "Safety gloves",
        "quantity": 2.0,
        "unit_price": 25.0,
        "total_price": 50.0
    }

    assert fields["line_items"][1]["description"] == "Protective goggles"
    assert fields["line_items"][1]["quantity"] == 1.0
    assert fields["line_items"][1]["total_price"] == 40.0

def test_extract_receipt_fields_with_column_layout():
    text = """
    CEDAR BAY OFFICE SUPPLIES
    RECEIPT
    Receipt No: CBO-RCP-2026-127
    Date: 24 December 2026
    Customer: Northstar Demo Trading LLC
    Currency: AED

    Description
    Quantity
    Unit price
    Amount
    Printer paper (A4)
    3
    18.00
    54.00
    Ink cartridges
    2
    65.00
    130.00
    Document folders
    5
    8.00
    40.00

    Subtotal: AED 224.00
    VAT (5%): AED 11.20
    TOTAL: AED 235.20
    Payment method: Card (demo)
    """

    result = extract_fields(text, "receipt")

    assert result["status"] == "success"

    fields = result["fields"]
    items = fields["line_items"]

    assert len(items) == 3

    assert items[0] == {
        "item_code": None,
        "description": "Printer paper (A4)",
        "quantity": 3.0,
        "unit_price": 18.0,
        "total_price": 54.0
    }

    assert items[1]["description"] == "Ink cartridges"
    assert items[1]["quantity"] == 2.0
    assert items[1]["unit_price"] == 65.0
    assert items[1]["total_price"] == 130.0

    assert items[2]["description"] == "Document folders"
    assert items[2]["quantity"] == 5.0
    assert items[2]["unit_price"] == 8.0
    assert items[2]["total_price"] == 40.0

    assert fields["subtotal"] == 224.0
    assert fields["vat"] == 11.2
    assert fields["total"] == 235.2

def test_receipt_uses_first_line_when_vendor_missing():
    text = """
    CEDAR BAY OFFICE SUPPLIES
    Receipt Number: RCP-002
    Date: 2026-12-24
    Total: 50.00
    """

    result = extract_fields(text, "receipt")

    assert result["fields"]["vendor"] == "CEDAR BAY OFFICE SUPPLIES"


def test_receipt_with_empty_text():
    result = extract_fields("", "receipt")

    assert result["status"] == "success"
    assert result["fields"]["vendor"] is None


# --------------------------------------------------
# Purchase order extraction
# --------------------------------------------------

def test_extract_purchase_order_fields():
    text = """
    PO Number: PO-001
    Order Date: 24 December 2026
    Buyer: Cedar Bay
    Supplier: Northstar Trading
    Currency: AED
    Subtotal: 1000.00
    VAT: 50.00
    Grand Total: 1050.00
    Delivery location
    Warehouse 4, Demo Industrial Zone
    """

    result = extract_fields(text, "purchase_order")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["document_number"] == "PO-001"
    assert fields["date"] == "24 December 2026"
    assert fields["buyer"] == "Cedar Bay"
    assert fields["supplier"] == "Northstar Trading"
    assert fields["currency"] == "AED"
    assert fields["subtotal"] == 1000.00
    assert fields["vat"] == 50.00
    assert fields["total"] == 1050.00
    assert fields["delivery_location"] == "Warehouse 4, Demo Industrial Zone"


# --------------------------------------------------
# Agreement extraction
# --------------------------------------------------

def test_extract_service_agreement_fields():
    text = """
    Contract ID: SA-001
    Effective date
    24 December 2026
    Parties
    Cedar Bay and Northstar Trading
    Service
    Equipment maintenance
    Term
    12 months
    Service fee
    AED 5000
    Payment terms
    Monthly
    Renewal
    Annual
    Termination
    30 days notice
    Governing law
    UAE
    Signatories
    Authorized representatives
    """

    result = extract_fields(text, "agreement")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["agreement_subtype"] == "service_agreement"
    assert fields["document_number"] == "SA-001"
    assert fields["effective_date"] == "24 December 2026"
    assert fields["parties"] == [
        "Cedar Bay",
        "Northstar Trading"
    ]
    assert fields["service"] == "Equipment maintenance"
    assert fields["term"] == "12 months"
    assert fields["service_fee"] == "AED 5000"
    assert fields["payment_terms"] == "Monthly"
    assert fields["renewal"] == "Annual"
    assert fields["termination"] == "30 days notice"
    assert fields["governing_law"] == "UAE"
    assert fields["signatories"] == "Authorized representatives"


def test_extract_confidentiality_agreement_fields():
    text = """
    Agreement ID: NDA-001
    Effective date: 24 December 2026
    Disclosing party: Northstar Trading
    Receiving party: Cedar Bay
    Purpose: Business collaboration
    Confidentiality period: 3 years
    Permitted use: Evaluation only
    Governing law: UAE
    """

    result = extract_fields(text, "agreement")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["agreement_subtype"] == "confidentiality_agreement"
    assert fields["document_number"] == "NDA-001"
    assert fields["effective_date"] == "24 December 2026"
    assert fields["disclosing_party"] == "Northstar Trading"
    assert fields["receiving_party"] == "Cedar Bay"
    assert fields["purpose"] == "Business collaboration"
    assert fields["confidentiality_period"] == "3 years"
    assert fields["permitted_use"] == "Evaluation only"
    assert fields["governing_law"] == "UAE"


# --------------------------------------------------
# Inspection report extraction
# --------------------------------------------------

def test_extract_inspection_report_fields():
    text = """
    EIR-2026-001
    Inspection date: 24 December 2026
    Asset: Forklift FL-009
    Inspector
    John Smith
    Site
    Dubai Warehouse
    Brake test: PASS
    Horn test: PASS
    Front-left tyre: Good
    Visual condition
    Good
    Overall result
    PASS
    Recommendation: Continue operation
    Next inspection
    24 June 2027
    """

    result = extract_fields(text, "inspection_report")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["document_number"] == "EIR-2026-001"
    assert fields["inspection_date"] == "24 December 2026"
    assert fields["asset"] == "Forklift FL-009"
    assert fields["inspector"] == "John Smith"
    assert fields["site"] == "Dubai Warehouse"
    assert fields["test_results"]["brake_test"] == "PASS"
    assert fields["test_results"]["horn_test"] == "PASS"
    assert fields["findings"]["visual_condition"] == "Good"
    assert fields["findings"]["tyre_condition"] == "Good"
    assert fields["overall_result"] == "PASS"
    assert fields["recommendation"] == "Continue operation"
    assert fields["next_inspection"] == "24 June 2027"


def test_inspection_report_uses_alternative_labels():
    text = """
    Report ID
    EIR-2026-002
    Inspection date
    24 December 2026
    Equipment
    Generator G-100
    Brake test
    PASS
    Horn test
    FAIL
    Tyre condition
    Fair
    Recommended action
    Repair required
    """

    result = extract_fields(text, "inspection_report")

    fields = result["fields"]

    assert fields["document_number"] == "EIR-2026-002"
    assert fields["asset"] == "Generator G-100"
    assert fields["test_results"]["horn_test"] == "FAIL"
    assert fields["findings"]["tyre_condition"] == "Fair"
    assert fields["recommendation"] == "Repair required"


# --------------------------------------------------
# Service request extraction
# --------------------------------------------------

def test_extract_service_request_fields():
    text = """
    Request ID: SR-001
    Requester: John Smith
    Request date: 24 December 2026
    Asset: Pump P-100
    Issue: Abnormal vibration
    Priority: High
    Requested action: Inspect and repair
    """

    result = extract_fields(text, "service_request")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["document_number"] == "SR-001"
    assert fields["requester"] == "John Smith"
    assert fields["request_date"] == "24 December 2026"
    assert fields["asset"] == "Pump P-100"
    assert fields["issue"] == "Abnormal vibration"
    assert fields["priority"] == "High"
    assert fields["requested_action"] == "Inspect and repair"


# --------------------------------------------------
# Delivery note extraction
# --------------------------------------------------

def test_extract_delivery_note_fields():
    text = """
    Delivery note number
    DN-001
    Related PO
    PO-001
    Delivery date
    24 December 2026
    Supplier
    Northstar Trading
    Received by
    John Smith

    Item 1
    Safety Gloves | Ordered 100 | Delivered 100

    Item 2
    Safety Shoes | Ordered 50 | Delivered 40

    Condition
    Packaging damaged
    Receiver note
    Ten pairs missing
    """

    result = extract_fields(text, "delivery_note")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["document_number"] == "DN-001"
    assert fields["related_po"] == "PO-001"
    assert fields["delivery_date"] == "24 December 2026"
    assert fields["supplier"] == "Northstar Trading"
    assert fields["receiver"] == "John Smith"

    assert len(fields["items"]) == 2
    assert fields["total_ordered_quantity"] == 150
    assert fields["total_delivered_quantity"] == 140

    assert len(fields["exceptions"]) == 3
    assert any(
        "Safety Shoes" in exception
        for exception in fields["exceptions"]
    )
    assert any(
        "Packaging damaged" in exception
        for exception in fields["exceptions"]
    )


def test_delivery_note_without_items():
    text = """
    Delivery note number
    DN-002
    Related PO
    PO-002
    Supplier
    Northstar Trading
    """

    result = extract_fields(text, "delivery_note")

    fields = result["fields"]

    assert fields["items"] == []
    assert fields["total_ordered_quantity"] == 0
    assert fields["total_delivered_quantity"] == 0
    assert fields["exceptions"] == []


# --------------------------------------------------
# Vendor register extraction
# --------------------------------------------------

def test_extract_vendor_register_fields():
    text = """
    vendor_id | vendor_name | country | email | status
    V-001 | Northstar Trading | UAE | northstar@example.com | active
    V-002 | Cedar Bay Supplies | India | cedar@example.com | active
    """

    result = extract_fields(text, "vendor_register")

    assert result["status"] == "success"

    fields = result["fields"]

    assert fields["document_type"] == "vendor_register"
    assert fields["total_vendors"] == 2
    assert len(fields["vendors"]) == 2


def test_vendor_register_with_no_records():
    result = extract_fields(
        "No vendor records found",
        "vendor_register"
    )

    assert result["status"] == "success"
    assert result["fields"]["total_vendors"] == 0
    assert result["fields"]["vendors"] == []


# --------------------------------------------------
# Unsupported document type
# --------------------------------------------------

def test_extract_fields_unsupported_document_type():
    result = extract_fields(
        "Some document text",
        "unknown_document"
    )

    assert result["status"] == "unsupported"
    assert (
        result["reason"]
        == "Field extraction not implemented for unknown_document"
    )
