from database import SessionLocal
from models import AuditLog
import logging

def log_audit_action(invoice_id: str, action: str, status: str, details: str = ""):
    db = SessionLocal()
    try:
        log_entry = AuditLog(
            invoice_id=invoice_id,
            action=action,
            status=status,
            details=details
        )
        db.add(log_entry)
        db.commit()
    except Exception as e:
        logging.error(f"Failed to write audit log: {e}")
    finally:
        db.close()
