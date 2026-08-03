import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "SportRider Backend"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # Database Settings
    # Default to sqlite+aiosqlite for local test portability, PostgreSQL asyncpg in production
    DATABASE_URL: str = "sqlite+aiosqlite:///./sportrider.db"
    
    # Redis Settings
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Security & JWT
    SECRET_KEY: str = "sportrider_super_secret_jwt_key_change_in_production_50k_req_sec"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Financial Engine - TigerBeetle Ledger
    TIGERBEETLE_PAID_IN_CLUSTER_ID: int = 1001
    TIGERBEETLE_PAID_OUT_CLUSTER_ID: int = 1002
    TIGERBEETLE_ADDRESSES: List[str] = ["127.0.0.1:3001"]
    
    # Platform Financial Defaults
    CENTRAL_BUSINESS_OPAY_ACCOUNT: str = "STRIDESPOT_OPAY_88880000"
    DEFAULT_DRIVER_FEE_PERCENT: float = 10.0  # 10% platform fee
    
    # Payment API - OPay Business
    OPAY_MERCHANT_ID: str = "OPAY_MERCHANT_SPORT_RIDER"
    OPAY_API_KEY: str = "opay_sk_live_dummy_key_12345"
    OPAY_WEBHOOK_SECRET: str = "opay_wh_secret_998877"
    OPAY_BASE_URL: str = "https://cashierapi.opayweb.com/api/v3"
    
    # Google OTP Service
    GOOGLE_OTP_API_KEY: str = "google_otp_dummy_api_key"
    
    # CORS Origins
    CORS_ORIGINS: List[str] = ["*"]
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
