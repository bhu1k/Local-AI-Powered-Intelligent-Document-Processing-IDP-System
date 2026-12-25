
from pathlib import Path

from src.extraction.document_extractor import extract_document
from src.classification.classifier import classify_document
from src.extraction.field_extractor import extract_fields


PROJECT_ROOT = Path(__file__).resolve().parent
INPUT_DIR = PROJECT_ROOT / "data" / "input"

test_files = [
    "01_invoice.pdf",
    "06_scanned_receipt.png",
    "07_confidentiality_agreement.docx",
    "08_purchase_order.xlsx",
    "09_inspection_summary.pptx",
    "10_service_request.txt",
    "11_vendor_register.csv"
]

passed = 0
failed = 0

print("\n===================================")
print("    FULL IDP PIPELINE TEST")
print("===================================\n")

for filename in test_files:

    file_path = INPUT_DIR / filename

    print("-----------------------------------")
    print("Filename:", filename)

    # STEP 1: EXTRACTION
    extraction_result = extract_document(str(file_path))

    if extraction_result["status"] != "success":

        print("Extraction failed:", extraction_result.get("reason"))
        failed += 1
        continue

    if extraction_result["document_type"] == "pdf":

        extracted_text = "\n".join(
            page["text"]
            for page in extraction_result["data"]["pages"]
        )

    else:

        extracted_text = extraction_result["data"].get("text", "")

    if not extracted_text.strip():

        print("Extraction returned empty text")
        failed += 1
        continue

    print("Extraction: SUCCESS")

    # STEP 2: CLASSIFICATION
    classification_result = classify_document(extracted_text)

    print(
        "Classification:",
        classification_result["document_type"]
    )

    # STEP 3: FIELD EXTRACTION
    field_result = extract_fields(
        extracted_text,
        classification_result["document_type"]
    )

    print("Field extraction:", field_result["status"])

    if field_result["status"] == "success":

        print("Extracted fields:")

        for key, value in field_result["fields"].items():
            print(f"  {key}: {value}")

    else:

        print(
            "Field extraction message:",
            field_result.get("reason", "Not implemented for this type")
        )

    passed += 1

print("\n===================================")
print("       PIPELINE TEST SUMMARY")
print("===================================")
print("Passed:", passed)
print("Failed:", failed)
print("Total:", len(test_files))
