"""FastAPI 主入口模块"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import uvicorn

from config import settings
from routers import chat, vector, health
from middleware.logging import LoggingMiddleware

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化
    logger.info("FastAPI 服务启动中...")
    yield
    # 关闭时清理
    logger.info("FastAPI 服务关闭中...")

app = FastAPI(
    title="RAG AI 服务",
    description="企业知识库问答系统 AI 服务",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 请求日志中间件
app.add_middleware(LoggingMiddleware)

# 注册路由
app.include_router(health.router, prefix="/health", tags=["健康检查"])
app.include_router(chat.router, prefix="/api/ai", tags=["对话"])
app.include_router(vector.router, prefix="/api/ai", tags=["向量化"])

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.FASTAPI_PORT,
        reload=True
    )
