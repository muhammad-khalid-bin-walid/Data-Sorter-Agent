# Dependencies - Data Sorter Agent

## Overview

This project supports multiple AI providers. You can use **Ollama** (free, local, no API key) or cloud providers like **Google Gemini**, **OpenAI**, or **Anthropic Claude**.

---

## Required Dependencies (Always Installed)

| Package | Version | Purpose |
|---------|---------|---------|
| `flask` | >=3.0.0 | Web server framework |
| `flask-cors` | >=4.0.0 | Cross-origin requests |
| `flask-limiter` | >=3.0.0 | API rate limiting |
| `pandas` | >=2.0.0 | Data manipulation |
| `openpyxl` | >=3.1.0 | Excel file support |
| `python-dotenv` | >=1.0.0 | Config from `.env` file |
| `requests` | >=2.28.0 | HTTP client (Ollama API) |
| `bleach` | >=6.0.0 | Input sanitization |

## AI Provider Dependencies

| Provider | Package | When to Install |
|----------|---------|-----------------|
| **Ollama** | (built-in, uses `requests`) | Always available |
| **Google Gemini** | `google-genai>=0.2.0` | Only when using Gemini |
| **OpenAI** | `openai>=1.0.0` | Only when using OpenAI |
| **Anthropic** | `anthropic>=0.18.0` | Only when using Claude |

```bash
# Install all providers at once
pip install google-genai openai anthropic

# Or install only what you need
pip install google-genai     # For Gemini only
pip install openai           # For OpenAI only
pip install anthropic        # For Claude only
```

## Production Server (Auto-Selected)

| Package | Platform | Purpose |
|---------|----------|---------|
| `waitress` | Windows | Production WSGI server |
| `gunicorn` | Linux/Mac | Production WSGI server |

## Python Standard Library (No Install Needed)

| Module | Used In | Purpose |
|--------|---------|---------|
| `os` | server.py, agent/* | File paths, env vars |
| `sys` | server.py | System operations |
| `json` | server.py, llm_client.py | JSON parsing |
| `uuid` | server.py | Session IDs |
| `logging` | server.py | Application logging |
| `re` | data_engine.py, validator.py | Regex operations |
| `signal` | server.py | Graceful shutdown |
| `datetime` | server.py, validator.py | Timestamps |
| `time` | server.py | Request timing |
| `functools` | server.py | Decorators |

## Installation

```bash
# Minimal (Ollama only)
pip install -r requirements.txt

# Full (all providers)
pip install -r requirements.txt google-genai openai anthropic
```

## Dependency Tree

```
Data Sorter Agent
├── Flask (Web Server)
│   ├── flask-cors (CORS)
│   ├── flask-limiter (Rate Limiting)
│   └── werkzeug (File handling)
├── Pandas (Data Processing)
│   └── openpyxl (Excel I/O)
├── AI Layer
│   ├── Ollama via requests (Local)
│   ├── google-genai (Gemini cloud)
│   ├── openai (OpenAI cloud)
│   └── anthropic (Claude cloud)
└── Utilities
    ├── python-dotenv (config)
    ├── bleach (security)
    └── waitress / gunicorn (production)
```
