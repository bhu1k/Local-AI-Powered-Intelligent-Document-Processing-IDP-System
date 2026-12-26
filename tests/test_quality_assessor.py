
from src.validation.quality_assessor import (
    assess_extraction_quality,
    value_exists_in_source,
)


def test_value_exists_in_source():
    source = "Request ID: SR-2026-204"

    assert value_exists_in_source("SR-2026-204", source)


def test_numeric_equivalence():
    source = "Unit price: 25"

    assert value_exists_in_source(25.0, source)


def test_service_request_all_fields_supported():

    source = """
    Request ID: SR-2026-204
    Requester: Cedar Bay Facilities
    Request date: 23 December 2026
    Asset: Forklift FL-009
    Issue: Front-left tyre appears worn.
    Priority: Medium
    Requested action: Inspect and advise whether replacement is required.
    """

    fields = {
        "document_type": "service_request",
        "document_number": "SR-2026-204",
        "requester": "Cedar Bay Facilities",
        "request_date": "23 December 2026",
        "asset": "Forklift FL-009",
        "issue": "Front-left tyre appears worn.",
        "priority": "Medium",
        "requested_action": "Inspect and advise whether replacement is required."
    }

    result = assess_extraction_quality(
        "service_request",
        fields,
        source
    )

    assert result["status"] == "passed"
    assert result["summary"]["supported_fields"] == 7
    assert result["summary"]["fields_needing_review"] == 0
    assert result["summary"]["match_percentage"] == 100.0


def test_missing_source_support_needs_review():

    result = assess_extraction_quality(
        "service_request",
        {"requester": "Unknown Company"},
        "Request ID: SR-2026-204"
    )

    assert result["status"] == "needs_review"
    assert result["summary"]["fields_needing_review"] == 1


def test_null_field_is_not_provided():

    result = assess_extraction_quality(
        "service_request",
        {"requester": None},
        "Request ID: SR-2026-204"
    )

    assert result["summary"]["not_provided_fields"] == 1


def test_derived_fields_are_identified():

    result = assess_extraction_quality(
        "delivery_note",
        {"quantity_difference": 2},
        "Ordered quantity: 10"
    )

    assert result["summary"]["derived_fields"] == 1


def test_empty_source_text_fails():

    result = assess_extraction_quality(
        "invoice",
        {"vendor": "ABC Company"},
        ""
    )

    assert result["status"] == "failed"


def test_nested_line_items():

    result = assess_extraction_quality(
        "invoice",
        {
            "line_items": [
                {
                    "description": "Safety gloves",
                    "quantity": 10,
                    "unit_price": 25.0
                }
            ]
        },
        "Safety gloves Quantity 10 Unit price 25"
    )

    assert result["summary"]["supported_fields"] == 3
    assert result["summary"]["fields_needing_review"] == 0


def test_nested_vendor_records_with_business_status():

    source = """
    V-001 Northstar Demo Trading LLC UAE
    ap@example.invalid Active
    V-002 Cedar Bay Supplies FZE UAE
    procurement@example.invalid Pending
    """

    fields = {
        "total_vendors": 2,
        "vendors": [
            {
                "vendor_id": "V-001",
                "vendor_name": "Northstar Demo Trading LLC",
                "country": "UAE",
                "contact_email": "ap@example.invalid",
                "status": "Active"
            },
            {
                "vendor_id": "V-002",
                "vendor_name": "Cedar Bay Supplies FZE",
                "country": "UAE",
                "contact_email": "procurement@example.invalid",
                "status": "Pending"
            }
        ]
    }

    result = assess_extraction_quality(
        "vendor_register",
        fields,
        source
    )

    assert result["status"] == "passed"
    assert result["summary"]["fields_needing_review"] == 0
    assert result["summary"]["supported_fields"] == 10

def test_decimal_comma_matches_decimal_point():

    source = "Subtotal: 90.00 VAT: 4.50 TOTAL: 94,50"

    assert value_exists_in_source(94.5, source)


def test_delivery_item_status_is_derived():

    source = """
    Item 1
    Safety gloves | Ordered 10 | Delivered 10

    Item 2
    Protective goggles | Ordered 5 | Delivered 4
    """

    fields = {
        "items": [
            {
                "description": "Safety gloves",
                "ordered_quantity": 10,
                "delivered_quantity": 10,
                "quantity_difference": 0,
                "status": "complete"
            },
            {
                "description": "Protective goggles",
                "ordered_quantity": 5,
                "delivered_quantity": 4,
                "quantity_difference": 1,
                "status": "short_delivery"
            }
        ]
    }

    result = assess_extraction_quality(
        "delivery_note",
        fields,
        source
    )

    items = result["fields"]["items"]

    assert items[0]["status"]["status"] == "derived"
    assert items[1]["status"]["status"] == "derived"


def test_delivery_totals_are_derived():

    fields = {
        "total_ordered_quantity": 15,
        "total_delivered_quantity": 14
    }

    result = assess_extraction_quality(
        "delivery_note",
        fields,
        "Ordered 10 Delivered 10 Ordered 5 Delivered 4"
    )

    assert result["fields"]["total_ordered_quantity"]["status"] == "derived"
    assert result["fields"]["total_delivered_quantity"]["status"] == "derived"

    assert result["summary"]["derived_fields"] == 2
    assert result["summary"]["fields_needing_review"] == 0