"""Multi-bank CSV parser"""
import csv
import io
from datetime import datetime
from typing import List, Dict

from dateutil import parser as date_parser


class BankParser:
    """Parse bank CSV files from different banks"""

    def __init__(self):
        self.bank_patterns = {
            "hdfc": {
                "date_col": 0,
                "description_col": 1,
                "amount_col": 2,
                "balance_col": 3,
            },
            "sbi": {
                "date_col": 0,
                "description_col": 1,
                "amount_col": 2,
                "balance_col": 3,
            },
            "icici": {
                "date_col": 0,
                "description_col": 1,
                "amount_col": 2,
                "balance_col": 3,
            },
        }

    def detect_bank(self, csv_content: str) -> str:
        """Detect bank from CSV format"""
        reader = csv.reader(io.StringIO(csv_content))
        first_row = next(reader, None)
        if not first_row:
            return "unknown"

        # Check for bank-specific patterns
        first_row_lower = " ".join(first_row).lower()
        if "hdfc" in first_row_lower:
            return "hdfc"
        elif "sbi" in first_row_lower or "state bank" in first_row_lower:
            return "sbi"
        elif "icici" in first_row_lower:
            return "icici"
        else:
            # Default to generic format
            return "generic"

    def parse_csv(self, csv_content: str, bank_name: str = None) -> List[Dict]:
        """Parse CSV and extract transactions"""
        if not bank_name:
            bank_name = self.detect_bank(csv_content)

        reader = csv.reader(io.StringIO(csv_content))
        transactions = []

        # Skip header row
        next(reader, None)

        for row in reader:
            if not row or len(row) < 3:
                continue

            try:
                transaction = self._parse_row(row, bank_name)
                if transaction:
                    transactions.append(transaction)
            except Exception as e:
                # Skip invalid rows
                continue

        return transactions

    def _parse_row(self, row: List[str], bank_name: str) -> Dict:
        """Parse a single CSV row"""
        pattern = self.bank_patterns.get(bank_name, self.bank_patterns["hdfc"])

        # Extract date
        date_str = row[pattern["date_col"]].strip()
        try:
            date = date_parser.parse(date_str, dayfirst=True, fuzzy=True)
        except:
            return None

        # Extract amount
        amount_str = row[pattern["amount_col"]].strip().replace(",", "")
        try:
            amount = float(amount_str)
        except:
            return None

        # Extract description
        description = row[pattern["description_col"]].strip() if len(row) > pattern["description_col"] else ""

        # Extract UTR if present
        utr = self._extract_utr(description)

        return {
            "date": date,
            "amount": amount,
            "description": description,
            "utr": utr,
            "bank_name": bank_name,
        }

    def _extract_utr(self, description: str) -> str:
        """Extract UTR from description"""
        import re

        # UTR patterns
        utr_patterns = [
            r"UTR[:\s]+([A-Z0-9]+)",
            r"UPI[:\s]+([A-Z0-9]+)",
            r"REF[:\s]+([A-Z0-9]+)",
        ]

        for pattern in utr_patterns:
            match = re.search(pattern, description, re.IGNORECASE)
            if match:
                return match.group(1)

        return None


# Global instance
bank_parser = BankParser()
