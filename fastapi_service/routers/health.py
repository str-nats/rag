from fastapi import APIRouter

router = APIRouter()

@router.get("/")
async def health_check():
    """健康检查接口"""
    return {
        "code": 200,
        "message": "服务运行正常",
        "data": {
            "status": "healthy",
            "service": "FastAPI AI 服务"
        }
    }
