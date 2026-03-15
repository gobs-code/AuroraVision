from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AuroraVision"
    SECRET_KEY: str = "auroravision-secret-key-change-in-production"
    SITE_URL: str = "http://localhost"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./auroravision.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # AI Provider: "qwen" or "gemini"
    AI_PROVIDER: str = "qwen"

    # AI - Qwen / DashScope
    QWEN_API_KEY: str = ""
    QWEN_VL_MODEL: str = "qwen-vl-max"
    QWEN_TEXT_MODEL: str = "qwen-max"
    WANX_MODEL: str = "wanx-v1"

    # AI - DashScope Video Generation (Wan image-to-video)
    # Available: wan2.6-i2v-flash (fastest), wanx2.1-i2v-turbo (balanced), wanx2.1-i2v-plus (quality)
    WANX_VIDEO_MODEL: str = "wan2.6-i2v-flash"

    # AI - Google Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_VISION_MODEL: str = "gemini-2.5-flash-preview-05-20"
    GEMINI_TEXT_MODEL: str = "gemini-2.5-flash-preview-05-20"
    GEMINI_IMAGE_MODEL: str = "imagen-3.0-generate-002"

    # Gemini Flash Image Generation (OpenAI-compatible proxy)
    GEMINI_IMAGE_GEN_API_URL: str = "https://api.vectorengine.ai/v1/chat/completions"
    GEMINI_IMAGE_GEN_API_KEY: str = ""
    GEMINI_IMAGE_GEN_MODEL: str = "gemini-3.1-flash-image-preview"

    # Google Gemini Official API (direct, for image generation)
    GOOGLE_GEMINI_API_KEY: str = ""
    GOOGLE_GEMINI_IMAGE_MODEL: str = "gemini-2.5-flash-image"

    # Google Veo Video Generation (native Gemini API)
    VEO_MODEL: str = "veo-2.0-generate-001"

    # Legacy: Grok Video Generation (OpenAI-compatible proxy) — deprecated
    GROK_VIDEO_API_URL: str = "https://api.vectorengine.ai/v1/chat/completions"
    GROK_VIDEO_API_KEY: str = ""
    GROK_VIDEO_MODEL: str = "veo_3_1-fast-components-4K"

    # WeChat Mini Program
    WX_APPID: str = ""
    WX_APP_SECRET: str = ""

    # Alibaba Cloud SMS
    ALIYUN_ACCESS_KEY_ID: str = ""
    ALIYUN_ACCESS_KEY_SECRET: str = ""
    SMS_SIGN_NAME: str = "杭州巨量星耀信息科技"
    SMS_TEMPLATE_CODE: str = "SMS_501925917"

    # Upload
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB

    # Credits
    ADMIN_PHONE: str = "13800138000"
    ADMIN_CREDITS: int = 9999
    DEFAULT_CREDITS: int = 50000
    GENERATE_COST: int = 5

    class Config:
        env_file = ".env"
        extra = "allow"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
