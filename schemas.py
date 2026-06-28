from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date

class InvoiceLineItem(BaseModel):
    item_name: str = Field(..., description="Name of the product or service")
    quantity: float = Field(..., gt=0, description="Quantity of the item")
    unit_price: float = Field(..., ge=0, description="Price per unit without tax")
    tax_percent: float = Field(..., ge=0, description="Tax percentage applied to this item")

class InvoicePayload(BaseModel):
    invoice_id: str = Field(..., description="Unique identifier for the invoice from the ERP")
    issue_date: date = Field(..., description="Date the invoice was issued")
    supplier_vat_number: str = Field(..., description="VAT Registration Number of the supplier")
    customer_name: str = Field(..., description="Name of the customer")
    customer_vat_number: Optional[str] = Field(None, description="VAT Registration Number of the customer, if applicable")
    items: List[InvoiceLineItem] = Field(..., min_length=1, description="List of items in the invoice")
    total_amount_excluding_tax: float = Field(..., description="Total amount before taxes")
    total_tax_amount: float = Field(..., description="Total tax amount")
    total_amount_including_tax: float = Field(..., description="Total amount including taxes")
    webhook_url: Optional[str] = Field(None, description="URL to receive async status updates")

class InvoiceResponse(BaseModel):
    status: str
    message: str
    invoice_id: str
