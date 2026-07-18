"""
Hybrid evaluation engine.
Orchestrates all NLP analyzers and Gemini feedback into comprehensive evaluations.
The application calculates scores — Gemini provides qualitative feedback only.
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

from core.interview_manager import InterviewQuestion
from nlp.filler_detector import FillerDetector
from nlp.grammar import GrammarAnalyzer
from nlp.keyword_matcher import KeywordMatcher
from nlp.score_calculator import FinalScores, QuestionScore, ScoreCalculator
from nlp.semantic_similarity import SemanticSimilarityAnalyzer
from nlp.vocabulary import VocabularyAnalyzer
from services.gemini_service import GeminiService

logger = logging.getLogger(__name__)


@dataclass
class AnswerEvaluation:
    """Complete evaluation result for a single answer."""

    question_index: int
    question_text: str
    answer_text: str
    scores: QuestionScore
    grammar_details: dict[str, Any] = field(default_factory=dict)
    semantic_details: dict[str, Any] = field(default_factory=dict)
    keyword_details: dict[str, Any] = field(default_factory=dict)
    vocabulary_details: dict[str, Any] = field(default_factory=dict)
    filler_details: dict[str, Any] = field(default_factory=dict)
    gemini_feedback: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "question_index": self.question_index,
            "question_text": self.question_text,
            "answer_text": self.answer_text,
            "scores": self.scores.to_dict(),
            "grammar_details": self.grammar_details,
            "semantic_details": self.semantic_details,
            "keyword_details": self.keyword_details,
            "vocabulary_details": self.vocabulary_details,
            "filler_details": self.filler_details,
            "gemini_feedback": self.gemini_feedback,
        }


class EvaluationEngine:
    """
    Hybrid evaluation engine combining rule-based NLP analysis
    with Gemini-powered qualitative feedback.

    Score computation is handled entirely by the application.
    Gemini provides strengths, weaknesses, suggestions, and missing concepts.
    """

    def __init__(self) -> None:
        """Initialize all analyzers and services."""
        self._grammar = GrammarAnalyzer()
        self._semantic = SemanticSimilarityAnalyzer()
        self._keywords = KeywordMatcher()
        self._vocabulary = VocabularyAnalyzer()
        self._filler = FillerDetector()
        self._score_calc = ScoreCalculator()
        self._gemini: Optional[GeminiService] = None

    def _get_gemini(self) -> GeminiService:
        """Lazy-initialize Gemini service."""
        if self._gemini is None:
            self._gemini = GeminiService()
        return self._gemini

    def evaluate_answer(
        self,
        question: InterviewQuestion,
        answer_text: str,
        role: str = "",
    ) -> AnswerEvaluation:
        """
        Perform hybrid evaluation on a single answer.

        Args:
            question: The interview question object.
            answer_text: Transcribed answer text.
            role: Interview role for context.

        Returns:
            AnswerEvaluation with all metrics and feedback.
        """
        logger.info("Evaluating answer for Q%d", question.index + 1)

        # Run NLP analyzers
        grammar_result = self._grammar.analyze(answer_text)
        semantic_result = self._semantic.analyze(
            answer_text,
            question.expected_concepts,
            question.question,
        )
        keyword_result = self._keywords.analyze(
            answer_text,
            question.expected_keywords,
        )
        vocabulary_result = self._vocabulary.analyze(answer_text)
        filler_result = self._filler.analyze(answer_text)

        # Get Gemini qualitative feedback (NOT scores)
        gemini_feedback = self._get_gemini_feedback(
            question, answer_text, role
        )

        # Convert Gemini feedback to technical score
        technical_score = ScoreCalculator.gemini_feedback_to_technical_score(
            gemini_feedback.get("strengths", []),
            gemini_feedback.get("weaknesses", []),
            gemini_feedback.get("missing_concepts", []),
        )

        # Calculate question score using our score calculator
        scores = self._score_calc.calculate_question_score(
            question_index=question.index,
            grammar_score=grammar_result.score,
            semantic_score=semantic_result.score,
            keyword_score=keyword_result.score,
            vocabulary_score=vocabulary_result.score,
            fluency_score=filler_result.fluency_score,
            confidence_score=filler_result.confidence_score,
            technical_score=technical_score,
        )

        return AnswerEvaluation(
            question_index=question.index,
            question_text=question.question,
            answer_text=answer_text,
            scores=scores,
            grammar_details=grammar_result.to_dict(),
            semantic_details=semantic_result.to_dict(),
            keyword_details=keyword_result.to_dict(),
            vocabulary_details=vocabulary_result.to_dict(),
            filler_details=filler_result.to_dict(),
            gemini_feedback=gemini_feedback,
        )

    def evaluate_all(
        self,
        questions: list[InterviewQuestion],
        answers: list[str],
        role: str = "",
    ) -> tuple[list[AnswerEvaluation], FinalScores]:
        """
        Evaluate all answers and compute final aggregated scores.

        Args:
            questions: List of interview questions.
            answers: List of transcribed answer texts.
            role: Interview role for context.

        Returns:
            Tuple of (list of evaluations, final aggregated scores).
        """
        evaluations: list[AnswerEvaluation] = []
        question_scores: list[QuestionScore] = []

        for question, answer in zip(questions, answers):
            evaluation = self.evaluate_answer(question, answer, role)
            evaluations.append(evaluation)
            question_scores.append(evaluation.scores)

        final_scores = self._score_calc.calculate_final_scores(question_scores)

        # Aggregate Gemini feedback for roadmap generation
        all_strengths: list[str] = []
        all_weaknesses: list[str] = []
        all_suggestions: list[str] = []
        all_missing: list[str] = []

        for ev in evaluations:
            fb = ev.gemini_feedback
            all_strengths.extend(fb.get("strengths", []))
            all_weaknesses.extend(fb.get("weaknesses", []))
            all_suggestions.extend(fb.get("suggestions", []))
            all_missing.extend(fb.get("missing_concepts", []))

        return evaluations, final_scores

    def _get_gemini_feedback(
        self,
        question: InterviewQuestion,
        answer: str,
        role: str,
    ) -> dict[str, Any]:
        """
        Get qualitative feedback from Gemini for an answer.
        Gemini does NOT provide scores — only feedback.
        """
        try:
            gemini = self._get_gemini()
            return gemini.evaluate_answer(
                question=question.question,
                answer=answer,
                expected_keywords=question.expected_keywords,
                expected_concepts=question.expected_concepts,
                role=role,
            )
        except Exception as exc:
            logger.error("Gemini feedback failed: %s", exc)
            return {
                "strengths": [],
                "weaknesses": ["Could not obtain AI feedback"],
                "suggestions": ["Retry evaluation if possible"],
                "missing_concepts": [],
            }

    def generate_learning_roadmap(
        self,
        evaluations: list[AnswerEvaluation],
        final_scores: FinalScores,
        role: str,
    ) -> list[dict[str, str]]:
        """
        Generate a personalized learning roadmap based on evaluation results.

        Args:
            evaluations: All answer evaluations.
            final_scores: Aggregated final scores.
            role: Target role.

        Returns:
            List of roadmap items with priority and topic.
        """
        try:
            gemini = self._get_gemini()

            # Collect all weaknesses and missing concepts
            weaknesses: list[str] = []
            missing: list[str] = []
            for ev in evaluations:
                fb = ev.gemini_feedback
                weaknesses.extend(fb.get("weaknesses", []))
                missing.extend(fb.get("missing_concepts", []))

            return gemini.generate_learning_roadmap(
                role=role,
                weaknesses=list(set(weaknesses)),
                missing_concepts=list(set(missing)),
                scores=final_scores.to_dict(),
            )
        except Exception as exc:
            logger.error("Roadmap generation failed: %s", exc)
            return [
                {
                    "priority": "High",
                    "topic": "Review core concepts for " + role,
                    "resource": "Online courses and documentation",
                }
            ]

    def cleanup(self) -> None:
        """Release resources held by analyzers."""
        self._grammar.cleanup()
