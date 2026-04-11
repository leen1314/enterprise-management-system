from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".xlsx", ".xls", ".docx", ".doc"}
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
}


def get_upload_dir() -> Path:
    """获取上传根目录，不存在则创建"""
    root = Path(settings.upload_dir)
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_file_path(relative_path: str) -> Path:
    """根据相对路径获取完整文件路径"""
    return get_upload_dir() / relative_path


def get_attachment_dir(claim_id: str) -> Path:
    """获取报销单对应附件目录"""
    d = get_upload_dir() / "expense_attachments" / claim_id
    d.mkdir(parents=True, exist_ok=True)
    return d


async def save_upload_file(upload_file: UploadFile, claim_id: str) -> tuple[str, int]:
    """
    保存上传文件到本地目录。
    返回 (relative_file_path, file_size)。
    文件名使用 UUID 重命名以避免冲突。
    """
    # 校验文件扩展名
    ext = Path(upload_file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型，仅支持：{' '.join(ALLOWED_EXTENSIONS)}",
        )

    # 读取内容校验大小
    content = await upload_file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.max_upload_size_mb:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"文件大小超过 {settings.max_upload_size_mb}MB 限制",
        )

    # 重置游标（可能被多次读取）
    await upload_file.seek(0)

    # 生成唯一文件名
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest_dir = get_attachment_dir(claim_id)
    dest_path = dest_dir / unique_name

    # 写入磁盘
    with open(dest_path, "wb") as f:
        await upload_file.seek(0)
        await upload_file.readinto(f)

    # 返回相对路径（相对于 upload_dir）
    relative_path = str(dest_path.relative_to(get_upload_dir()))
    return relative_path, len(content)
