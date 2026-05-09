# Configure AI Models - Data Sorter Agent

Choose your AI provider: **Ollama** (free, local), **Gemini**, **OpenAI**, or **Anthropic Claude**.

---

## Option 1: Ollama (Free, Local, No API Key)

### Setup
1. **Install Ollama**: https://ollama.com
2. **Pull a model**:
   ```bash
   ollama pull llama3.2
   ```
3. **Configure `.env`**:
   ```env
   LLM_PROVIDER=ollama
   LLM_API_KEY=
   OLLAMA_MODEL=llama3.2:latest
   ```

### Available Models
| Model | Size | Quality | Speed |
|-------|------|---------|-------|
| `llama3.2:1b` | ~1GB | Basic | Fast |
| `llama3.2` | ~2GB | Good | Medium |
| `llama3.1` | ~4.7GB | Better | Slow |
| `mistral` | ~4.1GB | Good | Medium |
| `qwen2.5:7b` | ~4.7GB | Very Good | Medium |

---

## Option 2: Google Gemini (Cloud, Free Tier)

### Setup
1. **Install**: `pip install google-genai`
2. **Get API key**: https://aistudio.google.com/apikey
3. **Configure `.env`**:
   ```env
   LLM_PROVIDER=gemini
   LLM_API_KEY=AIzaSy...
   GEMINI_MODEL=gemini-2.0-flash
   ```

### Available Models
| Model | Speed | Free Tier |
|-------|-------|-----------|
| `gemini-2.0-flash` | Fast | 1,500 req/day |
| `gemini-1.5-flash` | Fast | 1,500 req/day |
| `gemini-1.5-pro` | Medium | 50 req/day |

---

## Option 3: OpenAI (Cloud, Paid)

### Setup
1. **Install**: `pip install openai`
2. **Get API key**: https://platform.openai.com/api-keys
3. **Configure `.env`**:
   ```env
   LLM_PROVIDER=openai
   LLM_API_KEY=sk-...
   OPENAI_MODEL=gpt-4o-mini
   ```

### Available Models
| Model | Speed | Cost (per 1M input tokens) |
|-------|-------|---------------------------|
| `gpt-4o-mini` | Fast | $0.15 |
| `gpt-4o` | Medium | $2.50 |

---

## Option 4: Anthropic Claude (Cloud, Paid)

### Setup
1. **Install**: `pip install anthropic`
2. **Get API key**: https://console.anthropic.com/
3. **Configure `.env`**:
   ```env
   LLM_PROVIDER=anthropic
   LLM_API_KEY=sk-ant-...
   ANTHROPIC_MODEL=claude-3-5-haiku-20241022
   ```

### Available Models
| Model | Speed | Cost (per 1M input tokens) |
|-------|-------|---------------------------|
| `claude-3-5-haiku-20241022` | Fast | $1.00 |
| `claude-3-5-sonnet-20241022` | Medium | $3.00 |

---

## Switching Providers

Edit `.env` and restart:

```bash
# Stop server (Ctrl+C), then:
# Edit .env - change LLM_PROVIDER and LLM_API_KEY
python server.py
```

## Troubleshooting

| Error | Solution |
|-------|----------|
| `HTTPConnectionPool(host='localhost', port=11434)` | Ollama not running. `ollama serve` |
| `Quota exceeded` | Gemini free tier limit hit. Wait or switch provider |
| `Invalid API Key` | Check `.env` has the correct key |
| `ModuleNotFoundError` | Install the provider package (`pip install google-genai` etc.) |
| `timeout` | Ollama first request is slow. Cloud timeouts set to 30s |
