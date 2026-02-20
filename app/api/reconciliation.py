"""Reconciliation API endpoints"""
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services.reconciliation import reconciliation_engine

router = APIRouter(prefix="/reconciliation", tags=["reconciliation"])


@router.get("/status")
async def get_reconciliation_status(
    start_date: str = Query(...),
    end_date: str = Query(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get reconciliation status"""
    start = datetime.fromisoformat(start_date)
    end = datetime.fromisoformat(end_date)

    result = await reconciliation_engine.reconcile(db, current_user.temple_id, start, end)
    return result


@router.post("/auto-match")
async def auto_match_transactions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Auto-match transactions with donations"""
    result = await reconciliation_engine.auto_match_transactions(db, current_user.temple_id)
    return result
