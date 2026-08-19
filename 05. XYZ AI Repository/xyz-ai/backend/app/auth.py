"""
auth.py — issues and verifies identity tokens.

SECURITY NOTE (see SECURITY.md, "Fake role claims"):
Role is stamped into the JWT at login time from the trusted users table,
never taken from chat message content. Every downstream component reads
`identity.role` from the verified token, not from anything the user typed.
This is a demo auth flow (no passwords) — swap /api/login for a real
identity provider in production, the rest of the pipeline is unaffected.
"""
import os
import time
import jwt
from dataclasses import dataclass
from fastapi import Header, HTTPException

# demo only — use a real secrets manager + rotation in prod
SECRET = os.environ.get("XYZ_AI_JWT_SECRET", "xyz-ai-dev-secret-change-me-before-prod-32b")
ALGO = "HS256"


@dataclass
class Identity:
    user_id: str
    name: str
    role: str
    linked_student_id: str | None
    class_id: str | None


def issue_token(user: dict) -> str:
    payload = {
        "sub": user["id"],
        "name": user["name"],
        "role": user["role"],
        "linked_student_id": user.get("linked_student_id"),
        "class_id": user.get("class_id"),
        "iat": int(time.time()),
        "exp": int(time.time()) + 60 * 60 * 8,  # 8h demo session
    }
    return jwt.encode(payload, SECRET, algorithm=ALGO)


def verify_token(token: str) -> Identity:
    try:
        payload = jwt.decode(token, SECRET, algorithms=[ALGO])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return Identity(
        user_id=payload["sub"],
        name=payload["name"],
        role=payload["role"],
        linked_student_id=payload.get("linked_student_id"),
        class_id=payload.get("class_id"),
    )


def get_identity(authorization: str = Header(default=None)) -> Identity:
    """FastAPI dependency — resolves identity from the Authorization header only."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    return verify_token(token)
