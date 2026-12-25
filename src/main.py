
import json
from pathlib import Path

from src.ingestion.service import ingest_multiple_documents
from src.ingestion.manifest import update_manifest

from src.extraction.document_extractor import extract_document
from src.extraction.field_extractor import extract_fields

from src.classification.classifier import classify_document
from src.validation.validator import validate_fields


PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_DIR = PROJECT_ROOT / "data" / "input"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"

# functions
def save_extraction_result(
    document_id: str,
    filename: str,
    extraction_result: dict,
    classification_result: dict = None,
    field_extraction_result: dict = None,
    validation_result: dict = None
):
    """Save all IDP processing results as JSON."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_data = {
        "document_id": document_id,
        "original_filename": filename,
        "extraction": extraction_result,
        "classification": classification_result,
        "field_extraction": field_extraction_result,
        "validation": validation_result
    }

    output_path = OUTPUT_DIR / f"{document_id}_extraction.json"

    output_path.write_text(
        json.dumps(output_data, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    return output_path


def get_extracted_text(extraction_result: dict) -> str:
    """Return extracted text from any supported document format."""

    data = extraction_result["data"]

    if extraction_result["document_type"] == "pdf":
        return "\n".join(
            page["text"]
            for page in data["pages"]
        )

    return data.get("text", "")


def main():

    print("\n===================================")
    print("       LOCAL IDP PIPELINE")
    print("===================================\n")

    if not INPUT_DIR.exists():
        print("Input folder does not exist!")
        return

    file_paths = [
        str(file)
        for file in INPUT_DIR.iterdir()
        if file.is_file() and not file.name.startswith(".")
    ]

    if not file_paths:
        print("No documents found in data/input/")
        return

    print(f"Found {len(file_paths)} document(s).\n")

    # STEP 1: DOCUMENT INGESTION
    results = ingest_multiple_documents(file_paths)


    for result in results:

        print("-----------------------------------")
        print(f"Filename: {result['filename']}")
        print(f"Ingestion status: {result['status']}")

        # Handle failed ingestion
        if result["status"] not in {"success", "duplicate"}:
            update_manifest(result)
            print(f"Reason: {result.get('reason', 'Document was not ingested')}")
            continue

        # Handle newly ingested documents
        if result["status"] == "success":

            document_id = result["document_id"]
            stored_path = result["stored_path"]

        # Handle previously ingested documents
        else:

            document_id = result["existing_document_id"]

            print("Existing document found. Reprocessing it...")

            file_extension = Path(result["filename"]).suffix.lower()

            stored_path = (
                PROJECT_ROOT
                / "data"
                / "processed"
                / "ingested"
                / document_id
                / f"original{file_extension}"
            )

            if not stored_path.exists():
                print("Stored document file not found. Skipping.")
                continue

        # Normalize the result so the manifest gets the existing ID too
        result["document_id"] = document_id
        result["stored_path"] = str(stored_path)

        update_manifest(result)

        print(f"Document ID: {document_id}")
        print(f"Stored at: {stored_path}")


        # STEP 2: TEXT EXTRACTION
        print("\nStarting text extraction...")

        extraction_result = extract_document(stored_path)

        print("Extraction status:", extraction_result["status"])

        classification_result = None
        field_extraction_result = None
        validation_result = None

        if extraction_result["status"] == "success":

            print(
                "Extraction method:",
                extraction_result["extraction_method"]
            )

            extracted_text = get_extracted_text(extraction_result)

            # STEP 3: DOCUMENT CLASSIFICATION
            print("\nStarting document classification...")

            classification_result = classify_document(extracted_text)

            document_type = classification_result["document_type"]

            print("Predicted document type:", document_type)
            print(
                "Classification confidence:",
                classification_result["confidence"]
            )

            # STEP 4: STRUCTURED FIELD EXTRACTION
            print("\nStarting structured field extraction...")

            field_extraction_result = extract_fields(
                extracted_text,
                document_type
            )

            print(
                "Field extraction status:",
                field_extraction_result["status"]
            )

            if field_extraction_result["status"] == "success":

                extracted_fields = field_extraction_result["fields"]

                print("\nExtracted fields:")

                print(
                    json.dumps(
                        extracted_fields,
                        indent=4,
                        ensure_ascii=False
                    )
                )

                # STEP 5: DATA VALIDATION
                print("\nStarting data validation...")

                validation_result = validate_fields(extracted_fields)

                print("Validation status:", validation_result["status"])

                if validation_result["errors"]:
                    print("\nValidation errors:")
                    for error in validation_result["errors"]:
                        print("-", error)

                if validation_result["warnings"]:
                    print("\nValidation warnings:")
                    for warning in validation_result["warnings"]:
                        print("-", warning)

                if not validation_result["errors"] and not validation_result["warnings"]:
                    print("All validation checks passed.")

            else:

                print(
                    "Field extraction reason:",
                    field_extraction_result.get(
                        "reason",
                        "Field extraction is not available for this document type."
                    )
                )

        else:

            print(
                "Extraction reason:",
                extraction_result.get("reason", "Unknown error")
            )

        # STEP 6: SAVE RESULTS
        try:

            output_path = save_extraction_result(
                document_id,
                result["filename"],
                extraction_result,
                classification_result,
                field_extraction_result,
                validation_result
            )

            print("\nOutput saved at:", output_path)

        except OSError as error:

            print("Failed to save output:", error)

    print("\n===================================")
    print("       IDP PIPELINE COMPLETED")
    print("===================================\n")


if __name__ == "__main__":
    main()
