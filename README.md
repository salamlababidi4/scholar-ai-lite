# Scholar AI Lite

An AI-powered academic research assistant combining local Retrieval-Augmented Generation (RAG), automated research paper processing, bibliometric analysis, interactive dashboards, and Excel reporting.

Developed as a lightweight academic research platform for an internship project, using free and open-source technologies without relying on paid AI APIs.

## Key Features

### AI Research Assistant

- Natural-language research chatbot.
- Semantic search across uploaded research papers.
- Individual paper or entire library querying.
- Context-aware answers using Retrieval-Augmented Generation.
- Supporting research passages, page numbers, and similarity scores.
- Local LLM inference through Ollama.
- Interactive side-by-side PDF viewer.
- Automatic navigation to retrieved source pages.
- Coordinate-based research passage highlighting.
- PDF page navigation and original document download.

### Automated PDF Processing

- Research paper PDF upload.
- Automatic metadata extraction.
- Editable title, authors, abstract, DOI, publication year, and publication source.
- Page-aware text extraction and chunking.
- Automatic embedding generation and vector indexing.

### Research Paper Library

- Centralized research paper collection.
- Search by title and author.
- Publication year filtering.
- Expandable paper details.
- DOI links and abstract viewing.

### Bibliometric Analysis

- Scopus CSV import.
- Duplicate publication detection using Scopus EIDs.
- Publication trends.
- Total, average, and median citations.
- Dataset H-index.
- Author productivity analysis.
- Keyword frequency analysis.
- Publication source analysis.
- Automatic country extraction from affiliations.
- Geographic publication distribution.
- Document type analysis.
- Citation distribution.

### Dashboards and Reporting

- Interactive bibliometric dashboards.
- Publication and citation visualizations.
- Geographic distribution charts.
- Formatted Excel reports containing 11 analytical worksheets.
- Downloadable cleaned research data.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Frontend | Streamlit |
| Backend | FastAPI |
| Database | PostgreSQL |
| Vector database extension | pgvector |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| PDF processing | PyMuPDF |
| Embedding model | all-MiniLM-L6-v2 |
| Local language model | Qwen2.5 1.5B |
| LLM runtime | Ollama |
| Data analysis | Pandas |
| Country normalization | Pycountry |
| Excel reporting | OpenPyXL |
| Containerization | Docker |
| Version control | Git and GitHub |

## System Architecture

```text
                 Streamlit Frontend
                         |
          +--------------+--------------+
          |                             |
      FastAPI Backend           Bibliometric Engine
          |                             |
    PDF Processing                 Scopus CSV
          |                             |
    Text Chunking                 Pandas Analysis
          |                             |
    Embedding Model              Interactive Charts
          |                             |
 PostgreSQL + pgvector             Excel Reports
          |
    Semantic Retrieval
          |
      RAG Pipeline
          |
     Ollama / Qwen
          |
    Research Answer
```

## Installation

### Prerequisites

- Python 3.12
- Git
- Docker Desktop
- Ollama

### 1. Clone the repository

```bash
git clone https://github.com/salamlababidi4/scholar-ai-lite.git
cd scholar-ai-lite
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file using the database configuration required by the Docker Compose and backend settings.

Do not commit database credentials or environment files to GitHub.

### 5. Start the database

Start Docker Desktop, then run:

```powershell
docker compose up -d
docker compose ps
```

Apply the database migrations:

```powershell
python -m alembic upgrade head
```

### 6. Install the local AI model

```powershell
ollama pull qwen2.5:1.5b
```

Ensure Ollama is running before using the research chatbot.

### 7. Start the backend

```powershell
python -m uvicorn backend.app.main:app --reload --port 8001
```

API documentation:

http://127.0.0.1:8001/docs

### 8. Start the frontend

Open another terminal, activate the virtual environment, and run:

```powershell
python -m streamlit run frontend/app.py
```

Application:

http://localhost:8501

## Research Workflow

1. Upload a research paper in PDF format.
2. Review automatically extracted metadata.
3. Confirm and process the paper.
4. Generate and store vector embeddings.
5. Ask research questions through the chatbot.
6. Review generated answers and supporting research sources.

## Bibliometric Workflow

1. Export publication records from Scopus in CSV format.
2. Upload the CSV file to the Bibliometric Analysis page.
3. Automatically process and analyze publication records.
4. Explore statistical and geographic dashboards.
5. Download the formatted Excel report.

## Privacy and Cost

Scholar AI Lite is designed to operate locally.

Research documents, embeddings, bibliometric datasets, and language model inference are processed locally without requiring paid AI APIs or external cloud processing services.

Development software and AI inference cost: $0, excluding hardware and electricity.

## Current Limitations

- AI-generated answers and extracted metadata require human verification.
- Metadata extraction and language model inference may be slow on CPU-based systems.
- Scanned PDFs may require OCR, which is not currently implemented.
- Country extraction depends on affiliation formatting and requires validation.
- Author names are not fully disambiguated.
- Citation statistics depend on the completeness of the uploaded dataset.
- Citation trends group accumulated citations by publication year.
- Advanced bibliometric networks are outside the current project scope.
- PDF highlighting relies on approximate text matching and may be incomplete for complex document layouts.
- The PDF viewer requires the frontend and backend to share access to local document storage.

## Future Improvements

- Improved metadata extraction performance.
- More accurate source citations.
- Enhanced author and affiliation normalization.
- OCR support for scanned documents.
- Automated evaluation of retrieval and answer accuracy.
- International research collaboration analysis.

## Developer

**Salam Lababidi**

Computer Engineering — Artificial Intelligence and Machine Learning

University of Balamand

## Project Status

Functional MVP developed for academic research and internship demonstration.