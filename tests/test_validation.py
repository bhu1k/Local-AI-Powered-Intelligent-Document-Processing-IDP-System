
import pytest

from src.validation.validator import validate_fields


@pytest.mark.parametrize(
    "fields, expected",
    [
        (
            {
                "document_type": "invoice",
                "document_number": "INV-001",
                "date": "24 December 2026",
                "vendor": "Northstar Trading",
                "customer": "Cedar Bay",
                "currency": "AED",
                "subtotal": 450.0,
                "vat": 22.5,
                "total": 472.5
            },
            "passed"
        ),
        (
            {
                "document_type": "invoice",
                "document_number": "INV-002",
                "date": "24 December 2026",
                "vendor": "Northstar Trading",
                "customer": "Cedar Bay",
                "currency": "AED",
                "subtotal": 450.0,
                "vat": 22.5,
                "total": 500.0
            },
            "failed"
        ),
        (
            {
                "document_type": "invoice",
                "document_number": "INV-003",
                "date": "24 December 2026",
                "vendor": None,
                "customer": "Cedar Bay",
                "currency": "AED",
                "subtotal": 450.0,
                "vat": 22.5,
                "total": 472.5
            },
            "failed"
        ),
        (
            {
                "document_type": "service_request",
                "document_number": "SR-001",
                "requester": "Cedar Bay",
                "request_date": "24 December 2026",
                "asset": "Forklift FL-009",
                "issue": "Tyre worn",
                "priority": "Medium",
                "requested_action": "Inspect and advise"
            },
            "passed"
        ),
        (
            {
                "document_type": "agreement",
                "agreement_subtype": "service_agreement",
                "document_number": "NSA-SVC-2026-031",
                "effective_date": "01 December 2026",
                "parties": ["Northstar Trading", "Cedar Bay"],
                "service": "Equipment inspection",
                "term": "12 months",
                "service_fee": "AED 3,600",
                "payment_terms": "Within 15 days",
                "renewal": "Written agreement required",
                "termination": "30 days notice",
                "governing_law": "United Arab Emirates"
            },
            "passed"
        ),
        (
            {
                "document_type": "agreement",
                "agreement_subtype": "service_agreement",
                "document_number": "NSA-SVC-2026-032",
                "effective_date": "01 December 2026",
                "parties": ["Northstar Trading"],
                "service": "Equipment inspection",
                "term": "12 months",
                "service_fee": "AED 3,600",
                "payment_terms": "Within 15 days",
                "renewal": "Written agreement required",
                "termination": "30 days notice",
                "governing_law": "United Arab Emirates"
            },
            "failed"
        ),
        (
            {
                "document_type": "agreement",
                "agreement_subtype": "confidentiality_agreement",
                "document_number": "NDA-2026-042",
                "effective_date": "22 December 2026",
                "disclosing_party": "Northstar Trading",
                "receiving_party": "Cedar Bay",
                "purpose": "Business partnership evaluation",
                "confidentiality_period": "3 years",
                "permitted_use": "Evaluation only",
                "governing_law": "United Arab Emirates"
            },
            "passed"
        ),
        (
            {
                "document_type": "inspection_report",
                "document_number": "EIR-2026-119",
                "inspection_date": "20 December 2026",
                "asset": "Forklift FL-009",
                "recommendation": "Replace front-left tyre",
                "test_results": {"brake_test": "PASS"}
            },
            "passed"
        ),
        (
            {
                "document_type": "vendor_register",
                "total_vendors": 1,
                "vendors": [
                    {
                        "vendor_id": "V-001",
                        "vendor_name": "Northstar Trading",
                        "country": "UAE",
                        "contact_email": "ap@example.com",
                        "status": "Active"
                    }
                ]
            },
            "passed"
        ),
    ]
)
def test_field_validation(fields, expected):

    result = validate_fields(fields)

    assert result["status"] == expected, (
        f"Expected {expected}, got {result['status']}. "
        f"Errors: {result.get('errors')}"
    )

# --------------------------------------------------
# ADDITIONAL BUSINESS VALIDATION TESTS
# --------------------------------------------------


def test_invoice_missing_vat_returns_warning():

    fields = {
        "document_type": "invoice",
        "document_number": "INV-010",
        "date": "24 December 2026",
        "vendor": "Northstar Trading",
        "customer": "Cedar Bay",
        "currency": "AED",
        "subtotal": 450.0,
        "vat": None,
        "total": 450.0
    }

    result = validate_fields(fields)

    assert result["status"] == "warning"
    assert "VAT is missing; total cannot be fully reconciled." in result["warnings"]


def test_invoice_amount_within_tolerance_passes():

    fields = {
        "document_type": "invoice",
        "document_number": "INV-011",
        "date": "24 December 2026",
        "vendor": "Northstar Trading",
        "customer": "Cedar Bay",
        "currency": "AED",
        "subtotal": 100.0,
        "vat": 5.0,
        "total": 105.01
    }

    result = validate_fields(fields)

    assert result["status"] == "passed"


def test_receipt_with_missing_required_field_fails():

    fields = {
        "document_type": "receipt",
        "document_number": "RCP-001",
        "date": "24 December 2026",
        "vendor": "Northstar Trading",
        "customer": None,
        "currency": "AED",
        "total": 105.0
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Required field is missing: customer" in result["errors"]


def test_purchase_order_missing_vat_returns_warning():

    fields = {
        "document_type": "purchase_order",
        "document_number": "PO-001",
        "date": "24 December 2026",
        "buyer": "Cedar Bay",
        "supplier": "Northstar Trading",
        "currency": "AED",
        "subtotal": 500.0,
        "vat": None,
        "total": 500.0
    }

    result = validate_fields(fields)

    assert result["status"] == "warning"
    assert len(result["warnings"]) == 1


# --------------------------------------------------
# VENDOR REGISTER VALIDATION
# --------------------------------------------------


def test_vendor_register_with_no_records_fails():

    fields = {
        "document_type": "vendor_register",
        "total_vendors": 0,
        "vendors": []
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Vendor register contains no vendor records." in result["errors"]


def test_vendor_register_detects_duplicate_ids():

    fields = {
        "document_type": "vendor_register",
        "total_vendors": 2,
        "vendors": [
            {
                "vendor_id": "V-001",
                "vendor_name": "Northstar Trading",
                "country": "UAE",
                "contact_email": "northstar@example.com",
                "status": "Active"
            },
            {
                "vendor_id": "V-001",
                "vendor_name": "Cedar Supplies",
                "country": "UAE",
                "contact_email": "cedar@example.com",
                "status": "Active"
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert any("duplicate vendor ID V-001" in error for error in result["errors"])


def test_vendor_register_detects_missing_vendor_id():

    fields = {
        "document_type": "vendor_register",
        "total_vendors": 1,
        "vendors": [
            {
                "vendor_name": "Northstar Trading",
                "country": "UAE",
                "contact_email": "northstar@example.com",
                "status": "Active"
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert any("missing vendor ID" in error for error in result["errors"])


def test_vendor_register_detects_missing_vendor_name():

    fields = {
        "document_type": "vendor_register",
        "total_vendors": 1,
        "vendors": [
            {
                "vendor_id": "V-001",
                "vendor_name": "",
                "country": "UAE",
                "contact_email": "northstar@example.com",
                "status": "Active"
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert any("missing vendor name" in error for error in result["errors"])


@pytest.mark.parametrize(
    "email",
    [
        "",
        "invalid-email",
        "missing-at.example.com",
        "missing-domain@",
        "two@@example.com"
    ]
)
def test_vendor_register_rejects_invalid_email(email):

    fields = {
        "document_type": "vendor_register",
        "total_vendors": 1,
        "vendors": [
            {
                "vendor_id": "V-001",
                "vendor_name": "Northstar Trading",
                "country": "UAE",
                "contact_email": email,
                "status": "Active"
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert any("invalid email address" in error for error in result["errors"])


def test_vendor_register_missing_country_and_status_returns_warnings():

    fields = {
        "document_type": "vendor_register",
        "total_vendors": 1,
        "vendors": [
            {
                "vendor_id": "V-001",
                "vendor_name": "Northstar Trading",
                "contact_email": "northstar@example.com"
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "warning"
    assert len(result["warnings"]) == 2


def test_vendor_register_declared_count_mismatch_returns_warning():

    fields = {
        "document_type": "vendor_register",
        "total_vendors": 5,
        "vendors": [
            {
                "vendor_id": "V-001",
                "vendor_name": "Northstar Trading",
                "country": "UAE",
                "contact_email": "northstar@example.com",
                "status": "Active"
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "warning"
    assert any("Declared vendor count" in warning for warning in result["warnings"])


# --------------------------------------------------
# AGREEMENT VALIDATION
# --------------------------------------------------


def test_agreement_with_unknown_subtype_fails():

    fields = {
        "document_type": "agreement",
        "agreement_subtype": "unknown"
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Unknown or missing agreement subtype." in result["errors"]


def test_agreement_with_missing_subtype_fails():

    fields = {
        "document_type": "agreement"
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Unknown or missing agreement subtype." in result["errors"]


def test_service_agreement_with_non_list_parties_fails():

    fields = {
        "document_type": "agreement",
        "agreement_subtype": "service_agreement",
        "document_number": "SA-001",
        "effective_date": "01 December 2026",
        "parties": "Northstar Trading and Cedar Bay",
        "service": "Equipment inspection",
        "term": "12 months",
        "service_fee": "AED 3600",
        "payment_terms": "Within 15 days",
        "renewal": "Written agreement required",
        "termination": "30 days notice",
        "governing_law": "United Arab Emirates"
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Service agreement must contain at least two parties." in result["errors"]


def test_confidentiality_agreement_missing_required_field_fails():

    fields = {
        "document_type": "agreement",
        "agreement_subtype": "confidentiality_agreement",
        "document_number": "NDA-001",
        "effective_date": "22 December 2026",
        "disclosing_party": "Northstar Trading",
        "receiving_party": "Cedar Bay",
        "purpose": "Business evaluation",
        "confidentiality_period": "3 years",
        "permitted_use": ""
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Required field is missing: permitted_use" in result["errors"]


# --------------------------------------------------
# DELIVERY NOTE VALIDATION
# --------------------------------------------------


def test_delivery_note_without_items_fails():

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-001",
        "related_po": "PO-001",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": []
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Delivery note contains no line items." in result["errors"]


@pytest.mark.parametrize(
    "ordered_quantity, delivered_quantity",
    [
        (-1, 5),
        (5, -1),
        (-1, -1)
    ]
)
def test_delivery_note_rejects_negative_quantities(
    ordered_quantity,
    delivered_quantity
):

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-002",
        "related_po": "PO-002",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": [
            {
                "description": "Office chairs",
                "ordered_quantity": ordered_quantity,
                "delivered_quantity": delivered_quantity
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert len(result["errors"]) >= 1


# --------------------------------------------------
# UNKNOWN DOCUMENT TYPE
# --------------------------------------------------


def test_unknown_document_type_returns_warning():

    fields = {
        "document_type": "unknown_document"
    }

    result = validate_fields(fields)

    assert result["status"] == "warning"
    assert result["errors"] == []
    assert "Validation rules are not yet defined for unknown_document." in result["warnings"]


# --------------------------------------------------
# DELIVERY NOTE ROBUSTNESS TESTS
# --------------------------------------------------


def test_delivery_note_missing_ordered_quantity_fails():

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-010",
        "related_po": "PO-010",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": [
            {
                "description": "Office chairs",
                "delivered_quantity": 5
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Item 1: ordered_quantity is missing." in result["errors"]


def test_delivery_note_missing_delivered_quantity_fails():

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-011",
        "related_po": "PO-011",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": [
            {
                "description": "Office chairs",
                "ordered_quantity": 5
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Item 1: delivered_quantity is missing." in result["errors"]


@pytest.mark.parametrize(
    "quantity_field",
    ["ordered_quantity", "delivered_quantity"]
)
def test_delivery_note_rejects_non_numeric_quantities(quantity_field):

    item = {
        "description": "Office chairs",
        "ordered_quantity": 5,
        "delivered_quantity": 5
    }

    item[quantity_field] = "five"

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-012",
        "related_po": "PO-012",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": [item]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert any(
        f"{quantity_field} must be numeric" in error
        for error in result["errors"]
    )


def test_delivery_note_rejects_boolean_quantities():

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-013",
        "related_po": "PO-013",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": [
            {
                "description": "Office chairs",
                "ordered_quantity": True,
                "delivered_quantity": 5
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert any(
        "ordered_quantity must be numeric" in error
        for error in result["errors"]
    )


def test_delivery_note_rejects_non_dictionary_item():

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-014",
        "related_po": "PO-014",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": ["invalid item"]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Item 1: line item must be an object." in result["errors"]


def test_delivery_note_rejects_non_list_items():

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-015",
        "related_po": "PO-015",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": {
            "description": "Office chairs",
            "ordered_quantity": 5,
            "delivered_quantity": 5
        }
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert "Delivery note items must be a list." in result["errors"]


@pytest.mark.parametrize(
    "quantity",
    [
        float("nan"),
        float("inf"),
        float("-inf")
    ]
)
def test_delivery_note_rejects_non_finite_quantities(quantity):

    fields = {
        "document_type": "delivery_note",
        "document_number": "DN-016",
        "related_po": "PO-016",
        "delivery_date": "24 December 2026",
        "supplier": "Northstar Trading",
        "receiver": "Cedar Bay",
        "items": [
            {
                "description": "Office chairs",
                "ordered_quantity": quantity,
                "delivered_quantity": 5
            }
        ]
    }

    result = validate_fields(fields)

    assert result["status"] == "failed"
    assert any(
        "ordered_quantity must be numeric" in error
        for error in result["errors"]
    )
