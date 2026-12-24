
import json
from pathlib import Path

from src.classification.classifier import classify_document
from src.extraction.field_extractor import extract_fields


PROJECT_ROOT = Path(__file__).resolve().parent

DOCUMENT_ID = "922c5463-0872-488c-a0d3-92d7d760c082"

JSON_PATH = (
    PROJECT_ROOT
    / "data"
    / "output"
    / f"{DOCUMENT_ID}_extraction.json"
)


def main():

    # Load actual extraction output
    document = json.loads(
        JSON_PATH.read_text(encoding="utf-8")
    )

    extraction = document["extraction"]

    if extraction["status"] != "success":
        print("Text extraction failed.")
        return

    # Get extracted text from all PDF pages
    extracted_text = "\n".join(
        page["text"]
        for page in extraction["data"]["pages"]
    )

    # Classify the document
    classification = classify_document(extracted_text)

    print("\n========== DOCUMENT CLASSIFICATION ==========")
    print("Document type:", classification["document_type"])

    # Extract structured fields
    field_result = extract_fields(
        extracted_text,
        classification["document_type"]
    )

    print("\n========== STRUCTURED FIELD EXTRACTION ==========")

    print(json.dumps(
        field_result,
        indent=4,
        ensure_ascii=False
    ))


if __name__ == "__main__":
    main()
