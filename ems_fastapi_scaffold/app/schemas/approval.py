from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ApprovalAction(BaseModel):
    comment: str | None = None


class ApprovalTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_id: str
    node_no: int
    approver_user_id: str
    status: str
    comment: str | None
    created_at: datetime
    updated_at: datetime


class ApprovalHistoryItem(BaseModel):
    task_id: str
    node_no: int
    approver_user_id: str
    approver_name: str | None
    action: str
    comment: str | None
    handled_at: datetime


# Approval Template schemas
class ApprovalTemplateNodeCreate(BaseModel):
    node_no: int
    node_type: str = "single"  # single/and/or/condition
    approver_role_id: str | None = None
    approver_user_id: str | None = None
    condition_expression: str | None = None
    sort_no: int = 0


class ApprovalTemplateCreate(BaseModel):
    name: str
    code: str
    description: str | None = None
    min_amount: float = 0.0
    max_amount: float = 999999999.99
    nodes: list[ApprovalTemplateNodeCreate] = []


class ApprovalTemplateUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    min_amount: float | None = None
    max_amount: float | None = None
    is_active: bool | None = None


class ApprovalTemplateNodeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    template_id: str
    node_no: int
    node_type: str
    approver_role_id: str | None
    approver_user_id: str | None
    condition_expression: str | None
    sort_no: int


class ApprovalTemplateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    code: str
    description: str | None
    min_amount: Decimal
    max_amount: Decimal
    is_active: bool
    version: int
    created_at: datetime
    updated_at: datetime
