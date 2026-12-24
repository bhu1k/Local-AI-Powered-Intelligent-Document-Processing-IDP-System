
from src.validation.validator import validate_fields


test_cases = [

    {
        "name": "Valid invoice",
        "fields": {
            "document_type": "invoice",
            "document_number": "INV-001",
            "date": "24 December 2026",
            "vendor": "Northstar Trading",
            "customer": "Cedar Bay",
            "currency": "AED",
            "subtotal": 450.0,
            "vat": 22.5,
            "total": 472.5
        },
        "expected": "passed"
    },

    {
        "name": "Invoice with incorrect total",
        "fields": {
            "document_type": "invoice",
            "document_number": "INV-002",
            "date": "24 December 2026",
            "vendor": "Northstar Trading",
            "customer": "Cedar Bay",
            "currency": "AED",
            "subtotal": 450.0,
            "vat": 22.5,
            "total": 500.0
        },
        "expected": "failed"
    },

    {
        "name": "Invoice with missing vendor",
        "fields": {
            "document_type": "invoice",
            "document_number": "INV-003",
            "date": "24 December 2026",
            "vendor": None,
            "customer": "Cedar Bay",
            "currency": "AED",
            "subtotal": 450.0,
            "vat": 22.5,
            "total": 472.5
        },
        "expected": "failed"
    },

    {
        "name": "Valid service request",
        "fields": {
            "document_type": "service_request",
            "document_number": "SR-001",
            "requester": "Cedar Bay",
            "request_date": "24 December 2026",
            "asset": "Forklift FL-009",
            "issue": "Tyre worn",
            "priority": "Medium"
        },
        "expected": "passed"
    },

    {
        "name": "Valid vendor register",
        "fields": {
            "document_type": "vendor_register",
            "total_vendors": 2,
            "vendors": [
                {
                    "vendor_id": "V-001",
                    "vendor_name": "Northstar Trading",
                    "country": "UAE",
                    "contact_email": "ap@example.com",
                    "status": "Active"
                },
                {
                    "vendor_id": "V-002",
                    "vendor_name": "Cedar Supplies",
                    "country": "UAE",
                    "contact_email": "sales@example.com",
                    "status": "Active"
                }
            ]
        },
        "expected": "passed"
    },
        {
        "name": "Valid service agreement",
        "fields": {
            "document_type": "agreement",
            "agreement_subtype": "service_agreement",
            "document_number": "NSA-SVC-2026-031",
            "effective_date": "01 December 2026",
            "parties": [
                "Northstar Demo Trading LLC",
                "Cedar Bay Facilities"
            ],
            "service": "Quarterly equipment inspection",
            "term": "12 months",
            "service_fee": "AED 3,600 per quarter, excluding VAT",
            "payment_terms": "Within 15 days of each invoice",
            "renewal": "Renewal requires written agreement",
            "termination": "Either party may terminate with 30 days written notice",
            "governing_law": "United Arab Emirates"
        },
        "expected": "passed"
    },

    {
        "name": "Valid confidentiality agreement",
        "fields": {
            "document_type": "agreement",
            "agreement_subtype": "confidentiality_agreement",
            "document_number": "NDA-2026-042",
            "effective_date": "22 December 2026",
            "disclosing_party": "Northstar Demo Trading LLC",
            "receiving_party": "Cedar Bay Facilities",
            "purpose": "Evaluation of a proposed equipment maintenance service",
            "confidentiality_period": "3 years from disclosure",
            "permitted_use": "Evaluation and negotiation of the proposed service",
            "governing_law": "United Arab Emirates"
        },
        "expected": "passed"
    },

    {
        "name": "Service agreement with missing party",
        "fields": {
            "document_type": "agreement",
            "agreement_subtype": "service_agreement",
            "document_number": "NSA-SVC-2026-032",
            "effective_date": "01 December 2026",
            "parties": ["Northstar Demo Trading LLC"],
            "service": "Equipment inspection",
            "term": "12 months",
            "service_fee": "AED 3,600",
            "payment_terms": "Within 15 days",
            "renewal": "Written agreement required",
            "termination": "30 days notice",
            "governing_law": "United Arab Emirates"
        },
        "expected": "failed"
    },

    {
        "name": "Valid PDF inspection report",
        "fields": {
            "document_type": "inspection_report",
            "document_number": "EIR-2026-119",
            "inspection_date": "20 December 2026",
            "site": "Cedar Bay Facilities — Warehouse 4",
            "asset": "Forklift FL-009",
            "inspector": "Jordan Example",
            "test_results": {
                "brake_test": "PASS",
                "horn_test": "PASS"
            },
            "findings": {
                "visual_condition": "Minor scratches on left panel",
                "tyre_condition": "ACTION REQUIRED"
            },
            "overall_result": "CONDITIONAL PASS",
            "recommendation": "Replace front-left tyre before next inspection",
            "next_inspection": "20 March 2027"
        },
        "expected": "passed"
    },

    {
        "name": "Valid PowerPoint inspection report with optional fields missing",
        "fields": {
            "document_type": "inspection_report",
            "document_number": "EIR-2026-119",
            "inspection_date": "20 December 2026",
            "site": None,
            "asset": "Forklift FL-009",
            "inspector": None,
            "test_results": {
                "brake_test": "PASS",
                "horn_test": "PASS"
            },
            "findings": {
                "visual_condition": None,
                "tyre_condition": "ACTION REQUIRED"
            },
            "overall_result": None,
            "recommendation": "Replace tyre before next inspection",
            "next_inspection": None
        },
        "expected": "passed"
    },
]


passed = 0
failed = 0

print("\n========== DATA VALIDATION TESTS ==========\n")

for test in test_cases:

    result = validate_fields(test["fields"])

    success = result["status"] == test["expected"]

    print("Test:", test["name"])
    print("Expected:", test["expected"])
    print("Actual:", result["status"])
    print("Result:", "PASS" if success else "FAIL")

    if result["errors"]:
        print("Errors:", result["errors"])

    if result["warnings"]:
        print("Warnings:", result["warnings"])

    print("-----------------------------------")

    if success:
        passed += 1
    else:
        failed += 1

print("\n========== TEST SUMMARY ==========")
print("Passed:", passed)
print("Failed:", failed)
print("Total:", len(test_cases))
