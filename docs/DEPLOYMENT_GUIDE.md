# CommerceFlow 3.0: Production Deployment Guide

This guide details instructions for deploying CommerceFlow 3.0 as a public commercial SaaS application with secure secrets handling, persistent tenant storage, environment configuration, and SSL/HTTPS.

---

## 1. Architecture & Deployment Options

CommerceFlow 3.0 is packaged as a containerized Python application that requires:
- **Persistent Volume:** A durable disk mount for `./data/` (SQLite database and tenant Parquet datasets).
- **Environment Variables:** Configuration for JWT secrets, database paths, and upload limits.
- **Reverse Proxy / HTTPS:** Nginx, AWS ALB, Cloudflare, or Render SSL termination.

### Recommended Cloud Platforms:
1. **Render / Fly.io / Railway:** Fastest for early-stage commercial SaaS ($7–$20/mo) with persistent volume support and automatic SSL.
2. **AWS ECS Fargate + EFS:** Enterprise cloud architecture with elastic scaling and encrypted persistent storage.
3. **Single VPS (DigitalOcean / Hetzner):** Cost-effective Docker Compose setup ($12/mo).

---

## 2. Environment Configuration

CommerceFlow uses standard environment variables. Never commit secrets to source control.

| Variable Name | Default Value | Description |
| :--- | :--- | :--- |
| `JWT_SECRET_KEY` | *(Random 32+ char key)* | Secret key for signing user authentication tokens |
| `SAAS_DB_PATH` | `./data/saas_metadata.db` | Absolute or relative path to the SQLite metadata DB |
| `MAX_FILE_SIZE_MB` | `50` | Maximum allowable spreadsheet file size in megabytes |
| `STREAMLIT_SERVER_PORT` | `8501` | Application port |
| `STREAMLIT_SERVER_HEADLESS` | `true` | Headless execution mode for production servers |

Create a production `.env` file:
```bash
JWT_SECRET_KEY="cfl_prod_$(openssl rand -hex 32)"
SAAS_DB_PATH="/app/data/saas_metadata.db"
MAX_FILE_SIZE_MB=50
STREAMLIT_SERVER_HEADLESS=true
STREAMLIT_SERVER_PORT=8501
```

---

## 3. Containerization (Dockerfile & Docker Compose)

### Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency specifications
COPY pyproject.toml requirements.txt* ./
RUN pip install --no-cache-dir -e .

# Copy application source code
COPY . .

# Ensure data directory exists
RUN mkdir -p /app/data

# Expose Streamlit application port
EXPOSE 8501

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Launch CommerceFlow 3.0
CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.headless=true", "--server.enableCORS=false"]
```

### Docker Compose with Persistent Storage
```yaml
version: '3.8'

services:
  commerceflow:
    build: .
    container_name: commerceflow_app
    restart: unless-stopped
    ports:
      - "8501:8501"
    environment:
      - JWT_SECRET_KEY=${JWT_SECRET_KEY}
      - SAAS_DB_PATH=/app/data/saas_metadata.db
      - MAX_FILE_SIZE_MB=50
    volumes:
      - commerceflow_data:/app/data

volumes:
  commerceflow_data:
    driver: local
```

---

## 4. Reverse Proxy & SSL (Nginx Example)

```nginx
server {
    listen 80;
    server_name app.commerceflow.io;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name app.commerceflow.io;

    ssl_certificate /etc/letsencrypt/live/app.commerceflow.io/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/app.commerceflow.io/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;

        # WebSocket support for Streamlit
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }
}
```

---

## 5. Backup & Data Retention Strategy

1. **Daily SQLite Backup:** Use SQLite's online vacuum/backup API:
   ```bash
   sqlite3 /app/data/saas_metadata.db ".backup '/app/backups/saas_metadata_$(date +%Y%m%d).db'"
   ```
2. **Parquet Storage Sync:** Sync `./data/saas_workspaces/` to an AWS S3 backup bucket:
   ```bash
   aws s3 sync /app/data/saas_workspaces/ s3://commerceflow-backups/workspaces/
   ```
3. **Data Retention Policy:** If a user requests account or dataset deletion, CommerceFlow deletes the physical Parquet directory immediately, adhering to GDPR/CCPA storage limitation standards.
