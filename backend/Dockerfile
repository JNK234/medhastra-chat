# ABOUTME: Docker configuration for Medhastra backend API
# ABOUTME: Provides isolated environment for running FastAPI with all dependencies

FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and README (required by pyproject.toml)
COPY pyproject.toml ./
COPY README.md ./
RUN pip install --no-cache-dir -e .

# Copy application code
COPY src/ ./src/
# Note: .env will be provided via docker-compose volume mount

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]