"""
Score calculation module.
Computes weighted overall scores from individual evaluation metrics.
Application calculates final scores — NOT the LLM.
"""

import logging
from dataclasses import dataclass, field
from typing import Any

from config import SCORE_WEIGHTS

logger = logging.getLogger(__name__)


@dataclass
class QuestionScore:
    """Scores for a single question evaluation."""

    question_index: int
    communication: float = 0.0
    technical_knowledge: float = 0.0
    grammar: float = 0.0
    semantic_similarity: float = 0.0
    keyword_coverage: float = 0.0
    vocabulary: float = 0.0
    confidence: float = 0.0
    fluency: float = 0.0
    overall: float = 0.0

    def to_dict(self) -> dict[str, float]:
        """Convert to dictionary."""
        return {
            "question_index": self.question_index,
            "communication": self.communication,
            "technical_knowledge": self.technical_knowledge,
            "grammar": self.grammar,
            "semantic_similarity": self.semantic_similarity,
            "keyword_coverage": self.keyword_coverage,
            "vocabulary": self.vocabulary,
            "confidence": self.confidence,
            "fluency": self.fluency,
            "overall": self.overall,
        }


@dataclass
class FinalScores:
    """Aggregated final scores across all questions."""

    overall_score: float = 0.0
    communication: float = 0.0
    technical_knowledge: float = 0.0
    grammar: float = 0.0
    semantic_similarity: float = 0.0
    keyword_coverage: float = 0.0
    vocabulary: float = 0.0
    confidence: float = 0.0
    fluency: float = 0.0
    question_scores: list[QuestionScore] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "overall_score": self.overall_score,
            "communication": self.communication,
            "technical_knowledge": self.technical_knowledge,
            "grammar": self.grammar,
            "semantic_similarity": self.semantic_similarity,
            "keyword_coverage": self.keyword_coverage,
            "vocabulary": self.vocabulary,
            "confidence": self.confidence,
            "fluency": self.fluency,
            "question_scores": [qs.to_dict() for qs in self.question_scores],
        }


class ScoreCalculator:
    """
    Calculates weighted scores from individual evaluation metrics.
    The application owns score computation — Gemini provides qualitative feedback only.
    """

    def __init__(self, weights: dict[str, float] | None = None) -> None:
        """
        Initialize score calculator with configurable weights.

        Args:
            weights: Optional custom weight dictionary.
        """
        self._weights = weights or SCORE_WEIGHTS

    def calculate_question_score(
        self,
        question_index: int,
        grammar_score: float,
        semantic_score: float,
        keyword_score: float,
        vocabulary_score: float,
        fluency_score: float,
        confidence_score: float,
        technical_score: float,
    ) -> QuestionScore:
        """
        Calculate scores for a single question answer.

        Communication is derived from fluency, vocabulary, and confidence.
        Technical knowledge combines semantic similarity, keywords, and Gemini feedback.

        Args:
            question_index: Index of the question.
            grammar_score: Grammar analysis score (0-100).
            semantic_score: Semantic similarity score (0-100).
            keyword_score: Keyword coverage score (0-100).
            vocabulary_score: Vocabulary richness score (0-100).
            fluency_score: Fluency score (0-100).
            confidence_score: Confidence estimate (0-100).
            technical_score: Technical completeness from Gemini (0-100).

        Returns:
            QuestionScore with all computed metrics.
        """
        # Communication = weighted blend of fluency, vocabulary, confidence
        communication = (
            fluency_score * 0.4 + vocabulary_score * 0.3 + confidence_score * 0.3
        )

        # Technical knowledge = blend of semantic, keywords, and Gemini assessment
        technical_knowledge = (
            semantic_score * 0.35 + keyword_score * 0.35 + technical_score * 0.30
        )

        # Overall weighted score using configured weights
        overall = (
            communication * self._weights["communication"]
            + technical_knowledge * self._weights["technical_knowledge"]
            + grammar_score * self._weights["grammar"]
            + semantic_score * self._weights["semantic_similarity"]
            + keyword_score * self._weights["keyword_coverage"]
            + vocabulary_score * self._weights["vocabulary"]
            + confidence_score * self._weights["confidence"]
            + fluency_score * self._weights["fluency"]
        )

        return QuestionScore(
            question_index=question_index,
            communication=round(communication, 2),
            technical_knowledge=round(technical_knowledge, 2),
            grammar=round(grammar_score, 2),
            semantic_similarity=round(semantic_score, 2),
            keyword_coverage=round(keyword_score, 2),
            vocabulary=round(vocabulary_score, 2),
            confidence=round(confidence_score, 2),
            fluency=round(fluency_score, 2),
            overall=round(overall, 2),
        )

    def calculate_final_scores(
        self,
        question_scores: list[QuestionScore],
    ) -> FinalScores:
        """
        Aggregate scores across all questions into final results.

        Args:
            question_scores: List of per-question scores.

        Returns:
            FinalScores with averaged metrics.
        """
        if not question_scores:
            return FinalScores()

        count = len(question_scores)

        final = FinalScores(question_scores=question_scores)
        final.communication = round(
            sum(qs.communication for qs in question_scores) / count, 2
        )
        final.technical_knowledge = round(
            sum(qs.technical_knowledge for qs in question_scores) / count, 2
        )
        final.grammar = round(
            sum(qs.grammar for qs in question_scores) / count, 2
        )
        final.semantic_similarity = round(
            sum(qs.semantic_similarity for qs in question_scores) / count, 2
        )
        final.keyword_coverage = round(
            sum(qs.keyword_coverage for qs in question_scores) / count, 2
        )
        final.vocabulary = round(
            sum(qs.vocabulary for qs in question_scores) / count, 2
        )
        final.confidence = round(
            sum(qs.confidence for qs in question_scores) / count, 2
        )
        final.fluency = round(
            sum(qs.fluency for qs in question_scores) / count, 2
        )
        final.overall_score = round(
            sum(qs.overall for qs in question_scores) / count, 2
        )

        logger.info("Final overall score: %.2f", final.overall_score)
        return final

    @staticmethod
    def gemini_feedback_to_technical_score(
        strengths: list[str],
        weaknesses: list[str],
        missing_concepts: list[str],
    ) -> float:
        """
        Convert Gemini qualitative feedback into a technical score (0-100).
        More strengths and fewer weaknesses/missing concepts = higher score.

        Args:
            strengths: List of identified strengths.
            weaknesses: List of identified weaknesses.
            missing_concepts: List of missing concepts.

        Returns:
            Technical completeness score between 0 and 100.
        """
        base_score = 50.0
        base_score += len(strengths) * 8
        base_score -= len(weaknesses) * 6
        base_score -= len(missing_concepts) * 10

        return round(max(min(base_score, 100.0), 10.0), 2)
