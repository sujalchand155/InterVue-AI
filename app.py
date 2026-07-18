"""
InterVue AI - Resume Based AI Interview Performance Analyzer
Main application entry point.

Run with: streamlit run app.py
"""

import logging
import sys
from pathlib import Path

import streamlit as st

# Ensure project root is on the Python path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import LAYOUT, PAGE_ICON, PAGE_TITLE
from pages.home import render_home_page
from pages.interview import render_interview_page
from pages.results import render_results_page
from utils.helpers import clean_temp_files, init_session_state, setup_logging
from config import TEMP_AUDIO_DIR

# Configure logging
setup_logging()
logger = logging.getLogger(__name__)


def main() -> None:
    """Main application entry point with page routing."""
    # Streamlit page configuration
    st.set_page_config(
        page_title=PAGE_TITLE,
        page_icon=PAGE_ICON,
        layout=LAYOUT,
        initial_sidebar_state="expanded",
    )

    # Initialize session state
    init_session_state()

    # Clean old temporary audio files
    clean_temp_files(TEMP_AUDIO_DIR)

    # Sidebar navigation
    _render_sidebar()

    # Route to appropriate page
    current_page = st.session_state.get("page", "home")

    if current_page == "home":
        render_home_page()
    elif current_page == "interview":
        render_interview_page()
    elif current_page == "results":
        render_results_page()
    else:
        st.session_state.page = "home"
        render_home_page()


def _render_sidebar() -> None:
    """Render the application sidebar with navigation and info."""
    with st.sidebar:
        st.markdown(
            """
            <div style="text-align: center; padding: 10px 0;">
                <h2 style="color: #00d4ff;">🎯 InterVue AI</h2>
                <p style="color: #808090; font-size: 0.85rem;">
                    AI Interview Analyzer
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("---")

        # Navigation
        st.markdown("**Navigation**")
        if st.button("🏠 Home", use_container_width=True):
            st.session_state.page = "home"
            st.rerun()

        if st.session_state.get("interview_started"):
            if st.button("🎤 Interview", use_container_width=True):
                st.session_state.page = "interview"
                st.rerun()

        if st.session_state.get("interview_complete") or st.session_state.get("final_scores"):
            if st.button("📊 Results", use_container_width=True):
                st.session_state.page = "results"
                st.rerun()

        st.markdown("---")

        # Session info
        if st.session_state.get("structured_resume"):
            resume = st.session_state.structured_resume
            st.markdown("**Current Session**")
            st.markdown(f"👤 {resume.get('name', 'Candidate')}")
            if st.session_state.get("role"):
                st.markdown(f"💼 {st.session_state.role}")
            if st.session_state.get("difficulty"):
                st.markdown(f"📊 {st.session_state.difficulty}")

            if st.session_state.get("interview_started"):
                total = len(st.session_state.get("questions", []))
                current = st.session_state.get("current_question_index", 0)
                st.markdown(f"📝 Question {min(current + 1, total)}/{total}")

        st.markdown("---")
        st.markdown(
            """
            <p style="color: #606070; font-size: 0.75rem; text-align: center;">
                InterVue AI v1.0<br>
                Final Year B.E. Project
            </p>
            """,
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()
