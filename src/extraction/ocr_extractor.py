
import pytesseract

from PIL import Image


def extract_text_from_image(image_path: str) -> dict:
    """
    Extract text from an image using Tesseract OCR.
    """

    try:
        with Image.open(image_path) as image:

            extracted_text = pytesseract.image_to_string(
                image,
                lang="eng"
            )

        return {
            "status": "success",
            "text": extracted_text
        }

    except Exception as error:
        return {
            "status": "failed",
            "reason": str(error)
        }
