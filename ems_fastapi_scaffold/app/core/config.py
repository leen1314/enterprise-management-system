from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = 'Enterprise Management System API'
    app_version: str = 'v1.1.0'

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

    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')


settings = Settings()
