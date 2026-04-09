from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import approval, auth, expense, feishu, project, project_ext, report, system, user

api_router = APIRouter(prefix='/api/v1')
api_router.include_router(auth.router)
api_router.include_router(user.router)
api_router.include_router(project.router)
api_router.include_router(expense.router)
api_router.include_router(approval.router)
api_router.include_router(feishu.router)
api_router.include_router(report.router)
api_router.include_router(report.router2)  # dashboard routes
api_router.include_router(project_ext.router)
api_router.include_router(system.router)
