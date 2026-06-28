from fastapi import FastAPI, HTTPException, status
from pydantic import ValidationError
from schemas import InvoicePayload, InvoiceResponse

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
    # TODO: Add logic for saving to database, transformation to UBL, and queueing for submission
    
    return InvoiceResponse(
        status="Accepted",
        message="Invoice received and passed initial validation. Queued for processing.",
        invoice_id=payload.invoice_id
    )
