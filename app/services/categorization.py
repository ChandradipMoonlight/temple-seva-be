"""Rule-based categorization engine"""
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.donation import Donation


class CategorizationEngine:
    """Rule-based donation categorization"""

    def __init__(self):
        # Default categories
        self.default_categories = [
            "Annadan",
            "General",
            "Festival",
            "Goshala",
            "Building fund",
        ]

    async def categorize_donation(
        self, db: AsyncSession, donation: Donation, temple_id: int
    ) -> Optional[Category]:
        """Categorize a donation based on rules"""
        # Check if already categorized
        if donation.category_id:
            return donation.category

        # Rule 1: Check purpose keywords
        if donation.purpose:
            purpose_lower = donation.purpose.lower()
            category = await self._match_by_keywords(db, temple_id, purpose_lower)
            if category:
                return category

        # Rule 2: Check donor history (if repeat donor, use their most common category)
        if donation.donor_id:
            category = await self._match_by_donor_history(db, donation.donor_id, temple_id)
            if category:
                return category

        # Rule 3: Default to "General"
        return await self._get_default_category(db, temple_id)

    async def _match_by_keywords(
        self, db: AsyncSession, temple_id: int, purpose: str
    ) -> Optional[Category]:
        """Match category by purpose keywords"""
        # Keyword mappings
        keyword_mappings = {
            "annadan": ["annadan", "food", "prasad", "bhandara"],
            "festival": ["festival", "janmashtami", "diwali", "holi", "ram navami"],
            "goshala": ["goshala", "cow", "gau", "gau seva"],
            "building": ["building", "construction", "renovation", "infrastructure"],
        }

        for category_name, keywords in keyword_mappings.items():
            if any(keyword in purpose for keyword in keywords):
                result = await db.execute(
                    select(Category).where(
                        Category.temple_id == temple_id,
                        Category.name.ilike(f"%{category_name}%"),
                        Category.is_active == True,
                    )
                )
                category = result.scalar_one_or_none()
                if category:
                    return category

        return None

    async def _match_by_donor_history(
        self, db: AsyncSession, donor_id: int, temple_id: int
    ) -> Optional[Category]:
        """Match category based on donor's donation history"""
        # Get most common category for this donor
        result = await db.execute(
            select(Donation.category_id, func.count(Donation.id))
            .where(Donation.donor_id == donor_id)
            .where(Donation.temple_id == temple_id)
            .where(Donation.category_id.isnot(None))
            .group_by(Donation.category_id)
            .order_by(func.count(Donation.id).desc())
            .limit(1)
        )
        row = result.first()
        if row and row[0]:
            result = await db.execute(select(Category).where(Category.id == row[0]))
            return result.scalar_one()

        return None

    async def _get_default_category(self, db: AsyncSession, temple_id: int) -> Category:
        """Get default 'General' category"""
        result = await db.execute(
            select(Category).where(
                Category.temple_id == temple_id,
                Category.name.ilike("%general%"),
                Category.is_active == True,
            )
        )
        category = result.scalar_one_or_none()
        if not category:
            # Create default category if it doesn't exist
            category = Category(
                temple_id=temple_id,
                name="General",
                is_active=True,
            )
            db.add(category)
            await db.commit()
            await db.refresh(category)

        return category


# Global instance
categorization_engine = CategorizationEngine()
