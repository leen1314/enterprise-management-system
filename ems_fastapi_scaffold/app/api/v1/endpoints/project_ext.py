from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from app.api.deps import CurrentActiveUser, DBSession
from app.db.models import (
    Material, MaterialCategory, MaterialRequest, MaterialRequestItem,
    MaterialStock, ProjectPhase, ProjectReceivable, ProjectPayable,
    PurchaseOrder, PurchaseOrderItem, Supplier,
)
from app.schemas.common import StandardResponse, ok, paged
from app.schemas.project_ext import (
    MaterialCategoryCreate, MaterialCategoryRead,
    MaterialCreate, MaterialRead, MaterialUpdate,
    MaterialRequestCreate, MaterialRequestRead, MaterialStockCreate, MaterialStockRead,
    ProjectPhaseCreate, ProjectPhaseRead, ProjectPhaseUpdate,
    ProjectPayableCreate, ProjectPayableRead, ProjectPayableUpdate,
    ProjectReceivableCreate, ProjectReceivableRead, ProjectReceivableUpdate,
    PurchaseOrderCreate, PurchaseOrderRead, PurchaseOrderUpdate,
    SupplierCreate, SupplierRead, SupplierUpdate,
)

router = APIRouter(prefix="/project-ext", tags=["ProjectExt"])


# ---------------------------------------------------------------------------
# 项目阶段
# ---------------------------------------------------------------------------

@router.get("/projects/{project_id}/phases", response_model=StandardResponse[list])
def list_phases(project_id: str, db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(ProjectPhase)
        .where(ProjectPhase.project_id == project_id, ProjectPhase.is_deleted.is_(False))
        .order_by(ProjectPhase.sort_no.asc())
    ).all()
    return ok([ProjectPhaseRead.model_validate(r).model_dump() for r in rows])


@router.post("/projects/{project_id}/phases", response_model=StandardResponse[dict])
def create_phase(project_id: str, body: ProjectPhaseCreate, db: DBSession) -> StandardResponse[dict]:
    phase = ProjectPhase(project_id=project_id, **body.model_dump())
    db.add(phase)
    db.commit()
    db.refresh(phase)
    return ok(ProjectPhaseRead.model_validate(phase).model_dump())


@router.patch("/phases/{phase_id}", response_model=StandardResponse[dict])
def update_phase(phase_id: str, body: ProjectPhaseUpdate, db: DBSession) -> StandardResponse[dict]:
    phase = db.get(ProjectPhase, phase_id)
    if not phase or phase.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Phase not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(phase, k, v)
    db.commit()
    db.refresh(phase)
    return ok(ProjectPhaseRead.model_validate(phase).model_dump())


@router.delete("/phases/{phase_id}", response_model=StandardResponse[dict])
def delete_phase(phase_id: str, db: DBSession) -> StandardResponse[dict]:
    phase = db.get(ProjectPhase, phase_id)
    if not phase or phase.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Phase not found")
    phase.is_deleted = True
    db.commit()
    return ok({"deleted": True})


# ---------------------------------------------------------------------------
# 供应商
# ---------------------------------------------------------------------------

@router.get("/suppliers", response_model=StandardResponse[dict])
def list_suppliers(db: DBSession, page: int = 1, page_size: int = 50) -> StandardResponse[dict]:
    base = select(Supplier).where(Supplier.is_deleted.is_(False))
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.offset((page - 1) * page_size).limit(page_size)).all()
    return paged([SupplierRead.model_validate(r).model_dump() for r in rows], total, page, page_size)


@router.post("/suppliers", response_model=StandardResponse[dict])
def create_supplier(body: SupplierCreate, db: DBSession) -> StandardResponse[dict]:
    supplier = Supplier(**body.model_dump())
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return ok(SupplierRead.model_validate(supplier).model_dump())


@router.patch("/suppliers/{id}", response_model=StandardResponse[dict])
def update_supplier(id: str, body: SupplierUpdate, db: DBSession) -> StandardResponse[dict]:
    s = db.get(Supplier, id)
    if not s or s.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supplier not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(s, k, v)
    db.commit()
    db.refresh(s)
    return ok(SupplierRead.model_validate(s).model_dump())


# ---------------------------------------------------------------------------
# 材料分类
# ---------------------------------------------------------------------------

@router.get("/material-categories", response_model=StandardResponse[list])
def list_categories(db: DBSession) -> StandardResponse[list]:
    rows = db.scalars(
        select(MaterialCategory).where(MaterialCategory.is_deleted.is_(False)).order_by(MaterialCategory.name)
    ).all()
    return ok([MaterialCategoryRead.model_validate(r).model_dump() for r in rows])


@router.post("/material-categories", response_model=StandardResponse[dict])
def create_category(body: MaterialCategoryCreate, db: DBSession) -> StandardResponse[dict]:
    c = MaterialCategory(**body.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return ok(MaterialCategoryRead.model_validate(c).model_dump())


# ---------------------------------------------------------------------------
# 材料
# ---------------------------------------------------------------------------

@router.get("/materials", response_model=StandardResponse[dict])
def list_materials(db: DBSession, page: int = 1, page_size: int = 50, category_id: str | None = None) -> StandardResponse[dict]:
    base = select(Material).where(Material.is_deleted.is_(False))
    if category_id:
        base = base.where(Material.category_id == category_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.offset((page - 1) * page_size).limit(page_size)).all()
    return paged([MaterialRead.model_validate(r).model_dump() for r in rows], total, page, page_size)


@router.post("/materials", response_model=StandardResponse[dict])
def create_material(body: MaterialCreate, db: DBSession) -> StandardResponse[dict]:
    m = Material(**body.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return ok(MaterialRead.model_validate(m).model_dump())


@router.patch("/materials/{id}", response_model=StandardResponse[dict])
def update_material(id: str, body: MaterialUpdate, db: DBSession) -> StandardResponse[dict]:
    m = db.get(Material, id)
    if not m or m.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(m, k, v)
    db.commit()
    db.refresh(m)
    return ok(MaterialRead.model_validate(m).model_dump())


# ---------------------------------------------------------------------------
# 材料采购申请
# ---------------------------------------------------------------------------

def gen_request_no(db) -> str:
    prefix = datetime.utcnow().strftime("MR-%Y%m%d-")
    count = db.scalar(select(func.count()).where(MaterialRequest.request_no.like(f"{prefix}%"))) or 0
    return f"{prefix}{count + 1:04d}"


@router.get("/material-requests", response_model=StandardResponse[dict])
def list_requests(db: DBSession, project_id: str | None = None, page: int = 1, page_size: int = 20) -> StandardResponse[dict]:
    base = select(MaterialRequest).where(MaterialRequest.is_deleted.is_(False))
    if project_id:
        base = base.where(MaterialRequest.project_id == project_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(MaterialRequest.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return paged([MaterialRequestRead.model_validate(r).model_dump() for r in rows], total, page, page_size)


@router.post("/material-requests", response_model=StandardResponse[dict])
def create_request(body: MaterialRequestCreate, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    from app.db.models import User
    user = db.get(User, current_user.id)
    req = MaterialRequest(
        request_no=gen_request_no(db),
        requester_user_id=current_user.id,
        department_id=user.department_id if user else None,
        project_id=body.project_id,
        reason=body.reason,
        expected_date=body.expected_date,
        status="draft",
    )
    db.add(req)
    db.flush()
    total = Decimal("0.00")
    for item in body.items:
        db.add(MaterialRequestItem(request_id=req.id, **item.model_dump()))
        total += Decimal(str(item.estimated_amount))
    req.total_amount = total
    db.commit()
    db.refresh(req)
    return ok(MaterialRequestRead.model_validate(req).model_dump())


@router.post("/material-requests/{id}/submit", response_model=StandardResponse[dict])
async def submit_request(id: str, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    from app.db.models import User, Role
    req = db.get(MaterialRequest, id)
    if not req or req.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if req.status != "draft":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft requests can be submitted")
    
    amount = req.total_amount or Decimal("0.00")
    
    # >3000元：不予提交
    if amount > Decimal("3000.00"):
        req.status = "rejected"
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="采购金额超过3000元，不予提交")
    
    # <500元：直接提交给财务
    if amount < Decimal("500.00"):
        req.status = "approved_pending_payment"
        db.commit()
        return ok({"id": id, "status": req.status, "message": "金额低于500元，直接提交财务"})
    
    # 500-3000元：需要主管审批
    req.status = "pending_approval"
    db.commit()
    
    # 查找部门主管
    department_head_role = db.scalar(select(Role).where(Role.code == "department_head"))
    if department_head_role:
        # 查找同部门的主管
        supervisor = db.scalar(
            select(User)
            .join(User.roles)
            .where(
                User.department_id == req.department_id,
                User.is_deleted == False,
                User.status == "active"
            )
            .limit(1)
        )
        if supervisor:
            # 可以发送飞书通知给主管
            pass
    
    return ok({"id": id, "status": req.status, "message": "已提交待主管审批"})


# ---------------------------------------------------------------------------
# 采购单
# ---------------------------------------------------------------------------

def gen_order_no(db) -> str:
    prefix = datetime.utcnow().strftime("PO-%Y%m%d-")
    count = db.scalar(select(func.count()).where(PurchaseOrder.order_no.like(f"{prefix}%"))) or 0
    return f"{prefix}{count + 1:04d}"


@router.get("/purchase-orders", response_model=StandardResponse[dict])
def list_orders(db: DBSession, project_id: str | None = None, page: int = 1, page_size: int = 20) -> StandardResponse[dict]:
    base = select(PurchaseOrder).where(PurchaseOrder.is_deleted.is_(False))
    if project_id:
        base = base.where(PurchaseOrder.project_id == project_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(PurchaseOrder.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return paged([PurchaseOrderRead.model_validate(r).model_dump() for r in rows], total, page, page_size)


@router.post("/purchase-orders", response_model=StandardResponse[dict])
def create_order(body: PurchaseOrderCreate, current_user: CurrentActiveUser, db: DBSession) -> StandardResponse[dict]:
    total = sum((Decimal(str(i.amount)) for i in body.items), Decimal("0.00"))
    order = PurchaseOrder(
        order_no=gen_order_no(db),
        project_id=body.project_id,
        supplier_id=body.supplier_id,
        purchaser_user_id=current_user.id,
        order_date=body.order_date,
        expected_date=body.expected_date,
        total_amount=total,
        status="draft",
    )
    db.add(order)
    db.flush()
    for item in body.items:
        db.add(PurchaseOrderItem(order_id=order.id, **item.model_dump()))
    db.commit()
    db.refresh(order)
    return ok(PurchaseOrderRead.model_validate(order).model_dump())


@router.patch("/purchase-orders/{id}", response_model=StandardResponse[dict])
def update_order(id: str, body: PurchaseOrderUpdate, db: DBSession) -> StandardResponse[dict]:
    order = db.get(PurchaseOrder, id)
    if not order or order.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(order, k, v)
    db.commit()
    db.refresh(order)
    return ok(PurchaseOrderRead.model_validate(order).model_dump())


@router.post("/purchase-orders/{id}/confirm", response_model=StandardResponse[dict])
def confirm_order(id: str, db: DBSession) -> StandardResponse[dict]:
    order = db.get(PurchaseOrder, id)
    if not order or order.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    order.status = "confirmed"
    db.commit()
    return ok({"id": id, "status": order.status})


# ---------------------------------------------------------------------------
# 入库记录
# ---------------------------------------------------------------------------

@router.get("/material-stocks", response_model=StandardResponse[dict])
def list_stocks(db: DBSession, project_id: str | None = None, page: int = 1, page_size: int = 50) -> StandardResponse[dict]:
    base = select(MaterialStock).where(MaterialStock.is_deleted.is_(False))
    if project_id:
        base = base.where(MaterialStock.project_id == project_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(MaterialStock.in_date.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return paged([MaterialStockRead.model_validate(r).model_dump() for r in rows], total, page, page_size)


@router.post("/material-stocks", response_model=StandardResponse[dict])
def create_stock(body: MaterialStockCreate, db: DBSession) -> StandardResponse[dict]:
    stock = MaterialStock(**body.model_dump())
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return ok(MaterialStockRead.model_validate(stock).model_dump())


# ---------------------------------------------------------------------------
# 应收账款
# ---------------------------------------------------------------------------

@router.get("/project-receivables", response_model=StandardResponse[dict])
def list_receivables(db: DBSession, project_id: str | None = None, page: int = 1, page_size: int = 20) -> StandardResponse[dict]:
    base = select(ProjectReceivable).where(ProjectReceivable.is_deleted.is_(False))
    if project_id:
        base = base.where(ProjectReceivable.project_id == project_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(ProjectReceivable.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return paged([ProjectReceivableRead.model_validate(r).model_dump() for r in rows], total, page, page_size)


@router.post("/project-receivables", response_model=StandardResponse[dict])
def create_receivable(body: ProjectReceivableCreate, db: DBSession) -> StandardResponse[dict]:
    rec = ProjectReceivable(**body.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return ok(ProjectReceivableRead.model_validate(rec).model_dump())


@router.patch("/project-receivables/{id}", response_model=StandardResponse[dict])
def update_receivable(id: str, body: ProjectReceivableUpdate, db: DBSession) -> StandardResponse[dict]:
    rec = db.get(ProjectReceivable, id)
    if not rec or rec.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(rec, k, v)
    db.commit()
    db.refresh(rec)
    return ok(ProjectReceivableRead.model_validate(rec).model_dump())


# ---------------------------------------------------------------------------
# 应付账款
# ---------------------------------------------------------------------------

@router.get("/project-payables", response_model=StandardResponse[dict])
def list_payables(db: DBSession, project_id: str | None = None, page: int = 1, page_size: int = 20) -> StandardResponse[dict]:
    base = select(ProjectPayable).where(ProjectPayable.is_deleted.is_(False))
    if project_id:
        base = base.where(ProjectPayable.project_id == project_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(ProjectPayable.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return paged([ProjectPayableRead.model_validate(r).model_dump() for r in rows], total, page, page_size)


@router.post("/project-payables", response_model=StandardResponse[dict])
def create_payable(body: ProjectPayableCreate, db: DBSession) -> StandardResponse[dict]:
    pay = ProjectPayable(**body.model_dump())
    db.add(pay)
    db.commit()
    db.refresh(pay)
    return ok(ProjectPayableRead.model_validate(pay).model_dump())


@router.patch("/project-payables/{id}", response_model=StandardResponse[dict])
def update_payable(id: str, body: ProjectPayableUpdate, db: DBSession) -> StandardResponse[dict]:
    pay = db.get(ProjectPayable, id)
    if not pay or pay.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(pay, k, v)
    db.commit()
    db.refresh(pay)
    return ok(ProjectPayableRead.model_validate(pay).model_dump())
