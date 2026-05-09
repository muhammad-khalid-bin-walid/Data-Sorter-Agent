# Production Deployment Guide

## Prerequisites

- Python 3.11+
- [Ollama](https://ollama.com) installed and running
- Git

## 1. Environment Setup

```bash
git clone <your-repo-url>
cd datasorter

# Create virtual environment
python -m venv venv
# source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate     # Windows

pip install -r requirements.txt
```

## 2. Configuration

Create a `.env` file:

```env
OLLAMA_MODEL=llama3.2:latest
SECRET_KEY=generate-a-random-secret-key-here
DEBUG=false
```

## 3. Ensure Ollama is Running

```bash
ollama list        # Verify model is pulled
ollama serve       # Start if not already running
```

## 4. Run Locally

```bash
python server.py
```

Visit: http://localhost:5000

## 5. Production Server

### Option A: Gunicorn (Linux)

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 --timeout 120 "server:app"
```

### Option B: Waitress (Windows)

```bash
pip install waitress
waitress-serve --port=5000 --threads=4 server:app
```

### Option C: Docker

```bash
docker build -t datasorter .
docker run -d -p 5000:5000 --name datasorter datasorter
```

## 6. Reverse Proxy (Nginx)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 7. SSL (Let's Encrypt)

```bash
sudo certbot --nginx -d your-domain.com
```

## 8. Systemd Service (Linux)

Create `/etc/systemd/system/datasorter.service`:

```ini
[Unit]
Description=Data Sorter Agent
After=network.target ollama.service

[Service]
User=www-data
WorkingDirectory=/opt/datasorter
Environment=PATH=/opt/datasorter/venv/bin
ExecStart=/opt/datasorter/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 --timeout 120 "server:app"
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable datasorter
sudo systemctl start datasorter
```
