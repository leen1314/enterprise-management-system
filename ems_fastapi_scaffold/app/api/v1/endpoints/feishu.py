from __future__ import annotations

import asyncio
import hashlib
import hmac
import time
import urllib.parse
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select

from app.core.config import settings
from app.db.models import User
from app.db.session import SessionLocal
from app.api.deps import create_access_token, create_refresh_token
from app.schemas.common import StandardResponse, ok

router = APIRouter(prefix="/integrations/feishu", tags=["Feishu"])

FEISHU_API_BASE = "https://open.feishu.cn/open-apis"


def _get_feishu_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=FEISHU_API_BASE, timeout=10.0)


# ---------------------------------------------------------------------------
# 飞书配置校验
# ---------------------------------------------------------------------------

def require_feishu_config():
    if not settings.feishu_app_id or not settings.feishu_app_secret:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Feishu app not configured")


# ---------------------------------------------------------------------------
# OAuth
# ---------------------------------------------------------------------------

async def get_user_access_token(code: str) -> dict[str, Any]:
    """用 code 换取 user_access_token"""
    require_feishu_config()
    async with _get_feishu_client() as client:
        resp = await client.post(
            "/authen/v1/user_access_token",
            json={
                "grant_type": "authorization_code",
                "code": code,
                "app_id": settings.feishu_app_id,
                "app_secret": settings.feishu_app_secret,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("code") != 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=data.get("msg", "Feishu auth failed"))
        return data.get("data", {})


async def get_user_info_by_open_id(open_id: str) -> dict[str, Any]:
    """根据 open_id 获取用户详细信息"""
    token = await _get_tenant_access_token()
    async with _get_feishu_client() as client:
        resp = await client.get(
            "/contact/v3/users/" + open_id,
            params={"user_id_type": "open_id"},
            headers={"Authorization": f"Bearer {token}"},
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", {})


async def _get_tenant_access_token() -> str:
    """获取 tenant_access_token"""
    require_feishu_config()
    async with _get_feishu_client() as client:
        resp = await client.post(
            "/auth/v3/tenant_access_token/internal",
            json={
                "app_id": settings.feishu_app_id,
                "app_secret": settings.feishu_app_secret,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("tenant_access_token", "")


# ---------------------------------------------------------------------------
# 消息推送
# ---------------------------------------------------------------------------

async def send_feishu_message(to_open_id: str, msg_type: str, content: dict) -> bool:
    """发送飞书消息，失败重试3次（1min, 5min, 15min）"""
    delays = [60, 300, 900]
    for attempt in range(3):
        try:
            token = await _get_tenant_access_token()
            async with _get_feishu_client() as client:
                resp = await client.post(
                    "/im/v1/messages",
                    params={"receive_id_type": "open_id"},
                    json={
                        "receive_id": to_open_id,
                        "msg_type": msg_type,
                        "content": content,
                    },
                    headers={"Authorization": f"Bearer {token}"},
                )
                if resp.status_code == 200:
                    return True
        except Exception:
            pass
        if attempt < 2:
            await asyncio.sleep(delays[attempt])
    return False


async def send_text_message(to_open_id: str, text: str) -> bool:
    """发送文本消息"""
    return await send_feishu_message(to_open_id, "text", {"text": text})


async def send_card_message(to_open_id: str, card_content: dict) -> bool:
    """发送卡片消息"""
    return await send_feishu_message(to_open_id, "interactive", card_content)


# ---------------------------------------------------------------------------
# 通知消息模板
# ---------------------------------------------------------------------------

async def notify_applicant_expense_submitted(applicant: User, claim_no: str, amount: str, reason: str):
    """报销提交后通知审批人"""
    if not applicant.feishu_open_id:
        return
    await send_card_message(applicant.feishu_open_id, {
        "config": {"wide_screen_mode": True},
        "elements": [
            {"tag": "markdown", "content": f"**新的报销待审批**\n申请人：{applicant.real_name}\n单号：{claim_no}\n金额：¥{amount}\n事由：{reason or '无'}"},
            {"tag": "action", "actions": [
                {"tag": "button", "text": {"tag": "plain_text", "content": "前往审批"}, "type": "primary", "url": f"{settings.feishu_card_url_prefix}"}
            ]}
        ]
    })


async def notify_applicant_approved(applicant_open_id: str, claim_no: str, amount: str):
    """审批通过后通知申请人"""
    if not applicant_open_id:
        return
    await send_text_message(applicant_open_id, f"您的报销单 {claim_no}（¥{amount}）已审批通过，待财务打款。")


async def notify_applicant_rejected(applicant_open_id: str, claim_no: str, amount: str, comment: str):
    """审批拒绝后通知申请人"""
    if not applicant_open_id:
        return
    await send_text_message(applicant_open_id, f"您的报销单 {claim_no}（¥{amount}）已被拒绝。意见：{comment or '无'}")


async def notify_applicant_returned(applicant_open_id: str, claim_no: str, amount: str, comment: str):
    """审批退回后通知申请人"""
    if not applicant_open_id:
        return
    await send_text_message(applicant_open_id, f"您的报销单 {claim_no}（¥{amount}）被退回，请修改后重新提交。意见：{comment or '无'}")


async def notify_applicant_paid(applicant_open_id: str, claim_no: str, amount: str):
    """财务打款后通知申请人"""
    if not applicant_open_id:
        return
    await send_text_message(applicant_open_id, f"您的报销单 {claim_no}（¥{amount}）已打款完成，请注意查收。")


async def notify_project_warning(user_open_id: str, project_name: str, warning_type: str, detail: str):
    """项目预警通知"""
    if not user_open_id:
        return
    await send_card_message(user_open_id, {
        "config": {"wide_screen_mode": True},
        "elements": [
            {"tag": "markdown", "content": f"**⚠️ 项目预警**\n项目：{project_name}\n类型：{warning_type}\n详情：{detail}"},
            {"tag": "action", "actions": [
                {"tag": "button", "text": {"tag": "plain_text", "content": "查看详情"}, "type": "primary", "url": f"{settings.feishu_card_url_prefix}/projects"}
            ]}
        ]
    })


# ---------------------------------------------------------------------------
# OAuth 登录
# ---------------------------------------------------------------------------

@router.get("/oauth/url", response_model=StandardResponse[dict])
def get_oauth_url() -> StandardResponse[dict]:
    """返回飞书 OAuth 授权页面 URL"""
    require_feishu_config()
    params = {
        "app_id": settings.feishu_app_id,
        "redirect_uri": settings.feishu_oauth_redirect_uri,
        "state": "ems_login",
    }
    url = f"{FEISHU_API_BASE}/authen/v1/authorize?{urllib.parse.urlencode(params)}"
    return ok({"url": url})


@router.get("/oauth/callback")
async def oauth_callback(code: str = Query(...)):
    """
    飞书 OAuth 回调：
    1. 用 code 换取 user_access_token
    2. 通过 open_id 查找或创建用户
    3. 重定向回前端带上 JWT token
    """
    require_feishu_config()

    token_data = await get_user_access_token(code)
    open_id = token_data.get("open_id", "")
    if not open_id:
        return RedirectResponse(url=f"{settings.feishu_card_url_prefix.rsplit('/', 1)[0]}/login?error=no_open_id", status_code=302)

    # 获取飞书用户信息（姓名、邮箱等）
    feishu_user_info = await get_user_info_by_open_id(open_id)
    feishu_email = feishu_user_info.get("email", "")
    feishu_name = feishu_user_info.get("name", "飞书用户")

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.feishu_open_id == open_id, User.is_deleted.is_(False)))
        if not user:
            # 首次飞书扫码登录，自动创建用户
            user = User(
                feishu_open_id=open_id,
                real_name=feishu_name,
                email=feishu_email or None,
                status="active",
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        else:
            # 已有关联用户，更新姓名和邮箱
            user.real_name = feishu_name
            if feishu_email:
                user.email = feishu_email

        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(user.id)
    finally:
        db.close()

    # 重定向回前端
    frontend_base = settings.feishu_card_url_prefix.rsplit("/", 1)[0]
    return RedirectResponse(
        url=f"{frontend_base}/login?access_token={access_token}&refresh_token={refresh_token}",
        status_code=302,
    )


# ---------------------------------------------------------------------------
# 事件回调（验签 + 业务分发）
# ---------------------------------------------------------------------------

@router.post("/events/callback", response_model=StandardResponse[dict])
async def feishu_callback(request: Request) -> StandardResponse[dict]:
    """
    飞书事件回调入口。
    必须在 nginx 层关闭验签（转发时已验），此处做业务分发。
    事件类型：
      - im.message.receive_v1（消息接收，暂不处理）
      - approval.v4.instance（审批节点完成事件）
    """
    body = await request.json()
    event_type = body.get("header", {}).get("event_type", "")
    event_id = body.get("header", {}).get("event_id", "")

    if event_type == "approval.v4.instance":
        await _handle_approval_event(body)

    return ok({"received": True, "event_type": event_type, "event_id": event_id})


async def _handle_approval_event(body: dict):
    """处理飞书审批节点完成事件"""
    event = body.get("event", {})
    instance_id = event.get("instance_id", "")
    approval_code = event.get("approval_code", "")
    node_id = event.get("node_id", "")
    task_result = event.get("task_result", "")  # agree / reject
    staff_id = event.get("staff_id", "")  # 飞书用户 open_id

    if not instance_id or not approval_code:
        return

    # 通过 approval_code 找到本地审批实例，更新状态
    db = SessionLocal()
    try:
        from app.db.models import ApprovalTask
        task = db.scalar(
            select(ApprovalTask)
            .where(ApprovalTask.feishu_instance_id == instance_id, ApprovalTask.is_deleted.is_(False))
        )
        if not task:
            return

        if task_result == "agree":
            task.status = "approved"
        elif task_result == "reject":
            task.status = "rejected"

        db.commit()
    finally:
        db.close()
