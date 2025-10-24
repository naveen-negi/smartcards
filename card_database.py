import sqlite3
import logging
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

DATABASE_FILE = Path(__file__).parent / "cards.db"


class CardDatabase:
    """SQLite database for tracking Anki cards created by this application."""

    def __init__(self, db_path: Path = DATABASE_FILE):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize the database schema if it doesn't exist."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Create cards table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cards (
                    note_id INTEGER PRIMARY KEY,
                    source_file TEXT NOT NULL,
                    topic TEXT,
                    card_type TEXT,
                    front_text TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    page_number INTEGER
                )
            """)

            # Create files table for tracking processing state
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    file_path TEXT PRIMARY KEY,
                    topic TEXT,
                    status TEXT NOT NULL,
                    processed_at TIMESTAMP,
                    error_message TEXT,
                    cards_count INTEGER DEFAULT 0,
                    file_type TEXT
                )
            """)

            # Create indexes for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_source
                ON cards(source_file)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_topic
                ON cards(topic)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_created
                ON cards(created_at)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_status
                ON files(status)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_file_topic
                ON files(topic)
            """)

            conn.commit()
            logger.info(f"Database initialized at {self.db_path}")

    def add_card(self, note_id: int, source_file: str, topic: str = None,
                 card_type: str = "basic", front_text: str = "", page_number: int = None):
        """
        Add a card record to the database.

        Args:
            note_id: Anki note ID
            source_file: Relative path to source file
            topic: Topic tag (from folder name)
            card_type: Type of card (basic/cloze)
            front_text: Question text (for identification)
            page_number: Page number for PDFs
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO cards
                    (note_id, source_file, topic, card_type, front_text, page_number)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (note_id, source_file, topic, card_type, front_text, page_number))
                conn.commit()
                logger.debug(f"Added card {note_id} to database")
        except Exception as e:
            logger.error(f"Error adding card to database: {e}")

    def add_cards_batch(self, cards: List[Dict]):
        """
        Add multiple cards in a batch.

        Args:
            cards: List of dicts with keys: note_id, source_file, topic, card_type, front_text, page_number
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.executemany("""
                    INSERT OR REPLACE INTO cards
                    (note_id, source_file, topic, card_type, front_text, page_number)
                    VALUES (:note_id, :source_file, :topic, :card_type, :front_text, :page_number)
                """, cards)
                conn.commit()
                logger.info(f"Added {len(cards)} cards to database")
        except Exception as e:
            logger.error(f"Error batch adding cards: {e}")

    def get_cards_by_source(self, source_file: str) -> List[Dict]:
        """Get all cards from a specific source file."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM cards WHERE source_file = ?
                ORDER BY created_at DESC
            """, (source_file,))
            return [dict(row) for row in cursor.fetchall()]

    def get_cards_by_topic(self, topic: str) -> List[Dict]:
        """Get all cards for a specific topic."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM cards WHERE topic = ?
                ORDER BY created_at DESC
            """, (topic,))
            return [dict(row) for row in cursor.fetchall()]

    def get_card_by_id(self, note_id: int) -> Optional[Dict]:
        """Get a specific card by note ID."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM cards WHERE note_id = ?", (note_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def delete_cards_by_id(self, note_ids: List[int]) -> int:
        """
        Delete cards from database by note IDs.

        Args:
            note_ids: List of Anki note IDs to delete

        Returns:
            Number of cards deleted
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                placeholders = ','.join('?' * len(note_ids))
                cursor.execute(f"""
                    DELETE FROM cards WHERE note_id IN ({placeholders})
                """, note_ids)
                deleted = cursor.rowcount
                conn.commit()
                logger.info(f"Deleted {deleted} cards from database")
                return deleted
        except Exception as e:
            logger.error(f"Error deleting cards: {e}")
            return 0

    def delete_cards_by_source(self, source_file: str) -> int:
        """
        Delete all cards from a specific source file.

        Args:
            source_file: Source file path

        Returns:
            Number of cards deleted
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM cards WHERE source_file = ?
                """, (source_file,))
                deleted = cursor.rowcount
                conn.commit()
                logger.info(f"Deleted {deleted} cards from source '{source_file}'")
                return deleted
        except Exception as e:
            logger.error(f"Error deleting cards by source: {e}")
            return 0

    def delete_cards_by_topic(self, topic: str) -> int:
        """Delete all cards for a specific topic."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM cards WHERE topic = ?
                """, (topic,))
                deleted = cursor.rowcount
                conn.commit()
                logger.info(f"Deleted {deleted} cards from topic '{topic}'")
                return deleted
        except Exception as e:
            logger.error(f"Error deleting cards by topic: {e}")
            return 0

    def get_all_sources(self) -> List[Dict]:
        """Get list of all source files with card counts."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT
                    source_file,
                    topic,
                    COUNT(*) as card_count,
                    MAX(created_at) as last_created
                FROM cards
                GROUP BY source_file
                ORDER BY last_created DESC
            """)
            return [dict(row) for row in cursor.fetchall()]

    def get_stats(self) -> Dict:
        """Get database statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Total cards
            cursor.execute("SELECT COUNT(*) FROM cards")
            total_cards = cursor.fetchone()[0]

            # Cards by topic
            cursor.execute("""
                SELECT topic, COUNT(*) as count
                FROM cards
                GROUP BY topic
                ORDER BY count DESC
            """)
            by_topic = cursor.fetchall()

            # Cards by type
            cursor.execute("""
                SELECT card_type, COUNT(*) as count
                FROM cards
                GROUP BY card_type
            """)
            by_type = cursor.fetchall()

            # Total sources
            cursor.execute("SELECT COUNT(DISTINCT source_file) FROM cards")
            total_sources = cursor.fetchone()[0]

            return {
                "total_cards": total_cards,
                "total_sources": total_sources,
                "by_topic": dict(by_topic) if by_topic else {},
                "by_type": dict(by_type) if by_type else {}
            }

    # File tracking methods

    def mark_file_processing(self, file_path: str, topic: str = None, file_type: str = None):
        """Mark a file as currently being processed."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO files (file_path, topic, status, file_type)
                    VALUES (?, ?, 'processing', ?)
                """, (file_path, topic, file_type))
                conn.commit()
                logger.debug(f"Marked {file_path} as processing")
        except Exception as e:
            logger.error(f"Error marking file as processing: {e}")

    def mark_file_processed(self, file_path: str, cards_count: int):
        """Mark a file as successfully processed."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE files
                    SET status = 'processed',
                        processed_at = CURRENT_TIMESTAMP,
                        cards_count = ?,
                        error_message = NULL
                    WHERE file_path = ?
                """, (cards_count, file_path))
                conn.commit()
                logger.info(f"Marked {file_path} as processed ({cards_count} cards)")
        except Exception as e:
            logger.error(f"Error marking file as processed: {e}")

    def mark_file_failed(self, file_path: str, error_message: str):
        """Mark a file as failed to process."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE files
                    SET status = 'failed',
                        processed_at = CURRENT_TIMESTAMP,
                        error_message = ?
                    WHERE file_path = ?
                """, (error_message, file_path))
                conn.commit()
                logger.warning(f"Marked {file_path} as failed: {error_message}")
        except Exception as e:
            logger.error(f"Error marking file as failed: {e}")

    def get_file_status(self, file_path: str) -> Optional[Dict]:
        """Get processing status of a file."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM files WHERE file_path = ?", (file_path,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def is_file_processed(self, file_path: str) -> bool:
        """Check if a file has already been processed successfully."""
        status = self.get_file_status(file_path)
        return status is not None and status['status'] == 'processed'

    def get_all_files(self) -> List[Dict]:
        """Get all tracked files with their status."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM files
                ORDER BY processed_at DESC
            """)
            return [dict(row) for row in cursor.fetchall()]

    def get_files_by_status(self, status: str) -> List[Dict]:
        """Get all files with a specific status (processed/failed/processing)."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM files WHERE status = ?
                ORDER BY processed_at DESC
            """, (status,))
            return [dict(row) for row in cursor.fetchall()]

    def reset_file_for_reprocessing(self, file_path: str) -> bool:
        """Reset a file's status to allow reprocessing. Returns True if file existed."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # Check if file exists
                cursor.execute("SELECT file_path FROM files WHERE file_path = ?", (file_path,))
                if not cursor.fetchone():
                    return False

                # Reset status
                cursor.execute("""
                    DELETE FROM files WHERE file_path = ?
                """, (file_path,))
                conn.commit()
                logger.info(f"Reset {file_path} for reprocessing")
                return True
        except Exception as e:
            logger.error(f"Error resetting file status: {e}")
            return False
