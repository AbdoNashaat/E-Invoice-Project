from fastapi import FastAPI, HTTPException, status
from pydantic import ValidationError
from schemas import InvoicePayload, InvoiceResponse
from transformer import generate_ubl_invoice
import logging

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Fawtara-Gateway",
    description="Multi-Tenant E-Invoicing Integration Middleware",
    version="1.0.0"
)

@app.get("/")
def read_root():
    return {"message": "Welcome to Fawtara-Gateway API"}

@app.post("/api/v1/invoices", response_model=InvoiceResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_invoice(payload: InvoicePayload):
    # Phase 1: Validation is handled by Pydantic (InvoicePayload)
    
    # Phase 2: Transformation to UBL 2.1 XML
    try:
        ubl_xml = generate_ubl_invoice(payload)
        logging.info(f"Generated UBL XML for Invoice ID {payload.invoice_id}:\n{ubl_xml.decode('utf-8')[:200]}...")
    except Exception as e:
        logging.error(f"Error generating UBL: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate XML")

    # TODO: Phase 3: Add logic for queueing for submission
    
    return InvoiceResponse(
        status="Accepted",
        message="Invoice received, validated, and transformed to UBL 2.1 XML.",
        invoice_id=payload.invoice_id
    )
