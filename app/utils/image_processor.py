"""Image preprocessing utilities for OCR"""
import io
from typing import Optional

from PIL import Image, ImageEnhance, ImageFilter


def preprocess_image(image_content: bytes) -> bytes:
    """Preprocess image for better OCR accuracy"""
    try:
        # Open image
        image = Image.open(io.BytesIO(image_content))

        # Convert to RGB if necessary
        if image.mode != "RGB":
            image = image.convert("RGB")

        # Enhance contrast
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.5)

        # Enhance sharpness
        enhancer = ImageEnhance.Sharpness(image)
        image = enhancer.enhance(1.2)

        # Convert back to bytes
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=95, optimize=True)
        return output.getvalue()

    except Exception as e:
        # If preprocessing fails, return original
        return image_content


def validate_image(image_content: bytes, max_size_mb: int = 10) -> bool:
    """Validate image file"""
    # Check size
    size_mb = len(image_content) / (1024 * 1024)
    if size_mb > max_size_mb:
        return False

    # Check if it's a valid image
    try:
        Image.open(io.BytesIO(image_content))
        return True
    except Exception:
        return False


def resize_image_if_needed(image_content: bytes, max_dimension: int = 2000) -> bytes:
    """Resize image if dimensions are too large"""
    try:
        image = Image.open(io.BytesIO(image_content))
        width, height = image.size

        if width <= max_dimension and height <= max_dimension:
            return image_content

        # Calculate new dimensions
        if width > height:
            new_width = max_dimension
            new_height = int(height * (max_dimension / width))
        else:
            new_height = max_dimension
            new_width = int(width * (max_dimension / height))

        # Resize
        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # Convert back to bytes
        output = io.BytesIO()
        image.save(output, format="JPEG", quality=95, optimize=True)
        return output.getvalue()

    except Exception:
        return image_content
