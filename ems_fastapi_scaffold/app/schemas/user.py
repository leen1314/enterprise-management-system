from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    username: str | None = None
    password: str | None = None
    real_name: str
    email: EmailStr | None = None
    phone: str | None = None
    title: str | None = None
    department_id: str | None = None


class UserUpdate(BaseModel):
    real_name: str | None = None
    password: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    title: str | None = None
    department_id: str | None = None


class UserStatusUpdate(BaseModel):
    status: str


class DepartmentCreate(BaseModel):
    name: str
    code: str | None = None
    parent_id: str | None = None
    sort_no: int | None = None


class DepartmentUpdate(BaseModel):
    name: str | None = None
    code: str | None = None
    parent_id: str | None = None
    sort_no: int | None = None


class RoleCreate(BaseModel):
    code: str
    name: str
    description: str | None = None


class RoleUpdate(BaseModel):
    name: str | None = None
    description: str | None = None


class BindRoleIds(BaseModel):
    role_ids: list[str]


class BindPermissionIds(BaseModel):
    permission_ids: list[str]


class PermissionRead(BaseModel):
    code: str
    name: str
    module: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str | None
    real_name: str
    email: str | None
    phone: str | None
    title: str | None
    department_id: str | None
    status: str
    created_at: datetime
    updated_at: datetime

