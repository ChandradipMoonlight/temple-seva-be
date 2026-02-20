"""Category API endpoints"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.category import Category
from app.models.user import User
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/categories", tags=["categories"])


class CategoryCreate(BaseModel):
    """Category creation schema"""

    name: str
    parent_id: Optional[int] = None


class CategoryResponse(BaseModel):
    """Category response schema"""

    id: int
    organization_id: int
    name: str
    parent_id: Optional[int] = None
    is_active: bool
    created_at: str

    class Config:
        from_attributes = True


@router.get("", response_model=List[CategoryResponse])
async def list_categories(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all categories"""
    result = await db.execute(
        select(Category).where(
            Category.temple_id == current_user.temple_id,
            Category.is_active == True,
        )
    )
    return list(result.scalars().all())


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    category_data: CategoryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new category"""
    category = Category(
        temple_id=current_user.temple_id,
        **category_data.model_dump(),
    )
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return category
