# Fake Job Posting Detector - Group G05 (Deep Learning and Software Engineering)
# Build:  docker build -t g05-fake-job-detector .
# Run:    docker run --rm -p 8000:8000 g05-fake-job-detector   ->  http://localhost:8000
ARG BASE_IMAGE=python:3.12-slim
FROM ${BASE_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    MODEL_DIR=/app/model

WORKDIR /app
RUN useradd --create-home appuser

# 1) CPU-only PyTorch (no GPU needed to run the model)
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
RUN pip install torch==2.15.0 --index-url ${TORCH_INDEX}

# 2) Rest of the dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt

# 3) Fine-tuned model (exported by training/train.py) - it is baked into the image,
#    so the image works offline on any computer.
COPY --chown=appuser model/ ./model/
RUN test -f model/config.json || (echo "ERROR: model/ is empty. Put the fine-tuned model there before building." && exit 1)

# 4) Application code
COPY --chown=appuser app/ ./app/

USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
