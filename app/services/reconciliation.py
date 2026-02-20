"""Reconciliation engine"""
from decimal import Decimal
from typing import Dict, List

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bank_transaction import BankTransaction, TransactionStatus
from app.models.donation import Donation, PaymentMode


class ReconciliationEngine:
    """Bank reconciliation engine"""

    async def reconcile(
        self, db: AsyncSession, temple_id: int, start_date, end_date
    ) -> Dict:
        """Run reconciliation"""
        # Get bank statement total
        bank_total_query = (
            select(func.sum(BankTransaction.amount))
            .where(BankTransaction.temple_id == temple_id)
            .where(BankTransaction.date >= start_date)
            .where(BankTransaction.date <= end_date)
        )
        bank_result = await db.execute(bank_total_query)
        bank_total = bank_result.scalar() or Decimal(0)

        # Get system total (bank/UPI donations)
        system_total_query = (
            select(func.sum(Donation.amount))
            .where(Donation.temple_id == temple_id)
            .where(Donation.date >= start_date)
            .where(Donation.date <= end_date)
            .where(Donation.payment_mode.in_([PaymentMode.UPI.value, PaymentMode.BANK.value]))
        )
        system_result = await db.execute(system_total_query)
        system_total = system_result.scalar() or Decimal(0)

        # Calculate difference
        difference = bank_total - system_total

        # Get unmatched transactions
        unmatched_transactions = await self._get_unmatched_transactions(
            db, temple_id, start_date, end_date
        )

        # Get unmatched donations
        unmatched_donations = await self._get_unmatched_donations(
            db, temple_id, start_date, end_date
        )

        return {
            "bank_total": float(bank_total),
            "system_total": float(system_total),
            "difference": float(difference),
            "is_balanced": abs(difference) < 0.01,  # Allow small rounding differences
            "unmatched_transactions_count": len(unmatched_transactions),
            "unmatched_donations_count": len(unmatched_donations),
            "unmatched_transactions": unmatched_transactions[:10],  # Limit to 10
            "unmatched_donations": unmatched_donations[:10],
        }

    async def _get_unmatched_transactions(
        self, db: AsyncSession, temple_id: int, start_date, end_date
    ) -> List[Dict]:
        """Get unmatched bank transactions"""
        query = (
            select(BankTransaction)
            .where(BankTransaction.temple_id == temple_id)
            .where(BankTransaction.date >= start_date)
            .where(BankTransaction.date <= end_date)
            .where(BankTransaction.status == TransactionStatus.PENDING.value)
        )
        result = await db.execute(query)
        transactions = result.scalars().all()

        return [
            {
                "id": t.id,
                "date": t.date.isoformat(),
                "amount": float(t.amount),
                "utr": t.utr,
                "description": t.description,
            }
            for t in transactions
        ]

    async def _get_unmatched_donations(
        self, db: AsyncSession, temple_id: int, start_date, end_date
    ) -> List[Dict]:
        """Get unmatched donations (UPI/Bank without matching transaction)"""
        query = (
            select(Donation)
            .where(Donation.temple_id == temple_id)
            .where(Donation.date >= start_date)
            .where(Donation.date <= end_date)
            .where(Donation.payment_mode.in_([PaymentMode.UPI.value, PaymentMode.BANK.value]))
            .where(Donation.utr.isnot(None))
        )
        result = await db.execute(query)
        donations = result.scalars().all()

        # Check which ones don't have matching transactions
        unmatched = []
        for donation in donations:
            if donation.utr:
                # Check if UTR exists in bank transactions
                trans_query = select(BankTransaction).where(
                    BankTransaction.temple_id == temple_id,
                    BankTransaction.utr == donation.utr,
                )
                trans_result = await db.execute(trans_query)
                if not trans_result.scalar_one_or_none():
                    unmatched.append(
                        {
                            "id": donation.id,
                            "receipt_no": donation.receipt_no,
                            "date": donation.date.isoformat(),
                            "amount": float(donation.amount),
                            "utr": donation.utr,
                        }
                    )

        return unmatched

    async def auto_match_transactions(
        self, db: AsyncSession, temple_id: int
    ) -> Dict[str, int]:
        """Auto-match transactions with donations by UTR"""
        # Get pending transactions
        query = select(BankTransaction).where(
            BankTransaction.temple_id == temple_id,
            BankTransaction.status == TransactionStatus.PENDING.value,
            BankTransaction.utr.isnot(None),
        )
        result = await db.execute(query)
        transactions = result.scalars().all()

        matched_count = 0
        for transaction in transactions:
            # Find matching donation by UTR
            donation_query = select(Donation).where(
                Donation.temple_id == temple_id,
                Donation.utr == transaction.utr,
                Donation.payment_mode.in_([PaymentMode.UPI.value, PaymentMode.BANK.value]),
            )
            donation_result = await db.execute(donation_query)
            donation = donation_result.scalar_one_or_none()

            if donation:
                transaction.matched_donation_id = donation.id
                transaction.status = TransactionStatus.MATCHED.value
                matched_count += 1

        await db.commit()
        return {"matched_count": matched_count, "total_processed": len(transactions)}


# Global instance
reconciliation_engine = ReconciliationEngine()
