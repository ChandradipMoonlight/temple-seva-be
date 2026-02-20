"""User schemas"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr
from app.models.user import User


class UserBase(BaseModel):
    """Base user schema"""

    email: EmailStr
    role: str = "staff"


class UserCreate(UserBase):
    """User creation schema"""

    password: str
    temple_id: int


class UserUpdate(BaseModel):
    """User update schema"""

    email: Optional[EmailStr] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


# Use SQLModel User directly as response schema
UserResponse = User


class UserLogin(BaseModel):
    """User login schema"""

    email: EmailStr
    password: str


class Token(BaseModel):
    """Token response schema"""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    """Token data schema"""

    user_id: Optional[int] = None
    email: Optional[str] = None
    temple_id: Optional[int] = None
    role: Optional[str] = None
