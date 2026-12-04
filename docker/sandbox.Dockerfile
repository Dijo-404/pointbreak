FROM python:3.11-slim
RUN pip install --no-cache-dir networkx==3.6.1 && useradd --create-home sandbox
USER sandbox
WORKDIR /work
