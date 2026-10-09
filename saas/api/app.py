"""
CommerceFlow 2.0 Multi-Tenant SaaS REST API Gateway.
Provides FastAPI endpoints for authentication, workspace management, file uploads,
background worker jobs, self-service analytics, and health telemetry.
"""

import os
import shutil
import tempfile
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

from saas.auth import register_user, authenticate_user, decode_access_token
from saas.workspace import (
    create_workspace, get_user_workspaces, verify_workspace_access,
    list_workspace_datasets, delete_workspace_dataset
)
from saas.ingest import GeneralizedIngestionEngine
from saas.worker import submit_background_job, get_job_status
from saas.analytics import query_tenant_analytics
from saas.metrics import get_platform_product_analytics

app = FastAPI(
    title="CommerceFlow 2.0 SaaS API Gateway",
    description="Multi-Tenant Self-Service Data Engineering & Analytics Platform API",
    version="2.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Models
class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str

class LoginRequest(BaseModel):
    email: str
    password: str

class CreateWorkspaceRequest(BaseModel):
    name: str

class AnalyticsQueryRequest(BaseModel):
    dataset_id: str
    select_cols: Optional[List[str]] = None
    group_by_col: Optional[str] = None
    agg_col: Optional[str] = None
    agg_func: str = "SUM"
    filter_col: Optional[str] = None
    filter_op: Optional[str] = None
    filter_val: Optional[Any] = None
    limit: int = 100

# Security Dependency
def get_current_user_id(authorization: Optional[str] = Header(None)) -> str:
    """Validates JWT bearer token header and returns current user_id."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header. Format must be 'Bearer <token>'."
        )
    token = authorization.split(" ")[1]
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token."
        )
    return payload["sub"]

# -------------------------------------------------------------
# Health Check Endpoint
# -------------------------------------------------------------
@app.get("/health", tags=["Telemetry"])
def health_check():
    """System health check endpoint."""
    return {"status": "HEALTHY", "version": "2.0.0", "service": "CommerceFlow SaaS"}

# -------------------------------------------------------------
# Auth Endpoints
# -------------------------------------------------------------
@app.post("/api/v1/auth/register", tags=["Auth"])
def api_register(req: RegisterRequest):
    try:
        return register_user(req.email, req.password, req.full_name)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@app.post("/api/v1/auth/login", tags=["Auth"])
def api_login(req: LoginRequest):
    try:
        return authenticate_user(req.email, req.password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

@app.get("/api/v1/auth/me", tags=["Auth"])
def api_get_me(user_id: str = Depends(get_current_user_id)):
    return {"user_id": user_id, "status": "AUTHENTICATED"}

# -------------------------------------------------------------
# Workspace Endpoints
# -------------------------------------------------------------
@app.post("/api/v1/workspaces", tags=["Workspaces"])
def api_create_workspace(req: CreateWorkspaceRequest, user_id: str = Depends(get_current_user_id)):
    return create_workspace(req.name, user_id)

@app.get("/api/v1/workspaces", tags=["Workspaces"])
def api_list_workspaces(user_id: str = Depends(get_current_user_id)):
    return get_user_workspaces(user_id)

# -------------------------------------------------------------
# Ingestion & Datasets Endpoints
# -------------------------------------------------------------
@app.post("/api/v1/workspaces/{workspace_id}/datasets/upload", tags=["Ingestion"])
async def api_upload_dataset(
    workspace_id: str,
    file: UploadFile = File(...),
    dataset_name: Optional[str] = Form(None),
    user_id: str = Depends(get_current_user_id)
):
    if not verify_workspace_access(user_id, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied to workspace '{workspace_id}'.")

    temp_dir = tempfile.mkdtemp()
    temp_file_path = os.path.join(temp_dir, file.filename)

    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        engine = GeneralizedIngestionEngine(workspace_id=workspace_id)
        result = engine.process_file_upload(temp_file_path, file.filename, dataset_name)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

@app.get("/api/v1/workspaces/{workspace_id}/datasets", tags=["Datasets"])
def api_list_datasets(workspace_id: str, user_id: str = Depends(get_current_user_id)):
    if not verify_workspace_access(user_id, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied to workspace '{workspace_id}'.")
    return list_workspace_datasets(workspace_id)

@app.delete("/api/v1/workspaces/{workspace_id}/datasets/{dataset_id}", tags=["Datasets"])
def api_delete_dataset(workspace_id: str, dataset_id: str, user_id: str = Depends(get_current_user_id)):
    if not verify_workspace_access(user_id, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied to workspace '{workspace_id}'.")
    success = delete_workspace_dataset(user_id, workspace_id, dataset_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dataset '{dataset_id}' not found.")
    return {"status": "DELETED", "dataset_id": dataset_id}

# -------------------------------------------------------------
# Background Worker Jobs Endpoints
# -------------------------------------------------------------
@app.post("/api/v1/workspaces/{workspace_id}/jobs/start", tags=["Jobs"])
def api_start_job(workspace_id: str, dataset_id: str, user_id: str = Depends(get_current_user_id)):
    if not verify_workspace_access(user_id, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied to workspace '{workspace_id}'.")
    return submit_background_job(workspace_id, dataset_id)

@app.get("/api/v1/workspaces/{workspace_id}/jobs/{job_id}", tags=["Jobs"])
def api_get_job(workspace_id: str, job_id: str, user_id: str = Depends(get_current_user_id)):
    if not verify_workspace_access(user_id, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied to workspace '{workspace_id}'.")
    job = get_job_status(job_id, workspace_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job '{job_id}' not found.")
    return job

# -------------------------------------------------------------
# Self-Service Analytics Endpoint
# -------------------------------------------------------------
@app.post("/api/v1/workspaces/{workspace_id}/analytics/query", tags=["Analytics"])
def api_query_analytics(workspace_id: str, req: AnalyticsQueryRequest, user_id: str = Depends(get_current_user_id)):
    if not verify_workspace_access(user_id, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied to workspace '{workspace_id}'.")
    try:
        return query_tenant_analytics(
            workspace_id=workspace_id,
            dataset_id=req.dataset_id,
            select_cols=req.select_cols,
            group_by_col=req.group_by_col,
            agg_col=req.agg_col,
            agg_func=req.agg_func,
            filter_col=req.filter_col,
            filter_op=req.filter_op,
            filter_val=req.filter_val,
            limit=req.limit
        )
    except (ValueError, FileNotFoundError, PermissionError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

# -------------------------------------------------------------
# Product Analytics Endpoint
# -------------------------------------------------------------
@app.get("/api/v1/metrics/platform", tags=["Telemetry"])
def api_get_platform_metrics():
    return get_platform_product_analytics()
