"""
Vocabulary richness analysis using spaCy.
Measures lexical diversity and vocabulary sophistication.
"""

import logging
from dataclasses import dataclass
from typing import Any, Optional

import spacy

logger = logging.getLogger(__name__)


@dataclass
class VocabularyResult:
    """Result of vocabulary analysis."""

    score: float  # 0-100
    unique_words: int
    total_words: int
    lexical_diversity: float
    avg_word_length: float
    complex_words: int

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "score": self.score,
            "unique_words": self.unique_words,
            "total_words": self.total_words,
            "lexical_diversity": self.lexical_diversity,
            "avg_word_length": self.avg_word_length,
            "complex_words": self.complex_words,
        }


class VocabularyAnalyzer:
    """
    Analyzes vocabulary richness using spaCy tokenization and POS tagging.
    Computes lexical diversity (type-token ratio) and word complexity.
    """

    def __init__(self) -> None:
        """Initialize vocabulary analyzer."""
        self._nlp: Optional[Any] = None

    def _load_model(self) -> None:
        """Lazy-load spaCy model."""
        if self._nlp is None:
            try:
                self._nlp = spacy.load("en_core_web_sm")
            except OSError:
                logger.warning("Downloading spaCy model...")
                from spacy.cli import download
                download("en_core_web_sm")
                self._nlp = spacy.load("en_core_web_sm")

    def analyze(self, text: str) -> VocabularyResult:
        """
        Analyze vocabulary richness in the given text.

        Args:
            text: Answer text to analyze.

        Returns:
            VocabularyResult with vocabulary metrics.
        """
        if not text or not text.strip():
            return VocabularyResult(
                score=0.0,
                unique_words=0,
                total_words=0,
                lexical_diversity=0.0,
                avg_word_length=0.0,
                complex_words=0,
            )

        self._load_model()
        assert self._nlp is not None

        try:
            doc = self._nlp(text)

            # Extract meaningful tokens (exclude punctuation, spaces, stop words)
            tokens = [
                token.text.lower()
                for token in doc
                if not token.is_stop
                and not token.is_punct
                and not token.is_space
                and token.is_alpha
            ]

            if not tokens:
                return VocabularyResult(
                    score=10.0,
                    unique_words=0,
                    total_words=0,
                    lexical_diversity=0.0,
                    avg_word_length=0.0,
                    complex_words=0,
                )

            unique_words = len(set(tokens))
            total_words = len(tokens)
            lexical_diversity = unique_words / total_words

            # Average word length as complexity indicator
            avg_word_length = sum(len(t) for t in tokens) / total_words

            # Count complex words (length > 6 characters)
            complex_words = sum(1 for t in tokens if len(t) > 6)

            # Score calculation:
            # - Lexical diversity contributes 40%
            # - Average word length contributes 30%
            # - Complex word ratio contributes 30%
            diversity_score = min(lexical_diversity * 200, 100)  # TTR ~0.5 = 100
            length_score = min(avg_word_length * 15, 100)  # avg ~6.5 = ~97
            complex_ratio = complex_words / total_words if total_words else 0
            complex_score = min(complex_ratio * 300, 100)

            final_score = (
                diversity_score * 0.4 + length_score * 0.3 + complex_score * 0.3
            )

            return VocabularyResult(
                score=round(min(final_score, 100.0), 2),
                unique_words=unique_words,
                total_words=total_words,
                lexical_diversity=round(lexical_diversity, 3),
                avg_word_length=round(avg_word_length, 2),
                complex_words=complex_words,
            )

        except Exception as exc:
            logger.error("Vocabulary analysis failed: %s", exc)
            return VocabularyResult(
                score=50.0,
                unique_words=0,
                total_words=0,
                lexical_diversity=0.0,
                avg_word_length=0.0,
                complex_words=0,
            )
