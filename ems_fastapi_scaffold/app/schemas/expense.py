from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ExpenseItemIn(BaseModel):
    expense_date: date
    amount: Decimal
    description: str | None = None


class ExpenseItemCreate(BaseModel):
    expense_date: date
    amount: float
    description: str | None = None


class ExpenseItemUpdate(BaseModel):
    expense_date: date | None = None
    amount: float | None = None
    description: str | None = None


class ExpenseClaimCreate(BaseModel):
    expense_type: str
    related_project_id: str | None = None
    reason: str | None = None
    items: list[ExpenseItemIn] = Field(default_factory=list)


class ExpenseClaimUpdate(BaseModel):
    expense_type: str | None = None
    related_project_id: str | None = None
    reason: str | None = None
    items: list[ExpenseItemIn] | None = None


class PayRequest(BaseModel):
    payment_method: str
    payment_reference_no: str
    payment_remark: str | None = None


class ExpenseClaimRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_no: str
    applicant_user_id: str
    expense_type: str
    related_project_id: str | None
    total_amount: Decimal
    status: str
    reason: str | None
    payment_method: str | None
    payment_reference_no: str | None
    payment_remark: str | None
    created_at: datetime
    updated_at: datetime


class ExpenseAttachmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_id: str
    file_name: str
    file_path: str
    file_size: int
    mime_type: str | None
    uploader_user_id: str
    created_at: datetime


class ExpenseItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_id: str
    expense_date: date
    amount: float
    description: str | None
