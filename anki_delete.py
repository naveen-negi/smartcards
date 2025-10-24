"""
AnkiConnect delete operations wrapper.
"""
import json
import requests
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


class AnkiDelete:
    """Handle deletion operations via AnkiConnect."""

    def __init__(self, url: str = "http://localhost:8765"):
        self.url = url

    def invoke(self, action: str, **params):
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
            logger.error(f"Error connecting to AnkiConnect: {e}")
            return None

    def delete_notes(self, note_ids: List[int]) -> bool:
        """
        Delete notes from Anki by note IDs.

        Args:
            note_ids: List of note IDs to delete

        Returns:
            True if successful, False otherwise
        """
        try:
            result = self.invoke("deleteNotes", notes=note_ids)
            if result is None:
                logger.info(f"Successfully deleted {len(note_ids)} notes from Anki")
                return True
            return False
        except Exception as e:
            logger.error(f"Error deleting notes: {e}")
            return False

    def find_notes(self, query: str) -> List[int]:
        """
        Find notes by search query.

        Args:
            query: Anki search query (e.g., "tag:machine-learning")

        Returns:
            List of note IDs matching the query
        """
        try:
            result = self.invoke("findNotes", query=query)
            return result if result else []
        except Exception as e:
            logger.error(f"Error finding notes: {e}")
            return []

    def get_note_info(self, note_ids: List[int]) -> List[Dict]:
        """
        Get detailed information about notes.

        Args:
            note_ids: List of note IDs

        Returns:
            List of note info dicts
        """
        try:
            result = self.invoke("notesInfo", notes=note_ids)
            return result if result else []
        except Exception as e:
            logger.error(f"Error getting note info: {e}")
            return []


# Convenience function for CLI
def delete_cards_from_anki(note_ids: List[int], url: str = "http://localhost:8765") -> int:
    """
    Delete cards from Anki by note IDs.

    Args:
        note_ids: List of note IDs to delete
        url: AnkiConnect URL

    Returns:
        Number of cards deleted
    """
    if not note_ids:
        return 0

    deleter = AnkiDelete(url)
    success = deleter.delete_notes(note_ids)
    return len(note_ids) if success else 0
