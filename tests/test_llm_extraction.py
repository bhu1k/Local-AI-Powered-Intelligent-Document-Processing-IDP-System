import pytest

from src.LLM.field_extractor import (
    extract_fields_with_LLM,
    get_document_schemas,
    build_extraction_prompt,
)

from src.LLM.schemas import (
    InvoiceSchema,
    PurchaseOrderSchema,
)


TEST_DOCUMENTS = [
    (
        "invoice",
        "invoice",
        """
        TAX INVOICE
        Invoice number: INV-001
        Invoice date: 24 December 2026
        Vendor: Northstar Trading
        Customer: Cedar Bay
        Currency: AED
        Subtotal: 450.00
        Item 1
        Industrial safety gloves | Qty 10 | Unit price 25.00
        Item 2
        Protective goggles | Qty 5 | Unit price 40.00
        VAT: 22.50
        Total: 472.50
        """
    ),
    (
        "service_agreement",
        "agreement",
        """
        SERVICE AGREEMENT
        Contract ID: NSA-SVC-2026-031
        Effective date: 01 December 2026
        Parties: Northstar Trading and Cedar Bay
        Service: Quarterly equipment inspection
        Term: 12 months
        Service fee: AED 3,600 per quarter
        Payment terms: Within 15 days of invoice
        Renewal: Written agreement required
        Termination: 30 days written notice
        Governing law: United Arab Emirates
        Signatories: A. Example / B. Sample
        """
    ),
    (
        "confidentiality_agreement",
        "agreement",
        """
        CONFIDENTIALITY AGREEMENT
        Agreement number: NDA-2026-015
        Effective date: 24 December 2026
        Disclosing party: Northstar Trading
        Receiving party: Cedar Bay
        Purpose: Evaluation of a potential business partnership
        Confidentiality period: 3 years
        Permitted use: Only for evaluating the proposed partnership
        Governing law: United Arab Emirates
        """
    ),
    (
        "receipt",
        "receipt",
        """
        RECEIPT
        Receipt number: RCP-001
        Date: 24 December 2026
        Vendor: Northstar Trading
        Customer: Cedar Bay
        Currency: AED
        Subtotal: 90.00
        VAT: 4.50
        Total: 94.50
        """
    ),
    (
        "purchase_order",
        "purchase_order",
        """
        PURCHASE ORDER
        PO Number: PO-001
        Order Date: 24 December 2026
        Buyer: Cedar Bay
        Supplier: Northstar Trading
        Currency: AED
        Item A-101 | Industrial safety gloves | Qty 10 | Unit price 25.00 | Total 250.00
        Item A-205 | Protective goggles | Qty 5 | Unit price 40.00 | Total 200.00
        Subtotal: 450.00
        VAT: 22.50
        Grand Total: 472.50
        """
    ),
    (
        "service_request",
        "service_request",
        """
        SERVICE REQUEST
        Request ID: SR-001
        Requester: Cedar Bay
        Request date: 24 December 2026
        Asset: Forklift FL-009
        Issue: Front-left tyre worn
        Priority: Medium
        Requested action: Inspect and advise.
        """
    ),
    (
        "inspection_report",
        "inspection_report",
        """
        EQUIPMENT INSPECTION REPORT
        Report ID: EIR-2026-119
        Inspection date: 20 December 2026
        Site: Cedar Bay Warehouse
        Asset: Forklift FL-009
        Inspector: Jordan Example
        Brake test: PASS
        Horn test: PASS
        Front-left tyre: ACTION REQUIRED
        Overall result: CONDITIONAL PASS
        Recommendation: Replace front-left tyre.
        Next inspection: 20 March 2027
        """
    ),
    (
        "delivery_note",
        "delivery_note",
        """
        DELIVERY NOTE
        Delivery note number: DN-001
        Related PO: PO-001
        Delivery date: 24 December 2026
        Supplier: Northstar Trading
        Received by: Cedar Bay
        Item 1
        Industrial filter | Ordered 10 | Delivered 8
        Condition: Good
        Receiver note: Two units pending.
        """
    ),
    (
        "vendor_register",
        "vendor_register",
        """
        vendor_id | vendor_name | country | contact_email | status
        V-001 | Northstar Trading | UAE | ap@example.com | Active
        V-002 | Cedar Bay Supplies | UAE | sales@example.com | Active
        V-003 | Example Industrial Services | UAE | info@example.com | Pending
        """
    ),
]


@pytest.mark.parametrize(
    "test_name, document_type, document_text",
    TEST_DOCUMENTS,
    ids=[item[0] for item in TEST_DOCUMENTS]
)
def test_llm_extraction(test_name, document_type, document_text):

    result = extract_fields_with_LLM(
        document_type,
        document_text
    )

    assert result["status"] == "success", (
        f"{test_name} extraction failed: "
        f"{result.get('reason')}"
    )

    assert isinstance(result["fields"], dict)

    assert result["fields"]["document_type"] == document_type

    assert result["fields"], "Extracted fields should not be empty"

    if document_type in ("invoice", "purchase_order"):

        line_items = result["fields"]["line_items"]

        assert len(line_items) == 2, (
            f"{test_name} should extract 2 line items, "
            f"but extracted {len(line_items)}"
        )

        assert line_items[0]["description"] == (
            "Industrial safety gloves"
        )

        assert line_items[0]["quantity"] == 10

        assert line_items[0]["unit_price"] == 25.0

        assert line_items[0]["total_price"] == 250.0

        assert line_items[1]["description"] == (
            "Protective goggles"
        )

        assert line_items[1]["quantity"] == 5

        assert line_items[1]["unit_price"] == 40.0

        assert line_items[1]["total_price"] == 200.0

        if document_type == "purchase_order":

            assert line_items[0]["item_code"] == "A-101"
            assert line_items[1]["item_code"] == "A-205"

def test_invoice_schema_supports_due_date():
    result = InvoiceSchema.model_validate({
        "document_number": "INV-001",
        "date": "18 December 2026",
        "due_date": "17 January 2027",
    })

    assert result.due_date == "17 January 2027"


def test_purchase_order_schema_supports_delivery_date():
    result = PurchaseOrderSchema.model_validate({
        "document_number": "PO-001",
        "date": "15 December 2026",
        "delivery_date": "28 December 2026",
    })

    assert result.delivery_date == "28 December 2026"


def test_invoice_prompt_includes_due_date():
    schemas = get_document_schemas()

    assert "due_date" in schemas["invoice"]

    prompt = build_extraction_prompt(
        "invoice",
        "Invoice date: 18 December 2026\n"
        "Due date: 17 January 2027"
    )

    assert "due_date" in prompt
    assert "payment due date" in prompt


def test_purchase_order_prompt_includes_delivery_date():
    schemas = get_document_schemas()

    assert "delivery_date" in schemas["purchase_order"]

    prompt = build_extraction_prompt(
        "purchase_order",
        "Order date: 15 December 2026\n"
        "Requested delivery: 28 December 2026"
    )

    assert "delivery_date" in prompt
    assert "requested delivery date" in prompt