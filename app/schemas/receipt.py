"""Receipt schemas"""
from typing import Optional

from pydantic import BaseModel
from app.models.receipt import Receipt


class ReceiptUpload(BaseModel):
    """Receipt upload schema"""

    pass  # File upload handled separately


# Use SQLModel Receipt directly as response schema
ReceiptResponse = Receipt


class ReceiptValidation(BaseModel):
    """Receipt validation schema"""

    receipt_no: str
    date: datetime
    donor_name: str
    amount: float
    purpose: Optional[str] = None
    pan: Optional[str] = None
    aadhaar: Optional[str] = None
    address: Optional[str] = None
