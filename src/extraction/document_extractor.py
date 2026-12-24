from pathlib import Path

from src.extraction.pdf_extractor import extract_text_from_pdf
from src.extraction.ocr_extractor import extract_text_from_image


def extract_document(file_path: str) -> dict:
    """
    Select the appropriate extraction method based on file extension.
    """

    path = Path(file_path)
    extension = path.suffix.lower()

    # Digital PDF extraction
    if extension == ".pdf":
        result = extract_text_from_pdf(str(path))

        if result["status"] == "success":
            return {
                "status": "success",
                "document_type": "pdf",
                "extraction_method": "pymupdf",
                "data": result
            }

        return result

    # Image OCR extraction
    elif extension in {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}:
        result = extract_text_from_image(str(path))

        if result["status"] == "success":
            return {
                "status": "success",
                "document_type": "image",
                "extraction_method": "tesseract",
                "data": result
            }

        return result

    else:
        return {
            "status": "failed",
            "reason": f"Unsupported extraction format: {extension}"
        }