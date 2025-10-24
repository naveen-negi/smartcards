import base64
import logging
from pathlib import Path
from typing import Dict, List, Optional
from io import BytesIO
import anthropic
from PIL import Image

logger = logging.getLogger(__name__)

# Register HEIF opener
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass  # pillow-heif not installed


class ClaudeVisionAnalyzer:
    """Analyzes book images using Claude Vision API to extract educational content."""

    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-5-sonnet-20241022"):
        # Get API key and model from config if not provided
        if api_key is None:
            from user_config import get_config
            config = get_config()
            api_key = config.anthropic_api_key
            model = config.claude_model

        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

        # Load the Andy Matuschak prompt template
        # Try multiple locations to handle both development and installed package
        prompt_locations = [
            Path(__file__).parent / "prompts" / "anki_prompt.txt",  # Development
            Path(__file__).parent.parent / "prompts" / "anki_prompt.txt",  # Editable install
            Path("/Users/naveennegi/projects/anki-ml/prompts/anki_prompt.txt"),  # Absolute path as fallback
        ]

        prompt_path = None
        for location in prompt_locations:
            if location.exists():
                prompt_path = location
                break

        if prompt_path is None:
            raise FileNotFoundError(
                "Could not find anki_prompt.txt. Tried locations: " +
                ", ".join(str(loc) for loc in prompt_locations)
            )

        with open(prompt_path, "r") as f:
            self.prompt_template = f.read()

        logger.info(f"Loaded prompt template from {prompt_path}")

    def encode_image(self, image_path: Path, max_size_mb: float = 4.5) -> tuple[str, str]:
        """
        Encode image to base64 and determine media type.
        Automatically compresses images that exceed Claude's 5MB limit.
        """
        extension = image_path.suffix.lower()
        max_size_bytes = int(max_size_mb * 1024 * 1024)

        # Load the image
        img = Image.open(image_path)

        # Convert HEIC or handle other formats
        if extension == ".heic" or img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        # Compress image to stay under size limit
        quality = 95
        while quality > 20:
            buffer = BytesIO()

            # Resize if too large (> 10MP)
            work_img = img.copy()
            pixels = work_img.width * work_img.height
            if pixels > 10_000_000:
                scale = (8_000_000 / pixels) ** 0.5
                new_width = int(work_img.width * scale)
                new_height = int(work_img.height * scale)
                work_img = work_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                logger.info(f"Resized {image_path.name} from {img.width}x{img.height} to {new_width}x{new_height}")

            work_img.save(buffer, format="JPEG", quality=quality, optimize=True)
            size = buffer.tell()

            if size <= max_size_bytes:
                image_data = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")
                logger.info(f"Encoded {image_path.name} (quality={quality}, size={size/1024/1024:.2f}MB)")
                return image_data, "image/jpeg"

            quality -= 10

        # Use minimum quality if still too large
        buffer = BytesIO()
        work_img.save(buffer, format="JPEG", quality=20, optimize=True)
        image_data = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")
        logger.warning(f"Encoded {image_path.name} at minimum quality (size={buffer.tell()/1024/1024:.2f}MB)")
        return image_data, "image/jpeg"

    def analyze_pdf_pages(self, page_images: List) -> List[Dict]:
        """
        Analyze all pages of a PDF document together as ONE cohesive source.
        Generates 3-5 cards for the ENTIRE document, not per page.

        Args:
            page_images: List of PIL Image objects (PDF pages)

        Returns:
            List of card dictionaries (3-5 cards total for whole document)
        """
        logger.info(f"Analyzing {len(page_images)} PDF pages as single document")

        # Encode all pages
        image_contents = []
        for i, page_image in enumerate(page_images, 1):
            # Save to temp buffer and encode
            buffer = BytesIO()

            # Resize if too large
            work_img = page_image.copy()
            pixels = work_img.width * work_img.height
            if pixels > 10_000_000:
                scale = (8_000_000 / pixels) ** 0.5
                new_width = int(work_img.width * scale)
                new_height = int(work_img.height * scale)
                work_img = work_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                logger.info(f"Resized page {i} from {page_image.width}x{page_image.height} to {new_width}x{new_height}")

            # Compress to JPEG
            work_img.convert("RGB").save(buffer, format="JPEG", quality=85, optimize=True)
            image_data = base64.standard_b64encode(buffer.getvalue()).decode("utf-8")

            size_mb = buffer.tell() / 1024 / 1024
            logger.info(f"Encoded page {i} (size={size_mb:.2f}MB)")

            image_contents.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": image_data,
                },
            })

        # Add the prompt after all images
        image_contents.append({
            "type": "text",
            "text": self.prompt_template
        })

        # Send all pages to Claude at once
        message = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            messages=[
                {
                    "role": "user",
                    "content": image_contents
                }
            ],
        )

        # Extract and parse JSON
        response_text = message.content[0].text

        # Debug logging
        logger.info(f"Raw response preview: {response_text[:200]}")
        print(f"  🔍 Raw response preview: {response_text[:200]}...")

        import json
        try:
            # Remove markdown code blocks if present
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0]

            cards = json.loads(response_text.strip())

            # Debug logging
            logger.info(f"Parsed {len(cards)} cards for entire document")
            print(f"  📋 Generated {len(cards)} cards for entire document")

            return cards
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {e}")
            logger.error(f"Response text: {response_text[:500]}")
            print(f"  ❌ Error parsing JSON response: {e}")
            return []

    def analyze_image(self, image_path: Path) -> List[Dict]:
        """
        Analyze a book image and generate Anki card suggestions.

        Returns:
            List of card dictionaries with 'type', 'front', 'back' (for basic)
            or 'text' (for cloze)
        """
        image_data, media_type = self.encode_image(image_path)

        # Use the Andy Matuschak prompt template
        prompt = self.prompt_template

        message = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ],
                }
            ],
        )

        # Extract JSON from response
        response_text = message.content[0].text

        # Debug: Print and log raw response
        logger.info(f"Raw response preview: {response_text[:200]}")
        print(f"  🔍 Raw response preview: {response_text[:200]}...")

        # Try to parse JSON
        import json
        try:
            # Remove markdown code blocks if present
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0]

            cards = json.loads(response_text.strip())

            # Debug: Print and log parsed cards
            logger.info(f"Parsed {len(cards)} cards")
            print(f"  📋 Parsed {len(cards)} cards")
            for i, card in enumerate(cards[:2], 1):  # Show first 2 cards
                card_info = f"Card {i}: type={card.get('type')}, has_content={bool(card.get('front') or card.get('text'))}"
                logger.info(card_info)
                print(f"     {card_info}")

            return cards
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing JSON response: {e}")
            logger.error(f"Response text: {response_text[:500]}")
            print(f"  ❌ Error parsing JSON response: {e}")
            print(f"  📄 Response text: {response_text[:500]}")
            return []
