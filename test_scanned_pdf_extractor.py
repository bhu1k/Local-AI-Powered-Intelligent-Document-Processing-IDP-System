
import pymupdf

from pathlib import Path
from src.extraction.pdf_extractor import extract_text_from_pdf


PROJECT_ROOT = Path(__file__).resolve().parent

IMAGE_PATH = PROJECT_ROOT / "data" / "input" / "06_scanned_receipt.png"

PDF_PATH = PROJECT_ROOT / "data" / "input" / "scanned_receipt_test.pdf"


def main():

    # Create a PDF containing the scanned receipt image
    pdf = pymupdf.open()

    page = pdf.new_page(width=595, height=842)

    page.insert_image(
        page.rect,
        filename=str(IMAGE_PATH)
    )

    pdf.save(PDF_PATH)
    pdf.close()

    print("Scanned PDF created successfully.")

    # Test automatic PDF extraction
    result = extract_text_from_pdf(str(PDF_PATH))

    print("\n========== SCANNED PDF TEST ==========")

    print("Status:", result["status"])

    if result["status"] == "success":

        for page in result["pages"]:

            print("\nPage:", page["page_number"])
            print("Extraction method:", page["extraction_method"])
            print("\nExtracted text:")
            print(page["text"])

    else:
        print("Error:", result["reason"])


if __name__ == "__main__":
    main()
