from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select

from app.api.deps import CurrentActiveUser, DBSession, require_roles
from app.core.config import settings
from app.db.models import AuditLog, Notification, Project, ProjectCost, User, Warning
from app.schemas.common import StandardResponse, ok, paged

router = APIRouter(prefix="/system", tags=["System"])


class SettingsUpdate(BaseModel):
    app_name: str | None = None
    token_prefix: str | None = None


@router.get("/settings", response_model=StandardResponse[dict])
def get_settings() -> StandardResponse[dict]:
    return ok(
        {
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "database_url": settings.database_url,
            "auto_create_tables": settings.auto_create_tables,
            "token_prefix": settings.token_prefix,
        }
    )


@router.patch("/settings", response_model=StandardResponse[dict])
def update_settings(body: SettingsUpdate) -> StandardResponse[dict]:
    if body.app_name is not None:
        settings.app_name = body.app_name
    if body.token_prefix is not None:
        settings.token_prefix = body.token_prefix
    return ok({"app_name": settings.app_name, "token_prefix": settings.token_prefix})


@router.get("/audit-logs", response_model=StandardResponse[dict])
def list_audit_logs(db: DBSession, page: int = 1, page_size: int = 20) -> StandardResponse[dict]:
    base = select(AuditLog)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [
        {
            "id": row.id,
            "user_id": row.user_id,
            "module": row.module,
            "action": row.action,
            "resource_id": row.resource_id,
            "result": row.result,
            "created_at": row.created_at,
        }
        for row in rows
    ]
    return paged(items, total, page, page_size)


# ---------------------------------------------------------------------------
# 预警扫描（可由外部 cron 触发，或由 BackgroundTasks 触发）
# ---------------------------------------------------------------------------

async def _scan_warnings(db) -> list[dict]:
    """扫描逾期项目和超支项目，生成预警记录，返回扫描报告"""
    today = date.today()
    warnings_created = []
    feishu = None
    try:
        from app.api.v1.endpoints.feishu import send_text_message
        feishu = send_text_message
    except Exception:
        pass

    # 1. 逾期项目预警
    overdue_projects = db.scalars(
        select(Project).where(
            Project.is_deleted.is_(False),
            Project.plan_end_date < today,
            Project.status.in_(["not_started", "in_progress"]),
        )
    ).all()
    for project in overdue_projects:
        # 检查是否已有未解决的同类预警
        existing = db.scalar(
            select(Warning).where(
                Warning.project_id == project.id,
                Warning.warning_type == "overdue",
                Warning.is_resolved.is_(False),
            )
        )
        if existing:
            continue
        days_overdue = (today - project.plan_end_date).days
        w = Warning(
            warning_type="overdue",
            project_id=project.id,
            resource_type="project",
            resource_id=project.id,
            message=f"项目「{project.name}」已逾期 {days_overdue} 天（计划结束日期：{project.plan_end_date}）",
            level="critical" if days_overdue > 30 else "warning",
        )
        db.add(w)
        warnings_created.append(w.message)
        # 飞书通知项目负责人
        owner = db.get(User, project.owner_user_id)
        if owner and owner.feishu_open_id and feishu:
            try:
                await feishu(owner.feishu_open_id, f"【预警】项目「{project.name}」已逾期 {days_overdue} 天，请尽快处理。")
            except Exception:
                pass

    # 2. 超支预警
    all_projects = db.scalars(select(Project).where(Project.is_deleted.is_(False))).all()
    for project in all_projects:
        total_cost = db.scalar(
            select(func.sum(ProjectCost.amount))
            .where(ProjectCost.project_id == project.id, ProjectCost.is_deleted.is_(False))
        ) or Decimal("0.00")
        if project.budget_amount and total_cost > project.budget_amount:
            overrun = total_cost - project.budget_amount
            existing = db.scalar(
                select(Warning).where(
                    Warning.project_id == project.id,
                    Warning.warning_type == "over_budget",
                    Warning.is_resolved.is_(False),
                )
            )
            if existing:
                continue
            w = Warning(
                warning_type="over_budget",
                project_id=project.id,
                resource_type="project",
                resource_id=project.id,
                message=f"项目「{project.name}」预算超支：超支 ¥{runover}（预算 ¥{project.budget_amount}，已发生 ¥{total_cost}）",
                level="critical",
            )
            db.add(w)
            warnings_created.append(w.message)
            # 飞书通知
            owner = db.get(User, project.owner_user_id)
            if owner and owner.feishu_open_id and feishu:
                try:
                    await feishu(owner.feishu_open_id, f"【预警】项目「{project.name}」预算超支 ¥{runover}，请注意。")
                except Exception:
                    pass

    db.commit()
    return warnings_created


@router.post("/warnings/scan", response_model=StandardResponse[dict])
async def scan_warnings(background_tasks: BackgroundTasks, db: DBSession) -> StandardResponse[dict]:
    """手动触发预警扫描（生产环境建议用外部 cron 调用）"""
    results = await _scan_warnings(db)
    return ok({"scanned": True, "warnings_created": len(results), "messages": results})


@router.get("/warnings", response_model=StandardResponse[dict])
def list_warnings(
    db: DBSession,
    page: int = 1,
    page_size: int = 20,
    warning_type: str | None = None,
    is_resolved: bool | None = None,
) -> StandardResponse[dict]:
    base = select(Warning).where(Warning.is_deleted.is_(False))
    if warning_type:
        base = base.where(Warning.warning_type == warning_type)
    if is_resolved is not None:
        base = base.where(Warning.is_resolved == is_resolved)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(Warning.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [
        {
            "id": row.id,
            "warning_type": row.warning_type,
            "project_id": row.project_id,
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
            "message": row.message,
            "level": row.level,
            "is_resolved": row.is_resolved,
            "created_at": row.created_at,
        }
        for row in rows
    ]
    return paged(items, total, page, page_size)


@router.post("/warnings/{id}/resolve", response_model=StandardResponse[dict])
def resolve_warning(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles("system_admin", "department_head", "project_owner")(current_user, db)
    w = db.get(Warning, id)
    if not w or w.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Warning not found")
    w.is_resolved = True
    w.resolved_at = datetime.utcnow()
    w.resolved_by = current_user.id
    db.commit()
    return ok({"id": id, "is_resolved": True})


# ---------------------------------------------------------------------------
# 通知中心
# ---------------------------------------------------------------------------

@router.get("/notifications", response_model=StandardResponse[dict])
def list_notifications(
    db: DBSession,
    current_user: CurrentActiveUser,
    page: int = 1,
    page_size: int = 20,
    is_read: bool | None = None,
) -> StandardResponse[dict]:
    base = select(Notification).where(Notification.user_id == current_user.id)
    if is_read is not None:
        base = base.where(Notification.is_read == is_read)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(Notification.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [
        {
            "id": row.id,
            "notification_type": row.notification_type,
            "title": row.title,
            "content": row.content,
            "is_read": row.is_read,
            "created_at": row.created_at,
        }
        for row in rows
    ]
    return paged(items, total, page, page_size)


@router.post("/notifications/{id}/read", response_model=StandardResponse[dict])
def mark_notification_read(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    n = db.get(Notification, id)
    if not n or n.is_deleted or n.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    n.is_read = True
    n.read_at = datetime.utcnow()
    db.commit()
    return ok({"id": id, "is_read": True})
