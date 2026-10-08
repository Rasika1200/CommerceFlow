# CommerceFlow Deployment Guide

## 1. Local Development Execution

```bash
# 1. Clone repository & set up virtual environment
git clone https://github.com/user/CommerceFlow.git
cd CommerceFlow
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

# 2. Generate raw Olist sample dataset
python ingestion/generate_sample_data.py

# 3. Run end-to-end ingestion & dbt pipeline
PYTHONPATH=. python orchestration/runner.py

# 4. Launch Streamlit Analytics Dashboard
streamlit run dashboard/app.py
```

## 2. Docker Container Deployment

```bash
# Build and run containers
docker-compose up --build -d

# Dashboard is accessible at http://localhost:8501
```

## 3. Production Cloud Deployment (AWS S3 & Snowflake)

1. Configure `.env` file with AWS credentials and Snowflake connection variables.
2. Initialize and apply Terraform infrastructure:
   ```bash
   cd infrastructure/terraform
   terraform init
   terraform apply
   ```
3. Run dbt targetting Snowflake:
   ```bash
   dbt run --target snowflake --project-dir transformations --profiles-dir transformations
   ```
