#!/usr/bin/env python3
"""
CLI tool for deleting Anki cards tracked by anki-ml.

Usage:
    python delete_cards.py --card-id 1234567890
    python delete_cards.py --source "machine-learning/Ml-1.pdf"
    python delete_cards.py --topic machine-learning
    python delete_cards.py --list-sources
    python delete_cards.py --stats
"""

import argparse
import sys
from card_database import CardDatabase
from anki_delete import AnkiDelete
from tabulate import tabulate


def list_sources(db: CardDatabase):
    """List all source files with card counts."""
    sources = db.get_all_sources()

    if not sources:
        print("📭 No sources found in database")
        return

    print(f"\n📚 Found {len(sources)} source file(s):\n")

    table_data = []
    for source in sources:
        table_data.append([
            source["source_file"],
            source["topic"] or "general",
            source["card_count"],
            source["last_created"]
        ])

    print(tabulate(table_data,
                   headers=["Source File", "Topic", "Cards", "Last Created"],
                   tablefmt="grid"))


def show_stats(db: CardDatabase):
    """Show database statistics."""
    stats = db.get_stats()

    print("\n📊 Database Statistics\n")
    print(f"Total Cards: {stats['total_cards']}")
    print(f"Total Sources: {stats['total_sources']}")

    if stats['by_topic']:
        print("\nCards by Topic:")
        for topic, count in stats['by_topic'].items():
            print(f"  • {topic}: {count} cards")

    if stats['by_type']:
        print("\nCards by Type:")
        for card_type, count in stats['by_type'].items():
            print(f"  • {card_type}: {count} cards")


def delete_by_card_id(db: CardDatabase, anki: AnkiDelete, note_ids: list, force: bool = False):
    """Delete specific cards by ID."""
    # Check if cards exist in database
    existing_cards = []
    for note_id in note_ids:
        card = db.get_card_by_id(note_id)
        if card:
            existing_cards.append(card)

    if not existing_cards:
        print(f"❌ No cards found in database with IDs: {note_ids}")
        return

    # Show what will be deleted
    print(f"\n⚠️  About to delete {len(existing_cards)} card(s):\n")
    for card in existing_cards:
        print(f"  • ID {card['note_id']}: {card['front_text'][:60]}...")
        print(f"    Source: {card['source_file']}, Topic: {card['topic']}")

    # Confirm deletion
    if not force:
        confirm = input("\nProceed with deletion? (yes/no): ")
        if confirm.lower() not in ['yes', 'y']:
            print("❌ Deletion cancelled")
            return

    # Delete from Anki
    print(f"\n🗑️  Deleting from Anki...")
    success = anki.delete_notes([c['note_id'] for c in existing_cards])

    if success:
        # Delete from database
        deleted = db.delete_cards_by_id([c['note_id'] for c in existing_cards])
        print(f"✅ Successfully deleted {deleted} card(s)")
    else:
        print("❌ Failed to delete from Anki")


def delete_by_source(db: CardDatabase, anki: AnkiDelete, source_file: str, force: bool = False):
    """Delete all cards from a source file."""
    # Get cards from source
    cards = db.get_cards_by_source(source_file)

    if not cards:
        print(f"❌ No cards found from source: {source_file}")
        return

    # Show what will be deleted
    print(f"\n⚠️  About to delete {len(cards)} card(s) from '{source_file}'")

    # Confirm deletion
    if not force:
        confirm = input("\nProceed with deletion? (yes/no): ")
        if confirm.lower() not in ['yes', 'y']:
            print("❌ Deletion cancelled")
            return

    # Delete from Anki
    print(f"\n🗑️  Deleting from Anki...")
    note_ids = [c['note_id'] for c in cards]
    success = anki.delete_notes(note_ids)

    if success:
        # Delete from database
        deleted = db.delete_cards_by_source(source_file)
        print(f"✅ Successfully deleted {deleted} card(s)")
    else:
        print("❌ Failed to delete from Anki")


def delete_by_topic(db: CardDatabase, anki: AnkiDelete, topic: str, force: bool = False):
    """Delete all cards with a specific topic tag."""
    # Get cards for topic
    cards = db.get_cards_by_topic(topic)

    if not cards:
        print(f"❌ No cards found for topic: {topic}")
        return

    # Show what will be deleted
    print(f"\n⚠️  About to delete {len(cards)} card(s) with topic '{topic}'")

    # Confirm deletion
    if not force:
        confirm = input("\nProceed with deletion? (yes/no): ")
        if confirm.lower() not in ['yes', 'y']:
            print("❌ Deletion cancelled")
            return

    # Delete from Anki
    print(f"\n🗑️  Deleting from Anki...")
    note_ids = [c['note_id'] for c in cards]
    success = anki.delete_notes(note_ids)

    if success:
        # Delete from database
        deleted = db.delete_cards_by_topic(topic)
        print(f"✅ Successfully deleted {deleted} card(s)")
    else:
        print("❌ Failed to delete from Anki")


def main():
    parser = argparse.ArgumentParser(
        description="Delete Anki cards tracked by anki-ml",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --card-id 1234567890
  %(prog)s --card-id 123 456 789  (delete multiple)
  %(prog)s --source "machine-learning/Ml-1.pdf"
  %(prog)s --topic machine-learning
  %(prog)s --list-sources
  %(prog)s --stats
        """
    )

    parser.add_argument("--card-id", type=int, nargs="+", help="Delete specific card(s) by note ID")
    parser.add_argument("--source", type=str, help="Delete all cards from a source file")
    parser.add_argument("--topic", type=str, help="Delete all cards with a topic tag")
    parser.add_argument("--list-sources", action="store_true", help="List all source files")
    parser.add_argument("--stats", action="store_true", help="Show database statistics")
    parser.add_argument("--force", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args()

    # Initialize database and Anki client
    db = CardDatabase()
    anki = AnkiDelete()

    # Handle commands
    if args.list_sources:
        list_sources(db)
    elif args.stats:
        show_stats(db)
    elif args.card_id:
        delete_by_card_id(db, anki, args.card_id, args.force)
    elif args.source:
        delete_by_source(db, anki, args.source, args.force)
    elif args.topic:
        delete_by_topic(db, anki, args.topic, args.force)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
