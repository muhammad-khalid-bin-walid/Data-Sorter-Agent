FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    portaudio19-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p uploads exports

COPY agent/ ./agent/
COPY server.py .
COPY config.py .
COPY templates/ ./templates/
COPY static/ ./static/

EXPOSE 5000

ENTRYPOINT ["python", "server.py"]
