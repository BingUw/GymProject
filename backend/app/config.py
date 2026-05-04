from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    APP_NAME: str = "智能健身指导系统"
    VERSION: str = "1.0.0"
    DEBUG: bool = True

    DATABASE_URL: str = "mysql+asyncmy://root:your_password@localhost:3306/gym_fitness"
    REDIS_URL: str = "redis://localhost:6379/0"

    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 200 * 1024 * 1024  # 200MB

    # DeepSeek LLM (OpenAI 兼容接口) — 用于 AI 智能健身计划推荐
    # 未配置 KEY 时推荐接口会回退到本地启发式规则，不影响其他功能
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
