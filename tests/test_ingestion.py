
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from src.ingestion import validator, service, manifest


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def create_text_file(path: Path, content: str = "Sample document") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def create_valid_pdf(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"%PDF-1.7\nSample PDF content")
    return path


def create_valid_office_file(path: Path, extension: str) -> Path:
    required_files = {
        ".docx": "word/document.xml",
        ".xlsx": "xl/workbook.xml",
        ".pptx": "ppt/presentation.xml",
    }

    path.parent.mkdir(parents=True, exist_ok=True)

    with ZipFile(path, "w") as archive:
        archive.writestr(
            required_files[extension],
            "<document>sample</document>"
        )

    return path


# --------------------------------------------------
# Document validator tests
# --------------------------------------------------

def test_validator_file_does_not_exist(tmp_path):
    result = validator.validate_document(
        str(tmp_path / "missing.pdf")
    )

    assert result["valid"] is False
    assert result["reason"] == "File does not exist"


def test_validator_rejects_directory(tmp_path):
    directory = tmp_path / "folder.pdf"
    directory.mkdir()

    result = validator.validate_document(str(directory))

    assert result["valid"] is False
    assert result["reason"] == "Not a regular file"


def test_validator_rejects_unsupported_extension(tmp_path):
    file_path = create_text_file(
        tmp_path / "sample.exe",
        "sample"
    )

    result = validator.validate_document(str(file_path))

    assert result["valid"] is False
    assert "Unsupported format" in result["reason"]


def test_validator_rejects_empty_file(tmp_path):
    file_path = tmp_path / "empty.txt"
    file_path.write_bytes(b"")

    result = validator.validate_document(str(file_path))

    assert result["valid"] is False
    assert result["reason"] == "Empty file"


def test_validator_rejects_file_exceeding_size_limit(
    tmp_path,
    monkeypatch
):
    monkeypatch.setattr(validator, "MAX_FILE_SIZE", 10)

    file_path = create_text_file(
        tmp_path / "large.txt",
        "This file is larger than ten bytes"
    )

    result = validator.validate_document(str(file_path))

    assert result["valid"] is False
    assert result["reason"] == "File exceeds 25 MB"


def test_validator_accepts_valid_pdf(tmp_path):
    file_path = create_valid_pdf(tmp_path / "sample.pdf")

    result = validator.validate_document(str(file_path))

    assert result["valid"] is True
    assert result["extension"] == ".pdf"
    assert result["file_size"] == file_path.stat().st_size


@pytest.mark.parametrize(
    "extension, signature",
    [
        (".png", b"\x89PNG\r\n\x1a\n"),
        (".jpg", b"\xff\xd8\xff"),
        (".jpeg", b"\xff\xd8\xff"),
        (".tiff", b"II*\x00"),
        (".tif", b"MM\x00*"),
        (".bmp", b"BM"),
    ]
)
def test_validator_accepts_valid_image_signatures(
    tmp_path,
    extension,
    signature
):
    file_path = tmp_path / f"sample{extension}"
    file_path.write_bytes(signature + b"sample image data")

    result = validator.validate_document(str(file_path))

    assert result["valid"] is True
    assert result["extension"] == extension


def test_validator_rejects_invalid_pdf_signature(tmp_path):
    file_path = tmp_path / "fake.pdf"
    file_path.write_bytes(b"Not a real PDF file")

    result = validator.validate_document(str(file_path))

    assert result["valid"] is False
    assert result["reason"] == "Invalid file signature"


@pytest.mark.parametrize(
    "extension",
    [".docx", ".xlsx", ".pptx"]
)
def test_validator_accepts_valid_office_files(
    tmp_path,
    extension
):
    file_path = create_valid_office_file(
        tmp_path / f"sample{extension}",
        extension
    )

    result = validator.validate_document(str(file_path))

    assert result["valid"] is True
    assert result["extension"] == extension


@pytest.mark.parametrize(
    "extension",
    [".docx", ".xlsx", ".pptx"]
)
def test_validator_rejects_invalid_office_structure(
    tmp_path,
    extension
):
    file_path = tmp_path / f"invalid{extension}"

    with ZipFile(file_path, "w") as archive:
        archive.writestr("wrong_file.xml", "sample")

    result = validator.validate_document(str(file_path))

    assert result["valid"] is False
    assert result["reason"] == "Invalid Office document structure"


def test_validator_rejects_invalid_office_archive(tmp_path):
    file_path = tmp_path / "broken.docx"
    file_path.write_bytes(b"This is not a ZIP archive")

    result = validator.validate_document(str(file_path))

    assert result["valid"] is False
    assert result["reason"] == "Invalid Office file"


def test_validator_accepts_valid_text_file(tmp_path):
    file_path = create_text_file(
        tmp_path / "sample.txt",
        "Valid UTF-8 document"
    )

    result = validator.validate_document(str(file_path))

    assert result["valid"] is True
    assert result["extension"] == ".txt"


def test_validator_rejects_invalid_utf8_text(tmp_path):
    file_path = tmp_path / "invalid.txt"
    file_path.write_bytes(b"\xff\xfe\xfa")

    result = validator.validate_document(str(file_path))

    assert result["valid"] is False
    assert result["reason"] == "Invalid UTF-8 text file"


# --------------------------------------------------
# File hash tests
# --------------------------------------------------

def test_calculate_file_hash(tmp_path):
    file_path = create_text_file(
        tmp_path / "hash.txt",
        "Hash this document"
    )

    expected_hash = hashlib.sha256(
        b"Hash this document"
    ).hexdigest()

    actual_hash = service.calculate_file_hash(str(file_path))

    assert actual_hash == expected_hash


# --------------------------------------------------
# Document ingestion tests
# --------------------------------------------------

@pytest.fixture
def ingestion_directory(tmp_path, monkeypatch):
    directory = tmp_path / "ingested"

    monkeypatch.setattr(
        service,
        "INGESTION_DIR",
        directory
    )

    return directory


def test_ingest_document_success(
    tmp_path,
    ingestion_directory
):
    source = create_text_file(
        tmp_path / "invoice.txt",
        "Invoice number INV-001"
    )

    result = service.ingest_document(str(source))

    assert result["status"] == "success"
    assert result["filename"] == "invoice.txt"
    assert result["document_id"]
    assert result["reason"] == "Document ingested successfully"

    stored_path = Path(result["stored_path"])

    assert stored_path.exists()
    assert stored_path.read_text(encoding="utf-8") == (
        "Invoice number INV-001"
    )

    metadata_path = (
        ingestion_directory
        / result["document_id"]
        / "metadata.json"
    )

    assert metadata_path.exists()

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    assert metadata["document_id"] == result["document_id"]
    assert metadata["original_filename"] == "invoice.txt"
    assert metadata["sha256"] == service.calculate_file_hash(
        str(source)
    )
    assert metadata["status"] == "ingested"


def test_ingest_document_detects_duplicate(
    tmp_path,
    ingestion_directory
):
    first_file = create_text_file(
        tmp_path / "first.txt",
        "Same document content"
    )

    second_file = create_text_file(
        tmp_path / "second.txt",
        "Same document content"
    )

    first_result = service.ingest_document(str(first_file))
    second_result = service.ingest_document(str(second_file))

    assert first_result["status"] == "success"
    assert second_result["status"] == "duplicate"
    assert (
        second_result["existing_document_id"]
        == first_result["document_id"]
    )
    assert second_result["reason"] == "Document already ingested"


def test_ingest_document_rejects_invalid_file(
    tmp_path,
    ingestion_directory
):
    missing_file = tmp_path / "missing.pdf"

    result = service.ingest_document(str(missing_file))

    assert result["status"] == "failed"
    assert result["filename"] == "missing.pdf"
    assert result["reason"] == "File does not exist"


def test_ingest_document_skips_corrupted_metadata(
    tmp_path,
    ingestion_directory
):
    metadata_folder = ingestion_directory / "old-document"
    metadata_folder.mkdir(parents=True)

    (metadata_folder / "metadata.json").write_text(
        "{invalid json",
        encoding="utf-8"
    )

    source = create_text_file(
        tmp_path / "new.txt",
        "New document"
    )

    result = service.ingest_document(str(source))

    assert result["status"] == "success"


def test_ingest_multiple_documents(
    tmp_path,
    ingestion_directory
):
    first_file = create_text_file(
        tmp_path / "first.txt",
        "First document"
    )

    second_file = create_text_file(
        tmp_path / "second.txt",
        "Second document"
    )

    results = service.ingest_multiple_documents(
        [str(first_file), str(second_file)]
    )

    assert len(results) == 2
    assert all(
        result["status"] == "success"
        for result in results
    )


def test_ingest_document_handles_copy_error(
    tmp_path,
    ingestion_directory,
    monkeypatch
):
    source = create_text_file(
        tmp_path / "copy-error.txt",
        "Test copy failure"
    )

    def raise_copy_error(source, destination):
        raise OSError("Simulated copy failure")

    monkeypatch.setattr(
        service.shutil,
        "copy2",
        raise_copy_error
    )

    result = service.ingest_document(str(source))

    assert result["status"] == "failed"
    assert result["reason"] == "Simulated copy failure"


# --------------------------------------------------
# Manifest tests
# --------------------------------------------------

def test_update_manifest_creates_file_and_header(
    tmp_path,
    monkeypatch
):
    manifest_path = tmp_path / "processed" / "manifest.csv"

    monkeypatch.setattr(
        manifest,
        "MANIFEST_PATH",
        manifest_path
    )

    result = {
        "filename": "invoice.pdf",
        "status": "success",
        "document_id": "doc-001",
        "reason": "Document ingested successfully"
    }

    manifest.update_manifest(result)

    assert manifest_path.exists()

    with manifest_path.open(
        newline="",
        encoding="utf-8"
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["filename"] == "invoice.pdf"
    assert rows[0]["status"] == "success"
    assert rows[0]["document_id"] == "doc-001"


def test_update_manifest_appends_records(
    tmp_path,
    monkeypatch
):
    manifest_path = tmp_path / "manifest.csv"

    monkeypatch.setattr(
        manifest,
        "MANIFEST_PATH",
        manifest_path
    )

    manifest.update_manifest({
        "filename": "first.pdf",
        "status": "success",
        "document_id": "doc-001",
        "reason": "Success"
    })

    manifest.update_manifest({
        "filename": "second.pdf",
        "status": "failed",
        "reason": "Invalid document"
    })

    with manifest_path.open(
        newline="",
        encoding="utf-8"
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2
    assert rows[0]["filename"] == "first.pdf"
    assert rows[1]["filename"] == "second.pdf"
    assert rows[1]["document_id"] == ""


def test_update_manifest_uses_existing_document_id_for_duplicate(
    tmp_path,
    monkeypatch
):
    manifest_path = tmp_path / "manifest.csv"

    monkeypatch.setattr(
        manifest,
        "MANIFEST_PATH",
        manifest_path
    )

    manifest.update_manifest({
        "filename": "duplicate.pdf",
        "status": "duplicate",
        "existing_document_id": "doc-existing",
        "reason": "Document already ingested"
    })

    with manifest_path.open(
        newline="",
        encoding="utf-8"
    ) as file:
        rows = list(csv.DictReader(file))

    assert rows[0]["document_id"] == "doc-existing"
    assert rows[0]["status"] == "duplicate"
