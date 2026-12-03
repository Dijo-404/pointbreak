FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends make tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md .python-version ./
RUN uv sync --frozen --no-install-project
COPY . .
RUN uv sync --frozen
ENV POINTBREAK_MODE=replay
CMD ["uv", "run", "make", "all"]
