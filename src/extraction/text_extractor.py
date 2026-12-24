
import csv


def extract_text_from_txt(file_path: str) -> dict:
    """
    Extract text from a TXT file.
    """

    try:
        with open(
            file_path,
            "r",
            encoding="utf-8-sig"
        ) as file:

            text = file.read()

        return {
            "status": "success",
            "text": text
        }

    except Exception as error:

        return {
            "status": "failed",
            "reason": str(error)
        }


def extract_text_from_csv(file_path: str) -> dict:
    """
    Extract rows and columns from a CSV file.
    """

    try:
        extracted_parts = []

        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.reader(file)

            for row in reader:

                if any(value.strip() for value in row):

                    extracted_parts.append(
                        " | ".join(row)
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
