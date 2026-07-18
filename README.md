# InterVue AI

**Resume-Based AI Interview Performance Analyzer**

A Final Year B.E. project that creates an AI interviewer asking questions based on uploaded resumes and evaluates candidates using NLP and LLMs.

---

## Features

- **Resume Parsing** — Extract text from PDF resumes using PyMuPDF
- **NLP Information Extraction** — Structured data extraction using spaCy NER, Sentence Transformers, and section detection
- **AI Question Generation** — Gemini generates 5 tailored interview questions from structured resume data
- **Voice Interview** — Text-to-Speech (gTTS) for questions, Speech-to-Text (Whisper) for answers
- **Hybrid Evaluation** — Combines LanguageTool, Sentence Transformers, spaCy, NLTK, and Gemini feedback
- **Performance Dashboard** — Radar charts, skill matrix, strengths/weaknesses analysis
- **PDF Report** — Downloadable professional interview report via ReportLab

---

## Project Structure

```
InterVue-AI/
├── app.py                          # Main Streamlit entry point
├── config.py                       # Configuration and environment variables
├── requirements.txt                # Python dependencies
├── .env                            # API keys (not committed)
├── .gitignore
├── README.md
├── assets/                         # Static assets
├── uploads/                        # Uploaded resume files
├── reports/                        # Generated PDF reports
├── temp_audio/                     # Temporary audio files
├── core/
│   ├── resume_parser.py            # PyMuPDF resume text extraction
│   ├── information_extractor.py    # NLP-based structured extraction
│   ├── interview_manager.py        # Interview session management
│   └── evaluation_engine.py        # Hybrid evaluation orchestrator
├── services/
│   ├── gemini_service.py           # Google Gemini API integration
│   ├── tts_service.py              # gTTS text-to-speech
│   ├── stt_service.py              # Whisper speech-to-text
│   └── report_service.py           # ReportLab PDF generation
├── nlp/
│   ├── grammar.py                  # LanguageTool grammar analysis
│   ├── semantic_similarity.py      # Sentence Transformer similarity
│   ├── keyword_matcher.py          # Keyword coverage analysis
│   ├── vocabulary.py               # spaCy vocabulary richness
│   ├── filler_detector.py          # NLTK filler word detection
│   └── score_calculator.py         # Weighted score computation
├── utils/
│   ├── helpers.py                  # Utility functions
│   └── constants.py                # App constants and theme CSS
└── pages/
    ├── home.py                     # Resume upload and settings
    ├── interview.py                # Interview session page
    └── results.py                  # Results dashboard
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Frontend | Streamlit |
| Backend | Python |
| LLM | Google Gemini API |
| Speech-to-Text | OpenAI Whisper |
| Text-to-Speech | gTTS |
| Resume Parsing | PyMuPDF |
| NLP | spaCy, Sentence Transformers, NLTK, LanguageTool |
| Visualization | Plotly |
| Report Generation | ReportLab |

---

## Installation

### Prerequisites

- Python 3.10 or higher
- pip package manager
- Google Gemini API key

### Step 1: Clone / Navigate to Project

```bash
cd InterVue-AI
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Download NLP Models

```bash
python -m spacy download en_core_web_sm
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab')"
```

### Step 5: Configure Environment

Edit the `.env` file and add your Gemini API key:

```
GEMINI_API_KEY=your_actual_api_key_here
```

---

## How to Run

```bash
streamlit run app.py
```

The application opens at `http://localhost:8501`.

---

## Usage Flow

1. **Upload Resume** — Upload a PDF resume on the home page
2. **Select Role & Difficulty** — Choose target role and interview difficulty
3. **Start Interview** — AI generates 5 tailored questions
4. **Answer Questions** — Listen to questions via TTS, record or type answers
5. **View Results** — Comprehensive dashboard with scores, charts, and feedback
6. **Download Report** — Generate and download a PDF performance report

---

## Evaluation Pipeline

The hybrid evaluation combines multiple NLP techniques:

| Metric | Tool | Weight |
|--------|------|--------|
| Grammar | LanguageTool | 10% |
| Semantic Similarity | Sentence Transformers | 15% |
| Keyword Coverage | NLP Matcher | 15% |
| Technical Completeness | Gemini (qualitative) | 25% |
| Vocabulary Richness | spaCy | 10% |
| Fluency | NLTK Filler Detection | 5% |
| Confidence | NLTK + Heuristics | 5% |
| Communication | Derived (Fluency + Vocab + Confidence) | 15% |

**Important:** The application calculates all final scores. Gemini provides only qualitative feedback (strengths, weaknesses, suggestions, missing concepts).

---

## Architecture

The project follows **Clean Architecture** principles:

- **Presentation Layer** — Streamlit pages (`pages/`)
- **Business Logic** — Core modules (`core/`)
- **Services Layer** — External API integrations (`services/`)
- **NLP Layer** — Analysis modules (`nlp/`)
- **Utilities** — Helpers and constants (`utils/`)

---

## License

This project is developed as a Final Year B.E. academic project.
