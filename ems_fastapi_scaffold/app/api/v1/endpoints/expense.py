from __future__ import annotations

import asyncio
from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, HTTPException, UploadFile, status
from sqlalchemy import and_, func, or_, select

from app.api.deps import CurrentActiveUser, DBSession, require_permission, require_roles
from app.db.models import ApprovalTask, ExpenseAttachment, ExpenseClaim, ExpenseItem, Project, User
from app.schemas.common import StandardResponse, ok, paged
from app.schemas.expense import (
    ExpenseAttachmentRead,
    ExpenseClaimCreate,
    ExpenseClaimRead,
    ExpenseClaimUpdate,
    ExpenseItemCreate,
    ExpenseItemUpdate,
    ExpenseItemRead,
    PayRequest,
)

router = APIRouter(tags=["Expense"])

ROLE_ADMIN = "system_admin"
ROLE_FINANCE = "finance"


def _data_filter(base, db, current_user: User):
    """报销单据数据权限过滤"""
    roles = []
    try:
        from app.api.deps import get_user_roles
        roles = get_user_roles(db, current_user.id)
    except Exception:
        pass

    if "system_admin" in roles or "management" in roles or "finance" in roles:
        return base  # 全量
    if "department_head" in roles:
        return base.where(ExpenseClaim.department_id == current_user.department_id)
    # 项目负责人 / 普通员工：只能看自己提交的
    return base.where(ExpenseClaim.applicant_user_id == current_user.id)


def gen_claim_no(db) -> str:
    prefix = datetime.utcnow().strftime("EXP-%Y%m%d-")
    count = db.scalar(select(func.count()).where(ExpenseClaim.claim_no.like(f"{prefix}%"))) or 0
    return f"{prefix}{count + 1:04d}"


def calc_total(items: list) -> Decimal:
    total = Decimal("0.00")
    for item in items:
        total += Decimal(str(item["amount"]))
    return total


# ---------------------------------------------------------------------------
# 报销申请
# ---------------------------------------------------------------------------

@router.get("/expense-claims", response_model=StandardResponse[dict])
def list_expense_claims(
    db: DBSession,
    current_user: CurrentActiveUser,
    page: int = 1,
    page_size: int = 20,
    status_filter: str | None = None,
) -> StandardResponse[dict]:
    base = select(ExpenseClaim).where(ExpenseClaim.is_deleted.is_(False))
    if status_filter:
        base = base.where(ExpenseClaim.status == status_filter)
    base = _data_filter(base, db, current_user)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(ExpenseClaim.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [ExpenseClaimRead.model_validate(row).model_dump() for row in rows]
    return paged(items, total, page, page_size)


@router.post("/expense-claims", response_model=StandardResponse[dict])
def create_expense_claim(body: ExpenseClaimCreate, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    user = db.get(User, current_user.id)
    claim = ExpenseClaim(
        claim_no=gen_claim_no(db),
        applicant_user_id=current_user.id,
        department_id=user.department_id,
        expense_type=body.expense_type,
        related_project_id=body.related_project_id,
        reason=body.reason,
        status="draft",
        total_amount=calc_total([item.model_dump() for item in body.items]),
    )
    db.add(claim)
    db.flush()
    for item in body.items:
        db.add(ExpenseItem(claim_id=claim.id, **item.model_dump()))
    db.commit()
    db.refresh(claim)
    return ok(ExpenseClaimRead.model_validate(claim).model_dump())


@router.get("/expense-claims/{id}", response_model=StandardResponse[dict])
def get_expense_claim(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense claim not found")
    # 数据权限
    base = _data_filter(select(ExpenseClaim).where(ExpenseClaim.id == id), db, current_user)
    if not db.scalars(base).first():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access")
    items = db.scalars(select(ExpenseItem).where(ExpenseItem.claim_id == id, ExpenseItem.is_deleted.is_(False))).all()
    data = ExpenseClaimRead.model_validate(claim).model_dump()
    data["items"] = [
        {"id": i.id, "expense_date": i.expense_date, "amount": str(i.amount), "description": i.description}
        for i in items
    ]
    return ok(data)


@router.patch("/expense-claims/{id}", response_model=StandardResponse[dict])
def update_expense_claim(id: str, body: ExpenseClaimUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense claim not found")
    if claim.applicant_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only applicant can update")
    if claim.status not in {"draft", "returned"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft/returned claim can be updated")

    update_data = body.model_dump(exclude_none=True, exclude={"items"})
    for key, value in update_data.items():
        setattr(claim, key, value)

    if body.items is not None:
        old_items = db.scalars(select(ExpenseItem).where(ExpenseItem.claim_id == id, ExpenseItem.is_deleted.is_(False))).all()
        for row in old_items:
            row.is_deleted = True
        for item in body.items:
            db.add(ExpenseItem(claim_id=claim.id, **item.model_dump()))
        claim.total_amount = calc_total([item.model_dump() for item in body.items])

    db.commit()
    db.refresh(claim)
    return ok(ExpenseClaimRead.model_validate(claim).model_dump())


@router.delete("/expense-claims/{id}", response_model=StandardResponse[dict])
def cancel_expense_claim(id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense claim not found")
    roles = []
    try:
        from app.api.deps import get_user_roles
        roles = get_user_roles(db, current_user.id)
    except Exception:
        pass
    if claim.applicant_user_id != current_user.id and "system_admin" not in roles:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No permission")
    claim.status = "cancelled"
    claim.is_deleted = True
    db.commit()
    return ok({"id": id, "status": claim.status})


# ---------------------------------------------------------------------------
# 报销明细（独立CRUD）
# ---------------------------------------------------------------------------

@router.post("/expense-claims/{id}/items", response_model=StandardResponse[dict])
def add_expense_item(id: str, body: ExpenseItemCreate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    if claim.applicant_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only applicant can add items")
    item = ExpenseItem(claim_id=id, **body.model_dump())
    db.add(item)
    db.flush()
    # 重新计算总额
    items = db.scalars(select(ExpenseItem).where(ExpenseItem.claim_id == id, ExpenseItem.is_deleted.is_(False))).all()
    claim.total_amount = sum((i.amount for i in items), Decimal("0.00"))
    db.commit()
    db.refresh(item)
    return ok({"id": item.id, "expense_date": item.expense_date, "amount": str(item.amount), "description": item.description})


@router.patch("/expense-claims/{id}/items/{item_id}", response_model=StandardResponse[dict])
def update_expense_item(id: str, item_id: str, body: ExpenseItemUpdate, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    if claim.applicant_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only applicant can update items")
    item = db.get(ExpenseItem, item_id)
    if not item or item.is_deleted or item.claim_id != id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(item, key, value)
    db.flush()
    # 重新计算总额
    items = db.scalars(select(ExpenseItem).where(ExpenseItem.claim_id == id, ExpenseItem.is_deleted.is_(False))).all()
    claim.total_amount = sum((i.amount for i in items), Decimal("0.00"))
    db.commit()
    db.refresh(item)
    return ok({"id": item.id, "expense_date": item.expense_date, "amount": str(item.amount), "description": item.description})


@router.delete("/expense-claims/{id}/items/{item_id}", response_model=StandardResponse[dict])
def delete_expense_item(id: str, item_id: str, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    if claim.applicant_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only applicant can delete items")
    item = db.get(ExpenseItem, item_id)
    if not item or item.is_deleted or item.claim_id != id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    item.is_deleted = True
    db.flush()
    items = db.scalars(select(ExpenseItem).where(ExpenseItem.claim_id == id, ExpenseItem.is_deleted.is_(False))).all()
    claim.total_amount = sum((i.amount for i in items), Decimal("0.00"))
    db.commit()
    return ok({"deleted": True})


# ---------------------------------------------------------------------------
# 提交审批
# ---------------------------------------------------------------------------

@router.post("/expense-claims/{id}/submit", response_model=StandardResponse[dict])
async def submit_expense_claim(id: str, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense claim not found")
    if claim.applicant_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No permission to submit")
    if claim.status not in {"draft", "returned"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Claim can not be submitted")

    # 按金额匹配审批模板
    from app.db.models import ApprovalTemplate, ApprovalTemplateNode
    template = db.scalar(
        select(ApprovalTemplate)
        .where(
            ApprovalTemplate.is_deleted.is_(False),
            ApprovalTemplate.is_active.is_(True),
            ApprovalTemplate.min_amount <= claim.total_amount,
            ApprovalTemplate.max_amount >= claim.total_amount,
        )
        .order_by(ApprovalTemplate.version.desc())
    )

    claim.status = "in_approval"
    if template:
        # 按模板节点顺序创建审批任务
        nodes = db.scalars(
            select(ApprovalTemplateNode)
            .where(ApprovalTemplateNode.template_id == template.id, ApprovalTemplateNode.is_deleted.is_(False))
            .order_by(ApprovalTemplateNode.sort_no.asc(), ApprovalTemplateNode.node_no.asc())
        ).all()
        for idx, node in enumerate(nodes):
            approver_id = node.approver_user_id
            if node.approver_role_id:
                # 取出该角色第一个有效用户作为审批人
                from app.db.models import User, UserRole
                approver = db.scalar(
                    select(User)
                    .join(UserRole, UserRole.user_id == User.id)
                    .where(
                        UserRole.role_id == node.approver_role_id,
                        User.is_deleted.is_(False),
                        User.status == "active",
                    )
                    .limit(1)
                )
                if approver:
                    approver_id = approver.id
            db.add(ApprovalTask(
                claim_id=claim.id,
                node_no=node.node_no,
                approver_user_id=approver_id or current_user.id,
                status="pending",
            ))
    else:
        # 无模板时默认创建单节点（申请人自己，方便开发测试）
        db.add(ApprovalTask(claim_id=claim.id, node_no=1, approver_user_id=current_user.id, status="pending"))

    db.commit()
    # 发送飞书通知给首节点审批人（异步，失败不阻塞）
    first_task = db.scalars(
        select(ApprovalTask)
        .where(ApprovalTask.claim_id == id, ApprovalTask.is_deleted.is_(False))
        .order_by(ApprovalTask.node_no.asc())
        .limit(1)
    ).first()
    if first_task:
        approver = db.get(User, first_task.approver_user_id)
        if approver and approver.feishu_open_id:
            try:
                from app.api.v1.endpoints.feishu import send_card_message
                from app.core.config import settings
                applicant = db.get(User, current_user.id)
                await send_card_message(approver.feishu_open_id, {
                    "config": {"wide_screen_mode": True},
                    "elements": [
                        {"tag": "markdown", "content": f"**新的报销待审批**\n申请人：{applicant.real_name}\n单号：{claim.claim_no}\n金额：¥{claim.total_amount}\n事由：{claim.reason or '无'}"},
                        {"tag": "action", "actions": [
                            {"tag": "button", "text": {"tag": "plain_text", "content": "前往审批"}, "type": "primary", "url": f"{settings.feishu_card_url_prefix}"}
                        ]}
                    ]
                })
            except Exception:
                pass  # 不阻塞主流程
    return ok({"id": id, "status": claim.status, "claim_no": claim.claim_no})


# ---------------------------------------------------------------------------
# 财务打款
# ---------------------------------------------------------------------------

@router.post("/expense-claims/{id}/pay", response_model=StandardResponse[dict])
async def pay_expense_claim(id: str, body: PayRequest, db: DBSession, current_user: CurrentActiveUser) -> StandardResponse[dict]:
    require_roles(ROLE_FINANCE, ROLE_ADMIN)(current_user, db)
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense claim not found")
    if claim.status not in {"approved_pending_payment", "in_approval"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Claim is not payable")
    claim.payment_method = body.payment_method
    claim.payment_reference_no = body.payment_reference_no
    claim.payment_remark = body.payment_remark
    claim.status = "paid"
    db.commit()
    # 飞书通知申请人打款完成
    applicant = db.get(User, claim.applicant_user_id)
    if applicant and applicant.feishu_open_id:
        try:
            from app.api.v1.endpoints.feishu import send_text_message
            await send_text_message(applicant.feishu_open_id, f"您的报销单 {claim.claim_no}（¥{claim.total_amount}）已打款完成，请注意查收。")
        except Exception:
            pass
    return ok({"id": id, "status": claim.status, "payment_reference_no": claim.payment_reference_no})


@router.get("/expense-claims/payment/pending", response_model=StandardResponse[dict])
def list_pending_payment(db: DBSession, current_user: CurrentActiveUser, page: int = 1, page_size: int = 20) -> StandardResponse[dict]:
    require_roles(ROLE_FINANCE, ROLE_ADMIN)(current_user, db)
    base = select(ExpenseClaim).where(
        ExpenseClaim.is_deleted.is_(False),
        ExpenseClaim.status.in_(["approved_pending_payment", "in_approval"]),
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(ExpenseClaim.created_at.asc()).offset((page - 1) * page_size).limit(page_size)).all()
    items = [ExpenseClaimRead.model_validate(row).model_dump() for row in rows]
    return paged(items, total, page, page_size)


# ---------------------------------------------------------------------------
# 报销附件
# ---------------------------------------------------------------------------

from app.core.file_storage import save_upload_file
from app.schemas.expense import ExpenseAttachmentRead


@router.post("/expense-claims/{id}/attachments", response_model=StandardResponse[dict])
async def upload_attachment(id: str, file: UploadFile, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    """上传报销单附件"""
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    if claim.applicant_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only applicant can upload attachments")

    relative_path, file_size = await save_upload_file(file, id)
    attachment = ExpenseAttachment(
        claim_id=id,
        file_name=file.filename or "unnamed",
        file_path=relative_path,
        file_size=file_size,
        mime_type=file.content_type,
        uploader_user_id=current_user.id,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return ok(ExpenseAttachmentRead.model_validate(attachment).model_dump())


@router.get("/expense-claims/{id}/attachments", response_model=StandardResponse[list])
def list_attachments(id: str, db: DBSession) -> StandardResponse[list]:
    """获取报销单附件列表"""
    rows = db.scalars(
        select(ExpenseAttachment)
        .where(ExpenseAttachment.claim_id == id, ExpenseAttachment.is_deleted.is_(False))
        .order_by(ExpenseAttachment.created_at.asc())
    ).all()
    return ok([ExpenseAttachmentRead.model_validate(r).model_dump() for r in rows])


@router.delete("/expense-claims/{id}/attachments/{attachment_id}", response_model=StandardResponse[dict])
def delete_attachment(id: str, attachment_id: str, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    """删除报销单附件"""
    claim = db.get(ExpenseClaim, id)
    if not claim or claim.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    attachment = db.get(ExpenseAttachment, attachment_id)
    if not attachment or attachment.claim_id != id or attachment.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found")
    attachment.is_deleted = True
    db.commit()
    return ok({"deleted": True})
