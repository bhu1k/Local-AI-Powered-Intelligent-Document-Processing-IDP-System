
import pymupdf


def extract_text_from_pdf(pdf_path: str) -> dict:
    """
    Extract text from a digital PDF document.
    """

    try:
        document = pymupdf.open(pdf_path)

        extracted_pages = []

        for page_number, page in enumerate(document, start=1):
            text = page.get_text()

            extracted_pages.append({
                "page_number": page_number,
                "text": text
            })

        document.close()

        return {
            "status": "success",
            "total_pages": len(extracted_pages),
            "pages": extracted_pages
        }

    except Exception as error:
        return {
            "status": "failed",
            "reason": str(error)
        }
