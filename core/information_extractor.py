"""
Structured information extraction from resume text.
Uses spaCy NER, Sentence Transformers, and section detection.
Email and phone use regex; all other fields use NLP-based extraction.
"""

import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Optional

import spacy
from sentence_transformers import SentenceTransformer, util

from utils.constants import COMMON_SKILLS, RESUME_SECTIONS

logger = logging.getLogger(__name__)


@dataclass
class StructuredResume:
    """Data class representing structured resume information."""

    name: str = ""
    email: str = ""
    phone: str = ""
    skills: list[str] = field(default_factory=list)
    projects: list[dict[str, str]] = field(default_factory=list)
    education: list[dict[str, str]] = field(default_factory=list)
    experience: list[dict[str, str]] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    summary: str = ""
    raw_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


class InformationExtractor:
    """
    Extracts structured information from raw resume text using NLP.
    Combines spaCy NER, semantic similarity, and section detection.
    """

    # Regex patterns for email and phone (as specified)
    EMAIL_PATTERN = re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
    )
    PHONE_PATTERN = re.compile(
        r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}"
    )

    def __init__(self) -> None:
        """Initialize NLP models for information extraction."""
        self._nlp: Optional[Any] = None
        self._sentence_model: Optional[SentenceTransformer] = None
        self._models_loaded: bool = False

    def _load_models(self) -> None:
        """Lazy-load spaCy and Sentence Transformer models."""
        if self._models_loaded:
            return

        try:
            logger.info("Loading spaCy model...")
            self._nlp = spacy.load("en_core_web_sm")
        except OSError:
            logger.warning("spaCy model not found, downloading...")
            from spacy.cli import download
            download("en_core_web_sm")
            self._nlp = spacy.load("en_core_web_sm")

        try:
            logger.info("Loading Sentence Transformer model...")
            self._sentence_model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception as exc:
            logger.error("Failed to load Sentence Transformer: %s", exc)
            raise RuntimeError(f"Could not load embedding model: {exc}") from exc

        self._models_loaded = True

    def extract(self, raw_text: str) -> StructuredResume:
        """
        Extract structured information from raw resume text.

        Args:
            raw_text: Plain text extracted from resume PDF.

        Returns:
            StructuredResume object with all extracted fields.
        """
        self._load_models()

        if not raw_text or not raw_text.strip():
            raise ValueError("Empty resume text provided")

        resume = StructuredResume(raw_text=raw_text)

        # Extract contact information
        resume.email = self._extract_email(raw_text)
        resume.phone = self._extract_phone(raw_text)
        resume.name = self._extract_name(raw_text)

        # Detect and parse sections
        sections = self._detect_sections(raw_text)

        resume.skills = self._extract_skills(raw_text, sections.get("skills", ""))
        resume.education = self._extract_education(sections.get("education", ""))
        resume.experience = self._extract_experience(sections.get("experience", ""))
        resume.projects = self._extract_projects(sections.get("projects", ""))
        resume.certifications = self._extract_certifications(
            sections.get("certifications", "")
        )
        resume.summary = sections.get("summary", "") or sections.get("objective", "")

        logger.info(
            "Extracted resume: %d skills, %d experiences, %d projects",
            len(resume.skills),
            len(resume.experience),
            len(resume.projects),
        )
        return resume

    def _extract_email(self, text: str) -> str:
        """Extract email address using regex."""
        match = self.EMAIL_PATTERN.search(text)
        return match.group() if match else ""

    def _extract_phone(self, text: str) -> str:
        """Extract phone number using regex."""
        match = self.PHONE_PATTERN.search(text)
        return match.group().strip() if match else ""

    def _extract_name(self, text: str) -> str:
        """Extract candidate name using spaCy NER from the first few lines."""
        assert self._nlp is not None
        first_lines = "\n".join(text.split("\n")[:5])
        doc = self._nlp(first_lines)

        for ent in doc.ents:
            if ent.label_ == "PERSON":
                return ent.text.strip()

        # Fallback: use first non-empty line if it looks like a name
        for line in text.split("\n"):
            line = line.strip()
            if line and len(line.split()) <= 4 and not self.EMAIL_PATTERN.search(line):
                return line

        return "Candidate"

    def _detect_sections(self, text: str) -> dict[str, str]:
        """
        Detect resume sections using semantic similarity with section headers.
        Uses Sentence Transformers to match lines to known section types.
        """
        assert self._sentence_model is not None

        lines = text.split("\n")
        sections: dict[str, str] = {}
        current_section = "general"
        current_content: list[str] = []

        # Pre-compute section header embeddings
        section_headers = [s.upper() for s in RESUME_SECTIONS]
        header_embeddings = self._sentence_model.encode(section_headers)

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            # Check if line is a section header using semantic similarity
            detected_section = self._match_section_header(
                stripped, section_headers, header_embeddings
            )

            if detected_section:
                # Save previous section content
                if current_content:
                    sections[current_section] = "\n".join(current_content)
                current_section = detected_section
                current_content = []
            else:
                current_content.append(stripped)

        # Save last section
        if current_content:
            sections[current_section] = "\n".join(current_content)

        return sections

    def _match_section_header(
        self,
        line: str,
        headers: list[str],
        header_embeddings: Any,
    ) -> Optional[str]:
        """Match a line to a section header using cosine similarity."""
        assert self._sentence_model is not None

        # Short uppercase lines are likely headers
        if len(line) > 60:
            return None

        line_embedding = self._sentence_model.encode(line.upper())
        similarities = util.cos_sim(line_embedding, header_embeddings)[0]

        best_idx = int(similarities.argmax())
        best_score = float(similarities[best_idx])

        if best_score > 0.5:
            return RESUME_SECTIONS[best_idx]

        # Also check direct keyword match for short lines
        line_lower = line.lower().strip(":-•| ")
        for section in RESUME_SECTIONS:
            if section in line_lower and len(line_lower) < 40:
                return section

        return None

    def _extract_skills(self, full_text: str, skills_section: str) -> list[str]:
        """
        Extract skills using spaCy token analysis and semantic matching
        against a known skills vocabulary.
        """
        assert self._nlp is not None
        assert self._sentence_model is not None

        search_text = skills_section if skills_section else full_text
        search_lower = search_text.lower()
        full_lower = full_text.lower()

        found_skills: set[str] = set()

        # Match against known skill vocabulary
        for skill in COMMON_SKILLS:
            if skill in search_lower or skill in full_lower:
                found_skills.add(skill.title())

        # Use spaCy to find noun phrases that might be skills
        doc = self._nlp(search_text[:3000])
        for chunk in doc.noun_chunks:
            phrase = chunk.text.strip().lower()
            if 2 <= len(phrase) <= 30 and not phrase.startswith(("the ", "a ")):
                # Check semantic similarity to known skills
                for skill in COMMON_SKILLS:
                    if skill in phrase or phrase in skill:
                        found_skills.add(skill.title())

        # Extract comma/pipe-separated items from skills section
        if skills_section:
            for separator in [",", "|", "•", "·", ";"]:
                if separator in skills_section:
                    items = skills_section.split(separator)
                    for item in items:
                        cleaned = item.strip().strip("-• ")
                        if 1 < len(cleaned) < 40:
                            found_skills.add(cleaned)

        return sorted(found_skills)[:30]

    def _extract_education(self, education_section: str) -> list[dict[str, str]]:
        """Extract education entries using spaCy NER for organizations and dates."""
        if not education_section:
            return []

        assert self._nlp is not None
        entries: list[dict[str, str]] = []

        # Split by common delimiters (double newline or bullet points)
        blocks = re.split(r"\n\s*\n|(?=•|●|▪|–|-\s)", education_section)

        for block in blocks:
            block = block.strip().strip("•●▪-– ")
            if not block or len(block) < 5:
                continue

            doc = self._nlp(block)
            entry: dict[str, str] = {
                "institution": "",
                "degree": "",
                "year": "",
                "details": block,
            }

            for ent in doc.ents:
                if ent.label_ == "ORG":
                    entry["institution"] = ent.text
                elif ent.label_ == "DATE":
                    entry["year"] = ent.text

            # Detect degree keywords
            degree_keywords = [
                "bachelor", "master", "phd", "b.e", "b.tech", "m.tech",
                "b.sc", "m.sc", "mba", "bca", "mca", "diploma", "degree",
            ]
            block_lower = block.lower()
            for keyword in degree_keywords:
                if keyword in block_lower:
                    # Extract the line containing the degree
                    for line in block.split("\n"):
                        if keyword in line.lower():
                            entry["degree"] = line.strip()
                            break
                    break

            entries.append(entry)

        return entries[:5]

    def _extract_experience(self, experience_section: str) -> list[dict[str, str]]:
        """Extract work experience entries using NER and pattern detection."""
        if not experience_section:
            return []

        assert self._nlp is not None
        entries: list[dict[str, str]] = []

        blocks = re.split(r"\n\s*\n|(?=•|●|▪)", experience_section)

        for block in blocks:
            block = block.strip().strip("•●▪-– ")
            if not block or len(block) < 10:
                continue

            doc = self._nlp(block)
            entry: dict[str, str] = {
                "company": "",
                "role": "",
                "duration": "",
                "description": block,
            }

            for ent in doc.ents:
                if ent.label_ == "ORG" and not entry["company"]:
                    entry["company"] = ent.text
                elif ent.label_ == "DATE":
                    entry["duration"] = ent.text

            # First line often contains role/title
            lines = block.split("\n")
            if lines:
                entry["role"] = lines[0].strip()

            entries.append(entry)

        return entries[:8]

    def _extract_projects(self, projects_section: str) -> list[dict[str, str]]:
        """Extract project entries from the projects section."""
        if not projects_section:
            return []

        projects: list[dict[str, str]] = []
        blocks = re.split(r"\n\s*\n|(?=•|●|▪|Project)", projects_section)

        for block in blocks:
            block = block.strip().strip("•●▪-– ")
            if not block or len(block) < 10:
                continue

            lines = block.split("\n")
            project: dict[str, str] = {
                "name": lines[0].strip() if lines else "Project",
                "description": block,
                "technologies": "",
            }

            # Extract technologies mentioned
            tech_found = []
            block_lower = block.lower()
            for skill in COMMON_SKILLS:
                if skill in block_lower:
                    tech_found.append(skill.title())
            project["technologies"] = ", ".join(tech_found[:10])

            projects.append(project)

        return projects[:6]

    def _extract_certifications(self, cert_section: str) -> list[str]:
        """Extract certification names from the certifications section."""
        if not cert_section:
            return []

        certifications: list[str] = []
        lines = cert_section.split("\n")

        for line in lines:
            line = line.strip().strip("•●▪-– ")
            if line and len(line) > 3:
                certifications.append(line)

        return certifications[:10]
