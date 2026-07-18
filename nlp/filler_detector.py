"""
Filler word detection module using NLTK.
Analyzes fluency by detecting filler words and speech patterns.
"""

import logging
import re
from dataclasses import dataclass

import nltk
from nltk.tokenize import word_tokenize

from utils.constants import FILLER_WORDS

logger = logging.getLogger(__name__)


@dataclass
class FillerResult:
    """Result of filler word and fluency analysis."""

    fluency_score: float  # 0-100
    confidence_score: float  # 0-100 (estimated)
    filler_count: int
    filler_words_found: list[str]
    word_count: int
    filler_ratio: float

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "fluency_score": self.fluency_score,
            "confidence_score": self.confidence_score,
            "filler_count": self.filler_count,
            "filler_words_found": self.filler_words_found,
            "word_count": self.word_count,
            "filler_ratio": self.filler_ratio,
        }


class FillerDetector:
    """
    Detects filler words and estimates fluency/confidence
    from transcribed interview answers using NLTK.
    """

    def __init__(self) -> None:
        """Initialize filler detector and ensure NLTK data is available."""
        self._nltk_ready = False

    def _ensure_nltk_data(self) -> None:
        """Download required NLTK data if not present."""
        if self._nltk_ready:
            return

        try:
            nltk.data.find("tokenizers/punkt")
        except LookupError:
            nltk.download("punkt", quiet=True)

        try:
            nltk.data.find("tokenizers/punkt_tab")
        except LookupError:
            nltk.download("punkt_tab", quiet=True)

        self._nltk_ready = True

    def analyze(self, text: str) -> FillerResult:
        """
        Analyze filler words and estimate fluency/confidence.

        Args:
            text: Transcribed answer text.

        Returns:
            FillerResult with fluency and confidence scores.
        """
        if not text or not text.strip():
            return FillerResult(
                fluency_score=0.0,
                confidence_score=0.0,
                filler_count=0,
                filler_words_found=[],
                word_count=0,
                filler_ratio=0.0,
            )

        self._ensure_nltk_data()

        try:
            text_lower = text.lower()
            tokens = word_tokenize(text_lower)
            word_count = len(tokens)

            if word_count == 0:
                return FillerResult(
                    fluency_score=0.0,
                    confidence_score=0.0,
                    filler_count=0,
                    filler_words_found=[],
                    word_count=0,
                    filler_ratio=0.0,
                )

            # Detect filler words (single and multi-word)
            found_fillers: list[str] = []
            filler_count = 0

            # Check multi-word fillers first
            for filler in sorted(FILLER_WORDS, key=len, reverse=True):
                if " " in filler:
                    count = text_lower.count(filler)
                    if count > 0:
                        found_fillers.extend([filler] * count)
                        filler_count += count

            # Check single-word fillers in tokens
            single_fillers = [f for f in FILLER_WORDS if " " not in f]
            for token in tokens:
                if token in single_fillers:
                    found_fillers.append(token)
                    filler_count += 1

            filler_ratio = filler_count / word_count if word_count else 0

            # Fluency score: penalize high filler ratio
            # Ideal filler ratio is < 3%
            fluency_penalty = min(filler_ratio * 500, 70)
            fluency_score = max(100.0 - fluency_penalty, 30.0)

            # Confidence estimation based on:
            # - Low filler usage (40%)
            # - Adequate response length (30%)
            # - Sentence structure (30%)
            length_score = min(word_count / 50 * 100, 100)  # 50 words = full score

            # Check for complete sentences
            sentences = re.split(r"[.!?]+", text)
            complete_sentences = sum(1 for s in sentences if len(s.split()) > 3)
            structure_score = min(complete_sentences / 3 * 100, 100)

            filler_confidence = max(100.0 - filler_ratio * 400, 20.0)
            confidence_score = (
                filler_confidence * 0.4
                + length_score * 0.3
                + structure_score * 0.3
            )

            return FillerResult(
                fluency_score=round(fluency_score, 2),
                confidence_score=round(min(confidence_score, 100.0), 2),
                filler_count=filler_count,
                filler_words_found=found_fillers[:10],
                word_count=word_count,
                filler_ratio=round(filler_ratio, 4),
            )

        except Exception as exc:
            logger.error("Filler detection failed: %s", exc)
            return FillerResult(
                fluency_score=50.0,
                confidence_score=50.0,
                filler_count=0,
                filler_words_found=[],
                word_count=len(text.split()),
                filler_ratio=0.0,
            )
