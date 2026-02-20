"""Multi-sheet Excel generator for Income Tax reports"""
import io
from datetime import datetime
from decimal import Decimal
from typing import List

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.donation import Donation, PaymentMode
from app.models.category import Category


class ExcelGenerator:
    """Generate Income Tax-ready Excel reports"""

    def generate_report(
        self,
        db: Session,
        temple_id: int,
        start_date: str,
        end_date: str,
        report_type: str = "income_tax",
    ) -> bytes:
        """Generate Excel report"""
        start = datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date)

        # Create workbook
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet

        # Sheet 1: Detailed transactions
        self._create_detailed_sheet(wb, db, temple_id, start, end)

        # Sheet 2: Cash summary
        self._create_cash_summary_sheet(wb, db, temple_id, start, end)

        # Sheet 3: Bank summary
        self._create_bank_summary_sheet(wb, db, temple_id, start, end)

        # Sheet 4: Category summary
        self._create_category_summary_sheet(wb, db, temple_id, start, end)

        # Save to bytes
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    def generate_volunteer_report(
        self,
        db: Session,
        temple_id: int,
        volunteer_id: int,
        start_date: str,
        end_date: str,
    ) -> bytes:
        """Generate volunteer-specific donation report"""
        start = datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date)

        wb = Workbook()
        wb.remove(wb.active)

        ws = wb.create_sheet("My Donations")

        # Query donations created by this volunteer
        query = (
            select(Donation)
            .where(Donation.temple_id == temple_id)
            .where(Donation.created_by == volunteer_id)
            .where(Donation.date >= start)
            .where(Donation.date <= end)
            .order_by(Donation.date)
        )
        result = db.execute(query)
        donations = result.scalars().all()

        # Headers
        headers = [
            "Receipt No",
            "Date",
            "Donor Name",
            "Amount",
            "Payment Mode",
            "Purpose",
            "Category",
        ]
        ws.append(headers)

        # Style headers
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        # Data rows
        for donation in donations:
            row = [
                donation.receipt_no,
                donation.date.strftime("%Y-%m-%d"),
                donation.donor.name if donation.donor else "",
                float(donation.amount),
                donation.payment_mode,
                donation.purpose or "",
                donation.category.name if donation.category else "",
            ]
            ws.append(row)

        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    def _create_detailed_sheet(self, wb: Workbook, db: Session, temple_id: int, start: datetime, end: datetime):
        """Create detailed transactions sheet"""
        ws = wb.create_sheet("Detailed Transactions")

        # Query donations
        query = (
            select(Donation)
            .where(Donation.temple_id == temple_id)
            .where(Donation.date >= start)
            .where(Donation.date <= end)
            .order_by(Donation.date)
        )
        result = db.execute(query)
        donations = result.scalars().all()

        # Headers
        headers = [
            "Receipt No",
            "Date",
            "Donor Name",
            "PAN",
            "Aadhaar",
            "Address",
            "Amount",
            "Payment Mode",
            "UTR",
            "Purpose",
            "Category",
        ]
        ws.append(headers)

        # Style headers
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        # Data rows
        for donation in donations:
            row = [
                donation.receipt_no,
                donation.date.strftime("%Y-%m-%d"),
                donation.donor.name if donation.donor else "",
                donation.pan or "",
                donation.aadhaar or "",
                donation.address or "",
                float(donation.amount),
                donation.payment_mode,
                donation.utr or "",
                donation.purpose or "",
                donation.category.name if donation.category else "",
            ]
            ws.append(row)

        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    def _create_cash_summary_sheet(self, wb: Workbook, db: Session, temple_id: int, start: datetime, end: datetime):
        """Create cash summary sheet"""
        ws = wb.create_sheet("Cash Summary")

        # Query cash donations
        query = (
            select(func.sum(Donation.amount), func.count(Donation.id))
            .where(Donation.temple_id == temple_id)
            .where(Donation.date >= start)
            .where(Donation.date <= end)
            .where(Donation.payment_mode == PaymentMode.CASH.value)
        )
        result = db.execute(query)
        total_amount, count = result.first()

        ws.append(["Cash Donations Summary"])
        ws.append(["Period", f"{start.strftime('%Y-%m-%d')} to {end.strftime('%Y-%m-%d')}"])
        ws.append(["Total Amount", float(total_amount or 0)])
        ws.append(["Total Count", count or 0])

    def _create_bank_summary_sheet(self, wb: Workbook, db: Session, temple_id: int, start: datetime, end: datetime):
        """Create bank summary sheet"""
        ws = wb.create_sheet("Bank Summary")

        # Query bank donations
        query = (
            select(func.sum(Donation.amount), func.count(Donation.id))
            .where(Donation.temple_id == temple_id)
            .where(Donation.date >= start)
            .where(Donation.date <= end)
            .where(Donation.payment_mode.in_([PaymentMode.UPI.value, PaymentMode.BANK.value]))
        )
        result = db.execute(query)
        total_amount, count = result.first()

        ws.append(["Bank Donations Summary"])
        ws.append(["Period", f"{start.strftime('%Y-%m-%d')} to {end.strftime('%Y-%m-%d')}"])
        ws.append(["Total Amount", float(total_amount or 0)])
        ws.append(["Total Count", count or 0])

    def _create_category_summary_sheet(
        self, wb: Workbook, db: Session, temple_id: int, start: datetime, end: datetime
    ):
        """Create category summary sheet"""
        ws = wb.create_sheet("Category Summary")

        # Query by category
        query = (
            select(Category.name, func.sum(Donation.amount), func.count(Donation.id))
            .join(Donation, Donation.category_id == Category.id)
            .where(Donation.temple_id == temple_id)
            .where(Donation.date >= start)
            .where(Donation.date <= end)
            .group_by(Category.name)
        )
        result = db.execute(query)

        ws.append(["Category", "Total Amount", "Count"])
        for row in result:
            ws.append([row[0], float(row[1] or 0), row[2] or 0])


# Global instance
excel_generator = ExcelGenerator()
