# SmartCards - AI-Powered Anki Flashcard Generator

An intelligent CLI tool that automatically generates and imports high-quality Anki flashcards from any learning material using AI vision (Claude).

## Features

- 📸 **Image & PDF Analysis**: Uses Claude Vision API to understand book content
- 🧠 **Expert Card Generation**: Uses Andy Matuschak's spaced repetition principles
- 🎯 **Quality Over Quantity**: Generates 3-5 high-impact cards per document
- 🗄️ **Database Tracking**: Never reprocess the same file twice
- 🔄 **Easy Reprocessing**: Delete old cards and regenerate with one command
- 📦 **Installable CLI**: Install with pip, use from anywhere
- ⚡ **Real-time or Manual**: Watch folders or process files on demand
- ✏️ **Customizable Prompts**: Edit the card generation prompt to match your learning style

## How It Works

1. **Install**: Install the CLI tool with pip
2. **Configure**: Run `smartcards init` to set up your Anthropic API key
3. **Organize by topic**: Create folders for each topic (e.g., `machine-learning/`, `system-design/`)
4. **Add content**: Drop book images or PDFs into topic folders
5. **Process**: Run `smartcards watch` to automatically process new files, or `smartcards process <file>` for manual control
6. **AI analysis**: Claude Vision analyzes entire documents (all PDF pages together) using Andy Matuschak's principles
7. **Card generation**: 3-5 high-impact flashcards per document that distill the essence
8. **Auto-tagging**: Cards automatically tagged with the topic folder name
9. **Database tracking**: Files marked as processed to prevent duplicates
10. **Manage**: Use CLI commands to list, reprocess, or delete cards

### Card Quality Principles

Cards are generated following Andy Matuschak's research-backed principles:
- **Focused**: Each card targets ONE specific concept
- **Precise**: Questions are unambiguous
- **Tractable**: Designed for 90%+ accuracy (not trivial, not impossible)
- **Effortful**: Requires actual memory retrieval, not pattern matching
- **Atomic**: Complex ideas broken into digestible pieces

This ensures your cards are effective for long-term retention, not just short-term memorization.

## Prerequisites

1. **Anki Desktop**: Download from [apps.ankiweb.net](https://apps.ankiweb.net)
2. **AnkiConnect Addon**:
   - Open Anki → Tools → Add-ons → Get Add-ons
   - Enter code: `2055492159`
   - Restart Anki
3. **Anthropic API Key**: Get from [console.anthropic.com](https://console.anthropic.com)
4. **Python 3.8+**: Download from [python.org](https://www.python.org)

## Installation

### Option 1: Install with pip (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/smartcards.git
cd smartcards

# Install the package
pip install .

# Or install in development mode
pip install -e .
```

### Option 2: Install from source

```bash
# Clone the repository
git clone https://github.com/yourusername/smartcards.git
cd smartcards

# Install dependencies
pip install -r requirements.txt
```

### Additional Requirements

**For PDF support**, install Poppler (required for pdf2image):

```bash
# macOS
brew install poppler

# Ubuntu/Debian
sudo apt-get install poppler-utils

# Windows
# Download from: https://blog.alivate.com.au/poppler-windows/
```

### Initial Configuration

After installation, configure your API key:

```bash
smartcards init
```

This will prompt you to enter:
- Anthropic API key (required)
- Images folder path (default: `~/Documents/smartcards-images`)
- Anki deck name (default: "Book Notes")
- Claude model (default: claude-3-5-sonnet-20241022)
- Max cards per document (default: 5)

Your configuration is saved in `~/.smartcards/config.json` and can be updated anytime by running `smartcards init` again.

## Usage

### CLI Commands

SmartCards provides several commands for managing your flashcard generation:

#### Initialize Configuration

```bash
smartcards init
```

Sets up or updates your configuration (API key, folders, settings).

#### Watch for New Files

```bash
smartcards watch
```

Continuously watches your images folder for new files and processes them automatically.
- Processes only new files (skips already-processed ones)
- Press `Ctrl+C` to stop

#### Process a Specific File

```bash
smartcards process path/to/file.pdf
smartcards process --force file.pdf  # Force reprocess even if already done
```

Process a single file manually.

#### Reprocess a File

```bash
smartcards reprocess path/to/file.pdf
smartcards reprocess -y file.pdf  # Skip confirmation
```

Delete old cards from a file and generate new ones. Useful when you want fresh cards with updated prompts.

#### Delete Cards

```bash
# Delete all cards from a specific file
smartcards delete --source "machine-learning/ml-book.pdf"

# Delete all cards with a topic tag
smartcards delete --topic machine-learning

# Delete specific cards by ID
smartcards delete --card-id 1234567890 9876543210

# Skip confirmation
smartcards delete --source file.pdf --force
```

#### List Processed Files

```bash
# List all processed files
smartcards list

# Filter by status
smartcards list --status processed
smartcards list --status failed
```

Shows all files that have been processed with their status, topic, card count, and timestamp.

#### Show Status

```bash
smartcards status
```

Displays:
- Current configuration
- Database statistics
- Total cards and sources
- Cards per topic breakdown

### Quick Start Example

```bash
# 1. Configure
smartcards init

# 2. Create topic folders
mkdir -p ~/Documents/smartcards-images/machine-learning
mkdir -p ~/Documents/smartcards-images/system-design

# 3. Add your PDFs/images to topic folders

# 4. Process them
smartcards watch  # Auto-process new files
# OR
smartcards process ~/Documents/smartcards-images/machine-learning/textbook.pdf

# 5. View what was processed
smartcards list

# 6. Regenerate if needed
smartcards reprocess ~/Documents/smartcards-images/machine-learning/textbook.pdf
```

## Managing Cards

### Card Tracking

SmartCards automatically tracks all generated cards in a SQLite database located at `~/.smartcards/cards.db`. This enables:

- ✅ Automatic duplicate prevention (same file won't be processed twice)
- 🔄 Easy reprocessing of files
- 🗑️ Bulk deletion by source or topic
- 📊 Statistics and insights

### Database Location

- **Config**: `~/.smartcards/config.json`
- **Database**: `~/.smartcards/cards.db`
- **Logs**: `smartcards.log` (in working directory)

All commands use the database automatically - no manual database management needed!

## Folder Structure

### Installation Directory

```
smartcards/  (installation directory)
├── cli.py                    # Main CLI entry point
├── user_config.py            # Configuration management
├── card_database.py          # Database operations
├── processor.py              # File processing logic
├── claude_vision.py          # Claude API integration
├── anki_connect.py           # AnkiConnect integration
├── anki_delete.py            # Card deletion
├── pdf_processor.py          # PDF handling
├── prompts/
│   └── anki_prompt.txt      # Customizable card generation prompt
├── setup.py                  # Package installation
├── requirements.txt          # Dependencies
└── README.md
```

### User Directory

```
~/.smartcards/
├── config.json               # Your configuration (API key, settings)
└── cards.db                  # Database tracking processed files & cards
```

### Images Folder (Configurable)

Default: `~/Documents/smartcards-images/`

```
smartcards-images/
├── machine-learning/         # Topic folder → cards tagged "machine-learning"
│   ├── ml-textbook.pdf
│   └── deep-learning.pdf
├── system-design/            # Topic folder → cards tagged "system-design"
│   └── design-patterns.pdf
└── ...                       # Create more topic folders as needed
```

**Key Points:**
- Files stay in place (not moved after processing)
- Database tracks which files are processed
- Each subfolder becomes a topic tag in Anki
- Files in root folder get tagged as "general"

## Configuration

Configuration is stored in `~/.smartcards/config.json` and can be managed with:

```bash
smartcards init  # Interactive configuration setup
```

### Configuration Options

| Setting | Default | Description |
|---------|---------|-------------|
| `anthropic_api_key` | - | Your Claude API key (required) |
| `images_folder` | `~/Documents/smartcards-images` | Folder to watch for images |
| `anki_deck_name` | `Book Notes` | Anki deck to import cards into |
| `anki_connect_url` | `http://localhost:8765` | AnkiConnect URL |
| `claude_model` | `claude-3-5-sonnet-20241022` | Claude model to use |
| `max_cards_per_image` | `5` | Maximum cards per document |
| `database_path` | `~/.smartcards/cards.db` | SQLite database location |

### Manual Configuration

You can also directly edit `~/.smartcards/config.json`:

```json
{
  "anthropic_api_key": "sk-ant-...",
  "images_folder": "/Users/you/Documents/smartcards-images",
  "anki_deck_name": "Book Notes",
  "anki_connect_url": "http://localhost:8765",
  "claude_model": "claude-3-5-sonnet-20241022",
  "max_cards_per_image": 5,
  "database_path": "/Users/you/.smartcards/cards.db"
}
```

### Using Cloud Storage

Point `images_folder` to any folder, including cloud storage:

```json
{
  "images_folder": "/Users/you/Library/Mobile Documents/com~apple~CloudDocs/Anki",
  ...
}
```

Or during `smartcards init`, enter the cloud path when prompted.

Benefits:
- ☁️ Sync files across devices
- 📱 Add files from mobile apps
- 👥 Share folders with collaborators

## Card Generation

### Card Type

SmartCards generates **Basic (Q&A) cards only**:
- **Front**: Focused question or prompt
- **Back**: Comprehensive answer or explanation

### Quality Principles

Each card follows Andy Matuschak's principles:
- 🎯 **One concept per card**: Atomic, focused learning
- 🔍 **Precise questions**: Unambiguous about what's being asked
- ✅ **Tractable**: Designed for 90%+ accuracy (not trivial, not impossible)
- 🧠 **Requires retrieval**: Not pattern matching or trivial inference
- 📚 **Connects ideas**: Links concepts rather than isolated facts

### Quantity

- **3-5 cards per document** (maximum)
- Emphasis on quality over quantity
- Distills the essence of the material
- Longer, detailed answers are encouraged for clarity

## Supported Formats

### Images
- JPEG/JPG
- PNG
- GIF
- WebP
- HEIC (iPhone photos - automatically converted)

### Documents
- PDF (multi-page support - all pages analyzed together as one document)

## Troubleshooting

### "Could not connect to AnkiConnect"
- Ensure Anki is running
- Verify AnkiConnect addon is installed (code: 2055492159)
- Check that AnkiConnect is not blocked by firewall

### "No cards generated"
- Image may have low quality or unclear text
- Try taking a clearer photo or screenshot
- Check logs in `smartcards.log` for details

### Cards not appearing in Anki
- Check the deck name with `smartcards status`
- Look in Anki's browser for topic tags (e.g., "machine-learning")
- Check `smartcards.log` for error messages

### API Rate Limits
- Claude API has rate limits based on your plan
- If processing many images, add delays or batch process
- Check your API usage at console.anthropic.com

## Cost Considerations

Claude Vision API costs approximately:
- Claude 3.5 Sonnet: ~$3 per 1000 images (varies by image size)
- Check current pricing at [anthropic.com/pricing](https://www.anthropic.com/pricing)

## Tips for Best Results

1. **Image Quality**: Use clear, well-lit images with readable text
2. **Content Focus**: Capture specific concepts rather than full pages
3. **Review Cards**: Periodically review generated cards in Anki
4. **Batch Processing**: Process similar content together for consistency
5. **Deck Organization**: Use different deck names for different subjects

## Customizing Card Generation

The prompt used to generate cards is stored in `prompts/anki_prompt.txt` and follows Andy Matuschak's principles.

### How to Customize

1. Locate the prompts folder in the installation directory
2. Edit `prompts/anki_prompt.txt`
3. Reprocess files to use the updated prompt: `smartcards reprocess <file>`

### Customization Ideas

- Add domain-specific instructions (e.g., "Focus on medical terminology")
- Adjust the style of questions (more Socratic, more direct, etc.)
- Add personal context about your learning goals
- Change emphasis on certain types of knowledge

### Built-in Safeguards

The prompt is designed to avoid common pitfalls:
- ❌ No binary yes/no questions
- ❌ No pattern-matching cues
- ❌ No overly complex or provincial cards
- ✅ Focused on genuine understanding and retrieval

## Development

### Running in Development Mode

```bash
# Install in editable mode
pip install -e .

# Use the CLI commands
smartcards init
smartcards watch -v  # Verbose output for debugging

# Or run directly
python cli.py watch -v
```

### Testing Changes

After modifying code, test with a sample file:

```bash
smartcards process path/to/test.pdf -v
```

### Database Reset

To reset your database for testing:

```bash
rm ~/.smartcards/cards.db
# Database will be recreated on next run
```

## License

MIT

## Contributing

Contributions welcome! Please open an issue or submit a pull request.

## Acknowledgments

- Built with [Anthropic Claude](https://www.anthropic.com/claude)
- Uses [AnkiConnect](https://foosoft.net/projects/anki-connect/) by FooSoft
- Powered by [Watchdog](https://github.com/gorakhargosh/watchdog) for file monitoring
