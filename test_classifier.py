
from src.classification.classifier import classify_document


test_documents = {
    "Invoice": """
        TAX INVOICE
        Invoice Number: INV-2026-101
        Invoice Date: 24 December 2026
        Bill To: Cedar Bay Facilities
        Subtotal: 500.00
        Amount Due: 525.00
    """,

    "Receipt": """
        RECEIPT
        Receipt No: RCP-2026-101
        Payment method: Card
        Customer: Cedar Bay Facilities
        Thank you.
    """,

    "Purchase Order": """
        PURCHASE ORDER
        PO Number: PO-2026-101
        Ordered Quantity: 20
        Unit Price: 50.00
    """,

    "Delivery Note": """
        DELIVERY NOTE
        Delivery Challan: DN-2026-101
        Delivered By: ABC Logistics
        Received By: Cedar Bay Facilities
        Quantity Delivered: 20
    """,

    "Agreement": """
        CONFIDENTIALITY AGREEMENT
        This agreement is between two parties.
        Terms and Conditions apply.
        The parties agree to maintain confidentiality.
    """,

    "Inspection Report": """
        INSPECTION REPORT
        Inspection Date: 24 December 2026
        Inspected By: Quality Team
        Inspection Findings: All items passed.
    """,

    "Unknown": """
        General company information.
        This document contains no transaction details.
    """
}


def main():

    print("\n========== CLASSIFIER TESTS ==========")

    passed = 0
    total = len(test_documents)

    for name, text in test_documents.items():

        result = classify_document(text)

        predicted = result["document_type"]

        expected = (
            "purchase_order" if name == "Purchase Order"
            else "delivery_note" if name == "Delivery Note"
            else "inspection_report" if name == "Inspection Report"
            else name.lower()
        )

        status = "PASS" if predicted == expected else "FAIL"

        if status == "PASS":
            passed += 1

        print("\nTest:", name)
        print("Expected:", expected)
        print("Predicted:", predicted)
        print("Confidence:", result["confidence"])
        print("Result:", status)

    print("\n======================================")
    print(f"Tests passed: {passed}/{total}")
    print("======================================")


if __name__ == "__main__":
    main()
