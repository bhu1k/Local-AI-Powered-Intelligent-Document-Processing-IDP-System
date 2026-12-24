
import pymupdf
import pytesseract

from PIL import Image


def extract_text_from_pdf(pdf_path: str) -> dict:
    """
    Extract text from digital and scanned PDF documents.

    Digital pages: PyMuPDF
    Scanned pages: Tesseract OCR
    Mixed PDFs: Both methods, page by page.
    """

    try:
        document = pymupdf.open(pdf_path)

        extracted_pages = []

        for page_number, page in enumerate(document, start=1):

            # First, attempt normal digital text extraction
            text = page.get_text().strip()

            if text:
                extraction_method = "pymupdf"

            else:
                # If no text is found, render the page as an image
                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(2, 2),
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                # Extract text using Tesseract OCR
                text = pytesseract.image_to_string(
                    image,
                    lang="eng"
                ).strip()

                extraction_method = "tesseract_ocr"

            extracted_pages.append({
                "page_number": page_number,
                "text": text,
                "extraction_method": extraction_method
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
