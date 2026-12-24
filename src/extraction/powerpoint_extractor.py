
from pptx import Presentation


def extract_text_from_powerpoint(file_path: str) -> dict:
    """
    Extract text from slides and tables in a PPTX presentation.
    """

    try:
        presentation = Presentation(file_path)

        extracted_parts = []

        for slide_number, slide in enumerate(
            presentation.slides,
            start=1
        ):

            extracted_parts.append(
                f"Slide {slide_number}"
            )

            for shape in slide.shapes:

                # Extract normal text
                if shape.has_text_frame:

                    text = shape.text.strip()

                    if text:
                        extracted_parts.append(text)

                # Extract tables
                if shape.has_table:

                    for row in shape.table.rows:

                        row_values = [
                            cell.text.strip()
                            for cell in row.cells
                        ]

                        extracted_parts.append(
                            " | ".join(row_values)
                        )

        return {
            "status": "success",
            "text": "\n".join(extracted_parts)
        }

    except Exception as error:

        return {
            "status": "failed",
            "reason": str(error)
        }
