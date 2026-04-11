from __future__ import annotations

from datetime import date
from decimal import Decimal
from fastapi import APIRouter, HTTPException, status, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session
import os

from app.api.deps import CurrentActiveUser, DBSession, require_permission, require_roles
from app.core.file_storage import save_upload_file, get_file_path
from app.db.models import Project, ProjectCost, ProjectMilestone, ProjectMember, ProjectReport, ProjectReportAttachment, User
from app.schemas.common import StandardResponse, ok, paged
from app.schemas.project import (
    MilestoneCreate,
    MilestoneUpdate,
    ProjectCostCreate,
    ProjectCostUpdate,
    ProjectCreate,
    ProjectRead,
    ProjectReportCreate,
    ProjectUpdate,
)

router = APIRouter(tags=["Project"])

ROLE_ADMIN = "system_admin"


def _filter_by_role(base, db: Session, current_user: User):
    """根据用户角色追加数据权限过滤条件"""
    roles = []
    try:
        from app.api.deps import get_user_roles
        roles = get_user_roles(db, current_user.id)
    except Exception:
        pass

    if "system_admin" in roles or "management" in roles:
        return base  # 全量
    if "department_head" in roles:
        return base.where(Project.department_id == current_user.department_id)
    if "project_owner" in roles:
        return base.where(Project.owner_user_id == current_user.id)
    # 普通员工：只能看成员身份参与的项目
    sub = (
        select(ProjectMember.project_id)
        .where(ProjectMember.user_id == current_user.id, ProjectMember.is_deleted.is_(False))
    )
    return base.where(Project.id.in_(sub))


# ---------------------------------------------------------------------------
# 项目基础信息
# ---------------------------------------------------------------------------

@router.get("/projects", response_model=StandardResponse[dict])
def list_projects(
    db: DBSession,
    current_user: CurrentActiveUser,
    page: int = 1,
    page_size: int = 20,
    status_filter: str | None = None,
    department_id: str | None = None,
) -> StandardResponse[dict]:
    base = select(Project).where(Project.is_deleted.is_(False))
    if status_filter:
        base = base.where(Project.status == status_filter)
    if department_id:
        base = base.where(Project.department_id == department_id)
    base = _filter_by_role(base, db, current_user)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(Project.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [ProjectRead.model_validate(row).model_dump() for row in rows]
    return paged(items, total, page, page_size)


@router.post("/projects", response_model=StandardResponse[dict])
async def create_project(body: ProjectCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles("system_admin", "department_head")(current_user, db)
    existing = db.scalar(select(Project).where(Project.code == body.code, Project.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Project code already exists")
    project = Project(**body.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)

    # 飞书通知项目负责人
    if project.owner_user_id:
        owner = db.get(User, project.owner_user_id)
        if owner and owner.feishu_open_id:
            try:
                from app.api.v1.endpoints.feishu import send_card_message
                from app.core.config import settings
                await send_card_message(owner.feishu_open_id, {
                    "config": {"wide_screen_mode": True},
                    "elements": [
                        {"tag": "markdown", "content": f"**您被指定为项目负责人**\n项目编号：{project.code}\n项目名称：{project.name}\n项目类型：{project.project_type}\n合同金额：¥{project.contract_amount or 0}"},
                        {"tag": "action", "actions": [
                            {"tag": "button", "text": {"tag": "plain_text", "content": "查看项目"}, "type": "primary", "url": f"{settings.feishu_card_url_prefix}/projects/{project.id}"}
                        ]}
                    ]
                })
            except Exception:
                pass

    return ok(ProjectRead.model_validate(project).model_dump())


@router.get("/projects/{id}", response_model=StandardResponse[dict])
def get_project(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    project = db.get(Project, id)
    if not project or project.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    # 数据权限校验
    base = select(Project).where(Project.id == id)
    base = _filter_by_role(base, db, current_user)
    if not db.scalars(base).first():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to this project")
    return ok(ProjectRead.model_validate(project).model_dump())


@router.patch("/projects/{id}", response_model=StandardResponse[dict])
def update_project(id: str, body: ProjectUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    project = db.get(Project, id)
    if not project or project.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    # 权限：管理员/主管可改本部门，负责人可改负责项目
    roles = []
    try:
        from app.api.deps import get_user_roles
        roles = get_user_roles(db, current_user.id)
    except Exception:
        pass
    can_edit = "system_admin" in roles or "department_head" in roles
    can_edit_dept = "department_head" in roles and project.department_id == current_user.department_id
    can_edit_owner = "project_owner" in roles and project.owner_user_id == current_user.id
    if not (can_edit or can_edit_dept or can_edit_owner):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No permission to update this project")
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return ok(ProjectRead.model_validate(project).model_dump())


@router.delete("/projects/{id}", response_model=StandardResponse[dict])
def delete_project(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles("system_admin")(current_user, db)
    project = db.get(Project, id)
    if not project or project.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    project.is_deleted = True
    db.commit()
    return ok({"id": project.id, "deleted": True})


# ---------------------------------------------------------------------------
# 项目成员
# ---------------------------------------------------------------------------

@router.get("/projects/{id}/members", response_model=StandardResponse[list])
def list_project_members(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[list]:
    rows = db.scalars(
        select(ProjectMember)
        .where(ProjectMember.project_id == id, ProjectMember.is_deleted.is_(False))
        .order_by(ProjectMember.created_at.asc())
    ).all()
    return ok(
        [{"id": row.id, "project_id": row.project_id, "user_id": row.user_id, "role": row.role}
         for row in rows]
    )


@router.post("/projects/{id}/members", response_model=StandardResponse[dict])
def add_project_member(id: str, user_id: str, role: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("project:update")(current_user, db)
    existing = db.scalar(
        select(ProjectMember)
        .where(ProjectMember.project_id == id, ProjectMember.user_id == user_id, ProjectMember.is_deleted.is_(False))
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Member already exists")
    member = ProjectMember(project_id=id, user_id=user_id, role=role or "member")
    db.add(member)
    db.commit()
    db.refresh(member)
    return ok({"id": member.id, "project_id": member.project_id, "user_id": member.user_id, "role": member.role})


@router.delete("/projects/{id}/members/{user_id}", response_model=StandardResponse[dict])
def remove_project_member(id: str, user_id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("project:update")(current_user, db)
    member = db.scalar(
        select(ProjectMember)
        .where(ProjectMember.project_id == id, ProjectMember.user_id == user_id, ProjectMember.is_deleted.is_(False))
    )
    if not member:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found")
    member.is_deleted = True
    db.commit()
    return ok({"removed": True})


# ---------------------------------------------------------------------------
# 里程碑
# ---------------------------------------------------------------------------

@router.get("/projects/{id}/milestones", response_model=StandardResponse[list])
def list_milestones(id: str, db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(ProjectMilestone)
        .where(ProjectMilestone.project_id == id, ProjectMilestone.is_deleted.is_(False))
        .order_by(ProjectMilestone.sort_no.asc(), ProjectMilestone.created_at.asc())
    ).all()
    return ok(
        [
            {
                "id": row.id,
                "project_id": row.project_id,
                "name": row.name,
                "sort_no": row.sort_no,
                "plan_finish_date": row.plan_finish_date,
                "actual_finish_date": row.actual_finish_date,
                "progress_percent": str(row.progress_percent),
            }
            for row in rows
        ]
    )


@router.post("/projects/{id}/milestones", response_model=StandardResponse[dict])
def create_milestone(id: str, body: MilestoneCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("milestone:manage")(current_user, db)
    milestone = ProjectMilestone(project_id=id, **body.model_dump())
    db.add(milestone)
    db.commit()
    db.refresh(milestone)
    return ok(
        {
            "id": milestone.id,
            "project_id": milestone.project_id,
            "name": milestone.name,
            "sort_no": milestone.sort_no,
            "plan_finish_date": milestone.plan_finish_date,
            "actual_finish_date": milestone.actual_finish_date,
            "progress_percent": str(milestone.progress_percent),
        }
    )


@router.patch("/projects/{id}/milestones/{milestone_id}", response_model=StandardResponse[dict])
def update_milestone(id: str, milestone_id: str, body: MilestoneUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("milestone:manage")(current_user, db)
    milestone = db.get(ProjectMilestone, milestone_id)
    if not milestone or milestone.is_deleted or milestone.project_id != id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(milestone, key, value)
    db.commit()
    db.refresh(milestone)
    return ok(
        {
            "id": milestone.id,
            "project_id": milestone.project_id,
            "name": milestone.name,
            "sort_no": milestone.sort_no,
            "plan_finish_date": milestone.plan_finish_date,
            "actual_finish_date": milestone.actual_finish_date,
            "progress_percent": str(milestone.progress_percent),
        }
    )


@router.delete("/projects/{id}/milestones/{milestone_id}", response_model=StandardResponse[dict])
def delete_milestone(id: str, milestone_id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("milestone:manage")(current_user, db)
    milestone = db.get(ProjectMilestone, milestone_id)
    if not milestone or milestone.is_deleted or milestone.project_id != id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Milestone not found")
    milestone.is_deleted = True
    db.commit()
    return ok({"deleted": True})


# ---------------------------------------------------------------------------
# 日报/周报
# ---------------------------------------------------------------------------

@router.get("/projects/{id}/reports", response_model=StandardResponse[list])
def list_project_reports(id: str, db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(ProjectReport)
        .where(ProjectReport.project_id == id, ProjectReport.is_deleted.is_(False))
        .order_by(ProjectReport.report_date.desc())
    ).all()
    return ok(
        [
            {
                "id": row.id,
                "project_id": row.project_id,
                "report_type": row.report_type,
                "report_date": row.report_date,
                "content": row.content,
                "reporter_user_id": row.reporter_user_id,
            }
            for row in rows
        ]
    )


@router.post("/projects/{id}/reports", response_model=StandardResponse[dict])
def create_project_report(id: str, body: ProjectReportCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("report:manage")(current_user, db)
    report = ProjectReport(
        project_id=id,
        report_type=body.report_type,
        report_date=body.report_date,
        content=body.content,
        reporter_user_id=current_user.id,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ok(
        {
            "id": report.id,
            "project_id": report.project_id,
            "report_type": report.report_type,
            "report_date": report.report_date,
            "content": report.content,
            "reporter_user_id": report.reporter_user_id,
        }
    )


@router.get("/projects/{id}/reports/{report_id}", response_model=StandardResponse[dict])
def get_project_report(id: str, report_id: str, db: DBSession) -> StandardResponse[dict]:
    report = db.get(ProjectReport, report_id)
    if not report or report.is_deleted or report.project_id != id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return ok(
        {
            "id": report.id,
            "project_id": report.project_id,
            "report_type": report.report_type,
            "report_date": report.report_date,
            "content": report.content,
            "reporter_user_id": report.reporter_user_id,
        }
    )


# ---------------------------------------------------------------------------
# 日报/周报附件
# ---------------------------------------------------------------------------

@router.get("/projects/{project_id}/reports/{report_id}/attachments", response_model=StandardResponse[list])
def list_report_attachments(project_id: str, report_id: str, db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(ProjectReportAttachment)
        .where(ProjectReportAttachment.report_id == report_id, ProjectReportAttachment.is_deleted.is_(False))
        .order_by(ProjectReportAttachment.created_at.asc())
    ).all()
    return ok([
        {
            "id": r.id,
            "report_id": r.report_id,
            "file_name": r.file_name,
            "file_path": r.file_path,
            "file_size": r.file_size,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ])


@router.post("/projects/{project_id}/reports/{report_id}/attachments", response_model=StandardResponse[dict])
async def upload_report_attachment(
    project_id: str,
    report_id: str,
    file: UploadFile,
    current_user: CurrentActiveUser,
    db: DBSession,
) -> StandardResponse[dict]:
    require_permission("report:manage")(current_user, db)
    report = db.get(ProjectReport, report_id)
    if not report or report.is_deleted or report.project_id != project_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    
    # 验证文件类型
    allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only image files are allowed (jpg, png, gif, webp)")
    
    relative_path, file_size = await save_upload_file(file, f"reports/{report_id}")
    attachment = ProjectReportAttachment(
        report_id=report_id,
        file_name=file.filename,
        file_path=relative_path,
        file_size=file_size,
        uploader_user_id=current_user.id,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return ok({
        "id": attachment.id,
        "report_id": attachment.report_id,
        "file_name": attachment.file_name,
        "file_path": attachment.file_path,
        "file_size": attachment.file_size,
        "created_at": attachment.created_at.isoformat() if attachment.created_at else None,
    })


@router.delete("/projects/{project_id}/reports/{report_id}/attachments/{attachment_id}", response_model=StandardResponse[dict])
def delete_report_attachment(
    project_id: str,
    report_id: str,
    attachment_id: str,
    current_user: CurrentActiveUser,
    db: DBSession,
) -> StandardResponse[dict]:
    require_permission("report:manage")(current_user, db)
    attachment = db.get(ProjectReportAttachment, attachment_id)
    if not attachment or attachment.is_deleted or attachment.report_id != report_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
    attachment.is_deleted = True
    db.commit()
    return ok({"deleted": True})


@router.get("/attachments/{attachment_id}/download")
def download_report_attachment(attachment_id: str, db: DBSession):
    attachment = db.get(ProjectReportAttachment, attachment_id)
    if not attachment or attachment.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
    file_path = get_file_path(attachment.file_path)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
    return FileResponse(file_path, filename=attachment.file_name)


# ---------------------------------------------------------------------------
# 项目费用
# ---------------------------------------------------------------------------

@router.get("/projects/{id}/costs", response_model=StandardResponse[list])
def list_project_costs(id: str, db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(ProjectCost)
        .where(ProjectCost.project_id == id, ProjectCost.is_deleted.is_(False))
        .order_by(ProjectCost.cost_date.desc())
    ).all()
    return ok(
        [
            {
                "id": row.id,
                "project_id": row.project_id,
                "cost_date": row.cost_date,
                "category": row.category,
                "amount": str(row.amount),
                "description": row.description,
                "creator_user_id": row.creator_user_id,
            }
            for row in rows
        ]
    )


@router.post("/projects/{id}/costs", response_model=StandardResponse[dict])
def create_project_cost(id: str, body: ProjectCostCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("cost:manage")(current_user, db)
    cost = ProjectCost(
        project_id=id,
        cost_date=body.cost_date,
        category=body.category,
        amount=body.amount,
        description=body.description,
        creator_user_id=current_user.id,
    )
    db.add(cost)
    db.commit()
    db.refresh(cost)
    return ok(
        {
            "id": cost.id,
            "project_id": cost.project_id,
            "cost_date": cost.cost_date,
            "category": cost.category,
            "amount": str(cost.amount),
            "description": cost.description,
            "creator_user_id": cost.creator_user_id,
        }
    )


@router.patch("/projects/{id}/costs/{cost_id}", response_model=StandardResponse[dict])
def update_project_cost(id: str, cost_id: str, body: ProjectCostCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_permission("cost:manage")(current_user, db)
    cost = db.get(ProjectCost, cost_id)
    if not cost or cost.is_deleted or cost.project_id != id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cost not found")
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(cost, key, value)
    db.commit()
    db.refresh(cost)
    return ok(
        {
            "id": cost.id,
            "project_id": cost.project_id,
            "cost_date": cost.cost_date,
            "category": cost.category,
            "amount": str(cost.amount),
            "description": cost.description,
            "creator_user_id": cost.creator_user_id,
        }
    )


@router.get("/projects/{id}/costs/summary", response_model=StandardResponse[dict])
def cost_summary(id: str, db: DBSession) -> StandardResponse[dict]:
    """预算对比与超支统计"""
    project = db.get(Project, id)
    if not project or project.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    total_cost = db.scalar(
        select(func.sum(ProjectCost.amount))
        .where(ProjectCost.project_id == id, ProjectCost.is_deleted.is_(False))
    ) or Decimal("0.00")
    budget = project.budget_amount
    over_budget = total_cost > budget if budget else False
    return ok({
        "project_id": id,
        "budget_amount": str(budget),
        "total_cost": str(total_cost),
        "remaining": str(budget - total_cost),
        "over_budget": over_budget,
    })
