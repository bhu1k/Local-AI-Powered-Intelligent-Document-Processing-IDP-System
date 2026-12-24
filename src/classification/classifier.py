

import re


def classify_document(text: str) -> dict:
    """
    Identify document categories using keyword-based rules.
    """

    normalized_text = text.lower()

    document_keywords = {

        "invoice": [
            "tax invoice",
            "invoice number",
            "invoice no",
            "invoice date",
            "bill to",
            "subtotal",
            "amount due"
        ],

        "receipt": [
            "receipt",
            "receipt no",
            "receipt number",
            "payment method",
            "thank you"
        ],

        "purchase_order": [
            "purchase order",
            "po number",
            "po reference",
            "ordered quantity",
            "unit price"
        ],

        "delivery_note": [
            "delivery note",
            "delivery challan",
            "delivered by",
            "received by",
            "quantity delivered"
        ],

        "agreement": [
            "agreement",
            "confidentiality",
            "terms and conditions",
            "parties",
            "hereinafter"
        ],

        "inspection_report": [
            "inspection report",
            "inspection summary",
            "inspection date",
            "inspected by",
            "inspection findings"
        ],

        "service_request": [
            "service request",
            "request id",
            "requester",
            "requested action",
            "priority",
            "issue"
        ],

        "vendor_register": [
            "vendor_id",
            "vendor_name",
            "vendor register",
            "contact_email",
            "supplier register",
            "vendor status"
        ]
    }

    scores = {}

    for category, keywords in document_keywords.items():

        score = 0

        for keyword in keywords:

            if re.search(
                r"\b" + re.escape(keyword) + r"\b",
                normalized_text
            ):
                score += 1

        scores[category] = score

    best_category = max(scores, key=scores.get)
    best_score = scores[best_category]

    if best_score == 0:

        return {
            "status": "success",
            "document_type": "unknown",
            "confidence": 0.0,
            "scores": scores
        }

    return {
        "status": "success",
        "document_type": best_category,
        "confidence": round(
            best_score / len(document_keywords[best_category]),
            2
        ),
        "scores": scores
    }

