#!/usr/bin/env python3
"""
SmartCards - AI-powered flashcard generator for Anki.
Transforms any learning material into high-quality spaced repetition cards.
"""

import argparse
import sys
import logging
from pathlib import Path
from typing import Optional
from tabulate import tabulate

from user_config import get_config, init_config_interactive
from card_database import CardDatabase
from anki_delete import delete_cards_from_anki

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False):
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('smartcards.log'),
            logging.StreamHandler()
        ]
    )


def cmd_init(args):
    """Initialize configuration interactively."""
    init_config_interactive()


def cmd_watch(args):
    """Watch folder for new files and process them automatically."""
    from main import main as run_watcher

    config = get_config()

    if not config.is_configured():
        print("❌ Not configured. Please run 'anki-ml init' first.")
        sys.exit(1)

    print(f"👀 Watching {config.images_folder} for new files...")
    print("Press Ctrl+C to stop\n")

    try:
        run_watcher()
    except KeyboardInterrupt:
        print("\n\n👋 Stopped watching. Goodbye!")


def cmd_process(args):
    """Process a specific file."""
    from processor import ImageProcessor

    config = get_config()

    if not config.is_configured():
        print("❌ Not configured. Please run 'anki-ml init' first.")
        sys.exit(1)

    file_path = Path(args.file).resolve()

    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        sys.exit(1)

    # Check if already processed (unless --force is used)
    db = CardDatabase(config.database_path)
    relative_path = str(file_path.relative_to(config.images_folder)) if file_path.is_relative_to(config.images_folder) else str(file_path)

    if not args.force and db.is_file_processed(relative_path):
        print(f"⚠️  File already processed: {file_path.name}")
        print("Use --force to reprocess")
        sys.exit(0)

    processor = ImageProcessor()

    # Determine file type and process
    if file_path.suffix.lower() == '.pdf':
        result = processor.process_pdf(file_path)
    elif file_path.suffix.lower() in {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.heic'}:
        result = processor.process_image(file_path)
    else:
        print(f"❌ Unsupported file type: {file_path.suffix}")
        sys.exit(1)

    if result['success']:
        print(f"\n✅ Successfully processed {file_path.name}")
    else:
        print(f"\n❌ Failed to process: {result.get('reason', 'Unknown error')}")
        sys.exit(1)


def cmd_reprocess(args):
    """Delete old cards and reprocess a file."""
    from processor import ImageProcessor
    from anki_delete import delete_cards_from_anki

    config = get_config()

    if not config.is_configured():
        print("❌ Not configured. Please run 'anki-ml init' first.")
        sys.exit(1)

    file_path = Path(args.file).resolve()

    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        sys.exit(1)

    db = CardDatabase(config.database_path)
    relative_path = str(file_path.relative_to(config.images_folder)) if file_path.is_relative_to(config.images_folder) else str(file_path)

    # Check if file has been processed before
    file_status = db.get_file_status(relative_path)

    if file_status:
        # Get existing cards
        existing_cards = db.get_cards_by_source(relative_path)

        if existing_cards:
            print(f"📋 Found {len(existing_cards)} existing cards from {file_path.name}")

            if not args.yes:
                confirm = input("Delete these cards and regenerate? (y/N): ")
                if confirm.lower() != 'y':
                    print("Cancelled.")
                    sys.exit(0)

            # Delete from Anki
            print("🗑️  Deleting old cards from Anki...")
            note_ids = [card['note_id'] for card in existing_cards]
            deleted = delete_cards_from_anki(note_ids, config.anki_connect_url)
            print(f"   Deleted {deleted} cards from Anki")

            # Delete from database
            db.delete_cards_by_source(relative_path)
            print(f"   Removed {len(existing_cards)} cards from database")

        # Reset file status
        db.reset_file_for_reprocessing(relative_path)

    # Now process the file
    print(f"\n🔄 Reprocessing {file_path.name}...")
    processor = ImageProcessor()

    if file_path.suffix.lower() == '.pdf':
        result = processor.process_pdf(file_path)
    elif file_path.suffix.lower() in {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.heic'}:
        result = processor.process_image(file_path)
    else:
        print(f"❌ Unsupported file type: {file_path.suffix}")
        sys.exit(1)

    if result['success']:
        print(f"\n✅ Successfully reprocessed {file_path.name}")
        print(f"   Generated {result.get('cards_generated', 0)} new cards")
    else:
        print(f"\n❌ Failed to reprocess: {result.get('reason', 'Unknown error')}")
        sys.exit(1)


def cmd_delete(args):
    """Delete cards by source, topic, or card ID."""
    from anki_delete import delete_cards_from_anki

    config = get_config()
    db = CardDatabase(config.database_path)

    cards_to_delete = []

    if args.source:
        cards_to_delete = db.get_cards_by_source(args.source)
        print(f"📋 Found {len(cards_to_delete)} cards from source: {args.source}")
    elif args.topic:
        cards_to_delete = db.get_cards_by_topic(args.topic)
        print(f"📋 Found {len(cards_to_delete)} cards with topic: {args.topic}")
    elif args.card_id:
        for card_id in args.card_id:
            card = db.get_card_by_id(card_id)
            if card:
                cards_to_delete.append(card)
        print(f"📋 Found {len(cards_to_delete)} card(s) to delete")
    else:
        print("❌ Must specify --source, --topic, or --card-id")
        sys.exit(1)

    if not cards_to_delete:
        print("No cards found to delete.")
        sys.exit(0)

    # Show cards
    if len(cards_to_delete) <= 10:
        for card in cards_to_delete:
            print(f"  - {card['front_text'][:60]}...")

    # Confirm
    if not args.force:
        confirm = input(f"\nDelete {len(cards_to_delete)} card(s)? (y/N): ")
        if confirm.lower() != 'y':
            print("Cancelled.")
            sys.exit(0)

    # Delete from Anki
    note_ids = [card['note_id'] for card in cards_to_delete]
    deleted_from_anki = delete_cards_from_anki(note_ids, config.anki_connect_url)
    print(f"🗑️  Deleted {deleted_from_anki} cards from Anki")

    # Delete from database
    if args.source:
        db.delete_cards_by_source(args.source)
    elif args.topic:
        db.delete_cards_by_topic(args.topic)
    elif args.card_id:
        db.delete_cards_by_id(note_ids)

    print(f"✅ Deleted {len(cards_to_delete)} cards from database")


def cmd_list(args):
    """List processed files."""
    config = get_config()
    db = CardDatabase(config.database_path)

    if args.status:
        files = db.get_files_by_status(args.status)
    else:
        files = db.get_all_files()

    if not files:
        print("No files processed yet.")
        return

    # Prepare table
    headers = ["File", "Topic", "Status", "Cards", "Processed"]
    rows = []

    for file_info in files:
        rows.append([
            file_info['file_path'],
            file_info['topic'] or '-',
            file_info['status'],
            file_info['cards_count'] or 0,
            file_info['processed_at'][:19] if file_info['processed_at'] else '-'
        ])

    print(f"\n📚 Processed Files ({len(files)} total)\n")
    print(tabulate(rows, headers=headers, tablefmt="simple"))


def cmd_status(args):
    """Show configuration and database statistics."""
    config = get_config()
    db = CardDatabase(config.database_path)

    print("\n🔧 Configuration")
    print(f"  Config file: {config.config_path}")
    print(f"  API Key: {'✅ Set' if config.anthropic_api_key else '❌ Not set'}")
    print(f"  Images folder: {config.images_folder}")
    print(f"  Anki deck: {config.anki_deck_name}")
    print(f"  Claude model: {config.claude_model}")
    print(f"  Max cards per document: {config.max_cards_per_image}")
    print(f"  Database: {config.database_path}")

    stats = db.get_stats()
    print("\n📊 Statistics")
    print(f"  Total cards: {stats['total_cards']}")
    print(f"  Total sources: {stats['total_sources']}")

    if stats['by_topic']:
        print("\n  Cards by topic:")
        for topic, count in stats['by_topic'].items():
            print(f"    {topic}: {count}")

    # File status breakdown
    processed = len(db.get_files_by_status('processed'))
    failed = len(db.get_files_by_status('failed'))
    processing = len(db.get_files_by_status('processing'))

    print(f"\n  Files processed: {processed}")
    if failed > 0:
        print(f"  Files failed: {failed}")
    if processing > 0:
        print(f"  Files processing: {processing}")

    print()


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="SmartCards - AI-powered flashcard generator for Anki",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  smartcards init                          # Configure API key and settings
  smartcards watch                         # Watch folder for new files
  smartcards process file.pdf              # Process a specific file
  smartcards reprocess file.pdf            # Regenerate cards from file
  smartcards delete --source file.pdf      # Delete cards from a file
  smartcards delete --topic machine-learning  # Delete cards by topic
  smartcards list                          # List processed files
  smartcards status                        # Show configuration and stats
        """
    )

    parser.add_argument('-v', '--verbose', action='store_true', help='Verbose output')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # init command
    parser_init = subparsers.add_parser('init', help='Configure API key and settings')
    parser_init.set_defaults(func=cmd_init)

    # watch command
    parser_watch = subparsers.add_parser('watch', help='Watch folder for new files')
    parser_watch.set_defaults(func=cmd_watch)

    # process command
    parser_process = subparsers.add_parser('process', help='Process a specific file')
    parser_process.add_argument('file', help='File to process')
    parser_process.add_argument('-f', '--force', action='store_true', help='Force reprocessing even if already processed')
    parser_process.set_defaults(func=cmd_process)

    # reprocess command
    parser_reprocess = subparsers.add_parser('reprocess', help='Delete old cards and reprocess file')
    parser_reprocess.add_argument('file', help='File to reprocess')
    parser_reprocess.add_argument('-y', '--yes', action='store_true', help='Skip confirmation')
    parser_reprocess.set_defaults(func=cmd_reprocess)

    # delete command
    parser_delete = subparsers.add_parser('delete', help='Delete cards')
    delete_group = parser_delete.add_mutually_exclusive_group(required=True)
    delete_group.add_argument('--source', help='Delete cards from this source file')
    delete_group.add_argument('--topic', help='Delete cards with this topic')
    delete_group.add_argument('--card-id', nargs='+', type=int, help='Delete specific card IDs')
    parser_delete.add_argument('-f', '--force', action='store_true', help='Skip confirmation')
    parser_delete.set_defaults(func=cmd_delete)

    # list command
    parser_list = subparsers.add_parser('list', help='List processed files')
    parser_list.add_argument('--status', choices=['processed', 'failed', 'processing'], help='Filter by status')
    parser_list.set_defaults(func=cmd_list)

    # status command
    parser_status = subparsers.add_parser('status', help='Show configuration and statistics')
    parser_status.set_defaults(func=cmd_status)

    args = parser.parse_args()

    # Setup logging
    setup_logging(args.verbose)

    # Show help if no command specified
    if not args.command:
        parser.print_help()
        sys.exit(0)

    # Run command
    try:
        args.func(args)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=args.verbose)
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
