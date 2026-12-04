FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install pinned backend dependencies first for layer caching
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir -e .

# Sample data
COPY data ./data

EXPOSE 8000

CMD ["python", "-m", "bond_engine.main"]
