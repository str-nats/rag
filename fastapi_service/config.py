"""FastAPI 配置模块"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置类，从环境变量或 .env 文件加载配置"""

    # 千问 API 配置
    QWEN_API_KEY: str = ""
    QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    LLM_MODEL: str = "qwen-plus"
    EMBEDDING_MODEL: str = "text-embedding-v3"

    # ChromaDB 配置
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50

    # JWT 配置 - 无默认值，强制要求环境变量
    JWT_SECRET: str = Field(..., env="JWT_SECRET")
    JWT_ALGORITHM: str = "HS256"

    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379/0"

    # 服务配置
    FASTAPI_PORT: int = 8001

    class Config:
        env_file = ".env"


settings = Settings()
