"""RAG 服务模块，实现检索增强生成链路"""
import hashlib
import json
import logging
from typing import AsyncGenerator

import redis
from openai import OpenAI

from services.vector_service import vector_service
from config import settings

logger = logging.getLogger(__name__)

# Redis 缓存客户端
redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
CACHE_TTL = 600  # 缓存 10 分钟


class RAGService:
    """RAG 服务类，封装检索增强生成链路"""

    def __init__(self):
        """初始化 RAG 服务，包括 LLM 模型"""
        try:
            # 初始化 OpenAI 客户端（兼容千问 API）
            self.client = OpenAI(
                api_key=settings.QWEN_API_KEY,
                base_url=settings.QWEN_BASE_URL
            )
            logger.info("RAG 服务初始化成功")

        except Exception as e:
            logger.error(f"RAG 服务初始化失败: {e}")
            raise RuntimeError(f"RAG 服务初始化失败: {e}") from e

    def _build_messages(self, context: str, question: str) -> list[dict]:
        """构建 LLM 消息

        Args:
            context: 上下文信息
            question: 用户问题

        Returns:
            消息列表
        """
        system_prompt = """你是一个企业知识库助手。根据提供的上下文信息回答用户问题。
如果上下文中没有相关信息，请坦诚告知用户无法回答。
请用中文回答，保持专业和准确。"""

        user_prompt = f"""上下文信息：
{context}

用户问题：{question}

请根据上下文信息回答用户问题："""

        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

    def _get_cache_key(self, kb_id: int, question: str) -> str:
        """生成缓存键"""
        question_hash = hashlib.md5(question.encode()).hexdigest()
        return f"rag:kb{kb_id}:{question_hash}"

    def _get_cached_context(self, kb_id: int, question: str) -> str | None:
        """获取缓存的检索上下文"""
        try:
            cache_key = self._get_cache_key(kb_id, question)
            cached = redis_client.get(cache_key)
            if cached:
                logger.info(f"命中 RAG 缓存: kb_id={kb_id}")
                return cached
        except Exception as e:
            logger.warning(f"读取缓存失败: {e}")
        return None

    def _set_cached_context(self, kb_id: int, question: str, context: str):
        """缓存检索上下文"""
        try:
            cache_key = self._get_cache_key(kb_id, question)
            redis_client.setex(cache_key, CACHE_TTL, context)
            logger.info(f"写入 RAG 缓存: kb_id={kb_id}")
        except Exception as e:
            logger.warning(f"写入缓存失败: {e}")

    async def generate_answer(self, kb_id: int, question: str) -> dict:
        """生成 RAG 回答

        Args:
            kb_id: 知识库 ID
            question: 用户问题

        Returns:
            包含 answer 和 sources 的字典
        """
        try:
            # 尝试从缓存获取上下文
            context = self._get_cached_context(kb_id, question)
            sources = []

            if context:
                # 缓存命中，直接使用
                search_results = vector_service.search(kb_id, question, n_results=3)
                sources = search_results['metadatas'][0] if search_results['metadatas'] else []
            else:
                # 缓存未命中，检索向量库
                search_results = vector_service.search(kb_id, question, n_results=3)

                if not search_results['documents'][0]:
                    return {
                        "answer": "抱歉，未找到相关文档信息。",
                        "sources": []
                    }

                context = "\n\n".join(search_results['documents'][0])
                sources = search_results['metadatas'][0] if search_results['metadatas'] else []

                # 缓存检索结果
                self._set_cached_context(kb_id, question, context)

            # 构建消息
            messages = self._build_messages(context, question)

            # 调用 LLM
            response = self.client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                stream=False
            )

            return {
                "answer": response.choices[0].message.content,
                "sources": sources
            }

        except Exception as e:
            logger.error(f"RAG 生成回答失败: {e}")
            raise

    async def generate_stream(self, kb_id: int, question: str) -> AsyncGenerator[str, None]:
        """流式生成 RAG 回答

        Args:
            kb_id: 知识库 ID
            question: 用户问题

        Yields:
            生成的文本片段
        """
        try:
            # 尝试从缓存获取上下文
            context = self._get_cached_context(kb_id, question)

            if not context:
                # 缓存未命中，检索向量库
                search_results = vector_service.search(kb_id, question, n_results=3)

                if not search_results['documents'][0]:
                    yield "抱歉，未找到相关文档信息。"
                    return

                context = "\n\n".join(search_results['documents'][0])

                # 缓存检索结果
                self._set_cached_context(kb_id, question, context)

            # 构建消息
            messages = self._build_messages(context, question)

            # 调用 LLM（流式）
            stream = self.client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                stream=True
            )

            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

        except Exception as e:
            logger.error(f"RAG 流式生成失败: {e}")
            raise


# 创建全局实例
rag_service = RAGService()
