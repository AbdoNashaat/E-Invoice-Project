import httpx
import logging
import asyncio
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type
from audit import log_audit_action

logger = logging.getLogger(__name__)

class AuthorityError(Exception):
    pass

@retry(
    wait=wait_exponential(multiplier=1, min=2, max=10),
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type(AuthorityError)
)
async def submit_to_authority(xml_payload: bytes):
    async with httpx.AsyncClient() as client:
        # Hardcoded to local mock for demonstration
        url = "http://127.0.0.1:8000/mock/authority/submit"
        logger.info(f"Attempting to submit invoice to Authority at {url}")
        
        try:
            response = await client.post(
                url,
                content=xml_payload,
                headers={"Content-Type": "application/xml"},
                timeout=5.0
            )
        except httpx.RequestError as e:
            logger.warning(f"Network error when calling authority: {e}")
            raise AuthorityError("Network error")

        if response.status_code >= 500:
            logger.warning(f"Authority returned {response.status_code}, raising AuthorityError to trigger retry...")
            raise AuthorityError(f"Server error {response.status_code}")
            
        return response.json()

async def process_and_dispatch(invoice_id: str, xml_payload: bytes, webhook_url: str):
    """
    Background task that attempts to submit to the tax authority with retries,
    then dispatches a webhook to the ERP with the final status.
    """
    final_status = "Failed"
    details = ""
    try:
        authority_response = await submit_to_authority(xml_payload)
        final_status = authority_response.get("status", "Unknown")
        details = authority_response.get("details", "")
        logger.info(f"Authority submission completed. Status: {final_status}")
        log_audit_action(invoice_id, "SUBMITTED", final_status, details)
    except Exception as e:
        logger.error(f"Authority submission totally failed after retries: {e}")
        details = "Exhausted retries or encountered critical error"
        log_audit_action(invoice_id, "SUBMITTED", "Failed", details)

    if webhook_url:
        await dispatch_webhook(webhook_url, invoice_id, final_status, details)
    else:
        logger.info("No webhook URL provided, skipping dispatch.")

async def dispatch_webhook(url: str, invoice_id: str, status: str, details: str):
    logger.info(f"Dispatching webhook to ERP at {url} for invoice {invoice_id}...")
    async with httpx.AsyncClient() as client:
        try:
            payload = {
                "invoice_id": invoice_id,
                "status": status,
                "details": details
            }
            await client.post(url, json=payload, timeout=5.0)
            logger.info("Webhook dispatched successfully.")
            log_audit_action(invoice_id, "WEBHOOK", "Success", f"Dispatched to {url}")
        except Exception as e:
            logger.error(f"Failed to dispatch webhook: {e}")
            log_audit_action(invoice_id, "WEBHOOK", "Failed", str(e))
