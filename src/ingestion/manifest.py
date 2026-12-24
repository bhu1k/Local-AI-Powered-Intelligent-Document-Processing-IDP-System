
import csv

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

MANIFEST_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "ingestion_manifest.csv"
)


def update_manifest(result: dict):

    MANIFEST_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    file_exists = MANIFEST_PATH.exists()

    with MANIFEST_PATH.open(
        "a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "filename",
                "status",
                "document_id",
                "reason"
            ]
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "filename": result.get("filename", ""),
            "status": result.get("status", ""),
            "document_id": result.get(
                "document_id",
                result.get("existing_document_id", "")
            ),
            "reason": result.get("reason", "")
        })
