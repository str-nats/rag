"""ChromaDB 向量服务模块"""
import logging
import uuid
from typing import Optional

import chromadb
from chromadb.config import Settings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAI

from config import settings

logger = logging.getLogger(__name__)


class VectorService:
    """向量服务类，封装 ChromaDB 交互，提供文档索引、检索和删除功能"""

    def __init__(self):
        """初始化向量服务，包括 ChromaDB 客户端、Embedding 模型和文本分割器"""
        try:
            # 初始化 ChromaDB 客户端
            self.chroma_client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIR,
                settings=Settings(anonymized_telemetry=False)
            )

            # 初始化 OpenAI 客户端（兼容千问 API）
            self.client = OpenAI(
                api_key=settings.QWEN_API_KEY,
                base_url=settings.QWEN_BASE_URL
            )

            # 初始化文本分割器
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
            )

            logger.info("向量服务初始化成功")

        except Exception as e:
            logger.error(f"向量服务初始化失败: {e}")
            raise RuntimeError(f"向量服务初始化失败: {e}") from e

    def _embed_documents(self, texts: list[str]) -> list[list[float]]:
        """生成文档 Embedding

        Args:
            texts: 文本列表

        Returns:
            Embedding 向量列表
        """
        response = self.client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=texts
        )
        return [item.embedding for item in response.data]

    def _embed_query(self, text: str) -> list[float]:
        """生成查询 Embedding

        Args:
            text: 查询文本

        Returns:
            Embedding 向量
        """
        response = self.client.embeddings.create(
            model=settings.EMBEDDING_MODEL,
            input=[text]
        )
        return response.data[0].embedding

    def get_or_create_collection(self, kb_id: int) -> chromadb.Collection:
        """获取或创建知识库集合

        Args:
            kb_id: 知识库 ID

        Returns:
            ChromaDB 集合对象
        """
        collection_name = f"kb_{kb_id}"
        return self.chroma_client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, kb_id: int, documents: list[str], metadatas: Optional[list[dict]] = None) -> int:
        """添加文档到向量库

        Args:
            kb_id: 知识库 ID
            documents: 文档内容列表
            metadatas: 文档元数据列表（可选）

        Returns:
            添加的文档块数量
        """
        if not documents:
            logger.warning("文档列表为空，跳过添加")
            return 0

        try:
            collection = self.get_or_create_collection(kb_id)

            # 分割文本
            chunks = []
            chunk_metadatas = []
            for i, doc in enumerate(documents):
                doc_chunks = self.text_splitter.split_text(doc)
                chunks.extend(doc_chunks)
                if metadatas and i < len(metadatas):
                    chunk_metadatas.extend([metadatas[i]] * len(doc_chunks))

            if not chunks:
                logger.warning("文档分割后为空，跳过添加")
                return 0

            # 生成 Embedding
            document_vectors = self._embed_documents(chunks)

            # 生成唯一 ID
            batch_id = uuid.uuid4().hex[:8]
            ids = [f"doc_{kb_id}_{batch_id}_{i}" for i in range(len(chunks))]

            # 添加到 ChromaDB
            collection.add(
                embeddings=document_vectors,
                documents=chunks,
                metadatas=chunk_metadatas if chunk_metadatas else None,
                ids=ids
            )

            logger.info(f"成功添加 {len(chunks)} 个文档块到知识库 {kb_id}")
            return len(chunks)

        except Exception as e:
            logger.error(f"添加文档失败: {e}")
            raise

    def search(self, kb_id: int, query: str, n_results: int = 5) -> dict:
        """检索相关文档

        Args:
            kb_id: 知识库 ID
            query: 查询文本
            n_results: 返回结果数量，默认 5

        Returns:
            检索结果字典
        """
        if n_results < 1:
            raise ValueError("n_results 必须大于 0")

        try:
            collection = self.get_or_create_collection(kb_id)

            # 生成查询 Embedding
            query_embedding = self._embed_query(query)

            # 检索相似文档
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )

            return results

        except Exception as e:
            logger.error(f"检索文档失败: {e}")
            raise

    def delete_collection(self, kb_id: int) -> None:
        """删除知识库集合

        Args:
            kb_id: 知识库 ID
        """
        try:
            collection_name = f"kb_{kb_id}"
            self.chroma_client.delete_collection(collection_name)
            logger.info(f"成功删除知识库 {kb_id} 的向量集合")

        except ValueError as e:
            logger.warning(f"删除向量集合失败，集合可能不存在: {e}")
            raise
        except Exception as e:
            logger.error(f"删除向量集合失败: {e}")
            raise


# 创建全局实例
vector_service = VectorService()
