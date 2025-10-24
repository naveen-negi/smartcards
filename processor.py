import tempfile
from pathlib import Path
from typing import Dict
from claude_vision import ClaudeVisionAnalyzer
from anki_connect import AnkiConnectClient
from pdf_processor import PDFProcessor
from card_database import CardDatabase
import logging

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Processes book images and PDFs, creates Anki cards."""

    def __init__(self, config=None):
        from user_config import get_config
        self.config = config or get_config()
        self.vision_analyzer = ClaudeVisionAnalyzer(
            api_key=self.config.anthropic_api_key,
            model=self.config.claude_model
        )
        self.anki_client = AnkiConnectClient(url=self.config.anki_connect_url)
        self.pdf_processor = PDFProcessor()
        self.card_db = CardDatabase(self.config.database_path)
        self.images_folder = self.config.images_folder

    def _get_topic_from_path(self, file_path: Path) -> str:
        """Extract topic name from file path (parent folder name)."""
        # Get the parent folder relative to images_folder
        try:
            relative_path = file_path.relative_to(self.images_folder)
            # If file is in a subdirectory, use that as topic
            if len(relative_path.parts) > 1:
                topic = relative_path.parts[0]
                logger.info(f"Extracted topic '{topic}' from path")
                return topic
        except ValueError:
            pass

        # Default topic if file is in root images folder
        return "general"

    def _get_relative_path(self, file_path: Path) -> str:
        """Get file path relative to images folder."""
        try:
            return str(file_path.relative_to(self.images_folder))
        except ValueError:
            return str(file_path)

    def process_image(self, image_path: Path) -> Dict[str, any]:
        """
        Process a single image: analyze with Claude, generate cards, add to Anki.

        Returns:
            Dictionary with processing results
        """
        logger.info(f"Processing image: {image_path.name}")
        print(f"\n📸 Processing: {image_path.name}")

        # Get relative path and topic
        relative_path = self._get_relative_path(image_path)
        topic = self._get_topic_from_path(image_path)

        # Mark as processing in database
        self.card_db.mark_file_processing(relative_path, topic, "image")

        try:
            # Step 1: Analyze image with Claude Vision
            print("  🔍 Analyzing image with Claude Vision...")
            cards = self.vision_analyzer.analyze_image(image_path)

            if not cards:
                logger.warning(f"No cards generated for {image_path.name}")
                print("  ⚠️  No cards generated from this image")
                self.card_db.mark_file_failed(relative_path, "No cards generated")
                return {"success": False, "reason": "No cards generated"}

            print(f"  💡 Generated {len(cards)} card(s)")
            print(f"  🏷️  Topic: {topic}")

            # Step 2: Add cards to Anki
            print("  📤 Adding cards to Anki...")
            results = self.anki_client.add_cards(cards, deck_name=self.config.anki_deck_name, tags=[topic])

            success_count = results["success"]
            failed_count = results["failed"]
            note_ids_info = results.get("note_ids", [])

            # Step 3: Record successfully added cards in database
            if note_ids_info:
                db_records = []
                for note_info in note_ids_info:
                    card_index = note_info["card_index"]
                    original_card = cards[card_index]
                    db_records.append({
                        "note_id": note_info["note_id"],
                        "source_file": relative_path,
                        "topic": topic,
                        "card_type": original_card.get("type", "basic"),
                        "front_text": original_card.get("front", "")[:200],  # Truncate for storage
                        "page_number": None
                    })
                self.card_db.add_cards_batch(db_records)
                print(f"  💾 Recorded {len(db_records)} card(s) in database")

            # Step 4: Update file status in database
            if success_count > 0:
                print(f"  ✅ Successfully added {success_count} card(s)")
                self.card_db.mark_file_processed(relative_path, success_count)

                if failed_count > 0:
                    print(f"  ⚠️  {failed_count} card(s) failed to add")
            else:
                print(f"  ❌ All cards failed to add")
                self.card_db.mark_file_failed(relative_path, "Failed to add cards to Anki")

            return {
                "success": success_count > 0,
                "cards_generated": len(cards),
                "cards_added": success_count,
                "cards_failed": failed_count
            }

        except Exception as e:
            logger.error(f"Error processing {image_path.name}: {e}", exc_info=True)
            print(f"  ❌ Error: {str(e)}")
            self.card_db.mark_file_failed(relative_path, str(e))
            return {"success": False, "reason": str(e)}

    def process_pdf(self, pdf_path: Path) -> Dict[str, any]:
        """
        Process a PDF file: extract pages, analyze entire document, generate cards.

        Returns:
            Dictionary with processing results
        """
        logger.info(f"Processing PDF: {pdf_path.name}")
        print(f"\n📄 Processing PDF: {pdf_path.name}")

        # Get relative path and topic
        relative_path = self._get_relative_path(pdf_path)
        topic = self._get_topic_from_path(pdf_path)

        # Mark as processing in database
        self.card_db.mark_file_processing(relative_path, topic, "pdf")

        try:
            # Step 1: Get page count
            page_count = self.pdf_processor.get_page_count(pdf_path)
            print(f"  📖 Found {page_count} pages")

            # Step 2: Extract pages as images
            print(f"  🔍 Extracting pages from PDF...")
            page_images = self.pdf_processor.extract_pages_as_images(pdf_path)

            if not page_images:
                logger.warning(f"No pages extracted from {pdf_path.name}")
                print("  ⚠️  No pages could be extracted")
                self.card_db.mark_file_failed(relative_path, "No pages extracted")
                return {"success": False, "reason": "No pages extracted"}

            print(f"  ✅ Extracted {len(page_images)} pages")

            # Step 3: Analyze entire document with Claude Vision (all pages together)
            print(f"  🔍 Analyzing entire document ({len(page_images)} pages as one cohesive source)...")
            all_cards = self.vision_analyzer.analyze_pdf_pages(page_images)

            if not all_cards:
                logger.warning(f"No cards generated from {pdf_path.name}")
                print("  ⚠️  No cards generated from document")
                self.card_db.mark_file_failed(relative_path, "No cards generated")
                return {"success": False, "reason": "No cards generated"}

            print(f"  💡 Generated {len(all_cards)} card(s) from entire document")
            print(f"  🏷️  Topic: {topic}")

            # Step 4: Add cards to Anki
            print("  📤 Adding cards to Anki...")
            results = self.anki_client.add_cards(all_cards, deck_name=self.config.anki_deck_name, tags=[topic])

            success_count = results["success"]
            failed_count = results["failed"]
            note_ids_info = results.get("note_ids", [])

            # Step 5: Record successfully added cards in database
            if note_ids_info:
                db_records = []
                for note_info in note_ids_info:
                    card_index = note_info["card_index"]
                    original_card = all_cards[card_index]
                    db_records.append({
                        "note_id": note_info["note_id"],
                        "source_file": relative_path,
                        "topic": topic,
                        "card_type": original_card.get("type", "basic"),
                        "front_text": original_card.get("front", "")[:200],
                        "page_number": None  # Cards now generated from entire document
                    })
                self.card_db.add_cards_batch(db_records)
                print(f"  💾 Recorded {len(db_records)} card(s) in database")

            # Step 6: Update file status in database
            if success_count > 0:
                print(f"  ✅ Successfully added {success_count} card(s)")
                self.card_db.mark_file_processed(relative_path, success_count)

                if failed_count > 0:
                    print(f"  ⚠️  {failed_count} card(s) failed to add")
            else:
                print(f"  ❌ All cards failed to add")
                self.card_db.mark_file_failed(relative_path, "Failed to add cards to Anki")

            return {
                "success": success_count > 0,
                "pages_processed": len(page_images),
                "cards_generated": len(all_cards),
                "cards_added": success_count,
                "cards_failed": failed_count
            }

        except Exception as e:
            logger.error(f"Error processing PDF {pdf_path.name}: {e}", exc_info=True)
            print(f"  ❌ Error: {str(e)}")
            self.card_db.mark_file_failed(relative_path, str(e))
            return {"success": False, "reason": str(e)}

    def process_existing_images(self):
        """Process all existing images and PDFs in the images folder that haven't been processed yet."""
        image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}
        pdf_extension = {".pdf"}

        # Recursively find all files in subdirectories
        images = [
            f for f in self.images_folder.rglob("*")
            if f.is_file() and f.suffix.lower() in image_extensions
        ]

        pdfs = [
            f for f in self.images_folder.rglob("*")
            if f.is_file() and f.suffix.lower() in pdf_extension
        ]

        all_files = images + pdfs

        if not all_files:
            print("📭 No images or PDFs found in topic folders")
            print(f"   💡 Add files to {self.images_folder}")
            return

        # Filter out already processed files
        files_to_process = []
        skipped_count = 0

        for file_path in all_files:
            relative_path = self._get_relative_path(file_path)
            if self.card_db.is_file_processed(relative_path):
                skipped_count += 1
                logger.debug(f"Skipping already processed file: {file_path.name}")
            else:
                files_to_process.append(file_path)

        if skipped_count > 0:
            print(f"⏭️  Skipped {skipped_count} already processed file(s)")

        if not files_to_process:
            print("✅ All files already processed!")
            return

        print(f"\n📚 Found {len(files_to_process)} new file(s) to process")

        # Process files
        for file_path in files_to_process:
            if file_path.suffix.lower() == '.pdf':
                self.process_pdf(file_path)
            else:
                self.process_image(file_path)

        print("\n✨ Batch processing complete!")
