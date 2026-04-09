from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import (
    CurrentActiveUser,
    DBSession,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_user_permissions,
    get_user_roles,
    verify_password,
)
from app.db.models import User
from app.schemas.common import StandardResponse, ok

router = APIRouter(prefix="/auth", tags=["Auth"])


class FeishuLoginRequest(BaseModel):
    code: str


class PasswordLoginRequest(BaseModel):
    username: str
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


@router.post("/feishu/login", response_model=StandardResponse[dict])
def feishu_login(body: FeishuLoginRequest, db: DBSession) -> StandardResponse[dict]:
    # Dev fallback: map Feishu code to existing username.
    user = db.scalar(select(User).where(User.username == body.code, User.is_deleted.is_(False)))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is disabled")
    user.last_login_at = datetime.utcnow()
    db.commit()
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    return ok({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": 1800,
        "token_type": "Bearer",
    })


@router.post("/password/login", response_model=StandardResponse[dict])
def password_login(body: PasswordLoginRequest, db: DBSession) -> StandardResponse[dict]:
    user = db.scalar(select(User).where(User.username == body.username, User.is_deleted.is_(False)))
    if not user or user.status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.password_hash:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Password not set for this user")
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    user.last_login_at = datetime.utcnow()
    db.commit()
    access_token = create_access_token(user.id)
    refresh_token = create_refresh_token(user.id)
    return ok({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": 1800,
        "token_type": "Bearer",
    })


@router.post("/refresh", response_model=StandardResponse[dict])
def refresh_token(body: RefreshTokenRequest) -> StandardResponse[dict]:
    payload = decode_token(body.refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    access_token = create_access_token(user_id)
    return ok({
        "access_token": access_token,
        "expires_in": 1800,
        "token_type": "Bearer",
    })


@router.post("/logout", response_model=StandardResponse[dict])
def logout() -> StandardResponse[dict]:
    return ok({"message": "logged out"})


class RegisterRequest(BaseModel):
    username: str
    password: str
    real_name: str
    email: str | None = None
    phone: str | None = None


@router.post("/register", response_model=StandardResponse[dict])
def register(body: RegisterRequest, db: DBSession) -> StandardResponse[dict]:
    """用户自主注册"""
    from app.db.models import User
    from app.api.deps import hash_password
    # 检查用户名是否已存在
    existing = db.scalar(select(User).where(User.username == body.username, User.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="用户名已存在")
    # 创建用户（默认普通员工角色）
    password_hash = hash_password(body.password) if body.password else None
    user = User(
        username=body.username,
        password_hash=password_hash,
        real_name=body.real_name,
        email=body.email,
        phone=body.phone,
        status="active",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return ok({"id": user.id, "username": user.username, "real_name": user.real_name})


@router.get("/me", response_model=StandardResponse[dict])
def me(current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    roles = get_user_roles(db, current_user.id)
    permissions = get_user_permissions(db, current_user.id)
    return ok(
        {
            "user": {
                "id": current_user.id,
                "username": current_user.username,
                "real_name": current_user.real_name,
                "email": current_user.email,
                "phone": current_user.phone,
                "title": current_user.title,
                "department_id": current_user.department_id,
                "status": current_user.status,
            },
            "roles": roles,
            "permissions": permissions,
        }
    )
