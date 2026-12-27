import re
# Minimum score difference required for automatic classification.
MIN_SCORE_MARGIN = 4

DOCUMENT_KEYWORDS = {
    "invoice": {
        "tax invoice": 4,
        "invoice number": 3,
        "invoice no": 3,
        "invoice date": 2,
        "bill to": 2,
        "subtotal": 1,
        "amount due": 2,
    },

    "receipt": {
        "receipt": 3,
        "receipt no": 3,
        "receipt number": 3,
        "payment method": 2,
        "thank you": 1,
    },

    "purchase_order": {
        "purchase order": 4,
        "po number": 3,
        "po reference": 2,
        "ordered quantity": 2,
        "unit price": 1,
    },

        "delivery_note": {
        "delivery note": 4,
        "delivery challan": 4,
        "delivered by": 2,
        "received by": 1,
        "quantity delivered": 3,
        "delivery date": 2,
        "related po": 1,
        "supplier": 1,
    },

    "agreement": {
        "agreement": 2,
        "confidentiality": 3,
        "terms and conditions": 2,
        "parties": 1,
        "hereinafter": 2,
        "contract id": 3,
        "effective date": 1,
        "payment terms": 1,
        "renewal": 1,
        "termination": 1,
        "governing law": 2,
    },

    "inspection_report": {
        "inspection report": 4,
        "inspection summary": 3,
        "inspection date": 2,
        "inspected by": 2,
        "inspection findings": 3,
    },

    "service_request": {
        "service request": 4,
        "request id": 3,
        "requester": 1,
        "requested action": 2,
        "priority": 1,
        "issue": 1,
    },

    "vendor_register": {
        "vendor_id": 3,
        "vendor_name": 3,
        "vendor register": 4,
        "contact_email": 2,
        "supplier register": 3,
        "vendor status": 2,
    },
}


def calculate_confidence(best_score: int, second_score: int) -> float:
    """
    Calculate a heuristic classification confidence.

    This is an evidence indicator, not a statistically calibrated
    probability.
    """

    evidence_factor = best_score / (best_score + 2)

    separation_factor = (
        (best_score - second_score) / best_score
        if best_score > 0
        else 0
    )

    confidence = (
        0.7 * evidence_factor
        + 0.3 * separation_factor
    )

    return round(confidence, 2)


def classify_document(text: str) -> dict:
    """
    Identify document categories using weighted keyword rules.
    """

    normalized_text = re.sub(
        r"\s+",
        " ",
        text.lower()
    )

    scores = {}
    matched_keywords = {}

    for category, keywords in DOCUMENT_KEYWORDS.items():

        score = 0
        matches = []

        for keyword, weight in keywords.items():

            pattern = (
                r"\b"
                + re.escape(keyword)
                + r"\b"
            )

            if re.search(pattern, normalized_text):

                score += weight
                matches.append(keyword)

        scores[category] = score
        matched_keywords[category] = matches

    ranked_categories = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    best_category, best_score = ranked_categories[0]
    second_score = ranked_categories[1][1]

    if best_score == 0:

        return {
            "status": "success",
            "document_type": "unknown",
            "confidence": 0.0,
            "classification_status": "unknown",
            "score_margin": 0,
            "scores": scores,
            "matched_keywords": matched_keywords,
        }

    score_margin = best_score - second_score

    if score_margin < MIN_SCORE_MARGIN:
        classification_status = "needs_review"
    else:
        classification_status = "classified"

    return {
        "status": "success",
        "document_type": best_category,
        "confidence": calculate_confidence(
            best_score,
            second_score
        ),
        "classification_status": classification_status,
        "score_margin": score_margin,
        "scores": scores,
        "matched_keywords": matched_keywords,
    }