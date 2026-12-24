
from pathlib import Path

from src.extraction.document_extractor import extract_document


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

print("\n===================================")
print("       EXTRACTOR TEST RESULTS")
print("===================================\n")

passed = 0
failed = 0

for filename in test_files:

    file_path = INPUT_DIR / filename

    print("-----------------------------------")
    print("File:", filename)

    if not file_path.exists():
        print("Status: FILE NOT FOUND")
        failed += 1
        continue

    result = extract_document(str(file_path))

    print("Status:", result["status"])

    if result["status"] == "success":

        print("Document format:", result["document_type"])
        print("Extraction method:", result["extraction_method"])

        data = result["data"]

        if result["document_type"] == "pdf":
            extracted_text = "\n".join(
                page["text"] for page in data["pages"]
            )
        else:
            extracted_text = data["text"]

        print("Extracted characters:", len(extracted_text))
        print("Text preview:")
        print(extracted_text[:400])

        if extracted_text.strip():
            passed += 1
        else:
            print("WARNING: No text extracted")
            failed += 1

    else:
        print("Reason:", result.get("reason", "Unknown error"))
        failed += 1

print("\n===================================")
print("       TEST SUMMARY")
print("===================================")
print("Passed:", passed)
print("Failed:", failed)
print("Total:", len(test_files))
