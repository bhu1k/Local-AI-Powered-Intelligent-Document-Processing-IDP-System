
from pathlib import Path

from src.extraction.pdf_extractor import extract_text_from_pdf
from src.extraction.ocr_extractor import extract_text_from_image

from src.extraction.word_extractor import extract_text_from_word
from src.extraction.excel_extractor import extract_text_from_excel
from src.extraction.powerpoint_extractor import extract_text_from_powerpoint
from src.extraction.text_extractor import (
    extract_text_from_txt,
    extract_text_from_csv
)


def extract_document(file_path: str) -> dict:
    """
    Automatically select the appropriate extraction method
    based on the document extension.
    """

    path = Path(file_path)
    extension = path.suffix.lower()

    # PDF extraction
    if extension == ".pdf":

        result = extract_text_from_pdf(str(path))

        if result["status"] == "success":

            methods = {
                page["extraction_method"]
                for page in result["pages"]
            }

            if methods == {"pymupdf"}:
                overall_method = "pymupdf"

            elif methods == {"tesseract_ocr"}:
                overall_method = "tesseract_ocr"

            else:
                overall_method = "mixed"

            return {
                "status": "success",
                "document_type": "pdf",
                "extraction_method": overall_method,
                "data": result
            }

        return result

    # Image extraction
    elif extension in {
        ".png", ".jpg", ".jpeg",
        ".tiff", ".tif", ".bmp"
    }:

        result = extract_text_from_image(str(path))

        if result["status"] == "success":

            return {
                "status": "success",
                "document_type": "image",
                "extraction_method": "tesseract",
                "data": result
            }

        return result

    # Word extraction
    elif extension == ".docx":

        result = extract_text_from_word(str(path))
        document_type = "docx"
        method = "python-docx"

    # Excel extraction
    elif extension == ".xlsx":

        result = extract_text_from_excel(str(path))
        document_type = "xlsx"
        method = "openpyxl"

    # PowerPoint extraction
    elif extension == ".pptx":

        result = extract_text_from_powerpoint(str(path))
        document_type = "pptx"
        method = "python-pptx"

    # TXT extraction
    elif extension == ".txt":

        result = extract_text_from_txt(str(path))
        document_type = "txt"
        method = "python"

    # CSV extraction
    elif extension == ".csv":

        result = extract_text_from_csv(str(path))
        document_type = "csv"
        method = "python-csv"

    else:

        return {
            "status": "failed",
            "reason": f"Unsupported extraction format: {extension}"
        }

    if result["status"] == "success":

        return {
            "status": "success",
            "document_type": document_type,
            "extraction_method": method,
            "data": result
        }

    return result
