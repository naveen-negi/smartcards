import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# Default configuration directory
CONFIG_DIR = Path.home() / ".smartcards"
CONFIG_FILE = CONFIG_DIR / "config.json"

# Old directory for migration
OLD_CONFIG_DIR = Path.home() / ".anki-ml"

# Sensible defaults
DEFAULT_CONFIG = {
    "anthropic_api_key": "",
    "claude_model": "claude-3-5-sonnet-20241022",
    "images_folder": str(Path.home() / "Documents" / "smartcards-images"),
    "anki_deck_name": "Book Notes",
    "anki_connect_url": "http://localhost:8765",
    "max_cards_per_image": 5,
    "database_path": str(CONFIG_DIR / "cards.db"),
}


class UserConfig:
    """Manages user configuration stored in ~/.smartcards/config.json"""

    def __init__(self, config_path: Path = CONFIG_FILE):
        # Migrate from old location if needed
        self._migrate_from_old_location()

        self.config_path = config_path
        self.config_dir = config_path.parent
        self._config: Dict[str, Any] = {}
        self._ensure_config_dir()

    def _ensure_config_dir(self):
        """Ensure the config directory exists."""
        self.config_dir.mkdir(parents=True, exist_ok=True)

    def _migrate_from_old_location(self):
        """Migrate from old ~/.anki-ml/ directory to ~/.smartcards/"""
        if OLD_CONFIG_DIR.exists() and not CONFIG_DIR.exists():
            import shutil
            logger.info(f"Migrating configuration from {OLD_CONFIG_DIR} to {CONFIG_DIR}")
            print(f"🔄 Migrating from old location...")
            print(f"   {OLD_CONFIG_DIR} → {CONFIG_DIR}")

            try:
                # Move the entire directory
                shutil.move(str(OLD_CONFIG_DIR), str(CONFIG_DIR))
                logger.info("Migration completed successfully")
                print("   ✅ Migration completed!")

                # Fix the database path in the config if it points to old location
                config_file = CONFIG_DIR / "config.json"
                if config_file.exists():
                    import json
                    with open(config_file, 'r') as f:
                        config_data = json.load(f)

                    # Update database path if it still points to old location
                    if config_data.get("database_path", "").startswith(str(OLD_CONFIG_DIR)):
                        config_data["database_path"] = str(CONFIG_DIR / "cards.db")
                        with open(config_file, 'w') as f:
                            json.dump(config_data, f, indent=2)
                        logger.info("Updated database path in config")
                        print("   ✓ Updated database path")

            except Exception as e:
                logger.error(f"Error during migration: {e}")
                print(f"   ⚠️  Migration failed: {e}")
                print("   You may need to manually move your config directory")

    def load(self) -> Dict[str, Any]:
        """
        Load configuration from file. Returns defaults if file doesn't exist.
        Also attempts to migrate from .env file if config.json doesn't exist.
        """
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    self._config = {**DEFAULT_CONFIG, **json.load(f)}
                logger.info(f"Loaded config from {self.config_path}")
            except Exception as e:
                logger.error(f"Error loading config: {e}, using defaults")
                self._config = DEFAULT_CONFIG.copy()
        else:
            # Try to migrate from .env file
            self._config = self._migrate_from_env()

        return self._config

    def _migrate_from_env(self) -> Dict[str, Any]:
        """Attempt to migrate settings from .env file if it exists."""
        env_file = Path(".env")
        config = DEFAULT_CONFIG.copy()

        if env_file.exists():
            logger.info("Found .env file, migrating settings...")
            try:
                from dotenv import dotenv_values
                env_vars = dotenv_values(env_file)

                # Map env variables to config keys
                if "ANTHROPIC_API_KEY" in env_vars:
                    config["anthropic_api_key"] = env_vars["ANTHROPIC_API_KEY"]
                if "CLAUDE_MODEL" in env_vars:
                    config["claude_model"] = env_vars["CLAUDE_MODEL"]
                if "IMAGES_FOLDER" in env_vars:
                    config["images_folder"] = env_vars["IMAGES_FOLDER"]
                if "ANKI_DECK_NAME" in env_vars:
                    config["anki_deck_name"] = env_vars["ANKI_DECK_NAME"]
                if "ANKI_CONNECT_URL" in env_vars:
                    config["anki_connect_url"] = env_vars["ANKI_CONNECT_URL"]
                if "MAX_CARDS_PER_IMAGE" in env_vars:
                    config["max_cards_per_image"] = int(env_vars["MAX_CARDS_PER_IMAGE"])

                # Save migrated config
                self.save(config)
                logger.info("Successfully migrated settings from .env")
            except Exception as e:
                logger.warning(f"Could not migrate from .env: {e}")

        return config

    def save(self, config: Optional[Dict[str, Any]] = None):
        """Save configuration to file."""
        if config is not None:
            self._config = config

        try:
            with open(self.config_path, 'w') as f:
                json.dump(self._config, f, indent=2)
            logger.info(f"Saved config to {self.config_path}")
        except Exception as e:
            logger.error(f"Error saving config: {e}")
            raise

    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        return self._config.get(key, default)

    def set(self, key: str, value: Any):
        """Set a configuration value and save."""
        self._config[key] = value
        self.save()

    def is_configured(self) -> bool:
        """Check if the application is properly configured (has API key)."""
        return bool(self._config.get("anthropic_api_key"))

    def get_all(self) -> Dict[str, Any]:
        """Get all configuration values."""
        return self._config.copy()

    def reset_to_defaults(self):
        """Reset configuration to defaults."""
        self._config = DEFAULT_CONFIG.copy()
        self.save()
        logger.info("Reset configuration to defaults")

    # Convenience property accessors
    @property
    def anthropic_api_key(self) -> str:
        return self._config.get("anthropic_api_key", "")

    @property
    def claude_model(self) -> str:
        return self._config.get("claude_model", DEFAULT_CONFIG["claude_model"])

    @property
    def images_folder(self) -> Path:
        return Path(self._config.get("images_folder", DEFAULT_CONFIG["images_folder"]))

    @property
    def anki_deck_name(self) -> str:
        return self._config.get("anki_deck_name", DEFAULT_CONFIG["anki_deck_name"])

    @property
    def anki_connect_url(self) -> str:
        return self._config.get("anki_connect_url", DEFAULT_CONFIG["anki_connect_url"])

    @property
    def max_cards_per_image(self) -> int:
        return self._config.get("max_cards_per_image", DEFAULT_CONFIG["max_cards_per_image"])

    @property
    def database_path(self) -> Path:
        return Path(self._config.get("database_path", DEFAULT_CONFIG["database_path"]))


# Global config instance
_config_instance: Optional[UserConfig] = None


def get_config() -> UserConfig:
    """Get the global config instance."""
    global _config_instance
    if _config_instance is None:
        _config_instance = UserConfig()
        _config_instance.load()
    return _config_instance


def init_config_interactive():
    """Initialize configuration interactively (for CLI init command)."""
    import getpass

    config = get_config()
    print("\n🔧 SmartCards Configuration\n")

    # API Key
    current_key = config.anthropic_api_key
    if current_key:
        print(f"Current API key: {current_key[:8]}...{current_key[-4:]}")
        update = input("Update API key? (y/N): ").lower() == 'y'
    else:
        update = True

    if update:
        api_key = getpass.getpass("Enter your Anthropic API key: ").strip()
        if api_key:
            config.set("anthropic_api_key", api_key)

    # Images folder
    current_folder = config.images_folder
    print(f"\nCurrent images folder: {current_folder}")
    new_folder = input(f"Images folder path (press Enter to keep current): ").strip()
    if new_folder:
        config.set("images_folder", new_folder)

    # Deck name
    current_deck = config.anki_deck_name
    print(f"\nCurrent Anki deck: {current_deck}")
    new_deck = input("Deck name (press Enter to keep current): ").strip()
    if new_deck:
        config.set("anki_deck_name", new_deck)

    # Claude model
    current_model = config.claude_model
    print(f"\nCurrent Claude model: {current_model}")
    print("Available models:")
    print("  1. claude-3-5-sonnet-20241022 (recommended)")
    print("  2. claude-3-opus-20240229")
    print("  3. claude-3-haiku-20240307")
    model_choice = input("Choose model (1-3, or press Enter to keep current): ").strip()
    if model_choice == "2":
        config.set("claude_model", "claude-3-opus-20240229")
    elif model_choice == "3":
        config.set("claude_model", "claude-3-haiku-20240307")

    # Max cards
    current_max = config.max_cards_per_image
    print(f"\nCurrent max cards per document: {current_max}")
    new_max = input("Max cards (3-5 recommended, press Enter to keep current): ").strip()
    if new_max and new_max.isdigit():
        config.set("max_cards_per_image", int(new_max))

    print(f"\n✅ Configuration saved to {config.config_path}")
    print("\nYou can now run:")
    print("  smartcards watch    - Watch folder for new files")
    print("  smartcards process <file> - Process a specific file")
    print("  smartcards list     - View processed files")
