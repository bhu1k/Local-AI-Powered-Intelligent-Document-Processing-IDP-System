# Local AI-Powered Intelligent Document Processing (IDP) System

A locally running AI-powered Intelligent Document Processing (IDP) pipeline that ingests business documents, extracts text, classifies document types, extracts structured information using a local LLM, validates extracted fields, and generates CSV and Excel reports.

The project is designed to process business documents without depending on paid cloud AI APIs.

## Project Overview

This project implements an end-to-end document processing workflow using Python, OCR, local LLMs, Pydantic validation, and automated testing.

### Key Features

- **Document ingestion:** Batch ingestion from a local input directory.
- **File validation:** File type, size, and basic file integrity checks.
- **Duplicate detection:** SHA-256 hashing to identify previously ingested documents.
- **Document storage:** Unique document IDs, original file storage, and metadata.
- **Text extraction:** Extract text from PDF, image, Word, Excel, PowerPoint, TXT, and CSV files.
- **OCR:** Tesseract-based extraction from images and scanned PDF pages when applicable.
- **Document classification:** Keyword-based classification across eight business document categories.
- **Local LLM extraction:** Structured field extraction using Ollama and Qwen2.5 3B.
- **Schema validation:** Pydantic-based validation of extracted structures.
- **Business validation:** Checks for required fields, amounts, quantities, and document-specific business rules.
- **Fallback extraction:** Rule-based extraction when LLM extraction or validation fails.
- **Extraction quality assessment:** Checks whether extracted values are supported by the original document text.
- **Reporting:** Individual JSON outputs and consolidated CSV and Excel reports.
- **Automated testing:** Pytest test suite covering the main pipeline components.

## Architecture

```text
                        Input Documents
                                |
                                v
                        Document Ingestion
                                |
                                v
                        File Validation
                                |
                                v
                    Duplicate Detection (SHA-256)
                                |
                                v
                        Text Extraction
                                |
                     +----------+-------------+
                     |                        |
                     v                        v
            PDF Text(Digital Text/      OCR (Images /
            Office Extraction)          Scanned PDFs)
                     |                        |
                     +------------+-----------+
                                  |
                                  v
                        Document Classification
                                  |
                        +---------+---------+
                        |                   |
                    Classified          Needs Review
                        |                   |
                        v                   v
                       LLM               Skip Field
                    Extraction           Extraction
                        |
                        v
                Schema Validation
                       |
                +------+------+
                |             |
              Passed        Failed
                |             |
                |          Rule-Based
                |          Fallback
                |             |
                +------+------+
                       |
                       v
               Business Validation
                       |
                       v
                Extraction Quality
                    Assessment
                        |
                        v
                   JSON Outputs
                        |
                        v
                   CSV and Excel
                      Reports
```

## Supported Document Formats

| Format | Supported |
|---|---|
| PDF | Yes |
| PNG, JPG, JPEG | Yes |
| TIFF, BMP | Yes |
| DOCX | Yes |
| XLSX | Yes |
| PPTX | Yes |
| TXT | Yes |
| CSV | Yes |

PDF extraction uses PyMuPDF, with Tesseract OCR fallback for pages where digital text is unavailable.

Image extraction uses Tesseract OCR.

Office documents and text-based files are processed using their respective Python libraries.

## Document Classification

The classifier currently supports eight document categories:

1. Invoice
2. Receipt
3. Purchase Order
4. Delivery Note
5. Agreement
6. Inspection Report
7. Service Request
8. Vendor Register

Classification uses weighted keyword matching and a score-margin threshold.

Documents with insufficient classification confidence or ambiguous scores are marked for human review instead of proceeding automatically to field extraction.

## Local LLM-Based Extraction

The project uses:

- Ollama for local model execution.
- Qwen2.5 3B for structured information extraction.
- Pydantic for document-specific schema validation.

The LLM extracts structured fields based on the predicted document type.

If LLM extraction or validation fails, the pipeline attempts rule-based extraction as a fallback.

No paid cloud AI API is required.

## Validation and Quality Assessment

The pipeline uses multiple validation stages.

**1. Schema validation**

Pydantic checks whether extracted data follows the expected document structure.

**2. Business validation**

Document-specific rules check required fields, amounts, quantities, and other business constraints.

**3. Extraction quality assessment**

Extracted values are checked against the source document text.

The assessment distinguishes between:
- Values supported by the source document.
- Values requiring review.
- Values not provided in the source.
- Derived values.

The source-match percentage measures textual support for assessed values. It does not guarantee semantic correctness or perfect extraction.

## Reporting

The pipeline generates individual JSON extraction results and consolidated CSV and Excel reports.

The Excel report contains five worksheets:

| Worksheet | Contents |
|---|---|
| Documents | Document metadata, classification, extraction, validation, and quality results |
| Delivery Items | Extracted delivery note items |
| Purchase Order Items | Extracted purchase order line items |
| Invoice Items | Extracted invoice line items |
| Vendors | Extracted vendor information |

Generated reports are saved under:

```text
data/output/
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| PyMuPDF | PDF text extraction |
| Tesseract OCR | Optical character recognition |
| Pytesseract | Python interface for Tesseract |
| Pillow | Image processing |
| python-docx | Word document extraction |
| openpyxl | Excel extraction and report generation |
| python-pptx | PowerPoint extraction |
| Pydantic | Structured data and schema validation |
| Ollama | Local LLM execution |
| Qwen2.5 3B | Local language model |
| pytest | Automated testing |
| Git and GitHub | Version control |

## Project Structure

```text
local-idp-pipeline/
|
├── data/
│   ├── input/
│   ├── processed/
│   │   ├── ingested/
│   │   └── ingestion_manifest.csv
│   └── output/
|
├── src/
│   ├── ingestion/
│   ├── extraction/
│   ├── classification/
│   ├── LLM/
│   ├── validation/
│   ├── reporting/
│   └── main.py
|
├── tests/
│   ├── test_classifier.py
│   ├── test_document_extraction.py
│   ├── test_ingestion.py
│   ├── test_llm_extraction.py
│   ├── test_main.py
│   ├── test_quality_assessor.py
│   ├── test_reporting.py
│   ├── test_rule_based_extraction.py
│   └── test_validation.py
|
├── manual_all_formats_pipeline.py
├── manual_all_llm_extraction.py
├── manual_validation.py
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.13
- Git
- Tesseract OCR
- Ollama

### 1. Clone the repository

```bash
git clone https://github.com/bhu1k/Local-AI-Powered-Intelligent-Document-Processing-IDP-System.git

cd Local-AI-Powered-Intelligent-Document-Processing-IDP-System
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install Python dependencies

For application use:

```bash
python -m pip install -r requirements.txt
```

For development and testing:

```bash
python -m pip install -r requirements-dev.txt
```

### 4. Install Tesseract OCR

On macOS with Homebrew:

```bash
brew install tesseract
```

Verify the installation:

```bash
tesseract --version
```

### 5. Install Ollama and download the model

Install Ollama from:

https://ollama.com/

Download the model:

```bash
ollama pull qwen2.5:3b
```

Make sure the Ollama service is running before starting the application.

## Running the Application

Place your business documents inside:

```text
data/input/
```

Run the pipeline from the project root:

```bash
python -m src.main
```

The application processes the documents and generates extraction results and consolidated reports under `data/output/`.

## Running Tests

Run the complete automated test suite:

```bash
python -m pytest -q
```

The current test suite contains **184 passing tests**.

The tests cover ingestion, classification, document extraction, LLM extraction, rule-based extraction, validation, quality assessment, reporting, and main pipeline integration.

## Current Project Status

The project has implemented the core local IDP workflow, including document ingestion, extraction, classification, local LLM processing, validation, fallback extraction, quality assessment, and reporting.

It is currently a local Python CLI application and is still under development.

## Current Limitations

- Classification is based on weighted keyword matching rather than a trained classification model.
- Classification thresholds are heuristic and may require tuning for new document collections.
- OCR accuracy depends on document quality, image resolution, and scan quality.
- LLM extraction can produce incorrect or incomplete values and therefore requires validation.
- Source-text matching does not guarantee semantic correctness.
- Ambiguous classifications are skipped for field extraction and require human review.
- The application has not yet been deployed as a production service.

## Future Enhancements

- Improve classification using machine learning.
- Add more document types and extraction schemas.
- Improve OCR handling for complex and low-quality scans.
- Add human-in-the-loop review workflows.
- Integrate FastAPI for service-based access.
- Add structured application logging.
- Improve deployment and monitoring capabilities.

## Project Goal

Build a reliable, locally running Intelligent Document Processing system that combines document extraction, OCR, local LLMs, structured validation, and business rule processing to convert unstructured business documents into usable structured data.

The goal is to minimize dependence on paid cloud AI services while maintaining transparency through validation and extraction quality assessment.