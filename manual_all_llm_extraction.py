
from src.LLM.field_extractor import extract_fields_with_LLM


test_documents = {

    "invoice": """
    TAX INVOICE
    Invoice number: INV-001
    Invoice date: 24 December 2026
    Vendor: Northstar Trading
    Customer: Cedar Bay
    Currency: AED
    Subtotal: 450.00
    VAT: 22.50
    Total: 472.50
    """,

    "agreement": """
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
    """,

    "confidentiality_agreement": """
    CONFIDENTIALITY AGREEMENT
    Agreement number: NDA-2026-015
    Effective date: 24 December 2026
    Disclosing party: Northstar Trading
    Receiving party: Cedar Bay
    Purpose: Evaluation of a potential business partnership
    Confidentiality period: 3 years
    Permitted use: Only for evaluating the proposed partnership
    Governing law: United Arab Emirates
    """,


    "receipt": """
    RECEIPT
    Receipt number: RCP-001
    Date: 24 December 2026
    Vendor: Northstar Trading
    Customer: Cedar Bay
    Currency: AED
    Subtotal: 90.00
    VAT: 4.50
    Total: 94.50
    """,

    "purchase_order": """
    PURCHASE ORDER
    PO Number: PO-001
    Order Date: 24 December 2026
    Buyer: Cedar Bay
    Supplier: Northstar Trading
    Currency: AED
    Subtotal: 450.00
    VAT: 22.50
    Grand Total: 472.50
    """,

    "service_request": """
    SERVICE REQUEST
    Request ID: SR-001
    Requester: Cedar Bay
    Request date: 24 December 2026
    Asset: Forklift FL-009
    Issue: Front-left tyre worn
    Priority: Medium
    Requested action: Inspect and advise.
    """,

    "inspection_report": """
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
    """,

    "agreement": """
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
    """,

    "delivery_note": """
    DELIVERY NOTE
    Delivery note number
    DN-001
    Related PO
    PO-001
    Delivery date
    24 December 2026
    Supplier
    Northstar Trading
    Received by
    Cedar Bay
    Item 1
    Industrial filter | Ordered 10 | Delivered 8
    Condition
    Good
    Receiver note
    Two units pending.
    """,

    "vendor_register": """
    vendor_id | vendor_name | country | contact_email | status
    V-001 | Northstar Trading | UAE | ap@example.com | Active
    V-002 | Cedar Bay Supplies | UAE | sales@example.com | Active
    V-003 | Example Industrial Services | UAE | info@example.com | Pending
    """
}


print("\n========== ALL LLM EXTRACTION TESTS ==========\n")

passed = 0
failed = 0

for test_name, document_text in test_documents.items():

    document_type = (
        "agreement"
        if test_name == "confidentiality_agreement"
        else test_name
    )

    result = extract_fields_with_LLM(
        document_type,
        document_text
    )

    print("-----------------------------------")
    print("Test:", test_name)
    print("Document type:", document_type)
    print("Status:", result["status"])

    if result["status"] == "success":

        print("Extracted fields:")

        for key, value in result["fields"].items():
            print(f"{key}: {value}")

        passed += 1

    else:

        print("Error:", result["reason"])
        failed += 1

print("\n========== TEST SUMMARY ==========")
print("Passed:", passed)
print("Failed:", failed)
print("Total:", len(test_documents))
