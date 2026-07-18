"""
Google Gemini API service.
Handles question generation and qualitative answer evaluation.
Gemini does NOT provide scores — only feedback.
"""

import json
import logging
from typing import Any, Optional

import google.generativeai as genai

from config import (
    GEMINI_API_KEY,
    GEMINI_FALLBACK_MODELS,
    GEMINI_MODEL,
    TOTAL_QUESTIONS,
)
from utils.helpers import parse_json_response

logger = logging.getLogger(__name__)


class GeminiService:
    """
    Service class for interacting with Google Gemini API.
    Generates interview questions and provides qualitative feedback.
    """

    def __init__(self) -> None:
        """Initialize Gemini API client."""
        if not GEMINI_API_KEY:
            raise ValueError(
                "GEMINI_API_KEY not found. Please set it in your .env file."
            )

        genai.configure(api_key=GEMINI_API_KEY)
        self._model_name = GEMINI_MODEL
        self._model = genai.GenerativeModel(self._model_name)
        logger.info("Gemini service initialized with model: %s", self._model_name)

    def _get_model_candidates(self) -> list[str]:
        """Build ordered list of models to try (configured first, then fallbacks)."""
        candidates = [self._model_name]
        for model_name in GEMINI_FALLBACK_MODELS:
            if model_name not in candidates:
                candidates.append(model_name)
        return candidates

    @staticmethod
    def _is_model_not_found_error(exc: Exception) -> bool:
        """Return True if the exception indicates an unavailable/unsupported model."""
        message = str(exc).lower()
        return (
            "404" in message
            or "not found" in message
            or "not supported" in message
        )

    def _generate_content(self, prompt: str) -> Any:
        """
        Call Gemini generateContent with automatic model fallback on 404.

        Args:
            prompt: Text prompt to send to the model.

        Returns:
            Gemini response object.

        Raises:
            RuntimeError: If no configured or fallback model works.
        """
        last_error: Optional[Exception] = None

        for model_name in self._get_model_candidates():
            try:
                model = genai.GenerativeModel(model_name)
                response = model.generate_content(prompt)

                if model_name != self._model_name:
                    logger.warning(
                        "Model '%s' unavailable; switched to '%s'",
                        self._model_name,
                        model_name,
                    )
                    self._model_name = model_name
                    self._model = model

                return response

            except Exception as exc:
                if self._is_model_not_found_error(exc):
                    logger.warning("Gemini model '%s' unavailable: %s", model_name, exc)
                    last_error = exc
                    continue
                raise

        models_tried = ", ".join(self._get_model_candidates())
        raise RuntimeError(
            f"No working Gemini model found. Tried: {models_tried}. "
            f"Set GEMINI_MODEL in .env to a supported model "
            f"(e.g. gemini-2.5-flash or gemini-3.5-flash). "
            f"Last error: {last_error}"
        )

    def generate_questions(
        self,
        structured_resume: dict[str, Any],
        role: str,
        difficulty: str,
    ) -> list[dict[str, Any]]:
        """
        Generate exactly five interview questions based on structured resume data.

        Args:
            structured_resume: Parsed resume data (NOT raw PDF text).
            role: Target interview role.
            difficulty: Difficulty level (Easy/Medium/Hard).

        Returns:
            List of question dictionaries with required fields.

        Raises:
            RuntimeError: If question generation fails.
        """
        prompt = self._build_question_prompt(structured_resume, role, difficulty)

        try:
            response = self._generate_content(prompt)
            response_text = response.text

            parsed = parse_json_response(response_text)
            questions = parsed.get("questions", parsed if isinstance(parsed, list) else [])

            if isinstance(questions, dict):
                questions = questions.get("questions", [])

            if not questions:
                raise ValueError("No questions returned from Gemini")

            # Validate and normalize each question
            validated: list[dict[str, Any]] = []
            for idx, q in enumerate(questions[:TOTAL_QUESTIONS]):
                validated.append({
                    "question": q.get("question", f"Question {idx + 1}"),
                    "type": q.get("type", "technical"),
                    "difficulty": q.get("difficulty", difficulty),
                    "expected_keywords": q.get("expected_keywords", []),
                    "expected_concepts": q.get("expected_concepts", []),
                })

            # Pad with generic questions if fewer than 5 returned
            while len(validated) < TOTAL_QUESTIONS:
                validated.append(self._fallback_question(
                    len(validated), role, difficulty
                ))

            logger.info("Generated %d interview questions", len(validated))
            return validated

        except Exception as exc:
            logger.error("Question generation failed: %s", exc)
            raise RuntimeError(f"Failed to generate questions: {exc}") from exc

    def evaluate_answer(
        self,
        question: str,
        answer: str,
        expected_keywords: list[str],
        expected_concepts: list[str],
        role: str = "",
    ) -> dict[str, Any]:
        """
        Get qualitative feedback on an answer from Gemini.
        Does NOT return scores — only strengths, weaknesses, suggestions, missing concepts.

        Args:
            question: The interview question.
            answer: Candidate's transcribed answer.
            expected_keywords: Expected keywords in a good answer.
            expected_concepts: Expected concepts in a good answer.
            role: Interview role for context.

        Returns:
            Dictionary with strengths, weaknesses, suggestions, missing_concepts.
        """
        prompt = f"""You are an expert interview evaluator for a {role} position.

Analyze the following interview answer and provide qualitative feedback ONLY.
Do NOT provide any numerical scores or marks.

Question: {question}

Expected Keywords: {', '.join(expected_keywords)}
Expected Concepts: {', '.join(expected_concepts)}

Candidate's Answer: {answer}

Respond in JSON format ONLY with these fields:
{{
    "strengths": ["list of strengths in the answer"],
    "weaknesses": ["list of weaknesses in the answer"],
    "suggestions": ["list of improvement suggestions"],
    "missing_concepts": ["list of important concepts the candidate missed"]
}}

Provide 2-4 items in each list. Be specific and constructive."""

        try:
            response = self._generate_content(prompt)
            feedback = parse_json_response(response.text)

            return {
                "strengths": feedback.get("strengths", []),
                "weaknesses": feedback.get("weaknesses", []),
                "suggestions": feedback.get("suggestions", []),
                "missing_concepts": feedback.get("missing_concepts", []),
            }

        except Exception as exc:
            logger.error("Answer evaluation failed: %s", exc)
            return {
                "strengths": [],
                "weaknesses": ["Evaluation could not be completed"],
                "suggestions": ["Please try again"],
                "missing_concepts": [],
            }

    def generate_learning_roadmap(
        self,
        role: str,
        weaknesses: list[str],
        missing_concepts: list[str],
        scores: dict[str, Any],
    ) -> list[dict[str, str]]:
        """
        Generate a personalized learning roadmap.

        Args:
            role: Target role.
            weaknesses: Identified weaknesses.
            missing_concepts: Missing concepts from answers.
            scores: Final score dictionary.

        Returns:
            List of roadmap items with priority, topic, and resource.
        """
        prompt = f"""You are a career coach for {role} candidates.

Based on the interview performance below, create a personalized learning roadmap.

Weaknesses: {json.dumps(weaknesses)}
Missing Concepts: {json.dumps(missing_concepts)}
Scores: {json.dumps({k: v for k, v in scores.items() if k != 'question_scores'})}

Respond in JSON format ONLY:
{{
    "roadmap": [
        {{
            "priority": "High/Medium/Low",
            "topic": "Topic to study",
            "resource": "Recommended resource or action"
        }}
    ]
}}

Provide 5-8 roadmap items ordered by priority."""

        try:
            response = self._generate_content(prompt)
            parsed = parse_json_response(response.text)
            roadmap = parsed.get("roadmap", [])

            if not roadmap:
                return self._default_roadmap(role, weaknesses)

            return roadmap

        except Exception as exc:
            logger.error("Roadmap generation failed: %s", exc)
            return self._default_roadmap(role, weaknesses)

    def _build_question_prompt(
        self,
        resume: dict[str, Any],
        role: str,
        difficulty: str,
    ) -> str:
        """Build the prompt for question generation."""
        resume_summary = json.dumps({
            "name": resume.get("name", ""),
            "skills": resume.get("skills", []),
            "experience": resume.get("experience", []),
            "projects": resume.get("projects", []),
            "education": resume.get("education", []),
            "certifications": resume.get("certifications", []),
        }, indent=2)

        return f"""You are an expert technical interviewer conducting a {difficulty} level interview for a {role} position.

Based on the following structured resume data, generate exactly {TOTAL_QUESTIONS} interview questions.
Questions should be tailored to the candidate's skills, projects, and experience.

Resume Data:
{resume_summary}

Requirements:
- Generate exactly {TOTAL_QUESTIONS} questions
- Mix of question types: technical, behavioral, project-based, conceptual, problem-solving
- Difficulty level: {difficulty}
- Questions should reference specific skills/projects from the resume when possible

Respond in JSON format ONLY:
{{
    "questions": [
        {{
            "question": "The interview question text",
            "type": "technical|behavioral|project-based|conceptual|problem-solving",
            "difficulty": "{difficulty}",
            "expected_keywords": ["keyword1", "keyword2", "keyword3"],
            "expected_concepts": ["concept1", "concept2", "concept3"]
        }}
    ]
}}"""

    def _fallback_question(
        self,
        index: int,
        role: str,
        difficulty: str,
    ) -> dict[str, Any]:
        """Generate a fallback question if Gemini returns fewer than required."""
        fallback_questions = [
            {
                "question": f"Describe your experience relevant to the {role} role.",
                "type": "behavioral",
                "difficulty": difficulty,
                "expected_keywords": ["experience", "skills", "project"],
                "expected_concepts": ["professional background", "relevant skills"],
            },
            {
                "question": "Explain a challenging technical problem you solved recently.",
                "type": "problem-solving",
                "difficulty": difficulty,
                "expected_keywords": ["problem", "solution", "approach", "result"],
                "expected_concepts": ["problem analysis", "solution design"],
            },
            {
                "question": f"What tools and technologies are essential for a {role}?",
                "type": "technical",
                "difficulty": difficulty,
                "expected_keywords": ["tools", "technology", "framework"],
                "expected_concepts": ["technology stack", "industry standards"],
            },
            {
                "question": "How do you stay updated with the latest trends in your field?",
                "type": "behavioral",
                "difficulty": difficulty,
                "expected_keywords": ["learning", "courses", "community"],
                "expected_concepts": ["continuous learning", "professional development"],
            },
            {
                "question": "Walk me through a project you are most proud of.",
                "type": "project-based",
                "difficulty": difficulty,
                "expected_keywords": ["project", "role", "outcome", "technology"],
                "expected_concepts": ["project management", "technical implementation"],
            },
        ]
        return fallback_questions[index % len(fallback_questions)]

    @staticmethod
    def _default_roadmap(
        role: str,
        weaknesses: list[str],
    ) -> list[dict[str, str]]:
        """Return default roadmap if Gemini fails."""
        items = [
            {
                "priority": "High",
                "topic": f"Core {role} fundamentals",
                "resource": "Review official documentation and tutorials",
            },
        ]
        for weakness in weaknesses[:4]:
            items.append({
                "priority": "Medium",
                "topic": f"Improve: {weakness}",
                "resource": "Practice with online exercises and projects",
            })
        return items
