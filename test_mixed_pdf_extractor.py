
import pymupdf

from pathlib import Path
from src.extraction.document_extractor import extract_document


PROJECT_ROOT = Path(__file__).resolve().parent

IMAGE_PATH = PROJECT_ROOT / "data" / "input" / "06_scanned_receipt.png"

PDF_PATH = PROJECT_ROOT / "data" / "input" / "mixed_document_test.pdf"


def main():

    # Create a mixed PDF
    pdf = pymupdf.open()

    # Page 1: Digital text
    page1 = pdf.new_page()
    page1.insert_text(
        (72, 100),
        "NORTHSTAR DEMO TRADING LLC\nDIGITAL INVOICE\nInvoice No: NST-INV-001"
    )

    # Page 2: Scanned image
    page2 = pdf.new_page()
    page2.insert_image(
        page2.rect,
        filename=str(IMAGE_PATH)
    )

    # Page 3: Digital text
    page3 = pdf.new_page()
    page3.insert_text(
        (72, 100),
        "PURCHASE ORDER\nPO Reference: CBF-PO-2026-088"
    )

    pdf.save(PDF_PATH)
    pdf.close()

    print("Mixed PDF created successfully.")

    # Test through the unified document extractor
    result = extract_document(str(PDF_PATH))

    print("\n========== MIXED PDF TEST ==========")
    print("Status:", result["status"])

    if result["status"] == "success":

        print("Document type:", result["document_type"])
        print("Overall extraction method:", result["extraction_method"])

        for page in result["data"]["pages"]:

            print("\nPage:", page["page_number"])
            print("Method:", page["extraction_method"])
            print("Text:", page["text"][:300])

    else:
        print("Error:", result["reason"])


if __name__ == "__main__":
    main()
