
from src.extraction.field_extractor import extract_fields


receipt_text = """
NORTHSTAR DEMO TRADING LLC

RECEIPT

Receipt No: NST-RCP-2026-009

Date: 21 December 2026

Customer: Cedar Bay Facilities
Currency: AED

Subtotal: 90.00
VAT 5%: 4.50
TOTAL: 94.50

Payment method: Card
Thank you.
"""


invoice_text = """
NORTHSTAR DEMO TRADING LLC

TAX INVOICE

Invoice No: NST-INV-2026-014
Invoice Date: 18 December 2026

Customer: Cedar Bay Facilities
Currency: AED

Subtotal: 450.00
VAT 5%: 22.50
Total: 472.50
"""


def main():

    documents = {
        "Receipt": receipt_text,
        "Invoice": invoice_text
    }

    for name, text in documents.items():

        result = extract_fields(
            text,
            name.lower()
        )

        print("\n===================================")
        print("Testing:", name)
        print("===================================")

        print("Status:", result["status"])

        if result["status"] == "success":

            for key, value in result["fields"].items():
                print(f"{key}: {value}")


if __name__ == "__main__":
    main()
