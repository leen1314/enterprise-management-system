from __future__ import annotations

from typing import Any, Generic, TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field

T = TypeVar('T')


class StandardResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = 'ok'
    data: T | None = None
    request_id: str = Field(default_factory=lambda: f'req_{uuid4().hex[:12]}')


class PageMeta(BaseModel):
    page: int = 1
    page_size: int = 20
    total: int = 0


class PagedData(BaseModel, Generic[T]):
    items: list[T] = Field(default_factory=list)
    meta: PageMeta = Field(default_factory=PageMeta)


def ok(data: Any = None, message: str = 'ok') -> StandardResponse[Any]:
    return StandardResponse(code=0, message=message, data=data)


def paged(items: list[Any], total: int, page: int, page_size: int) -> StandardResponse[dict[str, Any]]:
    return ok({"items": items, "total": total, "page": page, "page_size": page_size})
