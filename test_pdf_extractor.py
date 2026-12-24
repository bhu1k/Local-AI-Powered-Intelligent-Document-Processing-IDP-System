
import json
from pathlib import Path

from src.extraction.pdf_extractor import extract_text_from_pdf


PROJECT_ROOT = Path(__file__).resolve().parent

PDF_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "ingested"
    / "559dd5ae-eb64-4a3f-b66b-7a8175e84ba8"
    / "original.pdf"
)

# Extract text from the PDF
result = extract_text_from_pdf(str(PDF_PATH))

print("\n========== PDF EXTRACTION RESULT ==========\n")

print("Status:", result["status"])

if result["status"] == "success":

    print("Total Pages:", result["total_pages"])

    for page in result["pages"]:
        print(f"\n--- Page {page['page_number']} ---")
        print(page["text"])

    # Create the output folder if it does not exist
    OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save extracted text as JSON
    OUTPUT_PATH = OUTPUT_DIR / "invoice_extracted_text.json"

    OUTPUT_PATH.write_text(
        json.dumps(result, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\nJSON file saved successfully!")
    print("Saved at:", OUTPUT_PATH)

else:
    print("Error:", result["reason"])
