from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


# ---------------------------------------------------------------------------
# 项目阶段
# ---------------------------------------------------------------------------

class ProjectPhaseCreate(BaseModel):
    name: str
    sort_no: int = 0
    plan_start_date: date | None = None
    plan_end_date: date | None = None
    progress_percent: float = 0.0
    status: str = "pending"


class ProjectPhaseUpdate(BaseModel):
    name: str | None = None
    sort_no: int | None = None
    plan_start_date: date | None = None
    plan_end_date: date | None = None
    actual_start_date: date | None = None
    actual_end_date: date | None = None
    progress_percent: float | None = None
    status: str | None = None


class ProjectPhaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str
    name: str
    sort_no: int
    plan_start_date: date | None
    actual_start_date: date | None
    actual_end_date: date | None
    plan_end_date: date | None
    progress_percent: float
    status: str


# ---------------------------------------------------------------------------
# 供应商
# ---------------------------------------------------------------------------

class SupplierCreate(BaseModel):
    name: str
    code: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    address: str | None = None


class SupplierUpdate(BaseModel):
    name: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    address: str | None = None
    status: str | None = None


class SupplierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    code: str | None
    contact_name: str | None
    contact_phone: str | None
    address: str | None
    status: str


# ---------------------------------------------------------------------------
# 材料分类
# ---------------------------------------------------------------------------

class MaterialCategoryCreate(BaseModel):
    name: str
    code: str | None = None
    unit: str | None = None


class MaterialCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    code: str | None
    unit: str | None


# ---------------------------------------------------------------------------
# 材料
# ---------------------------------------------------------------------------

class MaterialCreate(BaseModel):
    name: str
    code: str | None = None
    category_id: str | None = None
    unit: str | None = None
    spec: str | None = None
    unit_price: float = 0.0


class MaterialUpdate(BaseModel):
    name: str | None = None
    category_id: str | None = None
    unit: str | None = None
    spec: str | None = None
    unit_price: float | None = None
    status: str | None = None


class MaterialRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    code: str | None
    category_id: str | None
    unit: str | None
    spec: str | None
    unit_price: float
    status: str


# ---------------------------------------------------------------------------
# 材料采购申请
# ---------------------------------------------------------------------------

class MaterialRequestItemCreate(BaseModel):
    material_id: str | None = None
    material_name: str
    quantity: float
    unit_price: float = 0.0
    estimated_amount: float = 0.0


class MaterialRequestCreate(BaseModel):
    project_id: str | None = None
    reason: str | None = None
    expected_date: date | None = None
    items: list[MaterialRequestItemCreate] = []


class MaterialRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    request_no: str
    project_id: str | None
    requester_user_id: str
    department_id: str | None
    total_amount: float
    status: str
    reason: str | None
    expected_date: date | None
    created_at: datetime


# ---------------------------------------------------------------------------
# 采购单
# ---------------------------------------------------------------------------

class PurchaseOrderItemCreate(BaseModel):
    material_id: str | None = None
    material_name: str
    quantity: float
    unit_price: float
    amount: float


class PurchaseOrderCreate(BaseModel):
    project_id: str | None = None
    supplier_id: str
    order_date: date | None = None
    expected_date: date | None = None
    items: list[PurchaseOrderItemCreate] = []


class PurchaseOrderUpdate(BaseModel):
    status: str | None = None
    actual_receive_date: date | None = None
    payment_status: str | None = None


class PurchaseOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    order_no: str
    project_id: str | None
    supplier_id: str
    purchaser_user_id: str
    status: str
    total_amount: float
    order_date: date | None
    expected_date: date | None
    actual_receive_date: date | None
    payment_status: str


# ---------------------------------------------------------------------------
# 入库记录
# ---------------------------------------------------------------------------

class MaterialStockCreate(BaseModel):
    project_id: str | None = None
    material_id: str | None = None
    material_name: str
    batch_no: str | None = None
    in_quantity: float
    in_date: date
    unit_price: float = 0.0
    total_amount: float
    source_type: str  # purchase / return
    source_id: str | None = None


class MaterialStockRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str | None
    material_id: str | None
    material_name: str
    batch_no: str | None
    in_quantity: float
    in_date: date
    unit_price: float
    total_amount: float
    source_type: str
    source_id: str | None


# ---------------------------------------------------------------------------
# 应收应付
# ---------------------------------------------------------------------------

class ProjectReceivableCreate(BaseModel):
    project_id: str | None = None
    customer_name: str
    invoice_no: str | None = None
    amount: float
    invoice_date: date | None = None
    due_date: date | None = None
    remark: str | None = None


class ProjectReceivableUpdate(BaseModel):
    received_amount: float | None = None
    status: str | None = None
    remark: str | None = None


class ProjectReceivableRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str | None
    customer_name: str
    invoice_no: str | None
    amount: float
    received_amount: float
    invoice_date: date | None
    due_date: date | None
    status: str
    remark: str | None


class ProjectPayableCreate(BaseModel):
    project_id: str | None = None
    supplier_id: str | None = None
    supplier_name: str
    invoice_no: str | None = None
    amount: float
    invoice_date: date | None = None
    due_date: date | None = None
    remark: str | None = None


class ProjectPayableUpdate(BaseModel):
    paid_amount: float | None = None
    status: str | None = None
    remark: str | None = None


class ProjectPayableRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str | None
    supplier_id: str | None
    supplier_name: str
    invoice_no: str | None
    amount: float
    paid_amount: float
    invoice_date: date | None
    due_date: date | None
    status: str
    remark: str | None
