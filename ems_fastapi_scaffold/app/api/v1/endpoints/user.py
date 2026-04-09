from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from app.api.deps import CurrentActiveUser, DBSession, hash_password, require_roles
from app.db.models import Department, Permission, Role, RolePermission, User, UserRole
from app.schemas.common import StandardResponse, ok, paged
from app.schemas.user import (
    BindPermissionIds,
    BindRoleIds,
    DepartmentCreate,
    DepartmentUpdate,
    PermissionRead,
    RoleCreate,
    RoleUpdate,
    UserCreate,
    UserRead,
    UserStatusUpdate,
    UserUpdate,
)

router = APIRouter(tags=["User"])

# ---------------------------------------------------------------------------
# 权限常量（对应功能模块，可与数据库 permissions 表对齐）
# ---------------------------------------------------------------------------
ROLE_ADMIN = "system_admin"


# ---------------------------------------------------------------------------
# 用户管理
# ---------------------------------------------------------------------------

@router.get("/users", response_model=StandardResponse[dict])
def list_users(
    db: DBSession,
    current_user: CurrentActiveUser,
    page: int = 1,
    page_size: int = 20,
    department_id: str | None = None,
    status_filter: str | None = None,
) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)  # 权限检查
    base = select(User).where(User.is_deleted.is_(False))
    if department_id:
        base = base.where(User.department_id == department_id)
    if status_filter:
        base = base.where(User.status == status_filter)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [UserRead.model_validate(row).model_dump() for row in rows]
    return paged(items, total, page, page_size)


@router.post("/users", response_model=StandardResponse[dict])
def create_user(body: UserCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    if body.username:
        existing = db.scalar(select(User).where(User.username == body.username, User.is_deleted.is_(False)))
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")
    password_hash = hash_password(body.password) if body.password else None
    user = User(
        username=body.username,
        password_hash=password_hash,
        real_name=body.real_name,
        email=body.email,
        phone=body.phone,
        title=body.title,
        department_id=body.department_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return ok(UserRead.model_validate(user).model_dump())


@router.get("/users/{id}", response_model=StandardResponse[dict])
def get_user(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    user = db.get(User, id)
    if not user or user.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return ok(UserRead.model_validate(user).model_dump())


@router.patch("/users/{id}", response_model=StandardResponse[dict])
def update_user(id: str, body: UserUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    user = db.get(User, id)
    if not user or user.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    data = body.model_dump(exclude_none=True)
    if "password" in data and data["password"]:
        data["password_hash"] = hash_password(data.pop("password"))
    for key, value in data.items():
        setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return ok(UserRead.model_validate(user).model_dump())


@router.patch("/users/{id}/status", response_model=StandardResponse[dict])
def update_user_status(id: str, body: UserStatusUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    if body.status not in {"active", "disabled"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status")
    user = db.get(User, id)
    if not user or user.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    user.status = body.status
    db.commit()
    return ok({"id": user.id, "status": user.status})


# ---------------------------------------------------------------------------
# 部门管理
# ---------------------------------------------------------------------------

@router.get("/departments/tree", response_model=StandardResponse[list])
def departments_tree(db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(Department)
        .where(Department.is_deleted.is_(False))
        .order_by(Department.sort_no.asc(), Department.name.asc())
    ).all()
    data = [
        {"id": row.id, "name": row.name, "code": row.code, "parent_id": row.parent_id, "sort_no": row.sort_no}
        for row in rows
    ]
    return ok(data)


@router.post("/departments", response_model=StandardResponse[dict])
def create_department(body: DepartmentCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    dep = Department(name=body.name, code=body.code, parent_id=body.parent_id, sort_no=body.sort_no or 0)
    db.add(dep)
    db.commit()
    db.refresh(dep)
    return ok({"id": dep.id, "name": dep.name, "code": dep.code, "parent_id": dep.parent_id, "sort_no": dep.sort_no})


@router.patch("/departments/{id}", response_model=StandardResponse[dict])
def update_department(id: str, body: DepartmentUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    dep = db.get(Department, id)
    if not dep or dep.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(dep, key, value)
    db.commit()
    db.refresh(dep)
    return ok({"id": dep.id, "name": dep.name, "code": dep.code, "parent_id": dep.parent_id})


@router.delete("/departments/{id}", response_model=StandardResponse[dict])
def delete_department(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    dep = db.get(Department, id)
    if not dep or dep.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    dep.is_deleted = True
    db.commit()
    return ok({"id": dep.id, "deleted": True})


# ---------------------------------------------------------------------------
# 角色管理
# ---------------------------------------------------------------------------

@router.get("/roles", response_model=StandardResponse[list])
def list_roles(db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(select(Role).where(Role.is_deleted.is_(False)).order_by(Role.created_at.desc())).all()
    return ok([{"id": row.id, "code": row.code, "name": row.name, "description": row.description} for row in rows])


@router.post("/roles", response_model=StandardResponse[dict])
def create_role(body: RoleCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    existing = db.scalar(select(Role).where(Role.code == body.code, Role.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Role code already exists")
    role = Role(code=body.code, name=body.name, description=body.description)
    db.add(role)
    db.commit()
    db.refresh(role)
    return ok({"id": role.id, "code": role.code, "name": role.name, "description": role.description})


@router.patch("/roles/{id}", response_model=StandardResponse[dict])
def update_role(id: str, body: RoleUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    role = db.get(Role, id)
    if not role or role.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(role, key, value)
    db.commit()
    db.refresh(role)
    return ok({"id": role.id, "code": role.code, "name": role.name, "description": role.description})


# ---------------------------------------------------------------------------
# 权限点管理
# ---------------------------------------------------------------------------

PERMISSION_LIST = [
    # 用户与权限
    {"code": "user:read", "name": "查看用户", "module": "user"},
    {"code": "user:create", "name": "创建用户", "module": "user"},
    {"code": "user:update", "name": "更新用户", "module": "user"},
    {"code": "user:delete", "name": "删除用户", "module": "user"},
    {"code": "department:read", "name": "查看部门", "module": "user"},
    {"code": "department:manage", "name": "管理部门", "module": "user"},
    {"code": "role:read", "name": "查看角色", "module": "user"},
    {"code": "role:manage", "name": "管理角色", "module": "user"},
    # 项目
    {"code": "project:read", "name": "查看项目", "module": "project"},
    {"code": "project:create", "name": "创建项目", "module": "project"},
    {"code": "project:update", "name": "更新项目", "module": "project"},
    {"code": "project:delete", "name": "删除项目", "module": "project"},
    {"code": "milestone:manage", "name": "管理里程碑", "module": "project"},
    {"code": "report:manage", "name": "管理日报周报", "module": "project"},
    {"code": "cost:manage", "name": "管理项目费用", "module": "project"},
    # 报销
    {"code": "expense:submit", "name": "提交报销", "module": "expense"},
    {"code": "expense:read", "name": "查看报销", "module": "expense"},
    {"code": "expense:pay", "name": "财务打款", "module": "expense"},
    # 审批
    {"code": "approval:approve", "name": "审批操作", "module": "approval"},
    # 报表
    {"code": "report:view", "name": "查看报表", "module": "report"},
    {"code": "report:export", "name": "导出报表", "module": "report"},
    # 系统
    {"code": "system:config", "name": "系统配置", "module": "system"},
    {"code": "system:audit", "name": "审计日志", "module": "system"},
]


@router.get("/permissions", response_model=StandardResponse[list])
def list_permissions() -> StandardResponse[list]:
    return ok([{"code": p["code"], "name": p["name"], "module": p["module"]} for p in PERMISSION_LIST])


# ---------------------------------------------------------------------------
# 角色-权限绑定
# ---------------------------------------------------------------------------

@router.put("/roles/{id}/permissions", response_model=StandardResponse[dict])
def bind_role_permissions(id: str, body: BindPermissionIds, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    role = db.get(Role, id)
    if not role or role.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    # 删除旧绑定
    db.execute(
        RolePermission.__table__.delete().where(RolePermission.role_id == id)
    )
    # 建立新绑定
    valid_codes = {p["code"] for p in PERMISSION_LIST}
    for perm_code in body.permission_ids:
        if perm_code not in valid_codes:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown permission: {perm_code}")
        perm = db.scalar(select(Permission).where(Permission.code == perm_code))
        if not perm:
            # 权限点不在 DB 中，自动创建
            perm = Permission(code=perm_code, name=perm_code, module=perm_code.split(":")[0])
            db.add(perm)
            db.flush()
        db.add(RolePermission(role_id=id, permission_id=perm.id))
    db.commit()
    return ok({"id": id, "permission_ids": body.permission_ids})


# ---------------------------------------------------------------------------
# 用户-角色绑定
# ---------------------------------------------------------------------------

@router.put("/users/{id}/roles", response_model=StandardResponse[dict])
def bind_user_roles(id: str, body: BindRoleIds, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    user = db.get(User, id)
    if not user or user.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    # 删除旧绑定
    db.execute(
        UserRole.__table__.delete().where(UserRole.user_id == id)
    )
    # 建立新绑定
    for role_id in body.role_ids:
        role = db.get(Role, role_id)
        if not role or role.is_deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Role {role_id} not found")
        db.add(UserRole(user_id=id, role_id=role_id))
    db.commit()
    return ok({"id": id, "role_ids": body.role_ids})
