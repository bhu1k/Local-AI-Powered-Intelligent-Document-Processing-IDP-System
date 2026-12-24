
import json
import hashlib
import shutil

from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

from src.ingestion.validator import validate_document


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INGESTION_DIR = (
    PROJECT_ROOT / "data" / "processed" / "ingested"
)


def calculate_file_hash(file_path: str) -> str:
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def ingest_document(file_path: str) -> dict:
    source_path = Path(file_path)

    validation = validate_document(str(source_path))

    if not validation["valid"]:
        return {
            "status": "failed",
            "filename": source_path.name,
            "reason": validation["reason"]
        }

    try:
        file_hash = calculate_file_hash(str(source_path))

        # Check for duplicate documents
        if INGESTION_DIR.exists():
            for metadata_file in INGESTION_DIR.glob("*/metadata.json"):
                try:
                    metadata = json.loads(
                        metadata_file.read_text(encoding="utf-8")
                    )
                except (OSError, json.JSONDecodeError):
                    continue

                if metadata.get("sha256") == file_hash:
                    return {
                        "status": "duplicate",
                        "filename": source_path.name,
                        "existing_document_id": metadata["document_id"],
                        "reason": "Document already ingested"
                    }

        # Create a unique document ID
        document_id = str(uuid4())

        document_folder = INGESTION_DIR / document_id
        document_folder.mkdir(parents=True, exist_ok=False)

        stored_filename = "original" + source_path.suffix.lower()
        stored_path = document_folder / stored_filename

        # Copy the original document
        shutil.copy2(source_path, stored_path)

        # Create document metadata
        metadata = {
            "document_id": document_id,
            "original_filename": source_path.name,
            "stored_filename": stored_filename,
            "file_extension": source_path.suffix.lower(),
            "file_size_bytes": stored_path.stat().st_size,
            "sha256": file_hash,
            "ingestion_timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "ingested",
            "source": "local"
        }

        metadata_path = document_folder / "metadata.json"

        metadata_path.write_text(
            json.dumps(metadata, indent=4),
            encoding="utf-8"
        )

        return {
            "status": "success",
            "filename": source_path.name,
            "document_id": document_id,
            "stored_path": str(stored_path),
            "reason": "Document ingested successfully"
        }

    except OSError as error:
        return {
            "status": "failed",
            "filename": source_path.name,
            "reason": str(error)
        }


def ingest_multiple_documents(file_paths: list) -> list:
    results = []

    for file_path in file_paths:
        result = ingest_document(file_path)
        results.append(result)

    return results
