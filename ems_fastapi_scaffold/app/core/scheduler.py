"""
预警定时扫描任务。
启动方式：在 main.py 的 startup 事件中调用 scheduler.start()，
在 shutdown 事件中调用 scheduler.shutdown()。
"""
from __future__ import annotations

import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from app.core.config import settings

logger = logging.getLogger(__name__)

# 全局 scheduler 实例
scheduler = BackgroundScheduler(timezone="Asia/Shanghai")


async def _scan_warnings_job():
    """定时扫描预警（异步包装）"""
    from app.db.session import SessionLocal
    from app.api.v1.endpoints.system import _scan_warnings

    logger.info("[Scheduler] 开始执行预警扫描...")
    db = SessionLocal()
    try:
        results = await _scan_warnings(db)
        if results:
            logger.info(f"[Scheduler] 预警扫描完成，新增 {len(results)} 条: {results}")
        else:
            logger.info("[Scheduler] 预警扫描完成，无新增预警")
    except Exception as e:
        logger.error(f"[Scheduler] 预警扫描失败: {e}", exc_info=True)
    finally:
        db.close()


def _run_sync():
    """包装为同步调用（APScheduler 要求）"""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # 如果已经在事件循环中（uvicorn 启动），用 ensure_future
            asyncio.ensure_future(_scan_warnings_job())
        else:
            loop.run_until_complete(_scan_warnings_job())
    except RuntimeError:
        # 极端情况：没有事件循环，创建新的
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(_scan_warnings_job())
        finally:
            loop.close()


def configure_scheduler():
    """配置定时任务并添加到 scheduler"""
    scan_interval_hours = getattr(settings, 'warning_scan_interval_hours', 1)

    scheduler.add_job(
        _run_sync,
        trigger=IntervalTrigger(hours=scan_interval_hours),
        id="warning_scan",
        name="预警扫描",
        replace_existing=True,
        max_instances=1,
    )
    logger.info(f"[Scheduler] 预警扫描任务已注册（每 {scan_interval_hours} 小时执行一次）")
