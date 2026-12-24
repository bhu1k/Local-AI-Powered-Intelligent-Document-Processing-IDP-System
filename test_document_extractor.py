
import json

from pathlib import Path

from src.extraction.document_extractor import extract_document


PROJECT_ROOT = Path(__file__).resolve().parent

# Test documents
TEST_FILES = [
    PROJECT_ROOT / "data" / "processed" / "ingested" /
    "559dd5ae-eb64-4a3f-b66b-7a8175e84ba8" / "original.pdf",

    PROJECT_ROOT / "data" / "input" / "06_scanned_receipt.png"
]


def main():

    for file_path in TEST_FILES:

        print("\n===================================")
        print(f"Testing: {file_path.name}")
        print("===================================")

        result = extract_document(str(file_path))

        print("Status:", result["status"])

        if result["status"] == "success":

            print("Document type:", result["document_type"])
            print("Extraction method:", result["extraction_method"])

            if result["document_type"] == "pdf":
                extracted_text = "\n".join(
                    page["text"]
                    for page in result["data"]["pages"]
                )
            else:
                extracted_text = result["data"]["text"]

            print("\nExtracted text:")
            print(extracted_text)

        else:
            print("Reason:", result["reason"])

        # Save individual results
        output_dir = PROJECT_ROOT / "data" / "output"
        output_dir.mkdir(parents=True, exist_ok=True)

        output_file = (
            output_dir /
            f"{file_path.stem}_unified_extraction.json"
        )

        output_file.write_text(
            json.dumps(result, indent=4, ensure_ascii=False),
            encoding="utf-8"
        )

        print("\nSaved output:", output_file)


if __name__ == "__main__":
    main()
