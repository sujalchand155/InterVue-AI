"""
Application-wide constants for roles, difficulty levels, and UI theming.
"""

from typing import Final

# Available interview roles
ROLES: Final[list[str]] = [
    "Software Engineer",
    "Data Scientist",
    "Machine Learning Engineer",
    "Full Stack Developer",
    "Backend Developer",
    "Frontend Developer",
    "DevOps Engineer",
    "Cloud Engineer",
    "Product Manager",
    "Business Analyst",
]

# Difficulty levels
DIFFICULTY_LEVELS: Final[list[str]] = ["Easy", "Medium", "Hard"]

# Question types returned by Gemini
QUESTION_TYPES: Final[list[str]] = [
    "technical",
    "behavioral",
    "project-based",
    "conceptual",
    "problem-solving",
]

# Resume section headers for section detection
RESUME_SECTIONS: Final[list[str]] = [
    "experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "summary",
    "objective",
    "achievements",
    "contact",
]

# Common technical skill keywords for NLP extraction
COMMON_SKILLS: Final[list[str]] = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "react", "angular", "vue", "node.js", "django", "flask", "fastapi",
    "spring", "docker", "kubernetes", "aws", "azure", "gcp",
    "sql", "mongodb", "postgresql", "mysql", "redis",
    "machine learning", "deep learning", "nlp", "computer vision",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy",
    "git", "ci/cd", "agile", "scrum", "rest api", "graphql",
    "html", "css", "tailwind", "bootstrap", "linux", "bash",
    "data analysis", "statistics", "spark", "hadoop", "kafka",
]

# Filler words detected during fluency analysis
FILLER_WORDS: Final[list[str]] = [
    "um", "uh", "like", "you know", "basically", "actually",
    "literally", "sort of", "kind of", "i mean", "right",
    "so yeah", "well", "okay so", "hmm", "ah",
]

# Dark theme CSS for Streamlit
DARK_THEME_CSS: Final[str] = """
<style>
    /* Main background */
    .stApp {
        background: linear-gradient(135deg, #0f0f23 0%, #1a1a2e 50%, #16213e 100%);
        color: #e0e0e0;
    }

    /* Headers */
    h1, h2, h3, h4 {
        color: #00d4ff !important;
        font-family: 'Segoe UI', sans-serif;
    }

    /* Metric cards */
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(0, 212, 255, 0.3);
        border-radius: 12px;
        padding: 15px;
        backdrop-filter: blur(10px);
    }

    div[data-testid="stMetric"] label {
        color: #a0a0b0 !important;
    }

    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        color: #00d4ff !important;
        font-size: 28px !important;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #00d4ff, #7b2ff7);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.6rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 25px rgba(0, 212, 255, 0.4);
    }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: rgba(15, 15, 35, 0.95);
        border-right: 1px solid rgba(0, 212, 255, 0.2);
    }

    /* File uploader */
    div[data-testid="stFileUploader"] {
        border: 2px dashed rgba(0, 212, 255, 0.4);
        border-radius: 12px;
        padding: 20px;
    }

    /* Progress bar */
    .stProgress > div > div {
        background: linear-gradient(90deg, #00d4ff, #7b2ff7);
    }

    /* Info boxes */
    .info-card {
        background: rgba(0, 212, 255, 0.08);
        border-left: 4px solid #00d4ff;
        padding: 16px;
        border-radius: 8px;
        margin: 10px 0;
    }

    .score-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-weight: bold;
        font-size: 14px;
    }

    .score-excellent { background: #00c853; color: white; }
    .score-good { background: #ffd600; color: #333; }
    .score-average { background: #ff9100; color: white; }
    .score-poor { background: #ff1744; color: white; }

    /* Hide Streamlit branding */
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
"""
