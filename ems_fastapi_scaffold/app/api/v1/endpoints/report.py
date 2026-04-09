from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, HTTPException, status, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, func, select

from app.api.deps import CurrentActiveUser, DBSession, require_permission, require_roles
from app.db.models import ExpenseClaim, ExpenseItem, Project, ProjectCost, ProjectMilestone, User
from app.schemas.common import StandardResponse, ok, paged

router = APIRouter(prefix="/reports", tags=["Report"])


# ---------------------------------------------------------------------------
# 项目进度
# ---------------------------------------------------------------------------

@router.get("/projects/progress", response_model=StandardResponse[dict])
def project_progress_report(db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("report:view")(current_user, db)
    total = db.scalar(select(func.count()).select_from(Project).where(Project.is_deleted.is_(False))) or 0
    in_progress = (
        db.scalar(
            select(func.count()).select_from(Project)
            .where(Project.is_deleted.is_(False), Project.status == "in_progress")
        )
        or 0
    )
    completed = (
        db.scalar(
            select(func.count()).select_from(Project)
            .where(Project.is_deleted.is_(False), Project.status.in_(["completed", "accepted"]))
        )
        or 0
    )
    not_started = (
        db.scalar(
            select(func.count()).select_from(Project)
            .where(Project.is_deleted.is_(False), Project.status == "not_started")
        )
        or 0
    )
    overdue = (
        db.scalar(
            select(func.count()).select_from(Project)
            .where(
                Project.is_deleted.is_(False),
                Project.plan_end_date < date.today(),
                Project.status.in_(["not_started", "in_progress"]),
            )
        )
        or 0
    )
    return ok({
        "total_projects": total,
        "in_progress_projects": in_progress,
        "completed_projects": completed,
        "not_started_projects": not_started,
        "overdue_projects": overdue,
    })


# ---------------------------------------------------------------------------
# 项目费用分析
# ---------------------------------------------------------------------------

@router.get("/projects/cost-analysis", response_model=StandardResponse[dict])
def project_cost_report(db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("report:view")(current_user, db)
    rows = db.execute(
        select(
            ProjectCost.project_id,
            func.sum(ProjectCost.amount).label("actual_cost"),
        )
        .where(ProjectCost.is_deleted.is_(False))
        .group_by(ProjectCost.project_id)
    ).all()

    projects = {}
    for row in rows:
        project = db.get(Project, row.project_id)
        if project:
            budget = project.budget_amount or Decimal("0.00")
            actual = row.actual_cost or Decimal("0.00")
            projects[row.project_id] = {
                "project_id": row.project_id,
                "project_name": project.name,
                "budget_amount": str(budget),
                "actual_cost": str(actual),
                "remaining": str(budget - actual),
                "over_budget": actual > budget,
            }

    total_budget = sum((Decimal(p["budget_amount"]) for p in projects.values()), Decimal("0.00"))
    total_actual = sum((Decimal(p["actual_cost"]) for p in projects.values()), Decimal("0.00"))
    return ok({
        "total_budget": str(total_budget),
        "total_actual_cost": str(total_actual),
        "by_project": list(projects.values()),
    })


# ---------------------------------------------------------------------------
# 报销多维统计
# ---------------------------------------------------------------------------

@router.get("/expenses/by-dimension", response_model=StandardResponse[dict])
def expenses_by_dimension(
    db: DBSession,
    current_user: CurrentActiveUser,
    dimension: str = "type",
    start_date: date | None = None,
    end_date: date | None = None,
) -> StandardResponse[dict]:
    require_permission("report:view")(current_user, db)
    base = select(ExpenseClaim).where(ExpenseClaim.is_deleted.is_(False))
    if start_date:
        base = base.where(ExpenseClaim.created_at >= start_date)
    if end_date:
        base = base.where(ExpenseClaim.created_at <= end_date)

    by_type_rows = db.execute(
        select(ExpenseClaim.expense_type, func.sum(ExpenseClaim.total_amount).label("total"), func.count().label("count"))
        .where(ExpenseClaim.is_deleted.is_(False))
        .group_by(ExpenseClaim.expense_type)
    ).all()
    by_status_rows = db.execute(
        select(ExpenseClaim.status, func.count().label("count"))
        .where(ExpenseClaim.is_deleted.is_(False))
        .group_by(ExpenseClaim.status)
    ).all()

    total_amount = sum((row.total or Decimal("0.00") for row in by_type_rows), Decimal("0.00"))
    total_count = sum((row.count for row in by_type_rows))

    return ok(
        {
            "summary": {"total_amount": str(total_amount), "total_count": total_count},
            "by_type": [{"expense_type": row.expense_type, "total_amount": str(row.total), "count": row.count} for row in by_type_rows],
            "by_status": [{"status": row.status, "count": row.count} for row in by_status_rows],
        }
    )


# ---------------------------------------------------------------------------
# 报销汇总（高级）
# ---------------------------------------------------------------------------

@router.get("/expenses/summary", response_model=StandardResponse[dict])
def expenses_summary(
    db: DBSession,
    current_user: CurrentActiveUser,
    start_date: date | None = None,
    end_date: date | None = None,
) -> StandardResponse[dict]:
    require_permission("report:view")(current_user, db)
    base = select(ExpenseClaim).where(ExpenseClaim.is_deleted.is_(False))
    if start_date:
        base = base.where(ExpenseClaim.created_at >= start_date)
    if end_date:
        base = base.where(ExpenseClaim.created_at <= end_date)

    rows = db.scalars(base.order_by(ExpenseClaim.created_at.desc())).all()
    total_amount = sum((r.total_amount for r in rows), Decimal("0.00"))
    pending_count = sum((1 for r in rows if r.status in {"in_approval", "approved_pending_payment"}), 0)
    paid_count = sum((1 for r in rows if r.status == "paid"), 0)
    return ok({
        "total_claims": len(rows),
        "total_amount": str(total_amount),
        "pending_count": pending_count,
        "paid_count": paid_count,
    })


# ---------------------------------------------------------------------------
# 通用导出（占位，返回空Excel流）
# ---------------------------------------------------------------------------

@router.get("/{report_code}/export")
def export_report(
    report_code: str,
    current_user: CurrentActiveUser,
    db: DBSession,
    format: str = "xlsx",
) -> Response:
    """导出报表为 Excel/PDF。占位实现，正式接入 openpyxl / reportlab"""
    require_permission("report:export")(current_user, db)
    if format == "xlsx":
        content = b"PK\x03\x04"  # Minimal ZIP/Excel placeholder
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{report_code}.xlsx"'},
        )
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported format")


# ---------------------------------------------------------------------------
# 项目看板
# ---------------------------------------------------------------------------

router2 = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router2.get("/projects/overview", response_model=StandardResponse[dict])
def dashboard_overview(db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    """项目总览指标"""
    require_permission("report:view")(current_user, db)
    total = db.scalar(select(func.count()).select_from(Project).where(Project.is_deleted.is_(False))) or 0
    in_progress = (
        db.scalar(
            select(func.count()).select_from(Project)
            .where(Project.is_deleted.is_(False), Project.status == "in_progress")
        )
        or 0
    )
    completed = (
        db.scalar(
            select(func.count()).select_from(Project)
            .where(Project.is_deleted.is_(False), Project.status.in_(["completed", "accepted"]))
        )
        or 0
    )
    overdue = (
        db.scalar(
            select(func.count()).select_from(Project)
            .where(
                Project.is_deleted.is_(False),
                Project.plan_end_date < date.today(),
                Project.status.in_(["not_started", "in_progress"]),
            )
        )
        or 0
    )
    # 费用汇总
    total_budget = db.scalar(select(func.sum(Project.budget_amount)).where(Project.is_deleted.is_(False))) or Decimal("0.00")
    total_cost = db.scalar(select(func.sum(ProjectCost.amount)).where(ProjectCost.is_deleted.is_(False))) or Decimal("0.00")
    return ok({
        "total_projects": total,
        "in_progress_projects": in_progress,
        "completed_projects": completed,
        "overdue_projects": overdue,
        "total_budget": str(total_budget),
        "total_spent": str(total_cost),
        "overdue_rate": f"{(overdue / total * 100):.1f}%" if total > 0 else "0%",
    })


@router2.get("/projects/warnings", response_model=StandardResponse[dict])
def dashboard_warnings(db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    """预警项目列表（逾期 + 超支）"""
    require_permission("report:view")(current_user, db)
    today = date.today()

    # 逾期项目
    overdue_projects = db.scalars(
        select(Project)
        .where(
            Project.is_deleted.is_(False),
            Project.plan_end_date < today,
            Project.status.in_(["not_started", "in_progress"]),
        )
        .order_by(Project.plan_end_date.asc())
    ).all()

    # 超支项目
    over_budget_projects = []
    all_projects = db.scalars(select(Project).where(Project.is_deleted.is_(False))).all()
    for p in all_projects:
        total_cost = db.scalar(
            select(func.sum(ProjectCost.amount))
            .where(ProjectCost.project_id == p.id, ProjectCost.is_deleted.is_(False))
        ) or Decimal("0.00")
        if p.budget_amount and total_cost > p.budget_amount:
            over_budget_projects.append({
                "project_id": p.id,
                "project_name": p.name,
                "budget_amount": str(p.budget_amount),
                "total_cost": str(total_cost),
                "overrun": str(total_cost - p.budget_amount),
                "type": "over_budget",
            })

    overdue_list = [
        {
            "project_id": p.id,
            "project_name": p.name,
            "plan_end_date": p.plan_end_date,
            "days_overdue": (today - p.plan_end_date).days,
            "type": "overdue",
        }
        for p in overdue_projects
    ]
    return ok({"overdue": overdue_list, "over_budget": over_budget_projects})
