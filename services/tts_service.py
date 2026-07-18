"""
Text-to-Speech service using gTTS.
Converts interview questions to audio for playback in Streamlit.
"""

import logging
from pathlib import Path
from typing import Optional

from gtts import gTTS

from config import TEMP_AUDIO_DIR
from utils.helpers import generate_unique_id

logger = logging.getLogger(__name__)


class TTSService:
    """
    Text-to-Speech service using Google Text-to-Speech (gTTS).
    Generates audio files from question text for interview playback.
    """

    def __init__(self, output_dir: Optional[Path] = None) -> None:
        """
        Initialize TTS service.

        Args:
            output_dir: Directory for generated audio files.
        """
        self._output_dir = output_dir or TEMP_AUDIO_DIR
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def text_to_speech(
        self,
        text: str,
        lang: str = "en",
        slow: bool = False,
    ) -> Path:
        """
        Convert text to speech and save as MP3 file.

        Args:
            text: Text to convert to speech.
            lang: Language code (default: English).
            slow: Whether to speak slowly.

        Returns:
            Path to the generated audio file.

        Raises:
            ValueError: If text is empty.
            RuntimeError: If audio generation fails.
        """
        if not text or not text.strip():
            raise ValueError("Cannot convert empty text to speech")

        filename = f"question_{generate_unique_id()}.mp3"
        output_path = self._output_dir / filename

        try:
            tts = gTTS(text=text, lang=lang, slow=slow)
            tts.save(str(output_path))

            logger.info("Generated TTS audio: %s", output_path.name)
            return output_path

        except Exception as exc:
            logger.error("TTS generation failed: %s", exc)
            raise RuntimeError(f"Text-to-speech failed: {exc}") from exc

    def generate_question_audio(self, question_text: str) -> Path:
        """
        Generate audio for an interview question with natural pacing.

        Args:
            question_text: The interview question.

        Returns:
            Path to the audio file.
        """
        # Prefix with context for natural speech
        speech_text = f"Here is your interview question. {question_text}"
        return self.text_to_speech(speech_text, slow=False)

    def cleanup_file(self, file_path: Path) -> None:
        """Remove a temporary audio file."""
        try:
            if file_path.exists():
                file_path.unlink()
                logger.debug("Cleaned up audio file: %s", file_path.name)
        except Exception as exc:
            logger.warning("Could not delete audio file: %s", exc)
