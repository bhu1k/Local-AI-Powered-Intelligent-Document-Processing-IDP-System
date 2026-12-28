
from pydantic import BaseModel, ConfigDict, Field


class DocumentSchema(BaseModel):
    """
    Base schema shared by all document types.

    Extra fields are temporarily allowed so useful LLM
    fields are not discarded while the schemas evolve.
    """

    model_config = ConfigDict(extra="allow")

class LineItemSchema(DocumentSchema):
    """
    Shared schema for invoice and purchase-order line items.
    """

    item_code: str | None = None
    description: str | None = None
    quantity: float | None = None
    unit_price: float | None = None
    total_price: float | None = None


# --------------------------------------------------
# INVOICE
# --------------------------------------------------

class InvoiceSchema(DocumentSchema):

    document_type: str = "invoice"
    document_number: str | None = None
    date: str | None = None
    due_date: str | None = None
    vendor: str | None = None
    customer: str | None = None
    currency: str | None = None

    subtotal: float | None = None
    vat: float | None = None
    total: float | None = None

    po_reference: str | None = None
    payment_terms: str | None = None

    line_items: list[LineItemSchema] = Field(
    default_factory=list
)

# --------------------------------------------------
# RECEIPT
# --------------------------------------------------

class ReceiptSchema(DocumentSchema):

    document_type: str = "receipt"
    document_number: str | None = None
    date: str | None = None
    vendor: str | None = None
    customer: str | None = None
    currency: str | None = None

    subtotal: float | None = None
    vat: float | None = None
    total: float | None = None
    payment_method: str | None = None

    line_items: list[LineItemSchema] = Field(
        default_factory=list
    )


# --------------------------------------------------
# PURCHASE ORDER
# --------------------------------------------------

class PurchaseOrderSchema(DocumentSchema):

    document_type: str = "purchase_order"
    document_number: str | None = None
    date: str | None = None
    delivery_date: str | None = None
    delivery_location: str | None = None
    buyer: str | None = None
    supplier: str | None = None
    currency: str | None = None

    subtotal: float | None = None
    vat: float | None = None
    total: float | None = None
    
    line_items: list[LineItemSchema] = Field(
        default_factory=list
    )


# --------------------------------------------------
# SERVICE AGREEMENT
# --------------------------------------------------

class ServiceAgreementSchema(DocumentSchema):

    document_type: str = "agreement"
    agreement_subtype: str = "service_agreement"

    document_number: str | None = None
    effective_date: str | None = None

    parties: list[str] = Field(default_factory=list)

    service: str | None = None
    term: str | None = None

    # Accommodates both numeric LLM output and
    # descriptive rule-based values.
    service_fee: str | int | float | None = None

    payment_terms: str | None = None
    renewal: str | None = None
    termination: str | None = None
    governing_law: str | None = None

    signatories: list[str] | str | None = None


# --------------------------------------------------
# CONFIDENTIALITY AGREEMENT
# --------------------------------------------------

class ConfidentialityAgreementSchema(DocumentSchema):

    document_type: str = "agreement"
    agreement_subtype: str = "confidentiality_agreement"

    document_number: str | None = None
    effective_date: str | None = None

    disclosing_party: str | None = None
    receiving_party: str | None = None
    purpose: str | None = None
    confidentiality_period: str | None = None
    permitted_use: str | None = None
    governing_law: str | None = None


# --------------------------------------------------
# INSPECTION REPORT
# --------------------------------------------------

class InspectionReportSchema(DocumentSchema):

    document_type: str = "inspection_report"

    document_number: str | None = None
    inspection_date: str | None = None
    site: str | None = None
    asset: str | None = None
    inspector: str | None = None

    test_results: dict[str, str | None] = Field(
        default_factory=dict
    )

    findings: dict[str, str | None] = Field(
        default_factory=dict
    )

    overall_result: str | None = None
    recommendation: str | None = None
    next_inspection: str | None = None


# --------------------------------------------------
# SERVICE REQUEST
# --------------------------------------------------

class ServiceRequestSchema(DocumentSchema):

    document_type: str = "service_request"

    document_number: str | None = None
    requester: str | None = None
    request_date: str | None = None
    asset: str | None = None
    issue: str | None = None
    priority: str | None = None
    requested_action: str | None = None


# --------------------------------------------------
# DELIVERY NOTE
# --------------------------------------------------

class DeliveryItemSchema(DocumentSchema):

    description: str | None = None
    ordered_quantity: int | None = None
    delivered_quantity: int | None = None

    quantity_difference: int | None = None
    status: str | None = None


class DeliveryNoteSchema(DocumentSchema):

    document_type: str = "delivery_note"

    document_number: str | None = None
    related_po: str | None = None
    delivery_date: str | None = None
    supplier: str | None = None
    receiver: str | None = None

    items: list[DeliveryItemSchema] = Field(
        default_factory=list
    )

    total_ordered_quantity: int | None = None
    total_delivered_quantity: int | None = None

    condition: str | None = None
    receiver_note: str | None = None
    exceptions: list[str] = Field(default_factory=list)


# --------------------------------------------------
# VENDOR REGISTER
# --------------------------------------------------

class VendorSchema(DocumentSchema):

    vendor_id: str | None = None
    vendor_name: str | None = None
    country: str | None = None
    contact_email: str | None = None
    status: str | None = None


class VendorRegisterSchema(DocumentSchema):

    document_type: str = "vendor_register"

    total_vendors: int = 0

    vendors: list[VendorSchema] = Field(
        default_factory=list
    )


# --------------------------------------------------
# SCHEMA VALIDATION
# --------------------------------------------------

DOCUMENT_SCHEMA_MAP = {
    "invoice": InvoiceSchema,
    "receipt": ReceiptSchema,
    "purchase_order": PurchaseOrderSchema,
    "inspection_report": InspectionReportSchema,
    "service_request": ServiceRequestSchema,
    "delivery_note": DeliveryNoteSchema,
    "vendor_register": VendorRegisterSchema,
}


def validate_document_schema(
    document_type: str,
    fields: dict
) -> dict:
    """
    Validate extracted fields against the appropriate
    Pydantic model.

    Returns normalized Python data or raises an error.
    """

    if document_type == "agreement":

        subtype = fields.get("agreement_subtype")

        if subtype == "service_agreement":
            schema = ServiceAgreementSchema

        elif subtype == "confidentiality_agreement":
            schema = ConfidentialityAgreementSchema

        else:
            raise ValueError(
                f"Unsupported agreement subtype: {subtype}"
            )

    else:

        schema = DOCUMENT_SCHEMA_MAP.get(document_type)

        if schema is None:
            raise ValueError(
                f"No schema registered for: {document_type}"
            )

    validated = schema.model_validate(fields)

    return validated.model_dump()
