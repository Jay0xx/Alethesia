# Alethesia

**Alethesia** is a Claim & Citation Integrity Miner designed to analyze statements, extract atomic sub-claims, retrieve multi-source evidence from OpenAlex peer-reviewed academic publications and Tavily web search, evaluate truthfulness using Groq LLM reasoning (`llama-3.3-70b-versatile`), and compute citation integrity scores with Redis performance caching.

---

## Key Features

- **Multi-Source Evidence Retrieval**: Queries OpenAlex REST API for peer-reviewed academic papers and DOIs, combined with Tavily real-time web search.
- **Calibrated LLM Verification Engine**: Powered by Groq's `llama-3.3-70b-versatile` model with strict JSON formatting, conservative confidence scoring, and explicit evidence grounding.
- **Citation Integrity Scoring**: Computes a 0.0–1.0 citation score assessing reference authority, peer-review quality, and directness.
- **Redis Performance Caching**: Hashed SHA256 caching layer storing `VerifyResponse` objects with 24-hour TTL, short-circuiting duplicate requests for sub-millisecond responses.
- **Resilient Fallback Architecture**: Graceful exception handling ensuring the API never crashes during LLM rate limits, network timeouts, or Redis downtime.
- **Track 2 Quality Benchmark Engine**: Standalone evaluation system (`scripts/evaluate.py`) scoring accuracy, category precision, confidence calibration, and citation metrics against diverse test claims.
- **Telegraph Miner Registration**: Pre-configured [`miner.yaml`](file:///c:/Users/a/Alethesia/miner.yaml) ready for Telegraph miner submission.

---

## Tech Stack

| Component | Technology / Library |
| :--- | :--- |
| **Core Framework** | Python 3.11+, FastAPI, Uvicorn |
| **Data Validation** | Pydantic v2, `pydantic-settings` |
| **LLM Engine** | Groq SDK (`llama-3.3-70b-versatile`) |
| **Web Retrieval** | Tavily Python SDK (`tavily-python`) |
| **Academic Retrieval** | OpenAlex REST API via `httpx` |
| **Caching Layer** | Redis (`redis-py` with Upstash TLS support) |
| **Testing & Evaluation** | `pytest`, custom `ClaimEvaluator` |
| **Specification** | PyYAML (`miner.yaml`) |

---

## Environment Variables

| Variable | Description | Default / Format |
| :--- | :--- | :--- |
| `APP_NAME` | Application title | `Alethesia` |
| `ENVIRONMENT` | Deployment environment | `development` / `production` |
| `DEBUG` | Enable OpenAPI docs & debug mode | `True` / `False` |
| `API_V1_STR` | Versioned API prefix | `/api/v1` |
| `GROQ_API_KEY` | Groq API Key | `gsk_...` |
| `GROQ_MODEL` | Groq LLM model name | `llama-3.3-70b-versatile` |
| `TAVILY_API_KEY` | Tavily Web Search API Key | `tvly-...` |
| `REDIS_URL` | Redis / Upstash connection URL | `redis://localhost:6379/0` or `rediss://...` |

---

## Quick Start & Installation

### 1. Prerequisites
- Python 3.11+
- Groq API Key
- Tavily API Key
- Redis server or Upstash Redis URL

### 2. Environment Setup
```bash
python -m venv .venv

# On Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

# On Linux/macOS:
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment File
Create a `.env` file from `.env.example`:
```env
APP_NAME=Alethesia
ENVIRONMENT=development
DEBUG=True
API_V1_STR=/api/v1
GROQ_API_KEY=gsk_your_groq_key_here
GROQ_MODEL=llama-3.3-70b-versatile
TAVILY_API_KEY=tvly_your_tavily_key_here
REDIS_URL=redis://localhost:6379/0
```

---

## Running the Application

### Via Uvicorn
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Via Makefile
```bash
make run
```

The API endpoints will be accessible at:
- **Health Check**: `GET http://127.0.0.1:8000/health` -> `{"status": "ok"}`
- **Verification**: `POST http://127.0.0.1:8000/verify` (or `POST http://127.0.0.1:8000/api/v1/verify`)
- **OpenAPI Docs**: `http://127.0.0.1:8000/api/v1/openapi.json`

---

## Running Tests & Quality Evaluation

### Run Complete Test Suite
```bash
pytest -v
# OR via Makefile:
make test
```

### Run Track 2 Quality Evaluation Benchmark
```bash
python scripts/evaluate.py
# OR via Makefile:
make eval
```

---

## Telegraph Registration (`miner.yaml`)

Alethesia is pre-configured for Telegraph registration via `miner.yaml`:

```yaml
name: Alethesia
version: 1.0.0
endpoint: http://localhost:8000/verify
supported_intents:
  - fact_check
  - content_verification
  - claim_mining
  - citation_audit
  - research_synthesis
```
