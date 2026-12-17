# Build the React UI, then serve API + UI with uvicorn.
FROM node:20-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.10-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 WRITER=auto
COPY pyproject.toml README.md ./
COPY backend backend
COPY qa qa
COPY ingestion ingestion
COPY evals evals
COPY --from=ui /ui/dist frontend/dist
RUN pip install --no-cache-dir -e . && useradd -m app && chown -R app /app
USER app
# Bake the embedding model into the image (one-time ~130 MB download at build).
RUN python -c "from transformers import AutoModel, AutoTokenizer; n='BAAI/bge-small-en-v1.5'; AutoTokenizer.from_pretrained(n); AutoModel.from_pretrained(n)"
ENV HF_HUB_OFFLINE=1
EXPOSE 8790
# Mount data/ and course/ as volumes; pass ANTHROPIC_API_KEY at runtime, never bake it in.
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8790"]
