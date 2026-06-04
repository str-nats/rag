"""对话接口模块，支持 SSE 流式输出"""
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import json
import logging

from services.rag_service import rag_service

logger = logging.getLogger(__name__)

router = APIRouter()

class ChatRequest(BaseModel):
    """对话请求模型"""
    kb_id: int = Field(..., gt=0, description="知识库 ID")
    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")

class ChatResponse(BaseModel):
    """对话响应模型"""
    code: int
    message: str
    data: Optional[dict] = None

@router.post("/chat")
async def chat(request: ChatRequest) -> ChatResponse:
    """非流式问答接口

    Args:
        request: 对话请求，包含 kb_id 和 question

    Returns:
        ChatResponse: 包含 answer 和 sources 的响应
    """
    try:
        result = await rag_service.generate_answer(
            kb_id=request.kb_id,
            question=request.question
        )

        return ChatResponse(
            code=200,
            message="问答成功",
            data=result
        )

    except (ValueError, RuntimeError) as e:
        logger.error(f"问答业务异常: kb_id={request.kb_id}, error={e}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.error(f"问答系统异常: kb_id={request.kb_id}, error={e}", exc_info=True)
        raise HTTPException(status_code=500, detail="问答服务异常")

@router.post("/chat/stream")
async def chat_stream(request: ChatRequest) -> StreamingResponse:
    """流式问答接口（SSE）

    Args:
        request: 对话请求，包含 kb_id 和 question

    Returns:
        StreamingResponse: SSE 流式响应
    """
    async def event_generator():
        try:
            # 发送开始标记
            yield f"data: {json.dumps({'type': 'start'})}\n\n"

            # 流式生成回答
            async for chunk in rag_service.generate_stream(
                kb_id=request.kb_id,
                question=request.question
            ):
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk})}\n\n"

            # 发送结束标记
            yield f"data: {json.dumps({'type': 'end'})}\n\n"

        except (ValueError, RuntimeError) as e:
            logger.warning(f"流式问答业务错误: kb_id={request.kb_id}, error={e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
        except Exception as e:
            logger.error(f"流式问答系统错误: kb_id={request.kb_id}, error={e}", exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'message': '问答服务异常'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
