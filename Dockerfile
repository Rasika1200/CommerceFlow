FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app DBT_SEND_ANONYMOUS_USAGE_STATS=False

COPY pyproject.toml README.md ./
COPY ingestion ingestion
COPY orchestration orchestration
COPY dashboard dashboard
COPY ml ml
COPY api api
RUN pip install --no-cache-dir ".[ml]"

COPY . .

# Build the warehouse at image build time so the dashboard starts ready
RUN python scripts/download_olist.py && python orchestration/runner.py \
    && python ml/train_late_delivery.py && python ml/customer_value.py

EXPOSE 8501
CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
