
import re


def find_value(pattern: str, text: str):
    """
    Find a text value using a regular expression.
    Return None if no match is found.
    """

    match = re.search(pattern, text, re.IGNORECASE)

    if match:
        return match.group(1).strip()

    return None

def find_labeled_value(label: str, text: str):
    """
    Extract a value from a label:value line.
    Example: Asset: Forklift FL-009
    """

    pattern = rf"(?im)^\s*{re.escape(label)}\s*:\s*(.*?)\s*$"

    match = re.search(pattern, text)

    if match:
        return match.group(1).strip()

    return None


def normalize_amount(value):
    """
    Normalize monetary amounts.

    94,50    -> 94.50
    1,234.50 -> 1234.50
    450.00   -> 450.00
    """

    if value is None:
        return None

    value = value.strip().replace(" ", "")

    if "," in value and "." in value:
        value = value.replace(",", "")

    elif "," in value:
        value = value.replace(",", ".")

    try:
        return float(value)

    except ValueError:
        return None


def find_amount(label_pattern: str, text: str):
    """
    Find a monetary amount following a field label.
    """

    pattern = (
        label_pattern
        + r"\s*[:|\-]?\s*"
        + r"(?:AED\s*)?"
        + r"([\d,]+(?:\.\d{1,2}|,\d{1,2})?)"
    )

    value = find_value(pattern, text)

    return normalize_amount(value)


def extract_vendor_records(text: str) -> list:
    """
    Extract multiple vendor records from pipe-separated text.
    """

    vendors = []

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for line in lines:

        columns = [
            column.strip()
            for column in line.split("|")
        ]

        # Skip the header row
        if columns[0].lower() in {"vendor_id", "vendor id"}:
            continue

        # Skip rows that do not contain all five columns
        if len(columns) != 5:
            continue

        vendor_id, vendor_name, country, email, status = columns

        # Basic validation to avoid extracting unrelated lines
        if not vendor_id.upper().startswith("V-"):
            continue

        vendors.append({
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "country": country,
            "contact_email": email,
            "status": status
        })

    return vendors

def extract_delivery_items(text: str) -> list:
    """
    Extract ordered and delivered quantities from delivery note items.
    """

    items = []

    pattern = (
        r"Item\s+\d+\s*\n"
        r"(.+?)\s*\|\s*Ordered\s+(\d+)"
        r"\s*\|\s*Delivered\s+(\d+)"
    )

    matches = re.finditer(
        pattern,
        text,
        re.IGNORECASE
    )

    for match in matches:

        description = match.group(1).strip()
        ordered = int(match.group(2))
        delivered = int(match.group(3))

        items.append({
            "description": description,
            "ordered_quantity": ordered,
            "delivered_quantity": delivered,
            "quantity_difference": ordered - delivered,
            "status": (
                "complete"
                if ordered == delivered
                else "short_delivery"
                if delivered < ordered
                else "over_delivery"
            )
        })

    return items

def extract_receipt_items(text: str) -> list:
    """
    Extract receipt line items from either:
    1. Inline format:
       Safety gloves 2 x 25.00 50.00

    2. Column-based format:
       Printer paper (A4)
       3
       18.00
       54.00

    Returns description, quantity, unit price and total price.
    """

    items = []

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    # FORMAT 1: Column-based receipt
    # Description -> Quantity -> Unit price -> Amount

    for index, line in enumerate(lines):
        if line.lower() == "description":

            headers = [
                value.lower()
                for value in lines[index:index + 4]
            ]

            if headers == [
                "description",
                "quantity",
                "unit price",
                "amount"
            ]:

                data_index = index + 4

                while data_index + 3 < len(lines):

                    description = lines[data_index]

                    # Stop at the receipt totals or footer.
                    if re.match(
                        r"^(subtotal|vat|total|payment method|thank you)",
                        description,
                        re.IGNORECASE
                    ):
                        break

                    quantity_text = lines[data_index + 1]
                    unit_price_text = lines[data_index + 2]
                    total_price_text = lines[data_index + 3]

                    number_pattern = r"^\d+(?:[.,]\d+)?$"

                    # Confirm that the next three lines are numeric.
                    if not all(
                        re.fullmatch(number_pattern, value)
                        for value in [
                            quantity_text,
                            unit_price_text,
                            total_price_text
                        ]
                    ):
                        break

                    items.append({
                        "item_code": None,
                        "description": description,
                        "quantity": float(
                            quantity_text.replace(",", ".")
                        ),
                        "unit_price": normalize_amount(
                            unit_price_text
                        ),
                        "total_price": normalize_amount(
                            total_price_text
                        )
                    })

                    data_index += 4

            if items:
                return items

    # FORMAT 2: Inline receipt items
    pattern = (
        r"(?im)^\s*"
        r"(.+?)\s+"
        r"(\d+(?:\.\d+)?)\s*[xX×]\s*"
        r"(\d+(?:,\d{1,2}|\.\d{1,2})?)\s+"
        r"(\d+(?:,\d{1,2}|\.\d{1,2})?)"
        r"\s*$"
    )

    for match in re.finditer(pattern, text):

        description = match.group(1).strip()

        items.append({
            "item_code": None,
            "description": description,
            "quantity": float(match.group(2)),
            "unit_price": normalize_amount(match.group(3)),
            "total_price": normalize_amount(match.group(4))
        })

    return items

def extract_fields(text: str, document_type: str) -> dict:
    """
    Extract structured fields based on document category.
    """

    fields = {
        "document_type": document_type
    }

    # INVOICE
    if document_type == "invoice":

        fields["document_number"] = find_value(
            r"Invoice\s*(?:No\.?|Number)\s*[:#]?\s*([A-Z0-9-]+)",
            text
        )

        fields["date"] = find_value(
            r"(?:Invoice\s*)?Date\s*[:#]?\s*"
            r"(\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{4}-\d{2}-\d{2})",
            text
        )

        fields["vendor"] = find_value(
            r"Vendor\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["customer"] = find_value(
            r"Customer\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["currency"] = find_value(
            r"\b(AED|USD|EUR|GBP|INR)\b",
            text
        )

        fields["subtotal"] = find_amount(r"\bSubtotal\b", text)

        fields["vat"] = find_amount(
            r"\bVAT(?:\s*\(?\s*\d+(?:\.\d+)?%\s*\)?)?",
            text
        )

        fields["total"] = find_amount(r"\bTotal\b", text)
        fields["payment_terms"] = (
            find_labeled_value("Payment terms", text)
            or find_value(
                r"Payment terms\s*\n\s*([^\n]+)",
                text
            )
        )
        

    # RECEIPT
    elif document_type == "receipt":

        fields["document_number"] = find_value(
            r"Receipt\s*(?:No\.?|Number)\s*[:#]?\s*([A-Z0-9-]+)",
            text
        )

        fields["date"] = find_value(
            r"Date\s*[:#]?\s*"
            r"(\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{4}-\d{2}-\d{2})",
            text
        )

        fields["vendor"] = find_value(
            r"Vendor\s*[:#]?\s*([^\n]+)",
            text
        )

        if fields["vendor"] is None:

            lines = [
                line.strip()
                for line in text.splitlines()
                if line.strip()
            ]

            fields["vendor"] = lines[0] if lines else None

        fields["customer"] = find_value(
            r"Customer\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["currency"] = find_value(
            r"\b(AED|USD|EUR|GBP|INR)\b",
            text
        )

        fields["subtotal"] = find_amount(r"\bSubtotal\b", text)

        fields["vat"] = find_amount(
            r"\bVAT(?:\s*\(?\s*\d+(?:\.\d+)?%\s*\)?)?",
            text
        )

        fields["total"] = find_amount(r"\bTotal\b", text)

        fields["payment_method"] = find_value(
            r"Payment method\s*[:#]?\s*([^\n(]+)",

            text
        )

        fields["line_items"] = extract_receipt_items(text)

    # PURCHASE ORDER
    elif document_type == "purchase_order":

        fields["document_number"] = find_value(
            r"PO Number\s*[:|#]?\s*([A-Z0-9-]+)",
            text
        )

        fields["date"] = find_value(
            r"Order Date\s*[:|#]?\s*([^\n|]+)",
            text
        )

        fields["delivery_location"] = (
            find_labeled_value("Delivery location", text)
            or find_value(
                r"Delivery location\s*\n\s*([^\n]+)",
                text
            )
        )

        fields["buyer"] = find_value(
            r"Buyer\s*[:|]?\s*([^\n|]+)",
            text
        )

        fields["supplier"] = find_value(
            r"Supplier\s*[:|]?\s*([^\n|]+)",
            text
        )

        fields["currency"] = find_value(
            r"\b(AED|USD|EUR|GBP|INR)\b",
            text
        )

        fields["subtotal"] = find_amount(r"\bSubtotal\b", text)

        fields["vat"] = find_amount(
            r"\bVAT(?:\s*\(?\s*\d+(?:\.\d+)?%\s*\)?)?",
            text
        )

        fields["total"] = find_amount(
            r"\bGrand Total\b",
            text
        )

    # CONFIDENTIALITY AGREEMENT
    elif document_type == "agreement":

        # Detect the agreement subtype.
        if re.search(r"(?im)^\s*Contract ID\s*(?::|$)", text):

            agreement_subtype = "service_agreement"

            document_number = (
                find_labeled_value("Contract ID", text)
                or find_value(r"Contract ID\s*\n\s*(.+)", text)
            )

            effective_date = find_value(
                r"Effective date\s*\n\s*(.+)", text
            )

            parties = find_value(
                r"Parties\s*\n\s*(.+)", text
            )

            service = find_value(
                r"Service\s*\n\s*(.+)", text
            )

            term = find_value(
                r"Term\s*\n\s*(.+)", text
            )

            service_fee = find_value(
                r"Service fee\s*\n\s*(.+)", text
            )

            payment_terms = find_value(
                r"Payment terms\s*\n\s*(.+)", text
            )

            renewal = find_value(
                r"Renewal\s*\n\s*(.+)", text
            )

            termination = find_value(
                r"Termination\s*\n\s*(.+)", text
            )

            governing_law = find_value(
                r"Governing law\s*\n\s*(.+)", text
            )

            signatories = find_value(
                r"Signatories\s*\n\s*(.+)", text
            )

            fields.update({
                "agreement_subtype": agreement_subtype,
                "document_number": document_number,
                "effective_date": effective_date,
                "parties": (
                    [
                        p.strip()
                        for p in re.split(r"\s+\band\b\s+|\s*\|\s*", parties)
                        if p.strip()
                    ]
                    if parties else []
                ),
                "service": service,
                "term": term,
                "service_fee": service_fee,
                "payment_terms": payment_terms,
                "renewal": renewal,
                "termination": termination,
                "governing_law": governing_law,
                "signatories": signatories
            })

        else:

            agreement_subtype = "confidentiality_agreement"

            fields.update({
                "agreement_subtype": agreement_subtype,
                "document_number": find_labeled_value(
                    "Agreement ID", text
                ),
                "effective_date": find_labeled_value(
                    "Effective date", text
                ),
                "disclosing_party": find_labeled_value(
                    "Disclosing party", text
                ),
                "receiving_party": find_labeled_value(
                    "Receiving party", text
                ),
                "purpose": find_labeled_value(
                    "Purpose", text
                ),
                "confidentiality_period": find_labeled_value(
                    "Confidentiality period", text
                ),
                "permitted_use": find_labeled_value(
                    "Permitted use", text
                ),
                "governing_law": find_labeled_value(
                    "Governing law", text
                )
    })

    # INSPECTION REPORT
    elif document_type == "inspection_report":

        # Report number appears inside the presentation heading.
        document_number_match = re.search(
            r"\bEIR-\d{4}-\d+\b",
            text
        )

        document_number = (
            document_number_match.group(0)
            if document_number_match
            else find_value(r"Report ID\s*\n\s*(.+)", text)
        )

        inspection_date = (
            find_labeled_value("Inspection date", text)
            or find_value(r"Inspection date\s*\n\s*(.+)", text)
        )

        asset = (
            find_labeled_value("Asset", text)
            or find_value(r"Equipment\s*\n\s*(.+)", text)
        )

        inspector = find_value(r"Inspector\s*\n\s*(.+)", text)

        site = find_value(r"Site\s*\n\s*(.+)", text)

        brake_test = (
            find_labeled_value("Brake test", text)
            or find_value(r"Brake test\s*\n\s*(.+)", text)
        )

        horn_test = (
            find_labeled_value("Horn test", text)
            or find_value(r"Horn test\s*\n\s*(.+)", text)
        )

        tyre_condition = (
            find_labeled_value("Front-left tyre", text)
            or find_value(r"Tyre condition\s*\n\s*(.+)", text)
        )

        visual_condition = find_value(
            r"Visual condition\s*\n\s*(.+)",
            text
        )

        overall_result = find_value(
            r"Overall result\s*\n\s*(.+)",
            text
        )

        recommendation = (
            find_labeled_value("Recommendation", text)
            or find_value(r"Recommended action\s*\n\s*(.+)", text)
        )

        next_inspection = find_value(
            r"Next inspection\s*\n\s*(.+)",
            text
        )

        fields.update({
            "document_number": document_number,
            "inspection_date": inspection_date,
            "site": site,
            "asset": asset,
            "inspector": inspector,
            "test_results": {
                "brake_test": brake_test,
                "horn_test": horn_test
            },
            "findings": {
                "visual_condition": visual_condition,
                "tyre_condition": tyre_condition
            },
            "overall_result": overall_result,
            "recommendation": recommendation,
            "next_inspection": next_inspection
    })

    # SERVICE REQUEST
    elif document_type == "service_request":

        fields["document_number"] = find_value(
            r"Request ID\s*[:#]?\s*([A-Z0-9-]+)",
            text
        )

        fields["requester"] = find_value(
            r"Requester\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["request_date"] = find_value(
            r"Request date\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["asset"] = find_value(
            r"Asset\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["issue"] = find_value(
            r"Issue\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["priority"] = find_value(
            r"Priority\s*[:#]?\s*([^\n]+)",
            text
        )

        fields["requested_action"] = find_value(
            r"Requested action\s*[:#]?\s*([^\n]+)",
            text
        )

    elif document_type == "delivery_note":

        document_number = find_value(
            r"Delivery note number\s*\n\s*(.+)",
            text
        )

        related_po = find_value(
            r"Related PO\s*\n\s*(.+)",
            text
        )

        delivery_date = find_value(
            r"Delivery date\s*\n\s*(.+)",
            text
        )

        supplier = find_value(
            r"Supplier\s*\n\s*(.+)",
            text
        )

        receiver = find_value(
            r"Received by\s*\n\s*(.+)",
            text
        )

        condition = find_value(
            r"Condition\s*\n\s*(.+)",
            text
        )

        receiver_note = find_value(
            r"Receiver note\s*\n\s*(.+)",
            text
        )

        items = extract_delivery_items(text)

        total_ordered = sum(
            item["ordered_quantity"]
            for item in items
        )

        total_delivered = sum(
            item["delivered_quantity"]
            for item in items
        )

        exceptions = []

        for item in items:

            if item["status"] != "complete":

                exceptions.append(
                    f"{item['description']}: "
                    f"ordered {item['ordered_quantity']}, "
                    f"delivered {item['delivered_quantity']}"
                )

        if condition:
            exceptions.append(f"Condition: {condition}")

        if receiver_note:
            exceptions.append(f"Receiver note: {receiver_note}")

        fields.update({
            "document_number": document_number,
            "related_po": related_po,
            "delivery_date": delivery_date,
            "supplier": supplier,
            "receiver": receiver,
            "items": items,
            "total_ordered_quantity": total_ordered,
            "total_delivered_quantity": total_delivered,
            "condition": condition,
            "receiver_note": receiver_note,
            "exceptions": exceptions
        })
    # VENDOR REGISTER
    elif document_type == "vendor_register":

        vendors = extract_vendor_records(text)

        fields["total_vendors"] = len(vendors)

        fields["vendors"] = vendors

    else:

        return {
            "status": "unsupported",
            "reason": (
                f"Field extraction not implemented for {document_type}"
            )
        }

    return {
        "status": "success",
        "fields": fields
    }
