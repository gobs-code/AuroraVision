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

    # ── 火山引擎 (Volcengine) ──
    # 视频生成 (CV API, V4签名): jimeng_ti2v_v30_pro
    VOLCENGINE_ACCESS_KEY_ID: str = ""
    VOLCENGINE_SECRET_ACCESS_KEY: str = ""
    # 图生图 (Ark API v3, Bearer Token): doubao-seedream-4-0-i2i
    ARK_API_KEY: str = ""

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
    GENERATE_COST: int = 15

    # ── Quality Critic 质检配置 ──
    CRITIC_QUALITY_THRESHOLD: float = 0.65      # 默认质量阈值
    CRITIC_HIGH_BAR_THRESHOLD: float = 0.75     # 高端品类质量阈值 (美妆/珠宝/轻奢)
    CRITIC_MAX_RETRY: int = 2                   # 每张图最大重试次数
    CRITIC_ENABLE_VL: bool = True               # 是否启用 Qwen-VL 语义评分（关闭可省钱）

    # ── Agent Pipeline 多智能体配置 ──
    USE_AGENT_PIPELINE: bool = True             # 启用 Agent 管线（Director→Asset→Critic 闭环）
    PIPELINE_MAX_ROUNDS: int = 2                # 闭环最大轮数
    MEMORY_MIN_SCORE: float = 0.8               # 记入记忆的最低分数

    class Config:
        env_file = ".env"
        extra = "allow"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
