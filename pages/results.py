"""
Results page - Performance dashboard, charts, and PDF report download.
"""

import logging
from typing import Any

import plotly.graph_objects as go
import streamlit as st

from core.evaluation_engine import EvaluationEngine
from core.interview_manager import InterviewQuestion
from services.report_service import ReportService
from utils.constants import DARK_THEME_CSS
from utils.helpers import get_score_badge_class, get_score_label

logger = logging.getLogger(__name__)


def render_results_page() -> None:
    """Render the interview results dashboard."""
    st.markdown(DARK_THEME_CSS, unsafe_allow_html=True)

    st.markdown(
        """
        <div style="text-align: center;">
            <h2>📊 Interview Results</h2>
            <p style="color: #a0a0b0;">Your comprehensive performance analysis</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Run evaluation if not done yet
    if not st.session_state.get("final_scores"):
        with st.spinner("Analyzing your performance..."):
            _run_evaluation()

    final_scores = st.session_state.get("final_scores")
    evaluations = st.session_state.get("evaluations", [])

    if not final_scores:
        st.error("Evaluation could not be completed.")
        if st.button("← Back to Home"):
            st.session_state.page = "home"
            st.rerun()
        return

    overall = final_scores.get("overall_score", 0)
    badge_class = get_score_badge_class(overall)
    score_label = get_score_label(overall)

    # Overall score hero
    st.markdown(
        f"""
        <div style="text-align: center; padding: 30px; 
                    background: rgba(0,212,255,0.08); border-radius: 16px; margin: 20px 0;">
            <h1 style="font-size: 4rem; margin: 0; color: #00d4ff;">{overall:.1f}</h1>
            <p style="font-size: 1.2rem; color: #a0a0b0;">Overall Score / 100</p>
            <span class="score-badge {badge_class}">{score_label}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Score metrics grid
    st.markdown("### Performance Metrics")
    metrics = [
        ("Communication", final_scores.get("communication", 0)),
        ("Technical Knowledge", final_scores.get("technical_knowledge", 0)),
        ("Grammar", final_scores.get("grammar", 0)),
        ("Semantic Similarity", final_scores.get("semantic_similarity", 0)),
        ("Keyword Coverage", final_scores.get("keyword_coverage", 0)),
        ("Vocabulary", final_scores.get("vocabulary", 0)),
        ("Confidence", final_scores.get("confidence", 0)),
        ("Fluency", final_scores.get("fluency", 0)),
    ]

    cols = st.columns(4)
    for idx, (label, score) in enumerate(metrics):
        with cols[idx % 4]:
            st.metric(label=label, value=f"{score:.1f}")

    st.markdown("---")

    # Charts row
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("### 🕸️ Performance Radar")
        _render_radar_chart(final_scores)

    with chart_col2:
        st.markdown("### 📈 Skill Matrix")
        _render_skill_matrix(final_scores)

    st.markdown("---")

    # Strengths and Weaknesses
    col_sw1, col_sw2 = st.columns(2)

    all_strengths: list[str] = []
    all_weaknesses: list[str] = []
    all_suggestions: list[str] = []

    for ev in evaluations:
        fb = ev.get("gemini_feedback", {})
        all_strengths.extend(fb.get("strengths", []))
        all_weaknesses.extend(fb.get("weaknesses", []))
        all_suggestions.extend(fb.get("suggestions", []))

    with col_sw1:
        st.markdown("### ✅ Strengths")
        unique_strengths = list(dict.fromkeys(all_strengths))[:8]
        for s in unique_strengths:
            st.markdown(f"- {s}")

    with col_sw2:
        st.markdown("### ⚠️ Areas for Improvement")
        unique_weaknesses = list(dict.fromkeys(all_weaknesses))[:8]
        for w in unique_weaknesses:
            st.markdown(f"- {w}")

    st.markdown("---")

    # Learning Roadmap
    st.markdown("### 🗺️ Learning Roadmap")
    roadmap = st.session_state.get("learning_roadmap", [])
    if roadmap:
        for item in roadmap:
            priority = item.get("priority", "Medium")
            priority_color = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(
                priority, "⚪"
            )
            st.markdown(
                f"""
                <div class="info-card">
                    {priority_color} <strong>[{priority}]</strong> {item.get('topic', '')}
                    <br><small style="color: #808090;">📚 {item.get('resource', '')}</small>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("---")

    # Question-wise breakdown
    st.markdown("### 📝 Question-wise Analysis")
    for ev in evaluations:
        q_idx = ev.get("question_index", 0) + 1
        q_scores = ev.get("scores", {})
        q_overall = q_scores.get("overall", 0)

        with st.expander(f"Question {q_idx} — Score: {q_overall:.1f}/100"):
            st.markdown(f"**Q:** {ev.get('question_text', '')}")
            st.markdown(f"**A:** {ev.get('answer_text', '')[:500]}")

            sub_cols = st.columns(4)
            sub_cols[0].metric("Grammar", f"{q_scores.get('grammar', 0):.1f}")
            sub_cols[1].metric("Semantic", f"{q_scores.get('semantic_similarity', 0):.1f}")
            sub_cols[2].metric("Keywords", f"{q_scores.get('keyword_coverage', 0):.1f}")
            sub_cols[3].metric("Fluency", f"{q_scores.get('fluency', 0):.1f}")

            fb = ev.get("gemini_feedback", {})
            if fb.get("suggestions"):
                st.markdown("**Suggestions:**")
                for sug in fb["suggestions"]:
                    st.markdown(f"- {sug}")

    st.markdown("---")

    # PDF Download
    col_dl1, col_dl2, col_dl3 = st.columns([1, 1, 1])
    with col_dl2:
        if st.button("📥 Download PDF Report", use_container_width=True):
            _generate_pdf_report(final_scores, evaluations)

    if st.session_state.get("report_path"):
        try:
            with open(st.session_state.report_path, "rb") as pdf_file:
                st.download_button(
                    label="⬇️ Save Report",
                    data=pdf_file.read(),
                    file_name="InterVue_Report.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
        except Exception as exc:
            logger.error("PDF download failed: %s", exc)

    # Navigation
    st.markdown("---")
    if st.button("🔄 Start New Interview"):
        _reset_session()
        st.session_state.page = "home"
        st.rerun()


def _run_evaluation() -> None:
    """Run the hybrid evaluation pipeline on all answers."""
    try:
        engine = EvaluationEngine()
        questions_data = st.session_state.get("questions", [])
        answers_data = st.session_state.get("answers", [])

        # Build InterviewQuestion objects
        questions = [
            InterviewQuestion(
                question=q.get("question", ""),
                type=q.get("type", "technical"),
                difficulty=q.get("difficulty", "Medium"),
                expected_keywords=q.get("expected_keywords", []),
                expected_concepts=q.get("expected_concepts", []),
                index=idx,
            )
            for idx, q in enumerate(questions_data)
        ]

        answer_texts = [a.get("transcribed_text", "") for a in answers_data]

        evaluations, final_scores = engine.evaluate_all(
            questions=questions,
            answers=answer_texts,
            role=st.session_state.get("role", ""),
        )

        st.session_state.evaluations = [ev.to_dict() for ev in evaluations]
        st.session_state.final_scores = final_scores.to_dict()

        # Generate learning roadmap
        roadmap = engine.generate_learning_roadmap(
            evaluations=evaluations,
            final_scores=final_scores,
            role=st.session_state.get("role", ""),
        )
        st.session_state.learning_roadmap = roadmap

        engine.cleanup()
        logger.info("Evaluation complete")

    except Exception as exc:
        logger.error("Evaluation failed: %s", exc)
        st.error(f"Evaluation failed: {exc}")


def _render_radar_chart(scores: dict[str, Any]) -> None:
    """Render a radar chart of performance metrics."""
    categories = [
        "Communication", "Technical", "Grammar",
        "Semantic", "Keywords", "Vocabulary",
        "Confidence", "Fluency",
    ]
    values = [
        scores.get("communication", 0),
        scores.get("technical_knowledge", 0),
        scores.get("grammar", 0),
        scores.get("semantic_similarity", 0),
        scores.get("keyword_coverage", 0),
        scores.get("vocabulary", 0),
        scores.get("confidence", 0),
        scores.get("fluency", 0),
    ]
    values.append(values[0])  # Close the polygon
    categories_closed = categories + [categories[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories_closed,
        fill="toself",
        fillcolor="rgba(0, 212, 255, 0.2)",
        line=dict(color="#00d4ff", width=2),
        name="Your Score",
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100],
                            gridcolor="rgba(255,255,255,0.1)"),
            bgcolor="rgba(0,0,0,0)",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        height=400,
        margin=dict(l=60, r=60, t=30, b=30),
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_skill_matrix(scores: dict[str, Any]) -> None:
    """Render a bar chart skill matrix."""
    categories = [
        "Communication", "Technical", "Grammar",
        "Semantic", "Keywords", "Vocabulary",
        "Confidence", "Fluency",
    ]
    values = [
        scores.get("communication", 0),
        scores.get("technical_knowledge", 0),
        scores.get("grammar", 0),
        scores.get("semantic_similarity", 0),
        scores.get("keyword_coverage", 0),
        scores.get("vocabulary", 0),
        scores.get("confidence", 0),
        scores.get("fluency", 0),
    ]

    colors_list = [
        "#00d4ff" if v >= 60 else "#ff9100" if v >= 40 else "#ff1744"
        for v in values
    ]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=categories,
        y=values,
        marker_color=colors_list,
        text=[f"{v:.0f}" for v in values],
        textposition="outside",
    ))
    fig.update_layout(
        yaxis=dict(range=[0, 105], gridcolor="rgba(255,255,255,0.1)"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e0e0e0"),
        height=400,
        margin=dict(l=40, r=20, t=30, b=60),
    )
    st.plotly_chart(fig, use_container_width=True)


def _generate_pdf_report(
    final_scores: dict[str, Any],
    evaluations: list[dict[str, Any]],
) -> None:
    """Generate and store PDF report."""
    with st.spinner("Generating PDF report..."):
        try:
            all_strengths: list[str] = []
            all_weaknesses: list[str] = []
            for ev in evaluations:
                fb = ev.get("gemini_feedback", {})
                all_strengths.extend(fb.get("strengths", []))
                all_weaknesses.extend(fb.get("weaknesses", []))

            resume = st.session_state.get("structured_resume", {})
            report_service = ReportService()
            report_path = report_service.generate_report(
                candidate_name=resume.get("name", "Candidate"),
                role=st.session_state.get("role", ""),
                difficulty=st.session_state.get("difficulty", ""),
                final_scores=final_scores,
                evaluations=evaluations,
                roadmap=st.session_state.get("learning_roadmap", []),
                strengths=list(dict.fromkeys(all_strengths)),
                weaknesses=list(dict.fromkeys(all_weaknesses)),
            )
            st.session_state.report_path = str(report_path)
            st.success("Report generated! Click below to download.")
            st.rerun()

        except Exception as exc:
            logger.error("Report generation failed: %s", exc)
            st.error(f"Report generation failed: {exc}")


def _reset_session() -> None:
    """Reset interview session state for a new interview."""
    keys_to_reset = [
        "interview_started", "interview_complete", "questions",
        "current_question_index", "answers", "evaluations",
        "final_scores", "report_path", "learning_roadmap",
        "current_audio_path",
    ]
    for key in keys_to_reset:
        if key in st.session_state:
            del st.session_state[key]
