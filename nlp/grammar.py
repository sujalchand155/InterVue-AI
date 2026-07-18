"""
Grammar analysis module using LanguageTool.
Evaluates grammatical correctness of interview answers.
"""

import logging
from dataclasses import dataclass
from typing import Optional

import language_tool_python

logger = logging.getLogger(__name__)


@dataclass
class GrammarResult:
    """Result of grammar analysis."""

    score: float  # 0-100
    error_count: int
    errors: list[dict[str, str]]
    suggestions: list[str]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "score": self.score,
            "error_count": self.error_count,
            "errors": self.errors,
            "suggestions": self.suggestions,
        }


class GrammarAnalyzer:
    """
    Analyzes grammar in text using LanguageTool.
    Returns a score and detailed error information.
    """

    def __init__(self) -> None:
        """Initialize LanguageTool grammar checker."""
        self._tool: Optional[language_tool_python.LanguageTool] = None

    def _load_tool(self) -> None:
        """Lazy-load LanguageTool instance."""
        if self._tool is None:
            try:
                logger.info("Loading LanguageTool...")
                self._tool = language_tool_python.LanguageTool("en-US")
            except Exception as exc:
                logger.error("Failed to load LanguageTool: %s", exc)
                raise RuntimeError(f"LanguageTool initialization failed: {exc}") from exc

    def analyze(self, text: str) -> GrammarResult:
        """
        Analyze grammar in the given text.

        Args:
            text: Answer text to analyze.

        Returns:
            GrammarResult with score and error details.
        """
        if not text or not text.strip():
            return GrammarResult(
                score=0.0,
                error_count=0,
                errors=[],
                suggestions=["No text provided for grammar analysis"],
            )

        self._load_tool()
        assert self._tool is not None

        try:
            matches = self._tool.check(text)
            word_count = max(len(text.split()), 1)

            errors: list[dict[str, str]] = []
            suggestions: list[str] = []

            for match in matches:
                error_info = {
                    "message": match.message,
                    "context": match.context,
                    "rule": match.ruleId,
                }
                errors.append(error_info)

                if match.replacements:
                    suggestions.append(
                        f"Replace '{match.context}' with '{match.replacements[0]}'"
                    )

            # Score: penalize errors relative to text length
            # Base score of 100, deduct points per error
            error_penalty = min(len(matches) * (100 / max(word_count * 0.5, 1)), 80)
            score = max(100.0 - error_penalty, 20.0)

            # Cap errors shown to avoid overwhelming output
            return GrammarResult(
                score=round(score, 2),
                error_count=len(matches),
                errors=errors[:10],
                suggestions=suggestions[:5],
            )

        except Exception as exc:
            logger.error("Grammar analysis failed: %s", exc)
            return GrammarResult(
                score=50.0,
                error_count=0,
                errors=[],
                suggestions=[f"Grammar analysis error: {exc}"],
            )

    def cleanup(self) -> None:
        """Release LanguageTool resources."""
        if self._tool is not None:
            self._tool.close()
            self._tool = None
