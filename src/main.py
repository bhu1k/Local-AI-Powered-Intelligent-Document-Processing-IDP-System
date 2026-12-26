import json
from pathlib import Path

from src.ingestion.service import ingest_multiple_documents
from src.ingestion.manifest import update_manifest

from src.extraction.document_extractor import extract_document
from src.extraction.field_extractor import extract_fields
from src.LLM.field_extractor import extract_fields_with_LLM

from src.classification.classifier import classify_document
from src.validation.validator import validate_fields
from src.validation.quality_assessor import assess_extraction_quality
from src.LLM.schemas import validate_document_schema
from src.reporting.exporter import export_reports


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
    validation_result: dict = None,
    quality_assessment: dict = None

):
    """Save all IDP processing results as JSON."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_data = {
        "document_id": document_id,
        "original_filename": filename,
        "extraction": extraction_result,
        "classification": classification_result,
        "field_extraction": field_extraction_result,
        "validation": validation_result,
        "quality_assessment": quality_assessment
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

def validate_extracted_fields(
    document_type: str,
    fields: dict
) -> tuple[dict | None, dict]:
    """
    Apply Pydantic schema validation followed by
    existing business validation.

    Returns:
        normalized fields and validation result.
    """

    try:

        # STEP 1: Structural and data type validation
        validated_fields = validate_document_schema(
            document_type,
            fields
        )

    except Exception as error:

        return None, {
            "status": "failed",
            "errors": [
                f"Pydantic schema validation failed: {error}"
            ],
            "warnings": []
        }

    # STEP 2: Business validation
    validation_result = validate_fields(validated_fields)

    return validated_fields, validation_result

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
    saved_document_count = 0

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
        quality_assessment = None
        extracted_text = ""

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

            if classification_result["classification_status"] == "classified":

                # STEP 4: STRUCTURED FIELD EXTRACTION

                print("\nStarting LLM-based structured field extraction...")

                field_extraction_result = extract_fields_with_LLM(
                    document_type=document_type,
                    document_text=extracted_text
                )

                validation_result = None
                extracted_fields = None

                llm_validation = None
                rule_based_validation = None

                # ------------------------------------------
                # ATTEMPT 1: LLM EXTRACTION
                # ------------------------------------------

                if field_extraction_result["status"] == "success":

                    print("LLM extraction successful.")

                    print("\nValidating LLM extraction...")

                    llm_fields, llm_validation = validate_extracted_fields(
                        document_type,
                        field_extraction_result["fields"]
                    )

                    print(
                        "LLM validation status:",
                        llm_validation["status"]
                    )

                    if llm_validation["status"] != "failed":

                        print("LLM result passed validation.")

                        extracted_fields = llm_fields

                        field_extraction_result["fields"] = llm_fields
                        field_extraction_result["extraction_engine"] = "ollama"

                        validation_result = llm_validation

                    else:

                        print("\nLLM result failed validation.")

                        # ----------------------------------
                        # ATTEMPT 2: RULE-BASED FALLBACK
                        # ----------------------------------

                        print("Trying rule-based extraction as fallback...")

                        rule_based_result = extract_fields(
                            extracted_text,
                            document_type
                        )

                        if rule_based_result["status"] == "success":

                            print("\nValidating rule-based extraction...")

                            rule_fields, rule_based_validation = (
                                validate_extracted_fields(
                                    document_type,
                                    rule_based_result["fields"]
                                )
                            )

                            print(
                                "Rule-based validation status:",
                                rule_based_validation["status"]
                            )

                            if rule_based_validation["status"] != "failed":

                                print(
                                    "Rule-based extraction passed validation."
                                )

                                field_extraction_result = rule_based_result

                                field_extraction_result["fields"] = rule_fields
                                field_extraction_result["extraction_engine"] = "rule_based"

                                extracted_fields = rule_fields
                                validation_result = rule_based_validation

                            else:

                                print(
                                    "Rule-based extraction also failed validation."
                                )

                        else:

                            print(
                                "Rule-based extraction failed:",
                                rule_based_result.get("reason")
                            )

                # ------------------------------------------
                # LLM EXTRACTION FAILED
                # ------------------------------------------

                else:

                    print(
                        "LLM extraction failed:",
                        field_extraction_result.get("reason")
                    )

                    print("\nTrying rule-based extraction as fallback...")

                    rule_based_result = extract_fields(
                        extracted_text,
                        document_type
                    )

                    if rule_based_result["status"] == "success":

                        print("\nValidating rule-based extraction...")

                        rule_fields, rule_based_validation = (
                            validate_extracted_fields(
                                document_type,
                                rule_based_result["fields"]
                            )
                        )

                        print(
                            "Rule-based validation status:",
                            rule_based_validation["status"]
                        )

                        if rule_based_validation["status"] != "failed":

                            print(
                                "Rule-based extraction passed validation."
                            )

                            field_extraction_result = rule_based_result

                            field_extraction_result["fields"] = rule_fields
                            field_extraction_result["extraction_engine"] = "rule_based"

                            extracted_fields = rule_fields
                            validation_result = rule_based_validation

                        else:

                            print(
                                "Rule-based extraction also failed validation."
                            )

                    else:

                        print(
                            "Rule-based extraction failed:",
                            rule_based_result.get("reason")
                        )

                # ------------------------------------------
                # FINAL RESULT HANDLING
                # ------------------------------------------

                if extracted_fields is None:

                    print("\nNo extraction engine produced valid fields.")

                    field_extraction_result = {
                        "status": "failed",
                        "extraction_engine": "none",
                        "reason": "Both extraction attempts failed validation or extraction.",
                        "attempts": {
                            "llm": {
                                "extraction_status": (
                                    "success"
                                    if llm_validation is not None
                                    else "failed"
                                ),
                                "validation": llm_validation
                            },
                            "rule_based": {
                                "extraction_status": (
                                    rule_based_result.get("status")
                                    if "rule_based_result" in locals()
                                    else "not_attempted"
                                ),
                                "validation": rule_based_validation
                            }
                        }
                    }

                    # Keep the most recent validation failure
                    # available for reporting and JSON output.
                    validation_result = (
                        rule_based_validation
                        if rule_based_validation is not None
                        else llm_validation
                    )

                    print(
                        "\nField extraction status:",
                        field_extraction_result["status"]
                )

                print(
                    "Extraction engine:",
                    field_extraction_result.get("extraction_engine")
                )

                if field_extraction_result["status"] == "success":

                    extracted_fields = field_extraction_result["fields"]

                    print("\nFinal extracted fields:")

                    print(
                        json.dumps(
                            extracted_fields,
                            indent=4,
                            ensure_ascii=False
                        )
                    )

                    if validation_result is not None:

                        print(
                            "\nFinal validation status:",
                            validation_result["status"]
                        )

                        if validation_result["errors"]:

                            print("\nValidation errors:")

                            for error in validation_result["errors"]:
                                print("-", error)

                        if validation_result["warnings"]:

                            print("\nValidation warnings:")

                            for warning in validation_result["warnings"]:
                                print("-", warning)

                        if (
                            not validation_result["errors"]
                            and not validation_result["warnings"]
                        ):
                            print("All validation checks passed.")

                else:

                    print(
                        "Field extraction reason:",
                        field_extraction_result.get(
                            "reason",
                            "Both LLM and rule-based extraction failed."
                        )
                    )
            else:
                classification_status = classification_result["classification_status"]

                print(
                    "\nClassification requires attention:",
                    classification_status
                )

                if classification_status == "needs_review":
                    reason = (
                        "Classification score margin is below "
                        "the required threshold. Human review is needed."
                    )
                else:
                    reason = (
                        "Document type could not be identified. "
                        "Human review is required."
                    )

                field_extraction_result = {
                    "status": "skipped",
                    "extraction_engine": "none",
                    "reason": reason
                }

                validation_result = None

                print("Field extraction skipped:", reason)

        else:

            print(
                "Extraction reason:",
                extraction_result.get("reason", "Unknown error")
            )        
                # STEP 5: EXTRACTION QUALITY ASSESSMENT

        if (
            extraction_result["status"] == "success"
            and field_extraction_result is not None
            and field_extraction_result["status"] == "success"
        ):

            print("\nStarting extraction quality assessment...")

            quality_assessment = assess_extraction_quality(
                document_type=classification_result["document_type"],
                fields=field_extraction_result["fields"],
                source_text=extracted_text
            )

            print(
                "Extraction quality status:",
                quality_assessment["status"]
            )

            if quality_assessment["status"] != "failed":

                summary = quality_assessment["summary"]

                print("\nQuality assessment summary:")
                print("Supported fields:", summary["supported_fields"])
                print(
                    "Fields needing review:",
                    summary["fields_needing_review"]
                )
                print(
                    "Not provided fields:",
                    summary["not_provided_fields"]
                )
                print("Derived fields:", summary["derived_fields"])
                print(
                    "Source match percentage:",
                    summary["match_percentage"]
                )

        # STEP 6: SAVE RESULTS

        try:

            output_path = save_extraction_result(
                document_id,
                result["filename"],
                extraction_result,
                classification_result,
                field_extraction_result,
                validation_result,
                quality_assessment=quality_assessment
            )

            saved_document_count += 1

            print("\nOutput saved at:", output_path)

        except OSError as error:

            print("Failed to save output:", error)

    # STEP 7: GENERATE CONSOLIDATED REPORTS

    if saved_document_count > 0:

        print("\nGenerating consolidated reports...")

        try:

            report_result = export_reports(OUTPUT_DIR)

            print("\nReport generation status:", report_result["status"])
            print(
                "Documents included:",
                report_result["documents_exported"]
            )
            print("CSV report:", report_result["csv_path"])
            print("Excel report:", report_result["excel_path"])

            if report_result["skipped_files"]:
                print(
                    "Skipped non-pipeline or invalid JSON files:",
                    report_result["skipped_files"]
                )

        except Exception as error:

            print("Report generation failed:", error)
            print("Individual JSON results have been preserved.")

    else:

        print("\nNo documents were successfully saved.")
        print("Consolidated reports were not generated.")
    print("\n===================================")
    print("       IDP PIPELINE COMPLETED")
    print("===================================\n")


if __name__ == "__main__":
    main()
