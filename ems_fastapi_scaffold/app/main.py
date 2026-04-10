from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.session import engine

logger = logging.getLogger(__name__)

# 预警调度器实例
_warning_scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _warning_scheduler
    # Startup
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)

    # 启动预警定时扫描
    scan_interval = getattr(settings, 'warning_scan_interval_hours', 0)
    if scan_interval > 0:
        from app.core.scheduler import configure_scheduler, scheduler
        configure_scheduler()
        scheduler.start()
        _warning_scheduler = scheduler
        logger.info(f"[Startup] 预警定时扫描任务已启动（每 {scan_interval} 小时执行一次）")
    else:
        logger.info("[Startup] 预警自动扫描已关闭（warning_scan_interval_hours = 0）")

    yield

    # Shutdown
    if _warning_scheduler is not None and _warning_scheduler.running:
        _warning_scheduler.shutdown(wait=False)
        logger.info("[Shutdown] 预警定时扫描任务已停止")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url='/docs',
    redoc_url='/redoc',
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
