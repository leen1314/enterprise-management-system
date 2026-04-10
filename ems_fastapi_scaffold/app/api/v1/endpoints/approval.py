from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, or_, select

from app.api.deps import CurrentActiveUser, DBSession, require_permission, require_roles
from app.db.models import (
    ApprovalTemplate,
    ApprovalTemplateNode,
    ApprovalTask,
    ExpenseClaim,
    User,
)
from app.schemas.approval import (
    ApprovalAction,
    ApprovalHistoryItem,
    ApprovalTaskRead,
    ApprovalTemplateCreate,
    ApprovalTemplateNodeRead,
    ApprovalTemplateRead,
    ApprovalTemplateUpdate,
)
from app.schemas.common import StandardResponse, ok, paged

router = APIRouter(prefix="/approval", tags=["Approval"])

ROLE_ADMIN = "system_admin"


async def _notify_after_action(claim: ExpenseClaim, action: str, comment: str | None, db: DBSession):
    """审批操作后异步通知申请人"""
    applicant = db.get(User, claim.applicant_user_id)
    if not applicant or not applicant.feishu_open_id:
        return
    try:
        from app.api.v1.endpoints.feishu import (
            notify_applicant_approved,
            notify_applicant_rejected,
            notify_applicant_returned,
        )
        amount_str = str(claim.total_amount)
        if action == "approve":
            await notify_applicant_approved(applicant.feishu_open_id, claim.claim_no, amount_str)
        elif action == "reject":
            await notify_applicant_rejected(applicant.feishu_open_id, claim.claim_no, amount_str, comment or "")
        else:
            await notify_applicant_returned(applicant.feishu_open_id, claim.claim_no, amount_str, comment or "")
    except Exception:
        pass  # 不阻塞主流程


def _handle_task(task_id: str, action: str, body: ApprovalAction, current_user_id: str, db: DBSession) -> dict:
    task = db.get(ApprovalTask, task_id)
    if not task or task.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    if task.approver_user_id != current_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No permission")
    if task.status != "pending":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Task already processed")

    claim = db.get(ExpenseClaim, task.claim_id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")

    if action == "approve":
        task.status = "approved"
        claim.status = "approved_pending_payment"
    elif action == "reject":
        task.status = "rejected"
        claim.status = "rejected"
    else:  # return
        task.status = "returned"
        claim.status = "returned"
    task.comment = body.comment
    db.commit()
    return {"task_id": task.id, "task_status": task.status, "claim_id": claim.id, "claim_status": claim.status}


# ---------------------------------------------------------------------------
# 审批任务
# ---------------------------------------------------------------------------

@router.get("/tasks/todo", response_model=StandardResponse[dict])
def todo_tasks(current_user: CurrentActiveUser, db: DBSession, page: int = 1, page_size: int = 20) -> StandardResponse[dict]:
    base = select(ApprovalTask).where(
        ApprovalTask.approver_user_id == current_user.id,
        ApprovalTask.status == "pending",
        ApprovalTask.is_deleted.is_(False),
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(ApprovalTask.created_at.asc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [ApprovalTaskRead.model_validate(row).model_dump() for row in rows]
    return paged(items, total, page, page_size)


@router.post("/tasks/{task_id}/approve", response_model=StandardResponse[dict])
async def approve_task(task_id: str, body: ApprovalAction, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    require_permission("approval:approve")(current_user, db)
    result = _handle_task(task_id, "approve", body, current_user.id, db)
    claim = db.get(ExpenseClaim, result["claim_id"])
    if claim:
        await _notify_after_action(claim, "approve", body.comment, db)
    return ok(result)


@router.post("/tasks/{task_id}/reject", response_model=StandardResponse[dict])
async def reject_task(task_id: str, body: ApprovalAction, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    require_permission("approval:approve")(current_user, db)
    result = _handle_task(task_id, "reject", body, current_user.id, db)
    claim = db.get(ExpenseClaim, result["claim_id"])
    if claim:
        await _notify_after_action(claim, "reject", body.comment, db)
    return ok(result)


@router.post("/tasks/{task_id}/return", response_model=StandardResponse[dict])
async def return_task(task_id: str, body: ApprovalAction, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    require_permission("approval:approve")(current_user, db)
    result = _handle_task(task_id, "return", body, current_user.id, db)
    claim = db.get(ExpenseClaim, result["claim_id"])
    if claim:
        await _notify_after_action(claim, "return", body.comment, db)
    return ok(result)


@router.get("/claims/{claim_id}/history", response_model=StandardResponse[list])
def approval_history(claim_id: str, db: DBSession) -> StandardResponse[list]:
    """审批轨迹"""
    tasks = db.scalars(
        select(ApprovalTask)
        .where(ApprovalTask.claim_id == claim_id, ApprovalTask.is_deleted.is_(False))
        .order_by(ApprovalTask.node_no.asc(), ApprovalTask.created_at.asc())
    ).all()
    result = []
    for task in tasks:
        approver = db.get(User, task.approver_user_id)
        action = "pending"
        if task.status == "approved":
            action = "approved"
        elif task.status == "rejected":
            action = "rejected"
        elif task.status == "returned":
            action = "returned"
        result.append(ApprovalHistoryItem(
            task_id=task.id,
            node_no=task.node_no,
            approver_user_id=task.approver_user_id,
            approver_name=approver.real_name if approver else None,
            action=action,
            comment=task.comment,
            handled_at=task.updated_at,
        ).model_dump())
    return ok(result)


# ---------------------------------------------------------------------------
# 审批模板管理
# ---------------------------------------------------------------------------

@router.get("/templates", response_model=StandardResponse[list])
def list_templates(db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(ApprovalTemplate)
        .where(ApprovalTemplate.is_deleted.is_(False))
        .order_by(ApprovalTemplate.created_at.desc())
    ).all()
    return ok([ApprovalTemplateRead.model_validate(row).model_dump() for row in rows])


@router.post("/templates", response_model=StandardResponse[dict])
def create_template(body: ApprovalTemplateCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    existing = db.scalar(select(ApprovalTemplate).where(ApprovalTemplate.code == body.code, ApprovalTemplate.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Template code already exists")
    template = ApprovalTemplate(
        name=body.name,
        code=body.code,
        description=body.description,
        min_amount=body.min_amount,
        max_amount=body.max_amount,
    )
    db.add(template)
    db.flush()
    for node in body.nodes:
        db.add(ApprovalTemplateNode(template_id=template.id, **node.model_dump()))
    db.commit()
    db.refresh(template)
    return ok(ApprovalTemplateRead.model_validate(template).model_dump())


@router.patch("/templates/{id}", response_model=StandardResponse[dict])
def update_template(id: str, body: ApprovalTemplateUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_ADMIN)(current_user, db)
    template = db.get(ApprovalTemplate, id)
    if not template or template.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(template, key, value)
    db.commit()
    db.refresh(template)
    return ok(ApprovalTemplateRead.model_validate(template).model_dump())


@router.post("/templates/{id}/publish", response_model=StandardResponse[dict])
def publish_template(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    """发布新版本"""
    require_roles(ROLE_ADMIN)(current_user, db)
    template = db.get(ApprovalTemplate, id)
    if not template or template.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")
    template.version += 1
    template.is_active = True
    db.commit()
    return ok({"id": template.id, "version": template.version, "is_active": template.is_active})


@router.get("/templates/{id}/nodes", response_model=StandardResponse[list])
def get_template_nodes(id: str, db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(ApprovalTemplateNode)
        .where(ApprovalTemplateNode.template_id == id, ApprovalTemplateNode.is_deleted.is_(False))
        .order_by(ApprovalTemplateNode.sort_no.asc(), ApprovalTemplateNode.node_no.asc())
    ).all()
    return ok([ApprovalTemplateNodeRead.model_validate(row).model_dump() for row in rows])
