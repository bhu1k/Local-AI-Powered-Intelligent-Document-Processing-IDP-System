
from pathlib import Path
from zipfile import ZipFile, BadZipFile

SUPPORTED_EXTENSIONS = {
    ".pdf", ".png", ".jpg", ".jpeg",
    ".tiff", ".tif", ".bmp",
    ".docx", ".xlsx", ".pptx",
    ".txt", ".csv"
}

MAX_FILE_SIZE = 25 * 1024 * 1024

SIGNATURES = {
    ".pdf": [b"%PDF-"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".tiff": [b"II*\x00", b"MM\x00*"],
    ".tif": [b"II*\x00", b"MM\x00*"],
    ".bmp": [b"BM"],
}


def validate_document(file_path: str) -> dict:
    path = Path(file_path)

    if not path.exists():
        return {"valid": False, "reason": "File does not exist"}

    if not path.is_file():
        return {"valid": False, "reason": "Not a regular file"}

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        return {
            "valid": False,
            "reason": f"Unsupported format: {extension}"
        }

    size = path.stat().st_size

    if size == 0:
        return {"valid": False, "reason": "Empty file"}

    if size > MAX_FILE_SIZE:
        return {"valid": False, "reason": "File exceeds 25 MB"}

    if extension in SIGNATURES:
        with path.open("rb") as file:
            header = file.read(16)

        valid = any(
            header.startswith(signature)
            for signature in SIGNATURES[extension]
        )

        if not valid:
            return {"valid": False, "reason": "Invalid file signature"}

    elif extension in {".docx", ".xlsx", ".pptx"}:
        try:
            with ZipFile(path) as archive:
                names = set(archive.namelist())

                required_files = {
                    ".docx": "word/document.xml",
                    ".xlsx": "xl/workbook.xml",
                    ".pptx": "ppt/presentation.xml"
                }

                if required_files[extension] not in names:
                    return {
                        "valid": False,
                        "reason": "Invalid Office document structure"
                    }

                if archive.testzip() is not None:
                    return {
                        "valid": False,
                        "reason": "Corrupted Office document"
                    }

        except (BadZipFile, OSError):
            return {"valid": False, "reason": "Invalid Office file"}

    elif extension in {".txt", ".csv"}:
        try:
            with path.open("r", encoding="utf-8-sig") as file:
                file.read(4096)
        except (UnicodeDecodeError, OSError):
            return {
                "valid": False,
                "reason": "Invalid UTF-8 text file"
            }

    return {
        "valid": True,
        "reason": "Validation successful",
        "extension": extension,
        "file_size": size
    }
