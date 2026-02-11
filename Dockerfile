# Use Python 3.11 slim image as base
FROM python:3.11-slim

# Set metadata labels
LABEL maintainer="Markus Schiesser <M.Schiesser@gmail.com>"
LABEL description="OwnTracks Gateway - HTTP to MQTT bridge for OwnTracks location data"
LABEL version="0.01"

# Set working directory
WORKDIR /app

# Install system dependencies (if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY owntracksGateway.py .
COPY owntracksGateway.yaml .
COPY logging_config.yaml .
COPY src/ ./src/

# Create data directory
RUN mkdir -p /app/data

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Expose HTTP server port
EXPOSE 8083

# Create non-root user for security
RUN useradd -m -u 1000 owntracks && \
    chown -R owntracks:owntracks /app
USER owntracks

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8083/docs').read()" || exit 1

# Run the application
CMD ["python3", "-u", "owntracksGateway.py"]
