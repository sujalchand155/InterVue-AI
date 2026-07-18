"""
Semantic similarity analysis using Sentence Transformers.
Compares candidate answers against expected concepts and keywords.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from sentence_transformers import SentenceTransformer, util

logger = logging.getLogger(__name__)


@dataclass
class SemanticResult:
    """Result of semantic similarity analysis."""

    score: float  # 0-100
    concept_scores: dict[str, float]
    best_matching_concept: str
    similarity_details: list[dict[str, float]]

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "score": self.score,
            "concept_scores": self.concept_scores,
            "best_matching_concept": self.best_matching_concept,
            "similarity_details": self.similarity_details,
        }


class SemanticSimilarityAnalyzer:
    """
    Computes semantic similarity between answers and expected concepts
    using Sentence Transformer embeddings.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2") -> None:
        """
        Initialize the semantic similarity analyzer.

        Args:
            model_name: Sentence Transformer model identifier.
        """
        self._model_name = model_name
        self._model: Optional[SentenceTransformer] = None

    def _load_model(self) -> None:
        """Lazy-load the Sentence Transformer model."""
        if self._model is None:
            try:
                logger.info("Loading Sentence Transformer: %s", self._model_name)
                self._model = SentenceTransformer(self._model_name)
            except Exception as exc:
                logger.error("Failed to load model: %s", exc)
                raise RuntimeError(f"Model loading failed: {exc}") from exc

    def analyze(
        self,
        answer: str,
        expected_concepts: list[str],
        question: str = "",
    ) -> SemanticResult:
        """
        Analyze semantic similarity between answer and expected concepts.

        Args:
            answer: Candidate's transcribed answer.
            expected_concepts: List of expected concept strings.
            question: The interview question for context.

        Returns:
            SemanticResult with similarity scores.
        """
        if not answer or not answer.strip():
            return SemanticResult(
                score=0.0,
                concept_scores={},
                best_matching_concept="",
                similarity_details=[],
            )

        self._load_model()
        assert self._model is not None

        try:
            # Include question context for better comparison
            reference_texts = expected_concepts.copy()
            if question:
                reference_texts.insert(0, question)

            if not reference_texts:
                return SemanticResult(
                    score=50.0,
                    concept_scores={},
                    best_matching_concept="",
                    similarity_details=[],
                )

            # Encode answer and reference texts
            answer_embedding = self._model.encode(answer, convert_to_tensor=True)
            reference_embeddings = self._model.encode(
                reference_texts, convert_to_tensor=True
            )

            # Compute cosine similarities
            similarities = util.cos_sim(answer_embedding, reference_embeddings)[0]

            concept_scores: dict[str, float] = {}
            similarity_details: list[dict[str, float]] = []

            for idx, concept in enumerate(expected_concepts):
                # Offset by 1 if question was included
                sim_idx = idx + (1 if question else 0)
                sim_score = float(similarities[sim_idx]) * 100
                concept_scores[concept] = round(sim_score, 2)
                similarity_details.append({
                    "concept": concept,
                    "similarity": round(sim_score, 2),
                })

            # Overall score is the average of concept similarities
            if concept_scores:
                avg_score = sum(concept_scores.values()) / len(concept_scores)
                best_concept = max(concept_scores, key=concept_scores.get)  # type: ignore
            else:
                # Compare directly with question if no concepts
                avg_score = float(similarities[0]) * 100 if question else 50.0
                best_concept = question if question else ""

            return SemanticResult(
                score=round(min(avg_score, 100.0), 2),
                concept_scores=concept_scores,
                best_matching_concept=best_concept,
                similarity_details=similarity_details,
            )

        except Exception as exc:
            logger.error("Semantic analysis failed: %s", exc)
            return SemanticResult(
                score=50.0,
                concept_scores={},
                best_matching_concept="",
                similarity_details=[],
            )
