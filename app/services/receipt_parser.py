"""Receipt parser to extract structured data from OCR text"""
import re
from datetime import datetime
from typing import Optional

from dateutil import parser as date_parser


class ReceiptParser:
    """Parse receipt data from OCR text"""

    def __init__(self):
        # Common patterns
        self.receipt_no_patterns = [
            r"receipt\s*[#:]?\s*(\d+)",
            r"receipt\s*no[.:]?\s*(\d+)",
            r"receipt\s*number[.:]?\s*(\d+)",
            r"#\s*(\d+)",
        ]
        self.amount_patterns = [
            r"amount[:\s]*₹?\s*([\d,]+\.?\d*)",
            r"total[:\s]*₹?\s*([\d,]+\.?\d*)",
            r"₹\s*([\d,]+\.?\d*)",
            r"rs\.?\s*([\d,]+\.?\d*)",
            r"rupees?\s*([\d,]+\.?\d*)",
        ]
        self.date_patterns = [
            r"date[:\s]*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
        ]
        self.pan_pattern = r"[A-Z]{5}\d{4}[A-Z]"
        self.aadhaar_pattern = r"\d{4}\s*\d{4}\s*\d{4}"

    def parse(self, ocr_text: str) -> dict:
        """Parse OCR text and extract structured data"""
        ocr_text_lower = ocr_text.lower()

        result = {
            "receipt_no": self._extract_receipt_no(ocr_text),
            "date": self._extract_date(ocr_text),
            "donor_name": self._extract_donor_name(ocr_text),
            "amount": self._extract_amount(ocr_text),
            "purpose": self._extract_purpose(ocr_text),
            "pan": self._extract_pan(ocr_text),
            "aadhaar": self._extract_aadhaar(ocr_text),
            "address": self._extract_address(ocr_text),
        }

        return result

    def _extract_receipt_no(self, text: str) -> Optional[str]:
        """Extract receipt number"""
        for pattern in self.receipt_no_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return None

    def _extract_date(self, text: str) -> Optional[datetime]:
        """Extract date"""
        for pattern in self.date_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    # Try to parse the date
                    date_str = match.replace("/", "-")
                    parsed_date = date_parser.parse(date_str, dayfirst=True, fuzzy=True)
                    return parsed_date
                except (ValueError, TypeError):
                    continue
        return None

    def _extract_donor_name(self, text: str) -> Optional[str]:
        """Extract donor name"""
        # Look for patterns like "Name:", "Donor:", "Received from:"
        patterns = [
            r"name[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
            r"donor[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
            r"received\s+from[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def _extract_amount(self, text: str) -> Optional[float]:
        """Extract amount"""
        for pattern in self.amount_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(",", "")
                try:
                    return float(amount_str)
                except ValueError:
                    continue
        return None

    def _extract_purpose(self, text: str) -> Optional[str]:
        """Extract purpose"""
        patterns = [
            r"purpose[:\s]+(.+)",
            r"for[:\s]+(.+)",
            r"towards[:\s]+(.+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                purpose = match.group(1).strip()
                # Take first line or first 100 chars
                purpose = purpose.split("\n")[0][:100]
                return purpose
        return None

    def _extract_pan(self, text: str) -> Optional[str]:
        """Extract PAN number"""
        match = re.search(self.pan_pattern, text.upper())
        if match:
            return match.group(0)
        return None

    def _extract_aadhaar(self, text: str) -> Optional[str]:
        """Extract Aadhaar number"""
        # Remove spaces and check
        text_no_spaces = re.sub(r"\s+", "", text)
        match = re.search(r"\d{12}", text_no_spaces)
        if match:
            return match.group(0)
        return None

    def _extract_address(self, text: str) -> Optional[str]:
        """Extract address"""
        patterns = [
            r"address[:\s]+(.+?)(?:\n\n|\n[A-Z])",
            r"address[:\s]+(.+?)(?=purpose|amount|date|$)",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                address = match.group(1).strip()
                # Take first 200 chars
                return address[:200]
        return None


# Global instance
receipt_parser = ReceiptParser()
