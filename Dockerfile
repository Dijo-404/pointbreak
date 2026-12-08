FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends make libfribidi0 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md .python-version ./
RUN uv sync --frozen --extra hydraulics --no-install-project
COPY . .
RUN uv sync --frozen --extra hydraulics
ARG GIT_COMMIT=
ENV GIT_COMMIT=$GIT_COMMIT
ENV POINTBREAK_MODE=replay
CMD ["uv", "run", "make", "all"]
