"""
Authentication and JWT Security Module for CommerceFlow 2.0.
Handles password hashing, token generation, and user registration/login.
Includes zero-dependency fallback for JWT encoding/decoding using Python stdlib (hmac, hashlib, base64).
"""

import os
import uuid
import json
import time
import hmac
import base64
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional
from saas.db import get_db_connection

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "commerceflow_super_secret_jwt_key_2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 # 24 hours

# Try importing external PyJWT, otherwise use native stdlib implementation
try:
    import jwt as pyjwt
    HAS_PYJWT = True
except ImportError:
    HAS_PYJWT = False

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')

def _b64url_decode(data: str) -> bytes:
    padding = '=' * (4 - (len(data) % 4)) if len(data) % 4 != 0 else ''
    return base64.urlsafe_b64decode((data + padding).encode('utf-8'))

def hash_password(password: str) -> str:
    """Hashes password using PBKDF2-HMAC-SHA256 with salt."""
    salt = os.urandom(16)
    pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return salt.hex() + ":" + pwd_hash.hex()

def verify_password(password: str, hashed_password: str) -> bool:
    """Verifies a password against the stored salt:hash string."""
    try:
        salt_hex, hash_hex = hashed_password.split(":")
        salt = bytes.fromhex(salt_hex)
        pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
        return pwd_hash.hex() == hash_hex
    except Exception:
        return False

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Generates signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    exp_timestamp = int(expire.timestamp())
    to_encode.update({"exp": exp_timestamp})

    if HAS_PYJWT:
        try:
            return pyjwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        except Exception:
            pass

    # Native Python stdlib fallback
    header = {"alg": "HS256", "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(',', ':')).encode('utf-8'))
    payload_b64 = _b64url_encode(json.dumps(to_encode, separators=(',', ':')).encode('utf-8'))
    sig = hmac.new(SECRET_KEY.encode('utf-8'), f"{header_b64}.{payload_b64}".encode('utf-8'), hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)
    return f"{header_b64}.{payload_b64}.{sig_b64}"

def decode_access_token(token: str) -> Optional[dict]:
    """Decodes and validates JWT access token."""
    if HAS_PYJWT:
        try:
            return pyjwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except Exception:
            pass

    # Native Python stdlib fallback
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        expected_sig = _b64url_encode(hmac.new(SECRET_KEY.encode('utf-8'), f"{header_b64}.{payload_b64}".encode('utf-8'), hashlib.sha256).digest())
        if not hmac.compare_digest(sig_b64, expected_sig):
            return None
        payload_bytes = _b64url_decode(payload_b64)
        payload = json.loads(payload_bytes.decode('utf-8'))
        if "exp" in payload and time.time() > payload["exp"]:
            return None
        return payload
    except Exception:
        return None

def register_user(email: str, password: str, full_name: str) -> Dict[str, Any]:
    """Registers a new user and creates their default workspace."""
    email_clean = email.lower().strip()
    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if email exists
    cursor.execute("SELECT id FROM users WHERE email = ?", (email_clean,))
    if cursor.fetchone():
        conn.close()
        raise ValueError(f"User with email '{email_clean}' already exists.")

    user_id = f"user_{uuid.uuid4().hex[:12]}"
    hashed_pwd = hash_password(password)
    now_str = datetime.now(timezone.utc).isoformat()

    cursor.execute(
        "INSERT INTO users (id, email, hashed_password, full_name, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, email_clean, hashed_pwd, full_name, now_str)
    )

    # Create default workspace for user
    ws_id = f"ws_{uuid.uuid4().hex[:12]}"
    ws_name = f"{full_name.split()[0]}'s Workspace"
    cursor.execute(
        "INSERT INTO workspaces (id, name, owner_id, created_at) VALUES (?, ?, ?, ?)",
        (ws_id, ws_name, user_id, now_str)
    )

    # Add owner as workspace member
    cursor.execute(
        "INSERT INTO workspace_members (workspace_id, user_id, role, joined_at) VALUES (?, ?, ?, ?)",
        (ws_id, user_id, "OWNER", now_str)
    )

    conn.commit()
    conn.close()

    token = create_access_token({"sub": user_id, "email": email_clean})
    return {
        "user_id": user_id,
        "email": email_clean,
        "full_name": full_name,
        "default_workspace_id": ws_id,
        "access_token": token,
        "token_type": "bearer"
    }

def authenticate_user(email: str, password: str) -> Dict[str, Any]:
    """Authenticates user and returns JWT token."""
    email_clean = email.lower().strip()
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users WHERE email = ?", (email_clean,))
    user = cursor.fetchone()
    if not user or not verify_password(password, user["hashed_password"]):
        conn.close()
        raise ValueError("Invalid email or password.")

    user_id = user["id"]
    cursor.execute("SELECT workspace_id FROM workspace_members WHERE user_id = ? LIMIT 1", (user_id,))
    ws_row = cursor.fetchone()
    ws_id = ws_row["workspace_id"] if ws_row else None
    conn.close()

    token = create_access_token({"sub": user_id, "email": email_clean})
    return {
        "user_id": user_id,
        "email": email_clean,
        "full_name": user["full_name"],
        "default_workspace_id": ws_id,
        "access_token": token,
        "token_type": "bearer"
    }
