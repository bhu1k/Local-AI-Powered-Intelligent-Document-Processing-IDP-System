
import json
from pathlib import Path

from src.extraction.ocr_extractor import extract_text_from_image


PROJECT_ROOT = Path(__file__).resolve().parent

IMAGE_PATH = (
    PROJECT_ROOT
    / "data"
    / "input"
    / "06_scanned_receipt.png"
)

# Extract text using OCR
result = extract_text_from_image(str(IMAGE_PATH))

print("\n========== OCR EXTRACTION RESULT ==========\n")

print("Status:", result["status"])

if result["status"] == "success":

    print("\nExtracted Text:\n")
    print(result["text"])

    # Create output directory
    OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save OCR result as JSON
    OUTPUT_PATH = OUTPUT_DIR / "receipt_ocr_output.json"

    OUTPUT_PATH.write_text(
        json.dumps(result, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\nJSON file saved successfully!")
    print("Saved at:", OUTPUT_PATH)

else:
    print("Error:", result["reason"])
