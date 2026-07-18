"""
Interview session manager.
Orchestrates question flow, answer collection, and session state.
"""

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

from config import TOTAL_QUESTIONS

logger = logging.getLogger(__name__)


@dataclass
class InterviewQuestion:
    """Represents a single interview question."""

    question: str
    type: str
    difficulty: str
    expected_keywords: list[str] = field(default_factory=list)
    expected_concepts: list[str] = field(default_factory=list)
    index: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "question": self.question,
            "type": self.type,
            "difficulty": self.difficulty,
            "expected_keywords": self.expected_keywords,
            "expected_concepts": self.expected_concepts,
            "index": self.index,
        }


@dataclass
class InterviewAnswer:
    """Represents a candidate's answer to an interview question."""

    question_index: int
    question_text: str
    transcribed_text: str
    audio_path: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "question_index": self.question_index,
            "question_text": self.question_text,
            "transcribed_text": self.transcribed_text,
            "audio_path": self.audio_path,
        }


class InterviewManager:
    """
    Manages the interview session lifecycle including question progression,
    answer recording, and session completion tracking.
    """

    def __init__(self) -> None:
        """Initialize interview manager with empty state."""
        self._questions: list[InterviewQuestion] = []
        self._answers: list[InterviewAnswer] = []
        self._current_index: int = 0
        self._role: str = ""
        self._difficulty: str = ""
        self._is_complete: bool = False

    @property
    def questions(self) -> list[InterviewQuestion]:
        """Return all interview questions."""
        return self._questions

    @property
    def answers(self) -> list[InterviewAnswer]:
        """Return all recorded answers."""
        return self._answers

    @property
    def current_index(self) -> int:
        """Return current question index."""
        return self._current_index

    @property
    def is_complete(self) -> bool:
        """Check if interview is complete."""
        return self._is_complete

    @property
    def progress(self) -> float:
        """Return interview progress as a fraction (0.0 to 1.0)."""
        if not self._questions:
            return 0.0
        return len(self._answers) / len(self._questions)

    @property
    def current_question(self) -> Optional[InterviewQuestion]:
        """Return the current question or None if complete."""
        if self._current_index < len(self._questions):
            return self._questions[self._current_index]
        return None

    def setup_interview(
        self,
        questions_data: list[dict[str, Any]],
        role: str,
        difficulty: str,
    ) -> None:
        """
        Initialize interview with generated questions.

        Args:
            questions_data: List of question dictionaries from Gemini.
            role: Selected interview role.
            difficulty: Selected difficulty level.
        """
        self._questions = []
        self._answers = []
        self._current_index = 0
        self._is_complete = False
        self._role = role
        self._difficulty = difficulty

        for idx, q_data in enumerate(questions_data[:TOTAL_QUESTIONS]):
            question = InterviewQuestion(
                question=q_data.get("question", ""),
                type=q_data.get("type", "technical"),
                difficulty=q_data.get("difficulty", difficulty),
                expected_keywords=q_data.get("expected_keywords", []),
                expected_concepts=q_data.get("expected_concepts", []),
                index=idx,
            )
            self._questions.append(question)

        logger.info(
            "Interview setup: %d questions for %s (%s)",
            len(self._questions),
            role,
            difficulty,
        )

    def record_answer(
        self,
        transcribed_text: str,
        audio_path: Optional[str] = None,
    ) -> InterviewAnswer:
        """
        Record the candidate's answer for the current question.

        Args:
            transcribed_text: Whisper-transcribed answer text.
            audio_path: Optional path to recorded audio file.

        Returns:
            InterviewAnswer object.

        Raises:
            IndexError: If no current question available.
        """
        current = self.current_question
        if current is None:
            raise IndexError("No active question to answer")

        answer = InterviewAnswer(
            question_index=self._current_index,
            question_text=current.question,
            transcribed_text=transcribed_text,
            audio_path=audio_path,
        )
        self._answers.append(answer)

        logger.info(
            "Recorded answer for Q%d (%d chars)",
            self._current_index + 1,
            len(transcribed_text),
        )

        self._current_index += 1

        if self._current_index >= len(self._questions):
            self._is_complete = True
            logger.info("Interview complete")

        return answer

    def get_session_summary(self) -> dict[str, Any]:
        """Return a summary of the interview session."""
        return {
            "role": self._role,
            "difficulty": self._difficulty,
            "total_questions": len(self._questions),
            "answered": len(self._answers),
            "is_complete": self._is_complete,
            "progress": self.progress,
        }

    def get_qa_pairs(self) -> list[dict[str, str]]:
        """Return question-answer pairs for evaluation."""
        pairs: list[dict[str, str]] = []
        for answer in self._answers:
            pairs.append({
                "question": answer.question_text,
                "answer": answer.transcribed_text,
            })
        return pairs
