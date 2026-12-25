
from pathlib import Path

import pytest

from src.extraction.document_extractor import extract_document
from src.classification.classifier import classify_document


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_DIR = PROJECT_ROOT / "data" / "input"


TEST_FILES = [
    "01_invoice.pdf",
    "06_scanned_receipt.png",
    "07_confidentiality_agreement.docx",
    "08_purchase_order.xlsx",
    "09_inspection_summary.pptx",
    "10_service_request.txt",
    "11_vendor_register.csv",
]


@pytest.mark.parametrize("filename", TEST_FILES)
def test_document_extraction_and_classification(filename):

    file_path = INPUT_DIR / filename

    assert file_path.exists(), f"Test document not found: {file_path}"

    extraction_result = extract_document(str(file_path))

    assert extraction_result["status"] == "success", (
        f"Extraction failed for {filename}: "
        f"{extraction_result.get('reason')}"
    )

    if extraction_result["document_type"] == "pdf":
        extracted_text = "\n".join(
            page["text"]
            for page in extraction_result["data"]["pages"]
        )
    else:
        extracted_text = extraction_result["data"].get("text", "")

    assert extracted_text.strip(), (
        f"No text extracted from {filename}"
    )

    classification_result = classify_document(extracted_text)

    assert classification_result["document_type"], (
        f"Classification failed for {filename}"
    )
