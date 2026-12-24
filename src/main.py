
from pathlib import Path

from src.ingestion.service import ingest_multiple_documents
from src.ingestion.manifest import update_manifest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_DIR = PROJECT_ROOT / "data" / "input"


def main():
    print("\n===================================")
    print("       LOCAL IDP PIPELINE")
    print("===================================\n")

    # Check whether the input folder exists
    if not INPUT_DIR.exists():
        print("Input folder does not exist!")
        return

    # Find all files directly inside data/input
    file_paths = [
    str(file)
    for file in INPUT_DIR.iterdir()
    if file.is_file() and not file.name.startswith(".")
]

    if not file_paths:
        print("No documents found in data/input/")
        return

    print(f"Found {len(file_paths)} document(s).\n")

    # Send documents to the ingestion service
    results = ingest_multiple_documents(file_paths)

    # Display and record results
    for result in results:
        update_manifest(result)

        print("-----------------------------------")
        print(f"Filename: {result['filename']}")
        print(f"Status: {result['status']}")

        if result["status"] == "success":
            print(f"Document ID: {result['document_id']}")
            print(f"Stored at: {result['stored_path']}")
        else:
            print(f"Reason: {result['reason']}")

    print("\n===================================")
    print("       INGESTION COMPLETED")
    print("===================================\n")


if __name__ == "__main__":
    main()
