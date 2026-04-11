from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

PROJECT_TYPES = Literal["新建", "改造", "运维", "拆除"]


class ProjectCreate(BaseModel):
    code: str
    name: str
    project_type: PROJECT_TYPES
    location: str | None = None
    plan_start_date: date | None = None
    plan_end_date: date | None = None
    contract_amount: Decimal = Decimal("0.00")
    budget_amount: Decimal = Decimal("0.00")
    owner_user_id: str
    department_id: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = None
    project_type: PROJECT_TYPES | None = None
    location: str | None = None
    plan_start_date: date | None = None
    plan_end_date: date | None = None
    contract_amount: Decimal | None = None
    budget_amount: Decimal | None = None
    owner_user_id: str | None = None
    department_id: str | None = None
    status: str | None = None


class MilestoneCreate(BaseModel):
    name: str
    sort_no: int = 0
    plan_finish_date: date | None = None
    progress_percent: Decimal = Decimal("0.00")


class MilestoneUpdate(BaseModel):
    name: str | None = None
    sort_no: int | None = None
    plan_finish_date: date | None = None
    actual_finish_date: date | None = None
    progress_percent: Decimal | None = None


class ProjectReportCreate(BaseModel):
    report_type: str
    report_date: date
    content: str
    reporter_user_id: str | None = None


class ProjectCostCreate(BaseModel):
    cost_date: date
    category: str
    amount: Decimal
    description: str | None = None
    creator_user_id: str | None = None


class ProjectCostUpdate(BaseModel):
    cost_date: date | None = None
    category: str | None = None
    amount: Decimal | None = None
    description: str | None = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    project_type: str
    location: str | None
    status: str
    contract_amount: Decimal
    budget_amount: Decimal
    owner_user_id: str
    department_id: str | None
    created_at: datetime
    updated_at: datetime

