
from src.LLM.field_extractor import extract_fields_with_LLM


sample_invoice = """
NORTHSTAR DEMO TRADING LLC

TAX INVOICE

Invoice number: NST-INV-2026-014
Invoice date: 18 December 2026

Vendor: Northstar Demo Trading LLC
Customer: Cedar Bay Facilities

Currency: AED

Subtotal: 450.00
VAT: 22.50
Total: 472.50
"""


result = extract_fields_with_LLM(
    document_type="invoice",
    document_text=sample_invoice
)


print("\n========== LLM EXTRACTION TEST ==========\n")

print("Status:", result["status"])

if result["status"] == "success":

    print("\nExtracted fields:")

    for key, value in result["fields"].items():

        print(f"{key}: {value}")

else:

    print("Error:", result["reason"])
