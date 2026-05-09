# Data Sorter Agent

> AI-powered data sorting web application for CSV, Excel, and JSON files. Sort, filter, search, and export your data using natural language — powered by Ollama, Google Gemini, OpenAI, or Claude.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-lightgrey?logo=flask)](https://flask.palletsprojects.com)
[![Pandas](https://img.shields.io/badge/Pandas-2.0%2B-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![Ollama](https://img.shields.io/badge/Ollama-supported-5B5B5B?logo=ollama)](https://ollama.com)
[![Gemini](https://img.shields.io/badge/Gemini-supported-4285F4?logo=google)](https://ai.google.dev)
[![OpenAI](https://img.shields.io/badge/OpenAI-supported-412991?logo=openai)](https://openai.com)

---

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [Installation Guide](#installation-guide)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Endpoints](#api-endpoints)
- [Supported File Formats](#supported-file-formats)
- [AI Providers](#ai-providers)
- [Docker Deployment](#docker-deployment)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- **Natural Language Data Sorting** — Sort your data by simply typing "sort by revenue descending" or "order by name ascending" in natural language
- **AI-Powered Data Filtering** — Filter records with conversational queries like "show me sales above $1000" or "find products from region North America"
- **Smart Data Search** — Search across columns with contains, exact match, regex, or range operators
- **Multi-Format File Upload** — Drag-and-drop support for CSV, Excel (.xlsx/.xls), JSON, and TSV files
- **Flexible AI Backend** — Choose between local Ollama (free, no API key) or cloud providers like Google Gemini, OpenAI, or Anthropic Claude
- **One-Click Export** — Download processed results as CSV, Excel (XLSX), or JSON
- **Voice Input** — Speak your data queries using browser voice recognition (Chrome/Edge)
- **Dark Professional UI** — Modern, accessible interface designed for business users
- **Zero-Hallucination Processing** — Only operates on your actual uploaded data, never fabricates results
- **Session-Based Workflow** — Multi-step clarification ensures accurate data operations
- **Rate Limiting & Security** — XSS protection via Bleach, rate-limited API endpoints

---

## Quick Start

### Option 1: Ollama (Free, Local, No API Key)

```bash
# 1. Install Ollama from https://ollama.com
# 2. Pull a model
ollama pull llama3.2

# 3. Clone and install
git clone https://github.com/yourusername/datasorter.git
cd datasorter
pip install -r requirements.txt

# 4. Configure
echo "LLM_PROVIDER=ollama" > .env

# 5. Start
python server.py
```

Open **http://localhost:5000** in your browser.

### Option 2: Google Gemini (Cloud, Free Tier)

```bash
git clone https://github.com/yourusername/datasorter.git
cd datasorter
pip install -r requirements.txt

# Get API key at https://aistudio.google.com/apikey
echo "LLM_PROVIDER=gemini" > .env
echo "LLM_API_KEY=your-gemini-key" >> .env

python server.py
```

---

## Installation Guide

### Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| [Python](https://python.org) | 3.10+ | Required |
| [pip](https://pip.pypa.io) | Latest | Comes with Python |
| [Ollama](https://ollama.com) | Latest | Only for local AI (optional) |

### Step-by-Step

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Optional: Add OpenAI support
pip install openai

# 4. Optional: Add Anthropic Claude support
pip install anthropic

# 5. Configure
cp .env.example .env
# Edit .env with your preferred AI provider and API key

# 6. Start the server
python server.py
```

### Verify Installation

```bash
python -c "import flask, pandas; print('Installation OK')"
```

---

## Configuration

Edit the `.env` file in the project root:

```env
# AI Provider: ollama, gemini, openai, or anthropic
LLM_PROVIDER=ollama

# API key (required for cloud providers, leave empty for Ollama)
LLM_API_KEY=

# Model selection for each provider
OLLAMA_MODEL=llama3.2:latest
GEMINI_MODEL=gemini-2.0-flash
OPENAI_MODEL=gpt-4o-mini
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022

# Response settings
MAX_TOKENS=512
TEMPERATURE=0.1

# Flask settings
SECRET_KEY=change-this-to-a-random-secret-key
```

---

## Usage

### 1. Upload Your Data
Drag and drop a CSV, Excel, JSON, or TSV file into the sidebar, or click to browse.

### 2. Answer Clarifying Questions
Before processing, answer three questions about your goal:
- **Output format & timeframe** (e.g., "PDF report by end of day")
- **Business purpose** (e.g., "Identify top products for quarterly review")
- **Sorting rules** (e.g., "Sort by Revenue descending, then Date ascending")

### 3. Chat with Your Data
Type requests in natural language:
- `"Sort by revenue in descending order"`
- `"Search for products containing laptop"`
- `"Show all records where sales > 1000"`
- `"Filter by region equals North America"`
- `"Export results as Excel"`

### 4. Use Sidebar Buttons
- **Sort Data** — pick columns and order
- **Search Data** — search by contains, exact, regex, or range
- **Filter Data** — add multiple conditions
- **View Schema** — see column details and types
- **View Sample** — preview first 10 rows
- **Export Results** — download as CSV, XLSX, or JSON

### 5. Voice Input
Click the microphone icon to speak your request (Chrome/Edge recommended).

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Web interface |
| GET | `/api/health` | Health check |
| POST | `/api/session/new` | Create new session |
| POST | `/api/upload` | Upload data file |
| POST | `/api/clarify` | Submit clarification answer |
| POST | `/api/chat` | Send natural language query |
| POST | `/api/sort` | Sort data by columns |
| POST | `/api/search` | Search data in column |
| POST | `/api/filter` | Filter data by conditions |
| POST | `/api/schema` | Get table schema |
| POST | `/api/sample` | Get sample rows |
| POST | `/api/export` | Export results |

All endpoints (except `/` and `/api/health`) require `session_id` in the request body.

---

## Supported File Formats

| Format | Extension | Read | Export |
|--------|-----------|------|--------|
| CSV | `.csv` | ✅ | ✅ |
| Excel | `.xlsx`, `.xls` | ✅ | ✅ |
| JSON | `.json` | ✅ | ✅ |
| TSV | `.tsv` | ✅ | ❌ |

---

## AI Providers

| Provider | Cost | Speed | Setup | Internet |
|----------|------|-------|-------|----------|
| **Ollama** | Free | Slow (~70s) | Easy | No |
| **Gemini** | Free tier | Fast | Easy | Yes |
| **OpenAI** | Paid | Fast | Easy | Yes |
| **Claude** | Paid | Medium | Easy | Yes |

See [configure_ai_models.md](configure_ai_models.md) for detailed setup guides for each provider.

---

## Docker Deployment

```bash
# Build the image
docker build -t datasorter .

# Run with Ollama (no API key needed)
docker run -p 5000:5000 datasorter

# Run with cloud API key
docker run -p 5000:5000 --env-file .env datasorter
```

For production deployment, see [PRODUCTION.md](PRODUCTION.md).

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.10+, Flask 3.0 |
| **Data Processing** | Pandas 2.0+, OpenPyXL |
| **AI / LLM** | Ollama, Google Gemini, OpenAI, Anthropic Claude |
| **Frontend** | Vanilla JavaScript, CSS3, HTML5 |
| **Security** | Bleach (XSS prevention), Flask-Limiter (rate limiting) |
| **Production** | Waitress (Windows), Gunicorn (Linux), Docker |
| **Configuration** | python-dotenv |

---

## Project Structure

```
datasorter/
├── agent/                  # AI agent modules
│   ├── agent.py           # Main agent class
│   ├── data_engine.py     # Data operations (sort, filter, search)
│   ├── data_loader.py     # File loading (CSV, Excel, JSON, TSV)
│   ├── llm_client.py      # AI provider interface
│   ├── logger.py          # Logging configuration
│   ├── system_prompt.py   # AI system prompts
│   ├── validator.py       # Input validation & export
│   └── voice_input.py     # Voice recognition module
├── static/
│   ├── css/style.css      # Application styles
│   └── js/app.js          # Frontend application
├── templates/
│   └── index.html         # Single-page application
├── .env.example           # Environment configuration template
├── server.py              # Flask server and API
├── config.py              # Configuration loader
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container configuration
├── README.md              # This file
└── configure_ai_models.md # AI provider guides
```

---

## Troubleshooting

| Issue | Cause | Solution |
|-------|-------|----------|
| "LLM_API_KEY is required" | No API key configured | Set `LLM_PROVIDER=ollama` or add API key |
| "No data loaded" | No file uploaded | Upload a CSV, Excel, or JSON file first |
| Server won't start | Port 5000 in use | Kill the process or change port in `server.py` |
| Ollama slow | First request loads model | Subsequent requests are faster |
| Export fails | No results to export | Run a sort, search, or filter first |
| Voice input not working | Unsupported browser | Use Chrome or Edge |
| 429 Too Many Requests | Rate limit exceeded | Wait a minute and try again |

---

## License

MIT License — free for personal and commercial use.

---

## Keywords

AI data sorting, CSV sorter, Excel sorter, data analysis tool, natural language data processing, AI spreadsheet tool, data filter tool, pandas web interface, local AI data sorting, Ollama data analysis, Gemini data processing, free data sorting tool, open source data sorter, business intelligence tool
