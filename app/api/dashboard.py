"""Dashboard API endpoints"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import get_redis
from app.database import get_db
from app.models.donation import Donation, PaymentMode
from app.models.user import User, UserRole
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis=Depends(get_redis),
):
    """Get dashboard statistics"""
    # Try cache first
    cache_key = f"dashboard:stats:{current_user.temple_id}:{current_user.id if current_user.role == UserRole.VOLUNTEER.value else 'all'}"
    cached = await redis.get(cache_key)
    if cached:
        import json
        return json.loads(cached)

    # Calculate stats
    today = datetime.utcnow().date()
    month_start = datetime(today.year, today.month, 1)

    # Base query filter
    base_filter = Donation.temple_id == current_user.temple_id
    
    # Volunteers can only see their own donations
    if current_user.role == UserRole.VOLUNTEER.value:
        base_filter = base_filter & (Donation.created_by == current_user.id)

    # Today's collection
    today_query = select(func.sum(Donation.amount)).where(
        base_filter,
        func.date(Donation.date) == today,
    )
    today_result = await db.execute(today_query)
    today_total = float(today_result.scalar() or 0)

    # Monthly total
    monthly_query = select(func.sum(Donation.amount)).where(
        base_filter,
        Donation.date >= month_start,
    )
    monthly_result = await db.execute(monthly_query)
    monthly_total = float(monthly_result.scalar() or 0)

    # Mode split
    cash_query = select(func.sum(Donation.amount)).where(
        base_filter,
        Donation.date >= month_start,
        Donation.payment_mode == PaymentMode.CASH.value,
    )
    cash_result = await db.execute(cash_query)
    cash_total = float(cash_result.scalar() or 0)

    bank_query = select(func.sum(Donation.amount)).where(
        base_filter,
        Donation.date >= month_start,
        Donation.payment_mode.in_([PaymentMode.UPI.value, PaymentMode.BANK.value]),
    )
    bank_result = await db.execute(bank_query)
    bank_total = float(bank_result.scalar() or 0)

    stats = {
        "today_collection": today_total,
        "monthly_total": monthly_total,
        "cash_total": cash_total,
        "bank_total": bank_total,
        "mode_split": {
            "cash": cash_total,
            "bank": bank_total,
            "cash_percentage": (cash_total / monthly_total * 100) if monthly_total > 0 else 0,
            "bank_percentage": (bank_total / monthly_total * 100) if monthly_total > 0 else 0,
        },
    }

    # Cache for 5 minutes
    import json
    await redis.setex(cache_key, 300, json.dumps(stats))

    return stats


@router.get("/category-distribution")
async def get_category_distribution(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get category distribution"""
    from app.models.category import Category

    base_filter = Donation.temple_id == current_user.temple_id
    if current_user.role == UserRole.VOLUNTEER.value:
        base_filter = base_filter & (Donation.created_by == current_user.id)
    
    query = (
        select(Category.name, func.sum(Donation.amount), func.count(Donation.id))
        .join(Donation, Donation.category_id == Category.id)
        .where(base_filter)
        .group_by(Category.name)
    )
    result = await db.execute(query)

    distribution = [
        {"category": row[0], "amount": float(row[1] or 0), "count": row[2] or 0}
        for row in result
    ]

    return {"distribution": distribution}
