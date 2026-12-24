
from openpyxl import load_workbook


def extract_text_from_excel(file_path: str) -> dict:
    """
    Extract cell values from all worksheets in an XLSX workbook.
    """

    try:
        workbook = load_workbook(
            file_path,
            read_only=True,
            data_only=True
        )

        extracted_parts = []

        for worksheet in workbook.worksheets:

            extracted_parts.append(
                f"Worksheet: {worksheet.title}"
            )

            for row in worksheet.iter_rows(values_only=True):

                values = [
                    str(value)
                    for value in row
                    if value is not None
                ]

                if values:
                    extracted_parts.append(" | ".join(values))

        workbook.close()

        return {
            "status": "success",
            "text": "\n".join(extracted_parts)
        }

    except Exception as error:

        return {
            "status": "failed",
            "reason": str(error)
        }
