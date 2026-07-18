"""
PDF report generation service using ReportLab.
Creates professional interview performance reports for download.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config import REPORTS_DIR
from utils.helpers import generate_unique_id

logger = logging.getLogger(__name__)


class ReportService:
    """
    Generates professional PDF reports of interview performance.
    Includes scores, feedback, and learning roadmap.
    """

    def __init__(self, output_dir: Optional[Path] = None) -> None:
        """
        Initialize report service.

        Args:
            output_dir: Directory for generated reports.
        """
        self._output_dir = output_dir or REPORTS_DIR
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(
        self,
        candidate_name: str,
        role: str,
        difficulty: str,
        final_scores: dict[str, Any],
        evaluations: list[dict[str, Any]],
        roadmap: list[dict[str, str]],
        strengths: list[str],
        weaknesses: list[str],
    ) -> Path:
        """
        Generate a comprehensive PDF interview report.

        Args:
            candidate_name: Name of the candidate.
            role: Interview role.
            difficulty: Difficulty level.
            final_scores: Final aggregated scores.
            evaluations: Per-question evaluation details.
            roadmap: Learning roadmap items.
            strengths: Aggregated strengths.
            weaknesses: Aggregated weaknesses.

        Returns:
            Path to the generated PDF file.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"InterVue_Report_{candidate_name}_{timestamp}.pdf"
        file_path = self._output_dir / filename.replace(" ", "_")

        try:
            doc = SimpleDocTemplate(
                str(file_path),
                pagesize=A4,
                rightMargin=50,
                leftMargin=50,
                topMargin=50,
                bottomMargin=50,
            )

            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                "CustomTitle",
                parent=styles["Title"],
                fontSize=24,
                textColor=colors.HexColor("#1a1a2e"),
                spaceAfter=20,
                alignment=TA_CENTER,
            )
            heading_style = ParagraphStyle(
                "CustomHeading",
                parent=styles["Heading2"],
                fontSize=16,
                textColor=colors.HexColor("#00d4ff"),
                spaceBefore=15,
                spaceAfter=10,
            )
            body_style = ParagraphStyle(
                "CustomBody",
                parent=styles["Normal"],
                fontSize=11,
                leading=16,
                alignment=TA_LEFT,
            )

            story: list[Any] = []

            # Title
            story.append(Paragraph("InterVue AI", title_style))
            story.append(Paragraph(
                "Interview Performance Report",
                ParagraphStyle("Subtitle", parent=styles["Normal"],
                               fontSize=14, alignment=TA_CENTER,
                               textColor=colors.grey),
            ))
            story.append(Spacer(1, 20))

            # Candidate info
            info_data = [
                ["Candidate", candidate_name],
                ["Role", role],
                ["Difficulty", difficulty],
                ["Date", datetime.now().strftime("%B %d, %Y")],
                ["Overall Score", f"{final_scores.get('overall_score', 0):.1f}/100"],
            ]
            info_table = Table(info_data, colWidths=[2 * inch, 4 * inch])
            info_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f0f5")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 11),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ]))
            story.append(info_table)
            story.append(Spacer(1, 20))

            # Score breakdown
            story.append(Paragraph("Score Breakdown", heading_style))
            score_keys = [
                ("Communication", "communication"),
                ("Technical Knowledge", "technical_knowledge"),
                ("Grammar", "grammar"),
                ("Semantic Similarity", "semantic_similarity"),
                ("Keyword Coverage", "keyword_coverage"),
                ("Vocabulary", "vocabulary"),
                ("Confidence", "confidence"),
                ("Fluency", "fluency"),
            ]
            score_data = [["Metric", "Score"]]
            for label, key in score_keys:
                score_data.append([label, f"{final_scores.get(key, 0):.1f}/100"])

            score_table = Table(score_data, colWidths=[3.5 * inch, 2.5 * inch])
            score_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, colors.HexColor("#f8f8fc")]),
            ]))
            story.append(score_table)
            story.append(Spacer(1, 15))

            # Strengths and Weaknesses
            story.append(Paragraph("Strengths", heading_style))
            for strength in strengths[:8]:
                story.append(Paragraph(f"• {strength}", body_style))

            story.append(Paragraph("Areas for Improvement", heading_style))
            for weakness in weaknesses[:8]:
                story.append(Paragraph(f"• {weakness}", body_style))

            # Question-wise summary
            story.append(Paragraph("Question-wise Analysis", heading_style))
            for ev in evaluations:
                q_idx = ev.get("question_index", 0) + 1
                q_score = ev.get("scores", {}).get("overall", 0)
                story.append(Paragraph(
                    f"Q{q_idx}: Score {q_score:.1f}/100",
                    ParagraphStyle("QHeading", parent=body_style,
                                   fontName="Helvetica-Bold"),
                ))
                story.append(Paragraph(
                    f"Question: {ev.get('question_text', '')[:200]}",
                    body_style,
                ))
                story.append(Spacer(1, 8))

            # Learning Roadmap
            story.append(Paragraph("Learning Roadmap", heading_style))
            if roadmap:
                roadmap_data = [["Priority", "Topic", "Resource"]]
                for item in roadmap:
                    roadmap_data.append([
                        item.get("priority", ""),
                        item.get("topic", ""),
                        item.get("resource", ""),
                    ])
                roadmap_table = Table(
                    roadmap_data,
                    colWidths=[1 * inch, 2.5 * inch, 2.5 * inch],
                )
                roadmap_table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ]))
                story.append(roadmap_table)

            # Footer
            story.append(Spacer(1, 30))
            story.append(Paragraph(
                f"Generated by InterVue AI | Report ID: {generate_unique_id()}",
                ParagraphStyle("Footer", parent=body_style,
                               fontSize=8, textColor=colors.grey,
                               alignment=TA_CENTER),
            ))

            doc.build(story)
            logger.info("Report generated: %s", file_path.name)
            return file_path

        except Exception as exc:
            logger.error("Report generation failed: %s", exc)
            raise RuntimeError(f"PDF report generation failed: {exc}") from exc
