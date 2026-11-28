"""Science of Reading Atlas pipeline package."""

from pathlib import Path

from dotenv import load_dotenv

# Load settings from the project's .env (gitignored). Shell variables take precedence.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")
