# Use Python 3.11 slim image
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies (backend)
COPY backend/requirements/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend and frontend
COPY backend ./backend
COPY frontend ./frontend

# Create instance directory for database
RUN mkdir -p backend/instance

EXPOSE 5000

ENV FLASK_APP=backend.app:app
ENV FLASK_ENV=production

# Run from project root so backend.app resolves; serve on 0.0.0.0 for Docker
CMD ["gunicorn", "-b", "0.0.0.0:5000", "backend.app:app"]
