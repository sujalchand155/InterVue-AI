"""
Home page - Resume upload and interview configuration.
"""

import logging

import streamlit as st

from config import UPLOADS_DIR
from core.information_extractor import InformationExtractor
from core.resume_parser import ResumeParser
from utils.constants import DARK_THEME_CSS, DIFFICULTY_LEVELS, ROLES
from utils.helpers import save_uploaded_file

logger = logging.getLogger(__name__)


def render_home_page() -> None:
    """Render the home page with resume upload and role selection."""
    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)

    # Hero section
    st.markdown(
        """
        <div style="text-align: center; padding: 20px 0;">
            <h1 style="font-size: 3rem; margin-bottom: 0;">🎯 InterVue AI</h1>
            <p style="font-size: 1.2rem; color: #a0a0b0;">
                Resume-Based AI Interview Performance Analyzer
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.subheader("📄 Upload Resume")
        uploaded_file = st.file_uploader(
            "Upload your resume (PDF only)",
            type=["pdf"],
            help="Upload a PDF resume to extract skills and generate tailored questions",
        )

        if uploaded_file is not None:
            with st.spinner("Parsing resume..."):
                try:
                    file_path = save_uploaded_file(uploaded_file, UPLOADS_DIR)

                    # Parse PDF
                    parser = ResumeParser()
                    raw_text = parser.parse(file_path)

                    # Extract structured information
                    extractor = InformationExtractor()
                    structured = extractor.extract(raw_text)

                    # Store in session state
                    st.session_state.resume_data = raw_text
                    st.session_state.structured_resume = structured.to_dict()
                    st.session_state.resume_file_path = str(file_path)

                    st.success("✅ Resume parsed successfully!")

                except Exception as exc:
                    logger.error("Resume parsing failed: %s", exc)
                    st.error(f"Failed to parse resume: {exc}")
                    return

        # Display resume summary if available
        if st.session_state.get("structured_resume"):
            _display_resume_summary(st.session_state.structured_resume)

    with col2:
        st.subheader("⚙️ Interview Settings")

        role = st.selectbox(
            "Select Target Role",
            options=ROLES,
            index=0,
            help="Choose the role you're interviewing for",
        )

        difficulty = st.selectbox(
            "Select Difficulty Level",
            options=DIFFICULTY_LEVELS,
            index=1,
            help="Choose interview difficulty",
        )

        st.session_state.role = role
        st.session_state.difficulty = difficulty

        st.markdown("---")

        # Feature highlights
        st.markdown(
            """
            <div class="info-card">
                <h4>How It Works</h4>
                <ol style="color: #c0c0d0;">
                    <li>Upload your resume (PDF)</li>
                    <li>Select role & difficulty</li>
                    <li>AI generates 5 tailored questions</li>
                    <li>Answer via voice recording</li>
                    <li>Get comprehensive performance report</li>
                </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Start interview button
        can_start = (
            st.session_state.get("structured_resume") is not None
            and role is not None
            and difficulty is not None
        )

        if st.button(
            "🚀 Start Interview",
            disabled=not can_start,
            use_container_width=True,
        ):
            st.session_state.page = "interview"
            st.session_state.interview_started = False
            st.session_state.interview_complete = False
            st.session_state.current_question_index = 0
            st.session_state.questions = []
            st.session_state.answers = []
            st.session_state.evaluations = []
            st.rerun()


def _display_resume_summary(resume: dict) -> None:
    """Display extracted resume information summary."""
    st.markdown("#### 📋 Resume Summary")

    col_a, col_b = st.columns(2)
    with col_a:
        st.metric("Name", resume.get("name", "N/A"))
        st.metric("Email", resume.get("email", "N/A") or "Not found")
    with col_b:
        st.metric("Phone", resume.get("phone", "N/A") or "Not found")
        st.metric("Skills Found", len(resume.get("skills", [])))

    if resume.get("skills"):
        skills_text = ", ".join(resume["skills"][:15])
        st.markdown(f"**Skills:** {skills_text}")

    if resume.get("experience"):
        st.markdown(f"**Experience Entries:** {len(resume['experience'])}")
        for exp in resume["experience"][:2]:
            st.markdown(f"- {exp.get('role', 'N/A')} at {exp.get('company', 'N/A')}")

    if resume.get("projects"):
        st.markdown(f"**Projects:** {len(resume['projects'])}")
        for proj in resume["projects"][:2]:
            st.markdown(f"- {proj.get('name', 'Project')}")

    if resume.get("education"):
        st.markdown(f"**Education:** {len(resume['education'])} entries")
