#!/usr/bin/env python3
"""
SmartCards - AI-powered Anki flashcard generator.

This script watches a folder for new files and automatically:
1. Analyzes images/PDFs using Claude Vision API
2. Generates high-quality Anki cards following Andy Matuschak's principles
3. Imports cards into Anki via AnkiConnect
"""

import sys
import time
import logging
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from processor import ImageProcessor
from anki_connect import AnkiConnectClient
from user_config import get_config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('smartcards.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ImageHandler(FileSystemEventHandler):
    """Handles new image and PDF file events."""

    def __init__(self, processor: ImageProcessor):
        self.processor = processor
        self.image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}
        self.pdf_extension = ".pdf"

    def on_created(self, event):
        """Called when a new file is created."""
        if event.is_directory:
            return

        file_path = Path(event.src_path)
        file_extension = file_path.suffix.lower()

        # Wait a moment to ensure file is fully written
        time.sleep(1)

        # Check if already processed
        relative_path = self.processor._get_relative_path(file_path)
        if self.processor.card_db.is_file_processed(relative_path):
            logger.info(f"Skipping already processed file: {file_path.name}")
            return

        # Check if it's an image file
        if file_extension in self.image_extensions:
            logger.info(f"New image detected: {file_path.name}")
            self.processor.process_image(file_path)
        # Check if it's a PDF file
        elif file_extension == self.pdf_extension:
            logger.info(f"New PDF detected: {file_path.name}")
            self.processor.process_pdf(file_path)


def main():
    """Main entry point."""
    print("=" * 60)
    print("🎴 SmartCards - AI-Powered Flashcard Generator")
    print("=" * 60)

    # Load configuration
    config = get_config()

    if not config.is_configured():
        print("\n❌ Not configured. Please run 'smartcards init' first.")
        print("\nNote: If upgrading from anki-ml, your config will be migrated automatically.")
        sys.exit(1)

    # Check AnkiConnect connection
    print("\n🔌 Checking AnkiConnect connection...")
    anki_client = AnkiConnectClient()

    if not anki_client.check_connection():
        print("❌ Could not connect to AnkiConnect!")
        print("\nPlease ensure:")
        print("  1. Anki is running")
        print("  2. AnkiConnect addon is installed")
        print(f"  3. AnkiConnect is accessible at {config.anki_connect_url}")
        sys.exit(1)

    print("✅ Connected to AnkiConnect")

    # Initialize processor
    processor = ImageProcessor(config)

    # Process any existing images
    images_folder = config.images_folder
    print(f"\n📁 Watching folder: {images_folder.absolute()}")
    print("   Organize files into topic folders (e.g., machine-learning/)")
    processor.process_existing_images()

    # Setup file watcher for new images and PDFs (recursively watch subdirectories)
    print("\n👀 Watching for new images and PDFs in topic folders... (Press Ctrl+C to stop)")
    event_handler = ImageHandler(processor)
    observer = Observer()
    observer.schedule(event_handler, str(images_folder), recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n👋 Stopping... Goodbye!")
        observer.stop()

    observer.join()


if __name__ == "__main__":
    main()
