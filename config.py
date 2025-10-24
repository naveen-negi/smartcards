import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# API Configuration
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")

# Folder Configuration
IMAGES_FOLDER = Path(os.getenv("IMAGES_FOLDER", "./images"))
PROCESSED_FOLDER = Path(os.getenv("PROCESSED_FOLDER", "./processed"))
FAILED_FOLDER = Path(os.getenv("FAILED_FOLDER", "./failed"))

# Anki Configuration
ANKI_DECK_NAME = os.getenv("ANKI_DECK_NAME", "Book Notes")
ANKI_CONNECT_URL = os.getenv("ANKI_CONNECT_URL", "http://localhost:8765")

# AI Configuration
MAX_CARDS_PER_IMAGE = int(os.getenv("MAX_CARDS_PER_IMAGE", "5"))

# Ensure folders exist (with parents for nested paths)
IMAGES_FOLDER.mkdir(parents=True, exist_ok=True)
PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)
FAILED_FOLDER.mkdir(parents=True, exist_ok=True)
