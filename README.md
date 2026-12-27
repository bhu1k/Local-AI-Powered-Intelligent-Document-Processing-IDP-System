# Local AI-Powered Intelligent Document Processing (IDP) System

A locally running Intelligent Document Processing (IDP) pipeline that ingests business documents, extracts text, classifies document types, extracts structured information using a local Large Language Model (LLM), validates extracted fields, and generates consolidated CSV and Excel reports.

The project is designed to process business documents without depending on paid cloud AI APIs.

**Project Status:** Working local prototype — under development.

## 1. Project Overview

This project implements an end-to-end document processing workflow using Python, OCR, locally hosted LLMs, Pydantic validation, rule-based extraction, and automated testing.

The pipeline combines traditional document-processing techniques, keyword-based classification, local AI-powered extraction, and business validation to convert unstructured business documents into structured information.

## 2. Key Features

### 2.1 Document Ingestion

- Batch ingestion from a local input directory.
- Validate supported file formats, file signatures, and file sizes.
- Generate SHA-256 hashes for duplicate document detection.
- Assign unique document IDs.
- Store original documents and associated metadata.
- Maintain a CSV ingestion manifest.
- Reprocess previously ingested duplicate documents using their stored originals.

### 2.2 Multi-Format Text Extraction

- Extract digital PDF text using PyMuPDF.
- Perform OCR using Tesseract for image-based documents.
- Support scanned PDFs through OCR fallback when digital text is unavailable.
- Extract content from DOCX, XLSX, PPTX, TXT, and CSV files.

### 2.3 Document Classification

- Classify documents using a weighted keyword-based classifier.
- Support eight business document categories:
  - Invoice
  - Receipt
  - Purchase Order
  - Delivery Note
  - Agreement
  - Inspection Report
  - Service Request
  - Vendor Register
- Calculate classification confidence indicators and score margins.
- Identify ambiguous classifications using a score-margin threshold.
- Flag uncertain or unknown documents for human review instead of automatically proceeding to field extraction.

### 2.4 Local LLM-Based Information Extraction

- Use Ollama for local model execution.
- Use Qwen2.5 3B for structured information extraction.
- Extract document-specific fields based on the predicted document type.
- Normalize extracted information and line items.
- Validate structured extraction output using Pydantic schemas.
- Attempt rule-based extraction when LLM extraction or schema validation fails.

No paid cloud AI API is required.

### 2.5 Schema and Business Validation

The pipeline implements multiple validation stages.

**Schema validation**
- Validate extracted structures using document-specific Pydantic models.
- Check field types and expected data structures.

**Business validation**
- Validate required fields.
- Check financial totals and VAT calculations.
- Validate delivery quantities and line items.
- Check vendor register information.
- Validate agreement-specific fields.
- Identify document-specific errors and warnings.

### 2.6 Extraction Quality Assessment

- Compare extracted values against the original source document text.
- Identify values supported by the source.
- Identify fields requiring review.
- Identify values not provided in the source.
- Identify derived fields.
- Generate source-match quality metrics.

**Important:** Source-match percentage measures textual support for assessed values. It does not independently establish semantic correctness or guarantee perfect extraction.

### 2.7 Reporting

The pipeline generates individual JSON extraction results and consolidated CSV and Excel reports.

**Excel report worksheets:**

| Worksheet | Contents |
|---|---|
| Documents | Document metadata, classification, extraction, validation, and quality results |
| Delivery Items | Extracted delivery note items |
| Purchase Order Items | Extracted purchase order line items |
| Invoice Items | Extracted invoice line items |
| Vendors | Extracted vendor information |

## 3. Pipeline Architecture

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
                        +---------+---------+
                        |                   |
                        v                   v
               Digital Extraction          OCR
                (PDF / Office /          (Images /
                TXT / CSV)           Scanned PDFs)
                        |                   |
                        +---------+---------+
                                  |
                                  v
                        Document Classification
                                  |
                    +-------------+-------------+
                    |                           |
                Classified                Needs Review
                    |                           |
                    v                           v
                   LLM                     Skip Field
                Extraction                 Extraction
                    |
                    v
      Extraction / Schema Validation    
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

## 4. Supported Document Formats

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

**Text extraction technologies:**
- PyMuPDF for PDF text extraction.
- Tesseract OCR for images and scanned PDF pages when applicable.
- python-docx for Word documents.
- openpyxl for Excel documents.
- python-pptx for PowerPoint documents.
- Python standard libraries for TXT and CSV processing.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| PDF Processing | PyMuPDF |
| OCR Engine | Tesseract OCR |
| OCR Integration | Pytesseract |
| Image Processing | Pillow |
| Word Documents | python-docx |
| Excel Documents | openpyxl |
| PowerPoint Documents | python-pptx |
| Local LLM Runtime | Ollama |
| LLM Model | Qwen2.5 3B |
| Data Validation | Pydantic |
| Automated Testing | pytest |
| Version Control | Git and GitHub |

## 6. Project Structure

```text
local-idp-pipeline/
│
├── data/
│   ├── input/
│   ├── processed/
│   │   ├── ingested/
│   │   └── ingestion_manifest.csv
│   └── output/
│
├── src/
│   ├── ingestion/
│   ├── extraction/
│   ├── classification/
│   ├── LLM/
│   ├── validation/
│   ├── reporting/
│   └── main.py
│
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
│
├── manual_all_formats_pipeline.py
├── manual_all_llm_extraction.py
├── manual_validation.py
│
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## 7. Installation and Setup

### Prerequisites

- Python 3.13
- Git
- Tesseract OCR
- Ollama

### 7.1 Clone the repository

```bash
git clone https://github.com/bhu1k/Local-AI-Powered-Intelligent-Document-Processing-IDP-System.git

cd Local-AI-Powered-Intelligent-Document-Processing-IDP-System
```

### 7.2 Create a virtual environment

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 7.3 Install Python dependencies

For application use:

```bash
python -m pip install -r requirements.txt
```

For development and testing:

```bash
python -m pip install -r requirements-dev.txt
```

### 7.4 Install Tesseract OCR

On macOS using Homebrew:

```bash
brew install tesseract
```

Verify the installation:

```bash
tesseract --version
```

Tesseract must be installed separately from the Python dependencies.

### 7.5 Install Ollama and download the model

Install Ollama from:

https://ollama.com/

Download Qwen2.5 3B:

```bash
ollama pull qwen2.5:3b
```

Make sure the Ollama service is running before executing the pipeline.

## 8. Running the Application

Place business documents inside:

```text
data/input/
```

Run the pipeline from the project root:

```bash
python -m src.main
```

The application processes the input documents and generates individual JSON extraction results and consolidated CSV and Excel reports under:

```text
data/output/
```

## 9. Running Automated Tests

Run the complete test suite:

```bash
python -m pytest -q
```

**Current test results: 184 passing tests.**

The test suite covers:

- Document ingestion and file validation.
- Duplicate detection.
- Multi-format document extraction.
- Document classification.
- LLM-based extraction.
- Rule-based extraction.
- Schema and business validation.
- Extraction quality assessment.
- CSV and Excel reporting.
- Main pipeline integration.

## 10. Current Implementation Status

- [x] Document ingestion and file validation
- [x] SHA-256 duplicate detection
- [x] Document storage and metadata management
- [x] Multi-format text extraction
- [x] OCR and scanned PDF fallback
- [x] Rule-based document classification
- [x] Classification confidence indicators and human-review gate
- [x] Local LLM-based structured extraction
- [x] Pydantic schema validation
- [x] Rule-based extraction fallback
- [x] Business validation
- [x] Extraction quality assessment
- [x] Individual JSON output generation
- [x] Consolidated CSV reporting
- [x] Multi-sheet Excel reporting
- [x] Automated test suite

## 11. Current Limitations

- Classification uses weighted keyword matching rather than a trained machine learning classification model.
- Classification thresholds are heuristic and may require tuning for new document collections.
- OCR accuracy depends on document quality, image resolution, and scan quality.
- PDF OCR fallback is triggered when digital text is unavailable; poor-quality but nonempty digital text may require additional OCR handling.
- LLM extraction can produce incorrect or incomplete values and therefore requires validation.
- Source-text matching does not guarantee semantic correctness.
- Ambiguous or unknown classifications are skipped for automatic field extraction and require human review.
- The application is currently a local Python CLI prototype and has not been deployed as a production service.

## 12. Future Enhancements

- Improve classification using machine learning and a larger, more diverse document dataset.
- Improve extraction accuracy for complex layouts and tables.
- Explore Docling for advanced document layout understanding.
- Improve OCR handling and quality assessment for complex and low-quality scans.
- Introduce human-in-the-loop review workflows.
- Add structured application logging and monitoring.
- Integrate FastAPI for service-based access.
- Improve deployment, packaging, and production monitoring.
- Build a broader real-world evaluation dataset.

## 13. Project Goal

Build a reliable, locally running Intelligent Document Processing system that combines document extraction, OCR, local LLMs, structured validation, and business rule processing to convert unstructured business documents into usable structured data.

The goal is to minimize dependence on paid cloud AI services while maintaining transparency through validation and extraction quality assessment.