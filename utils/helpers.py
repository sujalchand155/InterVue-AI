"""
Utility helper functions used across the application.
"""

import json
import logging
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import streamlit as st

# Configure module-level logger
logger = logging.getLogger(__name__)


def setup_logging(level: int = logging.INFO) -> None:
    """Configure application-wide logging."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def generate_unique_id() -> str:
    """Generate a unique identifier for sessions and files."""
    return str(uuid.uuid4())[:8]


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename by removing unsafe characters."""
    safe_name = re.sub(r"[^\w\s\-_.]", "", filename)
    return safe_name.replace(" ", "_")


def save_uploaded_file(uploaded_file: Any, upload_dir: Path) -> Path:
    """
    Save an uploaded Streamlit file to the uploads directory.

    Args:
        uploaded_file: Streamlit UploadedFile object.
        upload_dir: Target directory path.

    Returns:
        Path to the saved file.

    Raises:
        IOError: If file cannot be written.
    """
    try:
        safe_name = sanitize_filename(uploaded_file.name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = upload_dir / f"{timestamp}_{safe_name}"

        with open(file_path, "wb") as file_handle:
            file_handle.write(uploaded_file.getbuffer())

        logger.info("Saved uploaded file: %s", file_path)
        return file_path

    except Exception as exc:
        logger.error("Failed to save uploaded file: %s", exc)
        raise IOError(f"Could not save file: {exc}") from exc


def parse_json_response(text: str) -> dict[str, Any]:
    """
    Parse JSON from LLM response, handling markdown code blocks.

    Args:
        text: Raw text response from LLM.

    Returns:
        Parsed dictionary.

    Raises:
        ValueError: If JSON cannot be parsed.
    """
    cleaned = text.strip()

    # Remove markdown code fences if present
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first line (```json) and last line (```)
        lines = [line for line in lines if not line.strip().startswith("```")]
        cleaned = "\n".join(lines)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        # Attempt to extract JSON object from mixed text
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
        raise ValueError(f"Failed to parse JSON response: {exc}") from exc


def get_score_badge_class(score: float) -> str:
    """Return CSS class for score badge based on score value."""
    if score >= 80:
        return "score-excellent"
    if score >= 60:
        return "score-good"
    if score >= 40:
        return "score-average"
    return "score-poor"


def get_score_label(score: float) -> str:
    """Return human-readable label for a score."""
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Average"
    return "Needs Improvement"


def init_session_state() -> None:
    """Initialize Streamlit session state with default values."""
    defaults: dict[str, Any] = {
        "session_id": generate_unique_id(),
        "resume_data": None,
        "structured_resume": None,
        "role": None,
        "difficulty": None,
        "questions": [],
        "current_question_index": 0,
        "answers": [],
        "evaluations": [],
        "interview_started": False,
        "interview_complete": False,
        "final_scores": None,
        "report_path": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def clean_temp_files(directory: Path, max_age_hours: int = 24) -> None:
    """Remove temporary files older than specified hours."""
    try:
        cutoff = datetime.now().timestamp() - (max_age_hours * 3600)
        for file_path in directory.glob("*"):
            if file_path.is_file() and file_path.stat().st_mtime < cutoff:
                file_path.unlink()
                logger.debug("Removed old temp file: %s", file_path)
    except Exception as exc:
        logger.warning("Error cleaning temp files: %s", exc)


def truncate_text(text: str, max_length: int = 200) -> str:
    """Truncate text to maximum length with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."
