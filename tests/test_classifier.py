import pytest

from src.classification.classifier import classify_document


@pytest.mark.parametrize(
    "document_type, text",
    [
        (
            "invoice",
            """
            TAX INVOICE
            Invoice Number: INV-001
            Invoice Date: 26 December 2026
            Bill To: Cedar Bay
            Subtotal: 450
            """
        ),
        (
            "receipt",
            """
            RECEIPT
            Receipt No: REC-001
            Payment Method: Card
            Thank you
            """
        ),
        (
            "purchase_order",
            """
            PURCHASE ORDER
            PO Number: PO-001
            Ordered Quantity: 10
            Unit Price: 25
            """
        ),
        (
            "delivery_note",
            """
            DELIVERY NOTE
            Delivered By: Northstar Trading
            Received By: Cedar Bay
            Quantity Delivered: 10
            """
        ),
        (
            "agreement",
            """
            CONFIDENTIALITY AGREEMENT
            The parties agree to the terms and conditions.
            Hereinafter referred to as the parties.
            """
        ),
        (
            "inspection_report",
            """
            INSPECTION REPORT
            Inspection Summary
            Inspection Date: 26 December 2026
            Inspected By: John
            Inspection Findings: Passed
            """
        ),
        (
            "service_request",
            """
            SERVICE REQUEST
            Request ID: SR-001
            Requester: John
            Requested Action: Repair
            Priority: High
            Issue: Equipment failure
            """
        ),
        (
            "vendor_register",
            """
            VENDOR REGISTER
            vendor_id,vendor_name,contact_email,vendor_status
            """
        ),
    ],
)
def test_classifies_all_supported_document_types(document_type, text):
    result = classify_document(text)

    assert result["status"] == "success"
    assert result["document_type"] == document_type
    assert result["confidence"] > 0


def test_unknown_document_returns_unknown():
    result = classify_document(
        "This document contains unrelated information."
    )

    assert result["status"] == "success"
    assert result["document_type"] == "unknown"
    assert result["confidence"] == 0.0


def test_scores_are_returned_for_all_categories():
    result = classify_document("TAX INVOICE")

    expected_categories = {
        "invoice",
        "receipt",
        "purchase_order",
        "delivery_note",
        "agreement",
        "inspection_report",
        "service_request",
        "vendor_register",
    }

    assert set(result["scores"].keys()) == expected_categories

def test_specific_keywords_have_higher_weights():
    result = classify_document(
        "INSPECTION REPORT"
    )

    assert result["document_type"] == "inspection_report"
    assert result["scores"]["inspection_report"] == 4


def test_matched_keywords_are_returned():
    result = classify_document(
        "TAX INVOICE Invoice Number: INV-001"
    )

    assert "tax invoice" in result["matched_keywords"]["invoice"]
    assert "invoice number" in result["matched_keywords"]["invoice"]


def test_classification_margin_is_returned():
    result = classify_document(
        """
        TAX INVOICE
        Invoice Number: INV-001
        Invoice Date: 26 December 2026
        Bill To: Cedar Bay
        """
    )

    assert result["score_margin"] > 0
    assert result["classification_status"] == "classified"

def test_unknown_document_has_unknown_classification_status():
    result = classify_document(
        "Unrelated document information."
    )

    assert result["classification_status"] == "unknown"
    assert result["document_type"] == "unknown"
    assert result["confidence"] == 0.0


def test_low_score_margin_requires_review():
    result = classify_document(
        """
        DELIVERY NOTE
        PO Reference: PO-001
        Received By: John
        """
    )

    assert result["document_type"] == "delivery_note"
    assert result["score_margin"] < 4
    assert result["classification_status"] == "needs_review"


def test_high_score_margin_is_classified():
    result = classify_document(
        """
        TAX INVOICE
        Invoice Number: INV-001
        Invoice Date: 26 December 2026
        Bill To: Cedar Bay
        Amount Due: 500
        """
    )

    assert result["score_margin"] >= 4
    assert result["classification_status"] == "classified"


def test_equal_scores_require_review():
    result = classify_document(
        """
        DELIVERY NOTE
        PURCHASE ORDER
        """
    )

    assert result["score_margin"] == 0
    assert result["classification_status"] == "needs_review"


def test_unknown_document_does_not_require_review():
    result = classify_document(
        "This document contains unrelated information."
    )

    assert result["document_type"] == "unknown"
    assert result["classification_status"] == "unknown"