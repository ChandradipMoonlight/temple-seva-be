"""Audit logging service"""
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog
from app.models.user import User


class AuditService:
    """Service for audit logging"""

    async def log_action(
        self,
        db: AsyncSession,
        temple_id: int,
        user_id: Optional[int],
        action: str,
        entity_type: str,
        entity_id: Optional[int] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        """Log an action to audit trail"""
        audit_log = AuditLog(
            temple_id=temple_id,
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.add(audit_log)
        await db.commit()
        await db.refresh(audit_log)
        return audit_log

    async def log_ocr_attempt(
        self,
        db: AsyncSession,
        temple_id: int,
        user_id: Optional[int],
        receipt_id: int,
        success: bool,
        confidence: Optional[float] = None,
        error_message: Optional[str] = None,
    ):
        """Log OCR processing attempt"""
        return await self.log_action(
            db=db,
            temple_id=temple_id,
            user_id=user_id,
            action="ocr_process",
            entity_type="receipt",
            entity_id=receipt_id,
            new_values={
                "success": success,
                "confidence": confidence,
                "error_message": error_message,
            },
        )

    async def log_donation_change(
        self,
        db: AsyncSession,
        temple_id: int,
        user_id: Optional[int],
        donation_id: int,
        action: str,
        old_values: Optional[Dict] = None,
        new_values: Optional[Dict] = None,
    ):
        """Log donation record change"""
        return await self.log_action(
            db=db,
            temple_id=temple_id,
            user_id=user_id,
            action=action,
            entity_type="donation",
            entity_id=donation_id,
            old_values=old_values,
            new_values=new_values,
        )


# Global instance
audit_service = AuditService()
