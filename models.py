from sqlalchemy import Column, Integer, String, DateTime
from database import Base
import datetime

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    invoice_id = Column(String, index=True)
    action = Column(String)  # e.g., 'INGESTED', 'TRANSFORMED', 'SUBMITTED', 'WEBHOOK'
    status = Column(String)
    details = Column(String, nullable=True)
