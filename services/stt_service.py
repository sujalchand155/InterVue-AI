"""
Speech-to-Text service using OpenAI Whisper.
Transcribes recorded interview answers to text.
"""

import logging
from pathlib import Path
from typing import Optional

import whisper

from config import TEMP_AUDIO_DIR, WHISPER_MODEL

logger = logging.getLogger(__name__)


class STTService:
    """
    Speech-to-Text service using OpenAI Whisper model.
    Transcribes audio recordings of interview answers.
    """

    def __init__(self, model_size: Optional[str] = None) -> None:
        """
        Initialize STT service.

        Args:
            model_size: Whisper model size (tiny, base, small, medium, large).
        """
        self._model_size = model_size or WHISPER_MODEL
        self._model: Optional[whisper.Whisper] = None
        self._temp_dir = TEMP_AUDIO_DIR
        self._temp_dir.mkdir(parents=True, exist_ok=True)

    def _load_model(self) -> None:
        """Lazy-load Whisper model."""
        if self._model is None:
            try:
                logger.info("Loading Whisper model: %s", self._model_size)
                self._model = whisper.load_model(self._model_size)
            except Exception as exc:
                logger.error("Failed to load Whisper model: %s", exc)
                raise RuntimeError(f"Whisper model loading failed: {exc}") from exc

    def transcribe(
        self,
        audio_path: Path,
        language: str = "en",
    ) -> str:
        """
        Transcribe an audio file to text.

        Args:
            audio_path: Path to the audio file (WAV, MP3, etc.).
            language: Expected language of the speech.

        Returns:
            Transcribed text string.

        Raises:
            FileNotFoundError: If audio file does not exist.
            RuntimeError: If transcription fails.
        """
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        self._load_model()
        assert self._model is not None

        try:
            logger.info("Transcribing audio: %s", audio_path.name)
            result = self._model.transcribe(
                str(audio_path),
                language=language,
                fp16=False,
            )

            transcribed_text = result.get("text", "").strip()

            if not transcribed_text:
                logger.warning("Whisper returned empty transcription")
                return ""

            logger.info(
                "Transcription complete: %d characters",
                len(transcribed_text),
            )
            return transcribed_text

        except Exception as exc:
            logger.error("Transcription failed: %s", exc)
            raise RuntimeError(f"Speech-to-text failed: {exc}") from exc

    def transcribe_bytes(
        self,
        audio_bytes: bytes,
        filename: str = "recording.wav",
        language: str = "en",
    ) -> str:
        """
        Transcribe audio from bytes (e.g., from Streamlit audio recorder).

        Args:
            audio_bytes: Raw audio data.
            filename: Temporary filename for the audio.
            language: Expected language.

        Returns:
            Transcribed text.
        """
        temp_path = self._temp_dir / filename

        try:
            with open(temp_path, "wb") as audio_file:
                audio_file.write(audio_bytes)

            return self.transcribe(temp_path, language=language)

        finally:
            # Clean up temporary file
            if temp_path.exists():
                temp_path.unlink()

    def save_recording(
        self,
        audio_bytes: bytes,
        session_id: str,
        question_index: int,
    ) -> Path:
        """
        Save a recorded answer to the temp directory.

        Args:
            audio_bytes: Raw audio data.
            session_id: Interview session identifier.
            question_index: Current question index.

        Returns:
            Path to saved audio file.
        """
        filename = f"answer_{session_id}_q{question_index}.wav"
        file_path = self._temp_dir / filename

        with open(file_path, "wb") as audio_file:
            audio_file.write(audio_bytes)

        logger.info("Saved recording: %s", filename)
        return file_path
