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
# 通用导出（Excel）
# ---------------------------------------------------------------------------

from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def _build_wb(data: list[dict], columns: list[dict], sheet_title: str = "Sheet1") -> Workbook:
    """根据列配置构建 Workbook 并返回"""
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_title

    # 表头样式
    header_fill = PatternFill("solid", fgColor="4472C4")
    header_font = Font(color="FFFFFF", bold=True)
    thin = Side(style="thin")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # 写表头
    headers = [col.get("title", col["dataIndex"]) for col in columns]
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")
        cell.border = border

    # 写数据行
    for row_idx, row in enumerate(data, 2):
        for col_idx, col in enumerate(columns, 1):
            val = row.get(col["dataIndex"], "")
            ws.cell(row=row_idx, column=col_idx, value=val).border = border

    # 自适应列宽
    for col_idx in range(1, len(columns) + 1):
        ws.column_dimensions[get_column_letter(col_idx)].width = 18

    return wb


def _expense_export(db: DBSession) -> Workbook:
    rows = db.scalars(
        select(ExpenseClaim).where(ExpenseClaim.is_deleted.is_(False)).order_by(ExpenseClaim.created_at.desc())
    ).all()
    STATUS_MAP2 = {
        "draft": "草稿", "submitted": "已提交", "in_approval": "审批中",
        "returned": "退回", "rejected": "拒绝", "approved_pending_payment": "待打款",
        "paid": "已打款", "cancelled": "已作废",
    }
    data = [
        {
            "claim_no": r.claim_no,
            "expense_type": r.expense_type,
            "total_amount": float(r.total_amount),
            "status": STATUS_MAP2.get(r.status, r.status),
            "reason": r.reason or "",
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M") if r.created_at else "",
        }
        for r in rows
    ]
    columns = [
        {"dataIndex": "claim_no", "title": "单号"},
        {"dataIndex": "expense_type", "title": "费用类型"},
        {"dataIndex": "total_amount", "title": "总金额"},
        {"dataIndex": "status", "title": "状态"},
        {"dataIndex": "reason", "title": "事由"},
        {"dataIndex": "created_at", "title": "申请时间"},
    ]
    return _build_wb(data, columns, "报销汇总")


def _project_export(db: DBSession) -> Workbook:
    rows = db.scalars(
        select(Project).where(Project.is_deleted.is_(False)).order_by(Project.created_at.desc())
    ).all()
    TYPE_MAP2 = {"新建": "新建", "改造": "改造", "运维": "运维", "拆除": "拆除"}
    STATUS_MAP3 = {
        "not_started": "未启动", "in_progress": "进行中",
        "completed": "已完成", "accepted": "已验收", "paused": "已暂停",
    }
    data = [
        {
            "code": r.code,
            "name": r.name,
            "project_type": TYPE_MAP2.get(r.project_type, r.project_type),
            "status": STATUS_MAP3.get(r.status, r.status),
            "budget_amount": float(r.budget_amount),
            "contract_amount": float(r.contract_amount),
            "plan_start_date": r.plan_start_date or "",
            "plan_end_date": r.plan_end_date or "",
        }
        for r in rows
    ]
    columns = [
        {"dataIndex": "code", "title": "项目编号"},
        {"dataIndex": "name", "title": "项目名称"},
        {"dataIndex": "project_type", "title": "项目类型"},
        {"dataIndex": "status", "title": "状态"},
        {"dataIndex": "budget_amount", "title": "预算金额"},
        {"dataIndex": "contract_amount", "title": "合同金额"},
        {"dataIndex": "plan_start_date", "title": "计划开始"},
        {"dataIndex": "plan_end_date", "title": "计划结束"},
    ]
    return _build_wb(data, columns, "项目汇总")


@router.get("/{report_code}/export")
def export_report(
    report_code: str,
    current_user: CurrentActiveUser,
    db: DBSession,
    format: str = "xlsx",
) -> Response:
    """导出报表为 Excel"""
    require_permission("report:export")(current_user, db)

    if format == "xlsx":
        if report_code == "expenses":
            wb = _expense_export(db)
        elif report_code == "projects":
            wb = _project_export(db)
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown report code")

        stream = BytesIO()
        wb.save(stream)
        stream.seek(0)
        return Response(
            content=stream.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{report_code}_export.xlsx"'},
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
