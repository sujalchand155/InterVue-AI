"""
Resume text extraction module using PyMuPDF.
Handles PDF parsing and raw text extraction from uploaded resumes.
"""

import logging
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class ResumeParser:
    """
    Parses resume PDF files and extracts raw text content.
    Uses PyMuPDF (fitz) for reliable PDF text extraction.
    """

    SUPPORTED_EXTENSIONS: set[str] = {".pdf"}

    def __init__(self) -> None:
        """Initialize the resume parser."""
        self._last_file_path: Optional[Path] = None
        self._extracted_text: str = ""

    @property
    def extracted_text(self) -> str:
        """Return the last extracted text."""
        return self._extracted_text

    @property
    def last_file_path(self) -> Optional[Path]:
        """Return the path of the last parsed file."""
        return self._last_file_path

    def validate_file(self, file_path: Path) -> bool:
        """
        Validate that the file exists and has a supported extension.

        Args:
            file_path: Path to the resume file.

        Returns:
            True if valid, False otherwise.
        """
        if not file_path.exists():
            logger.error("File does not exist: %s", file_path)
            return False

        if file_path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
            logger.error("Unsupported file type: %s", file_path.suffix)
            return False

        return True

    def parse(self, file_path: Path) -> str:
        """
        Extract text content from a resume PDF file.

        Args:
            file_path: Path to the PDF resume.

        Returns:
            Extracted text as a single string.

        Raises:
            FileNotFoundError: If file does not exist.
            ValueError: If file type is unsupported or extraction fails.
        """
        if not self.validate_file(file_path):
            raise ValueError(f"Invalid resume file: {file_path}")

        try:
            text_parts: list[str] = []

            with fitz.open(str(file_path)) as document:
                for page_num in range(len(document)):
                    page = document[page_num]
                    page_text = page.get_text("text")
                    if page_text.strip():
                        text_parts.append(page_text)

            self._extracted_text = "\n".join(text_parts).strip()
            self._last_file_path = file_path

            if not self._extracted_text:
                raise ValueError("No text could be extracted from the PDF")

            logger.info(
                "Extracted %d characters from %s",
                len(self._extracted_text),
                file_path.name,
            )
            return self._extracted_text

        except fitz.FileDataError as exc:
            logger.error("Corrupted PDF file: %s", exc)
            raise ValueError(f"Corrupted or invalid PDF: {exc}") from exc
        except Exception as exc:
            logger.error("PDF parsing failed: %s", exc)
            raise ValueError(f"Failed to parse resume: {exc}") from exc

    def get_page_count(self, file_path: Path) -> int:
        """Return the number of pages in the PDF."""
        try:
            with fitz.open(str(file_path)) as document:
                return len(document)
        except Exception as exc:
            logger.error("Could not get page count: %s", exc)
            return 0
