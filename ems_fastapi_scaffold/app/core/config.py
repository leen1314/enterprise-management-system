from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = 'Enterprise Management System API'
    app_version: str = 'v1.2.0'

    database_url: str = 'postgresql+psycopg://postgres:123@127.0.0.1:5432/ems'
    auto_create_tables: bool = False

    # JWT
    jwt_secret_key: str = 'ems-dev-secret-change-in-production'
    jwt_algorithm: str = 'HS256'
    jwt_access_token_expire_minutes: int = 30
    jwt_refresh_token_expire_days: int = 7

    # Feishu
    feishu_app_id: str = ''
    feishu_app_secret: str = ''
    feishu_oauth_redirect_uri: str = ''
    feishu_card_url_prefix: str = 'http://localhost:3000/approval'  # 审批卡片点击跳转地址

    # 附件存储
    upload_dir: str = 'uploads'  # 上传文件存储根目录（相对项目根目录）
    max_upload_size_mb: int = 20  # 单文件最大MB

    # 预警定时扫描
    warning_scan_interval_hours: int = 1  # 预警自动扫描间隔（小时），设为 0 则关闭自动扫描

    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')


settings = Settings()
