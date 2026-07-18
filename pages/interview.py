"""
Interview page - Question display, TTS playback, and answer recording.
"""

import logging

import streamlit as st

from core.interview_manager import InterviewManager
from services.gemini_service import GeminiService
from services.stt_service import STTService
from services.tts_service import TTSService
from utils.constants import DARK_THEME_CSS

logger = logging.getLogger(__name__)


def render_interview_page() -> None:
    """Render the active interview session page."""
    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)

    # Validate session state
    if not st.session_state.get("structured_resume"):
        st.warning("Please upload a resume first.")
        st.session_state.page = "home"
        st.rerun()
        return

    # Initialize interview if not started
    if not st.session_state.get("interview_started"):
        _initialize_interview()

    questions = st.session_state.get("questions", [])
    current_idx = st.session_state.get("current_question_index", 0)
    total = len(questions)

    if total == 0:
        st.error("No questions available. Please go back and try again.")
        if st.button("← Back to Home"):
            st.session_state.page = "home"
            st.rerun()
        return

    # Header with progress
    st.markdown(
        f"""
        <div style="text-align: center;">
            <h2>🎤 Interview Session</h2>
            <p style="color: #a0a0b0;">
                {st.session_state.get('role', '')} ·
                {st.session_state.get('difficulty', '')} Level
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Progress bar
    progress = current_idx / total
    st.progress(progress, text=f"Question {current_idx + 1} of {total}")

    # Check if interview is complete
    if current_idx >= total:
        st.session_state.interview_complete = True
        st.session_state.page = "results"
        st.rerun()
        return

    current_question = questions[current_idx]

    # Question display
    st.markdown("---")
    st.markdown(f"### Question {current_idx + 1}")
    st.markdown(
        f"""
        <div class="info-card">
            <p style="font-size: 1.1rem; color: #e0e0e0;">
                {current_question.get('question', '')}
            </p>
            <p style="color: #808090; font-size: 0.85rem;">
                Type: {current_question.get('type', 'technical').title()} ·
                Difficulty: {current_question.get('difficulty', 'Medium')}
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # TTS - Play question audio
    col_tts1, col_tts2 = st.columns([1, 3])
    with col_tts1:
        if st.button("🔊 Listen to Question", use_container_width=True):
            with st.spinner("Generating audio..."):
                try:
                    tts = TTSService()
                    audio_path = tts.generate_question_audio(
                        current_question.get("question", "")
                    )
                    st.session_state.current_audio_path = str(audio_path)
                except Exception as exc:
                    logger.error("TTS failed: %s", exc)
                    st.error(f"Could not generate audio: {exc}")

    # Play audio if available
    if st.session_state.get("current_audio_path"):
        try:
            with open(st.session_state.current_audio_path, "rb") as audio_file:
                st.audio(audio_file.read(), format="audio/mp3")
        except Exception as exc:
            logger.warning("Could not play audio: %s", exc)

    st.markdown("---")

    # Answer recording section
    st.markdown("### 🎙️ Record Your Answer")

    # Text input as primary method (Streamlit audio_input requires recent version)
    answer_text = st.text_area(
        "Type or paste your answer here",
        height=150,
        placeholder="Speak your answer or type it here...",
        key=f"answer_input_{current_idx}",
    )

    # Audio recorder (available in Streamlit 1.31+)
    audio_data = None
    try:
        audio_data = st.audio_input(
            "Or record your answer",
            key=f"audio_recorder_{current_idx}",
        )
    except Exception:
        st.info("Voice recording requires Streamlit 1.31+. Use text input above.")

    # Submit answer
    col_submit1, col_submit2, col_submit3 = st.columns([1, 1, 1])
    with col_submit2:
        submit_disabled = not answer_text and audio_data is None

        if st.button(
            "Submit Answer ➡️",
            disabled=submit_disabled,
            use_container_width=True,
        ):
            final_answer = answer_text

            # If audio was recorded, transcribe it
            if audio_data is not None:
                with st.spinner("Transcribing your answer..."):
                    try:
                        stt = STTService()
                        transcribed = stt.transcribe_bytes(
                            audio_data.getvalue(),
                            filename=f"answer_q{current_idx}.wav",
                        )
                        if transcribed:
                            final_answer = transcribed
                            st.info(f"Transcribed: {transcribed[:200]}...")
                    except Exception as exc:
                        logger.error("STT failed: %s", exc)
                        if not final_answer:
                            st.error(f"Transcription failed: {exc}")
                            return

            if not final_answer or not final_answer.strip():
                st.warning("Please provide an answer before submitting.")
                return

            # Store answer
            st.session_state.answers.append({
                "question_index": current_idx,
                "question_text": current_question.get("question", ""),
                "transcribed_text": final_answer,
            })

            st.session_state.current_question_index = current_idx + 1
            st.session_state.current_audio_path = None
            st.rerun()

    # Navigation
    st.markdown("---")
    col_nav1, col_nav2 = st.columns(2)
    with col_nav1:
        if st.button("← Back to Home"):
            st.session_state.page = "home"
            st.rerun()


def _initialize_interview() -> None:
    """Generate questions and set up the interview session."""
    with st.spinner("Generating tailored interview questions..."):
        try:
            gemini = GeminiService()
            questions = gemini.generate_questions(
                structured_resume=st.session_state.structured_resume,
                role=st.session_state.role,
                difficulty=st.session_state.difficulty,
            )

            st.session_state.questions = questions
            st.session_state.interview_started = True
            st.session_state.current_question_index = 0
            st.session_state.answers = []

            logger.info("Interview initialized with %d questions", len(questions))

        except Exception as exc:
            logger.error("Interview initialization failed: %s", exc)
            st.error(f"Failed to generate questions: {exc}")
            st.info(
                "Check your `.env` file: ensure `GEMINI_API_KEY` is valid and "
                "`GEMINI_MODEL` is a current model (e.g. `gemini-2.5-flash` or "
                "`gemini-3.5-flash`). Restart the app after editing `.env`."
            )
