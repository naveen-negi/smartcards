import json
import requests
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class AnkiConnectClient:
    """Client for interacting with AnkiConnect API."""

    def __init__(self, url: str = "http://localhost:8765"):
        self.url = url

    def invoke(self, action: str, **params) -> Optional[Dict]:
        """Send a request to AnkiConnect."""
        request_json = json.dumps({
            "action": action,
            "version": 6,
            "params": params
        })

        try:
            response = requests.post(self.url, data=request_json)
            response.raise_for_status()
            result = response.json()

            if len(result) != 2:
                raise Exception("Response has unexpected number of fields")
            if "error" not in result:
                raise Exception("Response is missing required error field")
            if "result" not in result:
                raise Exception("Response is missing required result field")
            if result["error"] is not None:
                raise Exception(result["error"])

            return result["result"]
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to AnkiConnect: {e}")
            print("Make sure Anki is running and AnkiConnect addon is installed")
            return None

    def check_connection(self) -> bool:
        """Check if AnkiConnect is accessible."""
        result = self.invoke("version")
        return result is not None

    def create_deck(self, deck_name: str) -> bool:
        """Create a deck if it doesn't exist."""
        result = self.invoke("createDeck", deck=deck_name)
        return result is not None

    def add_basic_note(self, front: str, back: str, deck_name: str = "Book Notes", tags: List[str] = None) -> Optional[int]:
        """Add a basic (front/back) note to Anki."""
        if tags is None:
            tags = ["anki-ml"]

        note = {
            "deckName": deck_name,
            "modelName": "Basic",
            "fields": {
                "Front": front,
                "Back": back
            },
            "tags": tags,
            "options": {
                "allowDuplicate": False
            }
        }

        result = self.invoke("addNote", note=note)
        return result

    def add_cloze_note(self, text: str, deck_name: str = "Book Notes", tags: List[str] = None) -> Optional[int]:
        """Add a cloze deletion note to Anki."""
        if tags is None:
            tags = ["anki-ml"]

        note = {
            "deckName": deck_name,
            "modelName": "Cloze",
            "fields": {
                "Text": text,
                "Back Extra": ""
            },
            "tags": tags,
            "options": {
                "allowDuplicate": False
            }
        }

        result = self.invoke("addNote", note=note)
        return result

    def add_cards(self, cards: List[Dict], deck_name: str = "Book Notes", tags: List[str] = None) -> Dict[str, int]:
        """
        Add multiple cards to Anki.

        Args:
            cards: List of card dictionaries with 'type', 'front', 'back' or 'text'
            deck_name: Name of the Anki deck
            tags: List of tags to add to all cards (e.g., topic names)

        Returns:
            Dictionary with 'success' and 'failed' counts
        """
        # Ensure deck exists
        self.create_deck(deck_name)

        # Prepare tags - combine default with custom tags
        if tags is None:
            tags = ["anki-ml"]
        else:
            # Add anki-ml as default tag plus custom tags
            tags = ["anki-ml"] + tags

        success_count = 0
        failed_count = 0
        note_ids = []  # Track successfully added note IDs

        for i, card in enumerate(cards, 1):
            card_type = card.get("type")

            try:
                if card_type == "basic":
                    front = card.get("front", "")
                    back = card.get("back", "")

                    # Validate basic card
                    if not front or not back:
                        print(f"✗ Card {i}: Empty basic card (front or back missing)")
                        failed_count += 1
                        continue

                    result = self.add_basic_note(front, back, deck_name, tags=tags)

                elif card_type == "cloze":
                    # Skip cloze cards - we only use basic cards now
                    print(f"⊘ Card {i}: Skipped cloze card (only basic cards supported)")
                    failed_count += 1
                    continue

                else:
                    print(f"✗ Card {i}: Unknown card type: {card_type}")
                    failed_count += 1
                    continue

                if result is not None:
                    success_count += 1
                    note_ids.append({
                        "note_id": result,
                        "card_index": i - 1,  # 0-based index into original cards list
                        "front": front if card_type == "basic" else None
                    })
                    print(f"✓ Card {i}: Added {card_type} card (ID: {result})")
                else:
                    failed_count += 1
                    print(f"✗ Card {i}: Failed to add {card_type} card")

            except Exception as e:
                failed_count += 1
                print(f"✗ Card {i}: Error adding {card_type} card: {str(e)}")
                continue

        return {
            "success": success_count,
            "failed": failed_count,
            "note_ids": note_ids
        }
