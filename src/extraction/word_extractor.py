
from docx import Document


def extract_text_from_word(file_path: str) -> dict:
    """
    Extract paragraphs and tables from a DOCX document.
    """

    try:
        document = Document(file_path)

        extracted_parts = []

        # Extract paragraphs
        for paragraph in document.paragraphs:

            text = paragraph.text.strip()

            if text:
                extracted_parts.append(text)

        # Extract tables
        for table in document.tables:

            for row in table.rows:

                row_values = [
                    cell.text.strip()
                    for cell in row.cells
                ]

                extracted_parts.append(" | ".join(row_values))

        return {
            "status": "success",
            "text": "\n".join(extracted_parts)
        }

    except Exception as error:

        return {
            "status": "failed",
            "reason": str(error)
        }
