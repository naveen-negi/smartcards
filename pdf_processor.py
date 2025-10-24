import logging
from pathlib import Path
from typing import List
from io import BytesIO
from PIL import Image
import PyPDF2

logger = logging.getLogger(__name__)

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False
    logger.warning("pdf2image not available. Install with: pip install pdf2image")


class PDFProcessor:
    """Processes PDF files by extracting pages as images."""

    def extract_pages_as_images(self, pdf_path: Path) -> List[Image.Image]:
        """
        Extract all pages from a PDF as PIL Image objects.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            List of PIL Image objects, one per page
        """
        logger.info(f"Extracting pages from PDF: {pdf_path.name}")

        if not PDF2IMAGE_AVAILABLE:
            raise ImportError(
                "pdf2image is required for PDF processing. "
                "Install with: pip install pdf2image\n"
                "Also install poppler:\n"
                "  macOS: brew install poppler\n"
                "  Ubuntu: apt-get install poppler-utils\n"
                "  Windows: Download from https://blog.alivate.com.au/poppler-windows/"
            )

        try:
            # Convert PDF pages to images
            images = convert_from_path(
                pdf_path,
                dpi=200,  # Good quality for text recognition
                fmt='jpeg'
            )

            logger.info(f"Extracted {len(images)} pages from {pdf_path.name}")
            return images

        except Exception as e:
            logger.error(f"Error extracting pages from {pdf_path.name}: {e}")
            raise

    def get_page_count(self, pdf_path: Path) -> int:
        """Get the number of pages in a PDF."""
        try:
            with open(pdf_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                return len(pdf_reader.pages)
        except Exception as e:
            logger.error(f"Error reading PDF {pdf_path.name}: {e}")
            return 0

    def save_page_as_image(self, image: Image.Image, output_path: Path, max_size_mb: float = 4.5):
        """
        Save a PDF page image to disk with compression to stay under size limit.

        Args:
            image: PIL Image to save
            output_path: Path where to save the image
            max_size_mb: Maximum file size in MB (default 4.5 to stay under Claude's 5MB limit)
        """
        from io import BytesIO

        max_size_bytes = int(max_size_mb * 1024 * 1024)

        # Start with high quality
        quality = 95

        # Try progressively lower quality until size is acceptable
        while quality > 20:
            buffer = BytesIO()

            # Resize if image is too large (> 10MP)
            img = image.copy()
            pixels = img.width * img.height
            if pixels > 10_000_000:
                # Scale down to ~8MP
                scale = (8_000_000 / pixels) ** 0.5
                new_width = int(img.width * scale)
                new_height = int(img.height * scale)
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                logger.info(f"Resized image from {image.width}x{image.height} to {new_width}x{new_height}")

            img.save(buffer, 'JPEG', quality=quality, optimize=True)
            size = buffer.tell()

            if size <= max_size_bytes:
                # Save to actual file
                with open(output_path, 'wb') as f:
                    f.write(buffer.getvalue())
                logger.info(f"Saved page to {output_path} (quality={quality}, size={size/1024/1024:.2f}MB)")
                return

            # Reduce quality and try again
            quality -= 10

        # If still too large, save anyway with lowest quality
        buffer = BytesIO()
        img.save(buffer, 'JPEG', quality=20, optimize=True)
        with open(output_path, 'wb') as f:
            f.write(buffer.getvalue())
        logger.warning(f"Saved page at minimum quality (size={buffer.tell()/1024/1024:.2f}MB)")
