"""
Keyword coverage analysis module.
Evaluates how well the candidate's answer covers expected keywords.
"""

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class KeywordResult:
    """Result of keyword coverage analysis."""

    score: float  # 0-100
    matched_keywords: list[str]
    missing_keywords: list[str]
    coverage_ratio: float

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "score": self.score,
            "matched_keywords": self.matched_keywords,
            "missing_keywords": self.missing_keywords,
            "coverage_ratio": self.coverage_ratio,
        }


class KeywordMatcher:
    """
    Matches expected keywords against candidate answers using
    NLP-informed matching (stemming-aware, case-insensitive).
    """

    def __init__(self) -> None:
        """Initialize keyword matcher."""
        pass

    def analyze(
        self,
        answer: str,
        expected_keywords: list[str],
    ) -> KeywordResult:
        """
        Analyze keyword coverage in the answer.

        Args:
            answer: Candidate's transcribed answer.
            expected_keywords: Keywords expected in a good answer.

        Returns:
            KeywordResult with coverage metrics.
        """
        if not expected_keywords:
            return KeywordResult(
                score=70.0,
                matched_keywords=[],
                missing_keywords=[],
                coverage_ratio=1.0,
            )

        if not answer or not answer.strip():
            return KeywordResult(
                score=0.0,
                matched_keywords=[],
                missing_keywords=expected_keywords,
                coverage_ratio=0.0,
            )

        answer_lower = answer.lower()
        answer_tokens = set(re.findall(r"\b\w+\b", answer_lower))

        matched: list[str] = []
        missing: list[str] = []

        for keyword in expected_keywords:
            keyword_lower = keyword.lower().strip()

            # Direct substring match
            if keyword_lower in answer_lower:
                matched.append(keyword)
                continue

            # Token-level match (handles partial matches)
            keyword_tokens = set(re.findall(r"\b\w+\b", keyword_lower))
            if keyword_tokens and keyword_tokens.issubset(answer_tokens):
                matched.append(keyword)
                continue

            # Fuzzy match: check if any token starts with keyword root
            if len(keyword_lower) > 3:
                root = keyword_lower[: max(len(keyword_lower) - 2, 3)]
                if any(token.startswith(root) for token in answer_tokens):
                    matched.append(keyword)
                    continue

            missing.append(keyword)

        coverage_ratio = len(matched) / len(expected_keywords)
        score = round(coverage_ratio * 100, 2)

        return KeywordResult(
            score=score,
            matched_keywords=matched,
            missing_keywords=missing,
            coverage_ratio=round(coverage_ratio, 3),
        )
