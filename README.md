# Local AI-Powered Intelligent Document Processing (IDP) System

An intelligent document processing system designed to run locally, with the goal of extracting structured information from different types of business documents.

**Status:** Under development.

## Current Features

- Document ingestion from a local input directory.
- File format and size validation.
- SHA-256 hashing for duplicate document detection.
- Document storage with unique IDs and metadata.
- CSV ingestion manifest.
- Digital PDF text extraction using PyMuPDF.
- Image-based OCR using Tesseract.
- JSON output for extracted text.

## Supported Document Formats

Currently supported for ingestion:

- PDF
- PNG, JPG, JPEG, TIFF, BMP
- DOCX, XLSX, PPTX
- TXT, CSV

Current text extraction support is implemented for digital PDFs and images.

## Technology Stack

- Python
- PyMuPDF
- Tesseract OCR
- Pytesseract
- Pillow
- Git and GitHub

## Project Structure

```text
local-idp-pipeline/
├── data/
│   ├── input/
│   ├── processed/
│   └── output/
├── src/
│   ├── ingestion/
│   ├── extraction/
│   └── main.py
├── test_pdf_extractor.py
├── test_ocr_extractor.py
├── requirements.txt
└── README.md
```

## Running the Project

Clone the repository:

```bash
git clone https://github.com/bhu1k/Local-AI-Powered-Intelligent-Document-Processing-IDP-System.git
cd Local-AI-Powered-Intelligent-Document-Processing-IDP-System
```

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Run the application from the project root:

```bash
python -m src.main
```

Place documents inside `data/input/` before running the application.

**Note:** Tesseract OCR must also be installed separately on your system.

## Planned Enhancements

- OCR fallback for scanned PDFs.
- Document classification.
- Local LLM-based information extraction.
- Structured output validation.
- JSON, CSV, and Excel export.
- FastAPI integration.
- Automated testing and logging.
- Batch document processing.

## Project Goal

Build a complete, locally running IDP pipeline that can process different business documents and extract meaningful structured information without depending on paid cloud AI APIs.

This project is actively under development.