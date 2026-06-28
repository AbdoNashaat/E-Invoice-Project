from fastapi import FastAPI, HTTPException, status, BackgroundTasks, Request, Depends
from fastapi.security import APIKeyHeader
from pydantic import ValidationError
from schemas import InvoicePayload, InvoiceResponse
from transformer import generate_ubl_invoice
from submission import process_and_dispatch
from audit import log_audit_action
from database import engine, Base
import logging
import random

logging.basicConfig(level=logging.INFO)

# Create database tables
Base.metadata.create_all(bind=engine)

API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

async def get_api_key(api_key: str = Depends(api_key_header)):
    if api_key != "demo-secret-api-key-123":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key",
        )
    return api_key

app = FastAPI(
    title="Fawtara-Gateway",
    description="Multi-Tenant E-Invoicing Integration Middleware",
    version="1.0.0"
)

@app.get("/")
def read_root():
    return {"message": "Welcome to Fawtara-Gateway API"}

@app.post("/api/v1/invoices", response_model=InvoiceResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_invoice(payload: InvoicePayload, background_tasks: BackgroundTasks, api_key: str = Depends(get_api_key)):
    # Phase 1: Validation is handled by Pydantic (InvoicePayload)
    log_audit_action(payload.invoice_id, "INGESTED", "Success", "Invoice received and passed JSON validation.")
    
    # Phase 2: Transformation to UBL 2.1 XML
    try:
        ubl_xml = generate_ubl_invoice(payload)
        log_audit_action(payload.invoice_id, "TRANSFORMED", "Success", "Converted JSON to UBL 2.1 XML.")
        logging.info(f"Generated UBL XML for Invoice ID {payload.invoice_id}:\n{ubl_xml.decode('utf-8')[:200]}...")
    except Exception as e:
        log_audit_action(payload.invoice_id, "TRANSFORMED", "Failed", str(e))
        logging.error(f"Error generating UBL: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate XML")

    # Phase 3: Add background task for submission and webhooks
    background_tasks.add_task(process_and_dispatch, payload.invoice_id, ubl_xml, payload.webhook_url)
    
    return InvoiceResponse(
        status="Accepted",
        message="Invoice received, validated, and transformed to UBL 2.1 XML. Queued for asynchronous submission.",
        invoice_id=payload.invoice_id
    )

@app.post("/mock/authority/submit")
async def mock_authority_submit(request: Request):
    """
    Mock Tax Authority API that randomly accepts, rejects, or throws 500 errors to test retries.
    """
    body = await request.body()
    rand_val = random.random()
    
    if rand_val < 0.1:
        # 10% chance of server error to test retries
        raise HTTPException(status_code=500, detail="Internal Authority Error")
    elif rand_val < 0.3:
        # 20% chance of business rejection
        return {"status": "Rejected", "details": "Invalid tax amounts or duplicate ID"}
    else:
        # 70% chance of success
        return {"status": "Accepted", "details": "Invoice cleared successfully"}

