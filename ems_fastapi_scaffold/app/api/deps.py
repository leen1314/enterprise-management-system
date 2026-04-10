from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
import bcrypt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Permission, Role, RolePermission, User, UserRole
from app.db.session import get_db

security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except Exception:
        return False


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def create_access_token(user_id: str, expires_delta: timedelta | None = None) -> str:
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.jwt_access_token_expire_minutes))
    to_encode = {"sub": user_id, "type": "access", "exp": expire}
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: str) -> str:
    expire = datetime.utcnow() + timedelta(days=settings.jwt_refresh_token_expire_days)
    to_encode = {"sub": user_id, "type": "refresh", "exp": expire}
    return jwt.encode(to_encode, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        return payload
    except JWTError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid token: {e}")


async def get_current_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> str:
    payload = decode_token(credentials.credentials)
    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload")
    return user_id


async def get_current_active_user(
    user_id: Annotated[str, Depends(get_current_user_id)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user = db.get(User, user_id)
    if not user or user.is_deleted:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is disabled")
    return user


def get_user_roles(db: Session, user_id: str) -> list[str]:
    """返回用户所有角色 code 列表"""
    rows = db.scalars(
        select(Role.code)
        .join(UserRole, UserRole.role_id == Role.id)
        .where(UserRole.user_id == user_id, Role.is_deleted.is_(False))
    ).all()
    return list(rows)


def get_user_permissions(db: Session, user_id: str) -> list[str]:
    """返回用户所有权限 code 列表（从角色-权限绑定继承）"""
    rows = db.scalars(
        select(Permission.code)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(UserRole, UserRole.role_id == RolePermission.role_id)
        .where(UserRole.user_id == user_id, Permission.is_deleted.is_(False))
    ).all()
    return list(rows)


def require_permission(*allowed_permissions: str):
    """
    检查函数，校验当前用户是否持有指定权限点之一。
    system_admin 角色拥有所有权限，直接放行。
    在 endpoint 中调用：

        @router.get("/...")
        def my_endpoint(current_user: CurrentActiveUser, db: DBSession):
            require_permission("user:read")(current_user, db)
            ...

    Raises HTTPException 403 if check fails.
    """
    def checker(user: User, db: Session) -> None:
        if not allowed_permissions:
            return
        # system_admin 拥有所有权限
        user_roles = get_user_roles(db, user.id)
        if "system_admin" in user_roles:
            return
        user_perms = get_user_permissions(db, user.id)
        if not any(p in allowed_permissions for p in user_perms):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    return checker


def require_roles(*allowed_roles: str):
    """
    检查函数，返回一个同步的权限校验函数。
    在 endpoint 中获得 current_user 后调用：

        @router.get("/...")
        def my_endpoint(current_user: CurrentActiveUser, db: DBSession):
            require_roles("system_admin")(current_user, db)
            ...

    Raises HTTPException 403 if check fails.
    """
    def checker(user: User, db: Session) -> None:
        if not allowed_roles:
            return
        user_roles = get_user_roles(db, user.id)
        if not any(r in allowed_roles for r in user_roles):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
    return checker


CurrentUser = Annotated[str, Depends(get_current_user_id)]
CurrentActiveUser = Annotated[User, Depends(get_current_active_user)]
DBSession = Annotated[Session, Depends(get_db)]
