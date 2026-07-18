"""
Application configuration module.
Loads environment variables and defines global paths and settings.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory of the project
BASE_DIR: Path = Path(__file__).resolve().parent

# Directory paths
UPLOADS_DIR: Path = BASE_DIR / "uploads"
REPORTS_DIR: Path = BASE_DIR / "reports"
TEMP_AUDIO_DIR: Path = BASE_DIR / "temp_audio"
ASSETS_DIR: Path = BASE_DIR / "assets"

# Ensure required directories exist at startup
for directory in (UPLOADS_DIR, REPORTS_DIR, TEMP_AUDIO_DIR, ASSETS_DIR):
    directory.mkdir(parents=True, exist_ok=True)

# API Keys
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

# Gemini model configuration (gemini-1.5-flash is deprecated — use current models)
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Fallback models tried automatically if the primary model returns 404
GEMINI_FALLBACK_MODELS: list[str] = [
    "gemini-2.5-flash",
    "gemini-3.5-flash",
    "gemini-flash-latest",
    "gemini-2.5-flash-lite",
    "gemini-1.5-flash-latest",
]

# Whisper model size (tiny, base, small, medium, large)
WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")

# Interview settings
TOTAL_QUESTIONS: int = 5

# Score weights for overall calculation (must sum to 1.0)
SCORE_WEIGHTS: dict[str, float] = {
    "communication": 0.15,
    "technical_knowledge": 0.25,
    "grammar": 0.10,
    "semantic_similarity": 0.15,
    "keyword_coverage": 0.15,
    "vocabulary": 0.10,
    "confidence": 0.05,
    "fluency": 0.05,
}

# Streamlit page configuration defaults
PAGE_TITLE: str = "InterVue AI"
PAGE_ICON: str = "🎯"
LAYOUT: str = "wide"
