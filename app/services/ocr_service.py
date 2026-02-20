"""Google Cloud Vision OCR service"""
import io
from typing import Optional

from google.cloud import vision
from google.cloud.vision_v1 import types
from PIL import Image

from app.config import get_settings

settings = get_settings()


class OCRService:
    """OCR service using Google Cloud Vision API"""

    def __init__(self):
        if settings.GOOGLE_APPLICATION_CREDENTIALS:
            self.client = vision.ImageAnnotatorClient()
        else:
            self.client = None

    async def extract_text(self, image_content: bytes) -> tuple[str, float]:
        """Extract text from image using document_text_detection
        
        Returns:
            tuple: (extracted_text, confidence_score)
        """
        if not self.client:
            raise Exception("Google Cloud Vision credentials not configured")

        try:
            # Prepare image
            image = types.Image(content=image_content)

            # Perform document text detection
            response = self.client.document_text_detection(image=image)
            document = response.full_text_annotation

            if not document:
                return "", 0.0

            # Extract text
            extracted_text = document.text

            # Calculate average confidence
            confidence_scores = []
            for page in document.pages:
                for block in page.blocks:
                    for paragraph in block.paragraphs:
                        for word in paragraph.words:
                            for symbol in word.symbols:
                                if symbol.property.detected_break:
                                    continue
                                if symbol.property.detected_language:
                                    confidence_scores.append(symbol.confidence)

            avg_confidence = (
                sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
            )

            return extracted_text, avg_confidence

        except Exception as e:
            raise Exception(f"OCR processing failed: {str(e)}")

    async def extract_text_from_url(self, image_url: str) -> tuple[str, float]:
        """Extract text from image URL"""
        if not self.client:
            raise Exception("Google Cloud Vision credentials not configured")

        try:
            image = types.Image()
            image.source.image_uri = image_url

            response = self.client.document_text_detection(image=image)
            document = response.full_text_annotation

            if not document:
                return "", 0.0

            extracted_text = document.text

            # Calculate average confidence
            confidence_scores = []
            for page in document.pages:
                for block in page.blocks:
                    for paragraph in block.paragraphs:
                        for word in paragraph.words:
                            for symbol in word.symbols:
                                if symbol.property.detected_break:
                                    continue
                                if symbol.property.detected_language:
                                    confidence_scores.append(symbol.confidence)

            avg_confidence = (
                sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0
            )

            return extracted_text, avg_confidence

        except Exception as e:
            raise Exception(f"OCR processing failed: {str(e)}")


# Global instance
ocr_service = OCRService()
