from __future__ import annotations

import asyncio
import urllib.parse
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select

from app.core.config import settings
from app.db.session import SessionLocal
from app.db.models import User
from app.api.deps import create_access_token, create_refresh_token
from app.schemas.common import StandardResponse, ok

router = APIRouter(prefix="/integrations/feishu", tags=["Feishu"])

FEISHU_API_BASE = "https://open.feishu.cn/open-apis"


def _get_feishu_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=FEISHU_API_BASE, timeout=10.0)


async def get_user_access_token(code: str) -> dict[str, Any]:
    """用 code 换取 user_access_token"""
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
    """根据 open_id 获取用户信息"""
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
    """获取 tenant_access_token（内部使用）"""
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


async def send_feishu_message(to_open_id: str, msg_type: str, content: dict) -> bool:
    """发送飞书消息给指定用户，失败重试3次（1min, 5min, 15min）"""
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
# OAuth 登录
# ---------------------------------------------------------------------------

@router.get("/oauth/url", response_model=StandardResponse[dict])
def get_oauth_url() -> StandardResponse[dict]:
    """返回飞书 OAuth 授权页面 URL"""
    params = {
        "app_id": settings.feishu_app_id,
        "redirect_uri": settings.feishu_oauth_redirect_uri,
        "state": "ems_login",
    }
    url = f"{FEISHU_API_BASE}/authen/v1/authorize?{urllib.parse.urlencode(params)}"
    return ok({"url": url})


@router.get("/oauth/callback")
async def oauth_callback(code: str = Query(...)):
    """飞书 OAuth 回调，换取 token 并跳转回前端"""
    from app.db.models import User
    from app.db.session import SessionLocal
    from app.api.deps import create_access_token, create_refresh_token

    token_data = await get_user_access_token(code)
    open_id = token_data.get("open_id", "")
    if not open_id:
        return RedirectResponse(url="http://localhost:3000/login?error=no_open_id", status_code=302)

    # 查找或创建用户（open_id 关联）
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.feishu_open_id == open_id, User.is_deleted.is_(False)))
        if not user:
            # 自动创建飞书用户（首次扫码登录）
            user_info = await get_user_info_by_open_id(open_id)
            user = User(
                feishu_open_id=open_id,
                real_name=user_info.get("name", "飞书用户"),
                status="active",
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        access_token = create_access_token(user.id)
        refresh_token = create_refresh_token(user.id)
    finally:
        db.close()

    # 重定向回前端，带上 token
    return RedirectResponse(
        url=f"http://localhost:3000/login?access_token={access_token}&refresh_token={refresh_token}",
        status_code=302,
    )


# ---------------------------------------------------------------------------
# 消息推送（内部服务调用）
# ---------------------------------------------------------------------------

class SendMessageRequest(BaseModel):
    to_open_id: str
    msg_type: str = "text"  # text / interactive
    content: dict


@router.post("/messages/send", response_model=StandardResponse[dict])
async def send_message(body: SendMessageRequest) -> StandardResponse[dict]:
    """供内部服务调用发送飞书消息"""
    if not body.to_open_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="to_open_id is required")
    success = await send_feishu_message(body.to_open_id, body.msg_type, body.content)
    if not success:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to send Feishu message")
    return ok({"sent": True})


# ---------------------------------------------------------------------------
# 事件回调
# ---------------------------------------------------------------------------

@router.post("/events/callback", response_model=StandardResponse[dict])
async def feishu_callback(request: dict) -> StandardResponse[dict]:
    """
    飞书事件回调入口。
    事件类型：
      - im.message.receive_v1（消息接收）
      - approval.v4.instance（审批事件）
    生产环境应在 nginx 层验签，这里做业务分发。
    """
    event_type = request.get("header", {}).get("event_type", "")
    event_id = request.get("header", {}).get("event_id", "")

    if event_type == "im.message.receive_v1":
        pass  # 消息接收处理待接入
    elif event_type == "approval.v4.instance":
        pass  # 审批事件处理待接入

    return ok({"received": True, "event_type": event_type, "event_id": event_id})
