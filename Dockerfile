FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app DBT_SEND_ANONYMOUS_USAGE_STATS=False

COPY pyproject.toml README.md ./
COPY commerceflow commerceflow
COPY ingestion ingestion
COPY orchestration orchestration
COPY dashboard dashboard
COPY ml ml
COPY api api
COPY scripts scripts
RUN pip install --no-cache-dir ".[ml]"

COPY . .

# Build the warehouse at image build time so the dashboard starts ready
RUN python scripts/download_olist.py && python -m commerceflow run --config configs/olist.yml

EXPOSE 8501
CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
