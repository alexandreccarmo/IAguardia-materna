FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/app/artifacts/hf_cache MPLCONFIGDIR=/app/artifacts/mpl \
    TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-dev.txt pyproject.toml ./
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 \
    && python -m pip install --no-cache-dir -r requirements-dev.txt
COPY . .
RUN python -m pip install --no-deps --no-build-isolation -e . \
    && useradd --create-home --uid 10001 guardia \
    && mkdir -p /app/artifacts /app/runtime \
    && chown -R guardia:guardia /app
USER guardia
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=300s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"
CMD ["python", "scripts/start.py"]
