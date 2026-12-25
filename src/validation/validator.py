
import re
from math import isclose, isfinite

REQUIRED_FIELDS = {
    "invoice": [
        "document_number",
        "date",
        "vendor",
        "customer",
        "currency",
        "subtotal",
        "total"
    ],

    "receipt": [
        "document_number",
        "date",
        "vendor",
        "customer",
        "currency",
        "total"
    ],

    "delivery_note": [
        "document_number",
        "related_po",
        "delivery_date",
        "supplier",
        "receiver"
    ],

    "purchase_order": [
        "document_number",
        "date",
        "buyer",
        "supplier",
        "currency",
        "subtotal",
        "total"
    ],

    "inspection_report": [
        "document_number",
        "inspection_date",
        "asset",
        "recommendation"
    ],

    "service_request": [
        "document_number",
        "requester",
        "request_date",
        "asset",
        "issue",
        "priority"
    ]
}


def validate_vendor_register(fields: dict) -> tuple:
    """
    Validate vendor records and detect duplicate IDs.
    """

    errors = []
    warnings = []

    vendors = fields.get("vendors", [])

    if not vendors:
        errors.append("Vendor register contains no vendor records.")
        return errors, warnings

    seen_ids = set()

    for index, vendor in enumerate(vendors, start=1):

        vendor_id = vendor.get("vendor_id")
        email = vendor.get("contact_email")

        if not vendor_id:
            errors.append(f"Vendor row {index}: missing vendor ID.")

        elif vendor_id in seen_ids:
            errors.append(f"Vendor row {index}: duplicate vendor ID {vendor_id}.")

        else:
            seen_ids.add(vendor_id)

        if not vendor.get("vendor_name"):
            errors.append(f"Vendor row {index}: missing vendor name.")

        if not email or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            errors.append(f"Vendor row {index}: invalid email address.")

        if not vendor.get("country"):
            warnings.append(f"Vendor row {index}: country is missing.")

        if not vendor.get("status"):
            warnings.append(f"Vendor row {index}: status is missing.")

    declared_count = fields.get("total_vendors")

    if declared_count != len(vendors):
        warnings.append(
            "Declared vendor count does not match extracted vendor records."
        )

    return errors, warnings


def validate_amounts(fields: dict) -> tuple:
    """
    Check whether subtotal plus VAT equals total.
    """

    errors = []
    warnings = []

    subtotal = fields.get("subtotal")
    vat = fields.get("vat")
    total = fields.get("total")

    if subtotal is not None and total is not None:

        if vat is None:
            warnings.append(
                "VAT is missing; total cannot be fully reconciled."
            )

        elif not isclose(
            subtotal + vat,
            total,
            rel_tol=0,
            abs_tol=0.02
        ):
            errors.append(
                "Total does not equal subtotal plus VAT."
            )

    return errors, warnings

def validate_fields(fields: dict) -> dict:
    """
    Validate extracted fields for a supported document category.
    """

    document_type = fields.get("document_type", "unknown")

    errors = []
    warnings = []

    if document_type == "vendor_register":

        errors, warnings = validate_vendor_register(fields)

    elif document_type == "agreement":

        agreement_subtype = fields.get("agreement_subtype")

        if agreement_subtype == "service_agreement":

            required_fields = [
                "document_number",
                "effective_date",
                "parties",
                "service",
                "term",
                "service_fee",
                "payment_terms",
                "renewal",
                "termination",
                "governing_law"
            ]

        elif agreement_subtype == "confidentiality_agreement":

            required_fields = [
                "document_number",
                "effective_date",
                "disclosing_party",
                "receiving_party",
                "purpose",
                "confidentiality_period",
                "permitted_use"
            ]

        else:

            required_fields = ["agreement_subtype"]

            errors.append(
                "Unknown or missing agreement subtype."
            )

        for field in required_fields:

            value = fields.get(field)

            if (
                value is None
                or (isinstance(value, str) and not value.strip())
                or (isinstance(value, (list, dict)) and not value)
            ):
                errors.append(
                    f"Required field is missing: {field}"
                )

        # Service agreements must contain at least two parties.
        if agreement_subtype == "service_agreement":

            parties = fields.get("parties", [])

            if not isinstance(parties, list) or len(parties) < 2:
                errors.append(
                    "Service agreement must contain at least two parties."
                )

    elif document_type in REQUIRED_FIELDS:

        for field in REQUIRED_FIELDS[document_type]:

            value = fields.get(field)

            if (
                value is None
                or (isinstance(value, str) and not value.strip())
                or (isinstance(value, (list, dict)) and not value)
            ):
                errors.append(
                    f"Required field is missing: {field}"
                )

        if document_type == "delivery_note":

            items = fields.get("items", [])

            if not isinstance(items, list):
                errors.append(
                    "Delivery note items must be a list."
                )
                items = []

            elif not items:
                errors.append(
                    "Delivery note contains no line items."
                )

            for index, item in enumerate(items, start=1):

                if not isinstance(item, dict):
                    errors.append(
                        f"Item {index}: line item must be an object."
                    )
                    continue

                for quantity_field in (
                    "ordered_quantity",
                    "delivered_quantity"
                ):

                    quantity = item.get(quantity_field)

                    if quantity is None:
                        errors.append(
                            f"Item {index}: {quantity_field} is missing."
                        )

                    elif (
                        isinstance(quantity, bool)
                        or not isinstance(quantity, (int, float))
                        or not isfinite(quantity)
                    ):
                        errors.append(
                            f"Item {index}: {quantity_field} must be numeric."
                        )

                    elif quantity < 0:
                        errors.append(
                            f"Item {index}: {quantity_field.replace('_', ' ')} cannot be negative."
                        )


        if document_type in {"invoice", "receipt", "purchase_order"}:

            amount_errors, amount_warnings = validate_amounts(fields)

            errors.extend(amount_errors)
            warnings.extend(amount_warnings)

    else:

        warnings.append(
            f"Validation rules are not yet defined for {document_type}."
        )

    if errors:
        status = "failed"

    elif warnings:
        status = "warning"

    else:
        status = "passed"

    return {
        "status": status,
        "document_type": document_type,
        "errors": errors,
        "warnings": warnings
    }
