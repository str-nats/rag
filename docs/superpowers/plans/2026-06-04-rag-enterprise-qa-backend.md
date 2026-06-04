# RAG 企业知识库问答系统 - 后端实现规划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现 RAG 企业知识库问答系统的后端服务，包括 FastAPI AI 服务和 Django 业务服务。

**Architecture:** 采用 Django + FastAPI 双服务架构，Django 负责用户认证和业务管理，FastAPI 负责 RAG 链路和文档向量化。两个服务通过 Redis 消息队列通信，共享 MySQL 数据库。

**Tech Stack:** Django 5, DRF, FastAPI, LangChain, ChromaDB, MySQL, Redis, 千问 API

---

## 文件结构

### FastAPI 服务文件
- `fastapi_service/main.py` - FastAPI 入口，配置 CORS、中间件
- `fastapi_service/config.py` - 配置（千问 API Key、ChromaDB 路径、JWT 密钥）
- `fastapi_service/services/rag_service.py` - RAG 链路：检索 → 上下文拼接 → LLM 生成
- `fastapi_service/services/vector_service.py` - 文档解析 → 分块 → Embedding → ChromaDB 存储
- `fastapi_service/routers/chat.py` - /api/ai/chat (SSE 流式输出)
- `fastapi_service/routers/vector.py` - /api/ai/vector (文档向量化)
- `fastapi_service/routers/health.py` - /health (健康检查)
- `fastapi_service/middleware/logging.py` - 请求日志中间件

### Django 服务文件
- `django_service/manage.py` - Django 管理脚本
- `django_service/config/settings.py` - Django 配置（数据库、CORS、JWT）
- `django_service/config/urls.py` - 总路由
- `django_service/apps/users/models.py` - User 模型
- `django_service/apps/users/serializers.py` - DRF 序列化器
- `django_service/apps/users/views.py` - 登录、用户信息、用户 CRUD
- `django_service/apps/users/urls.py` - 用户路由
- `django_service/apps/knowledge/models.py` - KnowledgeBase 模型
- `django_service/apps/knowledge/serializers.py` - 知识库序列化器
- `django_service/apps/knowledge/views.py` - 知识库 CRUD
- `django_service/apps/knowledge/urls.py` - 知识库路由
- `django_service/apps/documents/models.py` - Document 模型
- `django_service/apps/documents/serializers.py` - 文档序列化器
- `django_service/apps/documents/views.py` - 文档上传/列表/删除
- `django_service/apps/documents/urls.py` - 文档路由
- `django_service/utils/auth.py` - JWT 工具
- `django_service/utils/response.py` - 统一响应
- `django_service/utils/middleware.py` - 请求日志中间件

### 测试文件
- `fastapi_service/tests/test_rag_service.py` - RAG 服务测试
- `fastapi_service/tests/test_vector_service.py` - 向量服务测试
- `fastapi_service/tests/test_chat_router.py` - 对话路由测试
- `django_service/tests/test_users.py` - 用户认证测试
- `django_service/tests/test_knowledge.py` - 知识库管理测试
- `django_service/tests/test_documents.py` - 文档管理测试

---

## Task 1: FastAPI 基础框架搭建

**Files:**
- Create: `fastapi_service/main.py`
- Create: `fastapi_service/config.py`
- Create: `fastapi_service/requirements.txt`

- [ ] **Step 1: 创建 FastAPI 项目目录结构**

```bash
mkdir -p fastapi_service/services
mkdir -p fastapi_service/routers
mkdir -p fastapi_service/middleware
mkdir -p fastapi_service/tests
```

- [ ] **Step 2: 创建 requirements.txt**

```txt
fastapi==0.104.1
uvicorn==0.24.0
langchain==0.0.350
langchain-openai==0.0.2
chromadb==0.4.18
pypdf==3.17.1
python-docx==1.1.0
openpyxl==3.1.2
python-jose==3.3.0
redis==5.0.1
pydantic==2.5.2
pydantic-settings==2.1.0
python-multipart==0.0.6
sse-starlette==1.8.2
```

- [ ] **Step 3: 创建 config.py**

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # 千问 API 配置
    QWEN_API_KEY: str = ""
    QWEN_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    LLM_MODEL: str = "qwen-plus"
    EMBEDDING_MODEL: str = "text-embedding-v3"
    
    # ChromaDB 配置
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    
    # JWT 配置
    JWT_SECRET: str = "your-jwt-secret-key"
    JWT_ALGORITHM: str = "HS256"
    
    # Redis 配置
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # 服务配置
    FASTAPI_PORT: int = 8001
    
    class Config:
        env_file = ".env"

settings = Settings()
```

- [ ] **Step 4: 创建 main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from config import settings
from routers import chat, vector, health
from middleware.logging import LoggingMiddleware

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时初始化
    print("FastAPI 服务启动中...")
    yield
    # 关闭时清理
    print("FastAPI 服务关闭中...")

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
```

- [ ] **Step 5: 验证 FastAPI 服务启动**

```bash
cd fastapi_service
pip install -r requirements.txt
python main.py
```

Expected: 服务启动成功，访问 http://localhost:8001/docs 看到 Swagger 文档

- [ ] **Step 6: Commit**

```bash
git add fastapi_service/
git commit -m "feat: 初始化 FastAPI 基础框架"
```

---

## Task 2: FastAPI 健康检查接口

**Files:**
- Create: `fastapi_service/routers/__init__.py`
- Create: `fastapi_service/routers/health.py`

- [ ] **Step 1: 创建 routers 目录初始化文件**

```python
# fastapi_service/routers/__init__.py
```

- [ ] **Step 2: 创建 health.py**

```python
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
```

- [ ] **Step 3: 测试健康检查接口**

```bash
curl http://localhost:8001/health/
```

Expected: 返回 `{"code": 200, "message": "服务运行正常", "data": {"status": "healthy", "service": "FastAPI AI 服务"}}`

- [ ] **Step 4: Commit**

```bash
git add fastapi_service/routers/
git commit -m "feat: 添加健康检查接口"
```

---

## Task 3: FastAPI 请求日志中间件

**Files:**
- Create: `fastapi_service/middleware/__init__.py`
- Create: `fastapi_service/middleware/logging.py`

- [ ] **Step 1: 创建 middleware 目录初始化文件**

```python
# fastapi_service/middleware/__init__.py
```

- [ ] **Step 2: 创建 logging.py**

```python
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # 记录请求开始时间
        start_time = time.time()
        
        # 获取请求信息
        method = request.method
        path = request.url.path
        client_ip = request.client.host if request.client else "unknown"
        
        # 处理请求
        response = await call_next(request)
        
        # 计算处理时间
        process_time = time.time() - start_time
        
        # 记录日志
        logger.info(
            f"请求: {method} {path} | "
            f"IP: {client_ip} | "
            f"状态码: {response.status_code} | "
            f"耗时: {process_time:.3f}s"
        )
        
        return response
```

- [ ] **Step 3: 测试日志中间件**

```bash
curl http://localhost:8001/health/
```

Expected: 控制台输出请求日志，包含请求方法、路径、IP、状态码、耗时

- [ ] **Step 4: Commit**

```bash
git add fastapi_service/middleware/
git commit -m "feat: 添加请求日志中间件"
```

---

## Task 4: ChromaDB 向量服务

**Files:**
- Create: `fastapi_service/services/__init__.py`
- Create: `fastapi_service/services/vector_service.py`

- [ ] **Step 1: 创建 services 目录初始化文件**

```python
# fastapi_service/services/__init__.py
```

- [ ] **Step 2: 创建 vector_service.py**

```python
import chromadb
from chromadb.config import Settings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from config import settings
import logging

logger = logging.getLogger(__name__)

class VectorService:
    def __init__(self):
        # 初始化 ChromaDB 客户端
        self.chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # 初始化 Embedding 模型
        self.embeddings = OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            openai_api_key=settings.QWEN_API_KEY,
            openai_api_base=settings.QWEN_BASE_URL
        )
        
        # 初始化文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
    
    def get_or_create_collection(self, kb_id: int):
        """获取或创建知识库集合"""
        collection_name = f"kb_{kb_id}"
        return self.chroma_client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
    
    def add_documents(self, kb_id: int, documents: list[str], metadatas: list[dict] = None):
        """添加文档到向量库"""
        try:
            collection = self.get_or_create_collection(kb_id)
            
            # 分割文本
            chunks = []
            chunk_metadatas = []
            for i, doc in enumerate(documents):
                doc_chunks = self.text_splitter.split_text(doc)
                chunks.extend(doc_chunks)
                if metadatas:
                    chunk_metadatas.extend([metadatas[i]] * len(doc_chunks))
            
            # 生成 Embedding
            embeddings = self.embeddings.embed_documents(chunks)
            
            # 添加到 ChromaDB
            collection.add(
                embeddings=embeddings,
                documents=chunks,
                metadatas=chunk_metadatas if chunk_metadatas else None,
                ids=[f"doc_{kb_id}_{i}" for i in range(len(chunks))]
            )
            
            logger.info(f"成功添加 {len(chunks)} 个文档块到知识库 {kb_id}")
            return len(chunks)
            
        except Exception as e:
            logger.error(f"添加文档失败: {e}")
            raise
    
    def search(self, kb_id: int, query: str, n_results: int = 5):
        """检索相关文档"""
        try:
            collection = self.get_or_create_collection(kb_id)
            
            # 生成查询 Embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # 检索相似文档
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            
            return results
            
        except Exception as e:
            logger.error(f"检索文档失败: {e}")
            raise
    
    def delete_collection(self, kb_id: int):
        """删除知识库集合"""
        try:
            collection_name = f"kb_{kb_id}"
            self.chroma_client.delete_collection(collection_name)
            logger.info(f"成功删除知识库 {kb_id} 的向量集合")
            
        except Exception as e:
            logger.error(f"删除向量集合失败: {e}")
            raise

# 创建全局实例
vector_service = VectorService()
```

- [ ] **Step 3: 测试向量服务**

```python
# 在 Python shell 中测试
from services.vector_service import vector_service

# 添加测试文档
docs = ["这是一个测试文档", "RAG 是检索增强生成的缩写"]
vector_service.add_documents(kb_id=1, documents=docs)

# 检索测试
results = vector_service.search(kb_id=1, query="什么是 RAG")
print(results)
```

Expected: 返回相关文档片段

- [ ] **Step 4: Commit**

```bash
git add fastapi_service/services/
git commit -m "feat: 实现 ChromaDB 向量服务"
```

---

## Task 5: RAG 服务实现

**Files:**
- Create: `fastapi_service/services/rag_service.py`

- [ ] **Step 1: 创建 rag_service.py**

```python
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from services.vector_service import vector_service
from config import settings
import logging

logger = logging.getLogger(__name__)

class RAGService:
    def __init__(self):
        # 初始化 LLM
        self.llm = ChatOpenAI(
            model=settings.LLM_MODEL,
            openai_api_key=settings.QWEN_API_KEY,
            openai_api_base=settings.QWEN_BASE_URL,
            streaming=True
        )
    
    async def generate_answer(self, kb_id: int, question: str):
        """生成 RAG 回答"""
        try:
            # 检索相关文档
            search_results = vector_service.search(kb_id, question, n_results=3)
            
            if not search_results['documents'][0]:
                return {
                    "answer": "抱歉，未找到相关文档信息。",
                    "sources": []
                }
            
            # 构建上下文
            context = "\n\n".join(search_results['documents'][0])
            sources = search_results['metadatas'][0] if search_results['metadatas'] else []
            
            # 构建提示词
            system_prompt = """你是一个企业知识库助手。根据提供的上下文信息回答用户问题。
如果上下文中没有相关信息，请坦诚告知用户无法回答。
请用中文回答，保持专业和准确。"""
            
            user_prompt = f"""上下文信息：
{context}

用户问题：{question}

请根据上下文信息回答用户问题："""
            
            # 调用 LLM
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            response = await self.llm.ainvoke(messages)
            
            return {
                "answer": response.content,
                "sources": sources
            }
            
        except Exception as e:
            logger.error(f"RAG 生成回答失败: {e}")
            raise
    
    async def generate_stream(self, kb_id: int, question: str):
        """流式生成 RAG 回答"""
        try:
            # 检索相关文档
            search_results = vector_service.search(kb_id, question, n_results=3)
            
            if not search_results['documents'][0]:
                yield "抱歉，未找到相关文档信息。"
                return
            
            # 构建上下文
            context = "\n\n".join(search_results['documents'][0])
            
            # 构建提示词
            system_prompt = """你是一个企业知识库助手。根据提供的上下文信息回答用户问题。
如果上下文中没有相关信息，请坦诚告知用户无法回答。
请用中文回答，保持专业和准确。"""
            
            user_prompt = f"""上下文信息：
{context}

用户问题：{question}

请根据上下文信息回答用户问题："""
            
            # 调用 LLM（流式）
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            async for chunk in self.llm.astream(messages):
                if chunk.content:
                    yield chunk.content
            
        except Exception as e:
            logger.error(f"RAG 流式生成失败: {e}")
            raise

# 创建全局实例
rag_service = RAGService()
```

- [ ] **Step 2: 测试 RAG 服务**

```python
# 在 Python shell 中测试
import asyncio
from services.rag_service import rag_service

async def test():
    # 非流式测试
    result = await rag_service.generate_answer(kb_id=1, question="什么是 RAG")
    print(result)
    
    # 流式测试
    async for chunk in rag_service.generate_stream(kb_id=1, question="什么是 RAG"):
        print(chunk, end="", flush=True)

asyncio.run(test())
```

Expected: 返回 RAG 生成的回答

- [ ] **Step 3: Commit**

```bash
git add fastapi_service/services/rag_service.py
git commit -m "feat: 实现 RAG 服务"
```

---

## Task 6: FastAPI 对话接口（SSE 流式输出）

**Files:**
- Create: `fastapi_service/routers/chat.py`

- [ ] **Step 1: 创建 chat.py**

```python
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from services.rag_service import rag_service
import json
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

class ChatRequest(BaseModel):
    kb_id: int
    question: str

class ChatResponse(BaseModel):
    code: int
    message: str
    data: dict = None

@router.post("/chat")
async def chat(request: ChatRequest):
    """非流式问答接口"""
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
        
    except Exception as e:
        logger.error(f"问答接口错误: {e}")
        raise HTTPException(status_code=500, detail="问答服务异常")

@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """流式问答接口（SSE）"""
    try:
        async def event_generator():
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
        
        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
        
    except Exception as e:
        logger.error(f"流式问答接口错误: {e}")
        raise HTTPException(status_code=500, detail="问答服务异常")
```

- [ ] **Step 2: 测试对话接口**

```bash
# 非流式测试
curl -X POST http://localhost:8001/api/ai/chat \
  -H "Content-Type: application/json" \
  -d '{"kb_id": 1, "question": "什么是 RAG"}'

# 流式测试
curl -X POST http://localhost:8001/api/ai/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"kb_id": 1, "question": "什么是 RAG"}'
```

Expected: 返回 RAG 生成的回答，流式接口返回 SSE 格式数据

- [ ] **Step 3: Commit**

```bash
git add fastapi_service/routers/chat.py
git commit -m "feat: 实现对话接口（支持 SSE 流式输出）"
```

---

## Task 7: FastAPI 向量化接口

**Files:**
- Create: `fastapi_service/routers/vector.py`

- [ ] **Step 1: 创建 vector.py**

```python
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from services.vector_service import vector_service
import logging
import os
import tempfile

logger = logging.getLogger(__name__)

router = APIRouter()

class VectorRequest(BaseModel):
    kb_id: int
    doc_id: int
    file_path: str
    file_type: str

class VectorResponse(BaseModel):
    code: int
    message: str
    data: dict = None

@router.post("/vector")
async def vectorize_document(request: VectorRequest):
    """文档向量化接口"""
    try:
        # 读取文件内容
        file_content = await read_file(request.file_path, request.file_type)
        
        # 向量化
        chunk_count = vector_service.add_documents(
            kb_id=request.kb_id,
            documents=[file_content],
            metadatas=[{"doc_id": request.doc_id, "file_path": request.file_path}]
        )
        
        return VectorResponse(
            code=200,
            message="向量化成功",
            data={"chunk_count": chunk_count}
        )
        
    except Exception as e:
        logger.error(f"向量化接口错误: {e}")
        raise HTTPException(status_code=500, detail="向量化服务异常")

async def read_file(file_path: str, file_type: str) -> str:
    """读取文件内容"""
    try:
        if file_type == "pdf":
            import pypdf
            with open(file_path, 'rb') as f:
                pdf_reader = pypdf.PdfReader(f)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text()
                return text
                
        elif file_type == "docx":
            import docx
            doc = docx.Document(file_path)
            return "\n".join([paragraph.text for paragraph in doc.paragraphs])
            
        elif file_type == "xlsx":
            import openpyxl
            wb = openpyxl.load_workbook(file_path)
            text = ""
            for sheet in wb.worksheets:
                for row in sheet.iter_rows(values_only=True):
                    text += " ".join([str(cell) for cell in row if cell]) + "\n"
            return text
            
        elif file_type in ["txt", "md", "csv"]:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
                
        else:
            raise ValueError(f"不支持的文件类型: {file_type}")
            
    except Exception as e:
        logger.error(f"读取文件失败: {e}")
        raise

@router.delete("/vector/{kb_id}")
async def delete_vector_collection(kb_id: int):
    """删除知识库向量集合"""
    try:
        vector_service.delete_collection(kb_id)
        
        return VectorResponse(
            code=200,
            message="删除成功"
        )
        
    except Exception as e:
        logger.error(f"删除向量集合错误: {e}")
        raise HTTPException(status_code=500, detail="删除服务异常")
```

- [ ] **Step 2: 测试向量化接口**

```bash
# 创建测试文件
echo "这是一个测试文档内容" > test.txt

# 测试向量化
curl -X POST http://localhost:8001/api/ai/vector \
  -H "Content-Type: application/json" \
  -d '{"kb_id": 1, "doc_id": 1, "file_path": "test.txt", "file_type": "txt"}'
```

Expected: 返回向量化成功，包含 chunk_count

- [ ] **Step 3: Commit**

```bash
git add fastapi_service/routers/vector.py
git commit -m "feat: 实现向量化接口"
```

---

## Task 8: Django 基础框架搭建

**Files:**
- Create: `django_service/manage.py`
- Create: `django_service/config/settings.py`
- Create: `django_service/config/urls.py`
- Create: `django_service/requirements.txt`

- [ ] **Step 1: 创建 Django 项目目录结构**

```bash
mkdir -p django_service/config
mkdir -p django_service/apps/users
mkdir -p django_service/apps/knowledge
mkdir -p django_service/apps/documents
mkdir -p django_service/utils
mkdir -p django_service/tests
```

- [ ] **Step 2: 创建 requirements.txt**

```txt
django==5.0.1
djangorestframework==3.14.0
djangorestframework-simplejwt==5.3.1
django-cors-headers==4.3.1
PyJWT==2.8.0
mysqlclient==2.2.0
redis==5.0.1
celery==5.3.6
pydantic==2.5.2
```

- [ ] **Step 3: 创建 manage.py**

```python
#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys

def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)

if __name__ == '__main__':
    main()
```

- [ ] **Step 4: 创建 settings.py**

```python
import os
from pathlib import Path
from datetime import timedelta

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-your-secret-key-here'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # 第三方应用
    'rest_framework',
    'corsheaders',
    # 本地应用
    'apps.users',
    'apps.knowledge',
    'apps.documents',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'utils.middleware.RequestLoggingMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'db_enterprise_qa',
        'USER': 'root',
        'PASSWORD': '123456',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS 配置
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
]
CORS_ALLOW_CREDENTIALS = True

# REST Framework 配置
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '10/minute',
        'user': '60/minute',
        'chat': '20/minute',
    },
}

# JWT 配置
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': False,
    'BLACKLIST_AFTER_ROTATION': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'VERIFYING_KEY': None,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
}

# Redis 配置
REDIS_URL = 'redis://localhost:6379/0'

# Celery 配置
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
```

- [ ] **Step 5: 创建 urls.py**

```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('apps.users.urls')),
    path('api/knowledge/', include('apps.knowledge.urls')),
    path('api/documents/', include('apps.documents.urls')),
]
```

- [ ] **Step 6: 验证 Django 服务启动**

```bash
cd django_service
pip install -r requirements.txt
python manage.py runserver 8000
```

Expected: 服务启动成功，访问 http://localhost:8000/admin/ 看到 Django 管理界面

- [ ] **Step 7: Commit**

```bash
git add django_service/
git commit -m "feat: 初始化 Django 基础框架"
```

---

## Task 9: Django 用户认证应用

**Files:**
- Create: `django_service/apps/users/__init__.py`
- Create: `django_service/apps/users/models.py`
- Create: `django_service/apps/users/serializers.py`
- Create: `django_service/apps/users/views.py`
- Create: `django_service/apps/users/urls.py`

- [ ] **Step 1: 创建 users 应用目录初始化文件**

```python
# django_service/apps/users/__init__.py
```

- [ ] **Step 2: 创建 models.py**

```python
from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    """用户模型"""
    nickname = models.CharField('昵称', max_length=50, blank=True, null=True)
    role = models.CharField('角色', max_length=20, default='user')
    status = models.BooleanField('状态', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 't_user'
        verbose_name = '用户'
        verbose_name_plural = '用户'
    
    def __str__(self):
        return self.username
```

- [ ] **Step 3: 创建 serializers.py**

```python
from rest_framework import serializers
from .models import User

class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    class Meta:
        model = User
        fields = ['id', 'username', 'nickname', 'role', 'status', 'created_at']
        read_only_fields = ['id', 'created_at']

class LoginSerializer(serializers.Serializer):
    """登录序列化器"""
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True)

class UserCreateSerializer(serializers.ModelSerializer):
    """用户创建序列化器"""
    class Meta:
        model = User
        fields = ['username', 'password', 'nickname', 'role']
        extra_kwargs = {'password': {'write_only': True}}
    
    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

class UserUpdateSerializer(serializers.ModelSerializer):
    """用户更新序列化器"""
    class Meta:
        model = User
        fields = ['nickname', 'role', 'status']
```

- [ ] **Step 4: 创建 views.py**

```python
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from .models import User
from .serializers import (
    UserSerializer, 
    LoginSerializer, 
    UserCreateSerializer,
    UserUpdateSerializer
)
from utils.response import APIResponse

class LoginView(generics.GenericAPIView):
    """登录视图"""
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer
    throttle_scope = 'anon'
    
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        
        user = authenticate(username=username, password=password)
        
        if user is not None:
            if user.status:
                refresh = RefreshToken.for_user(user)
                return APIResponse.success(data={
                    'token': str(refresh.access_token),
                    'refresh': str(refresh),
                    'user': UserSerializer(user).data
                })
            else:
                return APIResponse.error('用户已被禁用')
        else:
            return APIResponse.error('用户名或密码错误')

class UserInfoView(generics.GenericAPIView):
    """用户信息视图"""
    serializer_class = UserSerializer
    
    def get(self, request):
        return APIResponse.success(data=UserSerializer(request.user).data)

class UserListView(generics.ListCreateAPIView):
    """用户列表视图"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserSerializer
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return APIResponse.success(data=serializer.data)
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return APIResponse.success(message='用户创建成功')

class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """用户详情视图"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserSerializer
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return APIResponse.success(data=serializer.data)
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return APIResponse.success(message='用户更新成功')
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return APIResponse.success(message='用户删除成功')
```

- [ ] **Step 5: 创建 urls.py**

```python
from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.LoginView.as_view(), name='login'),
    path('info/', views.UserInfoView.as_view(), name='user-info'),
    path('users/', views.UserListView.as_view(), name='user-list'),
    path('users/<int:pk>/', views.UserDetailView.as_view(), name='user-detail'),
]
```

- [ ] **Step 6: 测试用户认证接口**

```bash
# 测试登录
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'

# 测试获取用户信息
curl -X GET http://localhost:8000/api/auth/info/ \
  -H "Authorization: Bearer <your-token>"
```

Expected: 登录返回 token，用户信息接口返回用户数据

- [ ] **Step 7: Commit**

```bash
git add django_service/apps/users/
git commit -m "feat: 实现用户认证应用"
```

---

## Task 10: Django 知识库管理应用

**Files:**
- Create: `django_service/apps/knowledge/__init__.py`
- Create: `django_service/apps/knowledge/models.py`
- Create: `django_service/apps/knowledge/serializers.py`
- Create: `django_service/apps/knowledge/views.py`
- Create: `django_service/apps/knowledge/urls.py`

- [ ] **Step 1: 创建 knowledge 应用目录初始化文件**

```python
# django_service/apps/knowledge/__init__.py
```

- [ ] **Step 2: 创建 models.py**

```python
from django.db import models
from apps.users.models import User

class KnowledgeBase(models.Model):
    """知识库模型"""
    kb_name = models.CharField('知识库名称', max_length=100)
    description = models.TextField('描述', blank=True, null=True)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='创建者')
    doc_count = models.IntegerField('文档数量', default=0)
    status = models.BooleanField('状态', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 't_knowledge_base'
        verbose_name = '知识库'
        verbose_name_plural = '知识库'
    
    def __str__(self):
        return self.kb_name
```

- [ ] **Step 3: 创建 serializers.py**

```python
from rest_framework import serializers
from .models import KnowledgeBase
from apps.users.serializers import UserSerializer

class KnowledgeBaseSerializer(serializers.ModelSerializer):
    """知识库序列化器"""
    creator = UserSerializer(read_only=True)
    
    class Meta:
        model = KnowledgeBase
        fields = ['id', 'kb_name', 'description', 'creator', 'doc_count', 'status', 'created_at']
        read_only_fields = ['id', 'creator', 'doc_count', 'created_at']

class KnowledgeBaseCreateSerializer(serializers.ModelSerializer):
    """知识库创建序列化器"""
    class Meta:
        model = KnowledgeBase
        fields = ['kb_name', 'description']

class KnowledgeBaseUpdateSerializer(serializers.ModelSerializer):
    """知识库更新序列化器"""
    class Meta:
        model = KnowledgeBase
        fields = ['kb_name', 'description', 'status']
```

- [ ] **Step 4: 创建 views.py**

```python
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from .models import KnowledgeBase
from .serializers import (
    KnowledgeBaseSerializer, 
    KnowledgeBaseCreateSerializer,
    KnowledgeBaseUpdateSerializer
)
from utils.response import APIResponse

class KnowledgeBaseListView(generics.ListCreateAPIView):
    """知识库列表视图"""
    queryset = KnowledgeBase.objects.all()
    serializer_class = KnowledgeBaseSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # 普通用户只能看到自己创建的知识库
        if self.request.user.role == 'admin':
            return KnowledgeBase.objects.all()
        return KnowledgeBase.objects.filter(creator=self.request.user)
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return KnowledgeBaseCreateSerializer
        return KnowledgeBaseSerializer
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return APIResponse.success(data=serializer.data)
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(creator=request.user)
        return APIResponse.success(message='知识库创建成功')

class KnowledgeBaseDetailView(generics.RetrieveUpdateDestroyAPIView):
    """知识库详情视图"""
    queryset = KnowledgeBase.objects.all()
    serializer_class = KnowledgeBaseSerializer
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return KnowledgeBaseUpdateSerializer
        return KnowledgeBaseSerializer
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return APIResponse.success(data=serializer.data)
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return APIResponse.success(message='知识库更新成功')
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.delete()
        return APIResponse.success(message='知识库删除成功')
```

- [ ] **Step 5: 创建 urls.py**

```python
from django.urls import path
from . import views

urlpatterns = [
    path('', views.KnowledgeBaseListView.as_view(), name='kb-list'),
    path('<int:pk>/', views.KnowledgeBaseDetailView.as_view(), name='kb-detail'),
]
```

- [ ] **Step 6: 测试知识库管理接口**

```bash
# 测试创建知识库
curl -X POST http://localhost:8000/api/knowledge/ \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"kb_name": "测试知识库", "description": "这是一个测试知识库"}'

# 测试获取知识库列表
curl -X GET http://localhost:8000/api/knowledge/ \
  -H "Authorization: Bearer <your-token>"
```

Expected: 创建成功，返回知识库列表

- [ ] **Step 7: Commit**

```bash
git add django_service/apps/knowledge/
git commit -m "feat: 实现知识库管理应用"
```

---

## Task 11: Django 文档管理应用

**Files:**
- Create: `django_service/apps/documents/__init__.py`
- Create: `django_service/apps/documents/models.py`
- Create: `django_service/apps/documents/serializers.py`
- Create: `django_service/apps/documents/views.py`
- Create: `django_service/apps/documents/urls.py`

- [ ] **Step 1: 创建 documents 应用目录初始化文件**

```python
# django_service/apps/documents/__init__.py
```

- [ ] **Step 2: 创建 models.py**

```python
from django.db import models
from apps.knowledge.models import KnowledgeBase

class Document(models.Model):
    """文档模型"""
    STATUS_CHOICES = [
        ('uploading', '上传中'),
        ('vectorized', '已向量化'),
        ('failed', '失败'),
    ]
    
    kb = models.ForeignKey(KnowledgeBase, on_delete=models.CASCADE, verbose_name='知识库')
    file_name = models.CharField('文件名', max_length=255)
    file_path = models.CharField('文件路径', max_length=500)
    file_size = models.BigIntegerField('文件大小')
    file_type = models.CharField('文件类型', max_length=20)
    chunk_count = models.IntegerField('分块数量', default=0)
    status = models.CharField('状态', max_length=20, choices=STATUS_CHOICES, default='uploading')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 't_document'
        verbose_name = '文档'
        verbose_name_plural = '文档'
    
    def __str__(self):
        return self.file_name
```

- [ ] **Step 3: 创建 serializers.py**

```python
from rest_framework import serializers
from .models import Document

class DocumentSerializer(serializers.ModelSerializer):
    """文档序列化器"""
    class Meta:
        model = Document
        fields = ['id', 'kb', 'file_name', 'file_path', 'file_size', 'file_type', 'chunk_count', 'status', 'created_at']
        read_only_fields = ['id', 'file_path', 'file_size', 'file_type', 'chunk_count', 'status', 'created_at']

class DocumentUploadSerializer(serializers.ModelSerializer):
    """文档上传序列化器"""
    class Meta:
        model = Document
        fields = ['kb', 'file']
```

- [ ] **Step 4: 创建 views.py**

```python
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from django.conf import settings
import os
import uuid
import redis
import json
from .models import Document
from .serializers import DocumentSerializer, DocumentUploadSerializer
from utils.response import APIResponse

class DocumentListView(generics.ListAPIView):
    """文档列表视图"""
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        kb_id = self.kwargs.get('kb_id')
        return Document.objects.filter(kb_id=kb_id)
    
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return APIResponse.success(data=serializer.data)

class DocumentUploadView(generics.CreateAPIView):
    """文档上传视图"""
    serializer_class = DocumentUploadSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def create(self, request, *args, **kwargs):
        kb_id = request.data.get('kb')
        file = request.FILES.get('file')
        
        if not file:
            return APIResponse.error('请选择文件')
        
        # 生成文件路径
        file_ext = os.path.splitext(file.name)[1].lower()
        file_type = file_ext[1:] if file_ext else 'txt'
        file_name = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(settings.MEDIA_ROOT, 'documents', file_name)
        
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        # 保存文件
        with open(file_path, 'wb+') as destination:
            for chunk in file.chunks():
                destination.write(chunk)
        
        # 创建文档记录
        document = Document.objects.create(
            kb_id=kb_id,
            file_name=file.name,
            file_path=file_path,
            file_size=file.size,
            file_type=file_type,
            status='uploading'
        )
        
        # 发送向量化任务到 Redis
        try:
            redis_client = redis.from_url(settings.REDIS_URL)
            task_data = {
                'task_type': 'vectorize',
                'doc_id': document.id,
                'kb_id': kb_id,
                'file_path': file_path,
                'file_type': file_type
            }
            redis_client.lpush('tasks', json.dumps(task_data))
        except Exception as e:
            print(f"Redis 发送失败: {e}")
        
        return APIResponse.success(
            data=DocumentSerializer(document).data,
            message='文档上传成功'
        )

class DocumentDeleteView(generics.DestroyAPIView):
    """文档删除视图"""
    queryset = Document.objects.all()
    permission_classes = [IsAuthenticated]
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # 删除物理文件
        if os.path.exists(instance.file_path):
            os.remove(instance.file_path)
        
        # 删除数据库记录
        instance.delete()
        
        return APIResponse.success(message='文档删除成功')
```

- [ ] **Step 5: 创建 urls.py**

```python
from django.urls import path
from . import views

urlpatterns = [
    path('<int:kb_id>/', views.DocumentListView.as_view(), name='doc-list'),
    path('upload/', views.DocumentUploadView.as_view(), name='doc-upload'),
    path('<int:pk>/delete/', views.DocumentDeleteView.as_view(), name='doc-delete'),
]
```

- [ ] **Step 6: 测试文档管理接口**

```bash
# 测试上传文档
curl -X POST http://localhost:8000/api/documents/upload/ \
  -H "Authorization: Bearer <your-token>" \
  -F "kb=1" \
  -F "file=@test.txt"

# 测试获取文档列表
curl -X GET http://localhost:8000/api/documents/1/ \
  -H "Authorization: Bearer <your-token>"
```

Expected: 上传成功，返回文档列表

- [ ] **Step 7: Commit**

```bash
git add django_service/apps/documents/
git commit -m "feat: 实现文档管理应用"
```

---

## Task 12: Django 工具类

**Files:**
- Create: `django_service/utils/__init__.py`
- Create: `django_service/utils/auth.py`
- Create: `django_service/utils/response.py`
- Create: `django_service/utils/middleware.py`

- [ ] **Step 1: 创建 utils 目录初始化文件**

```python
# django_service/utils/__init__.py
```

- [ ] **Step 2: 创建 auth.py**

```python
import jwt
from datetime import datetime, timedelta
from django.conf import settings

def generate_token(user_id: int, username: str) -> str:
    """生成 JWT token"""
    payload = {
        'user_id': user_id,
        'username': username,
        'exp': datetime.utcnow() + timedelta(days=1),
        'iat': datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')

def verify_token(token: str) -> dict:
    """验证 JWT token"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        raise ValueError('Token 已过期')
    except jwt.InvalidTokenError:
        raise ValueError('无效的 Token')
```

- [ ] **Step 3: 创建 response.py**

```python
from rest_framework.response import Response

class APIResponse:
    """统一响应格式"""
    
    @staticmethod
    def success(data=None, message="操作成功", code=200):
        return Response({
            "code": code,
            "message": message,
            "data": data
        })
    
    @staticmethod
    def error(message="操作失败", code=400, data=None):
        return Response({
            "code": code,
            "message": message,
            "data": data
        }, status=code)
```

- [ ] **Step 4: 创建 middleware.py**

```python
import time
import logging
from django.utils.deprecation import MiddlewareMixin

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RequestLoggingMiddleware(MiddlewareMixin):
    """请求日志中间件"""
    
    def process_request(self, request):
        request.start_time = time.time()
    
    def process_response(self, request, response):
        # 计算处理时间
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time
        else:
            duration = 0
        
        # 获取请求信息
        method = request.method
        path = request.path
        user_id = request.user.id if request.user.is_authenticated else 'anonymous'
        ip = self.get_client_ip(request)
        status_code = response.status_code
        
        # 记录日志
        logger.info(
            f"请求: {method} {path} | "
            f"用户: {user_id} | "
            f"IP: {ip} | "
            f"状态码: {status_code} | "
            f"耗时: {duration:.3f}s"
        )
        
        return response
    
    def get_client_ip(self, request):
        """获取客户端 IP"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
```

- [ ] **Step 5: 测试工具类**

```python
# 在 Python shell 中测试
from utils.auth import generate_token, verify_token
from utils.response import APIResponse

# 测试生成 token
token = generate_token(1, 'admin')
print(token)

# 测试验证 token
payload = verify_token(token)
print(payload)
```

Expected: 成功生成和验证 token

- [ ] **Step 6: Commit**

```bash
git add django_service/utils/
git commit -m "feat: 实现工具类（JWT、响应、中间件）"
```

---

## Task 13: Django 数据库迁移

**Files:**
- Modify: `django_service/apps/users/models.py`
- Modify: `django_service/apps/knowledge/models.py`
- Modify: `django_service/apps/documents/models.py`

- [ ] **Step 1: 创建数据库**

```sql
CREATE DATABASE IF NOT EXISTS db_enterprise_qa CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

- [ ] **Step 2: 执行数据库迁移**

```bash
cd django_service
python manage.py makemigrations
python manage.py migrate
```

Expected: 迁移成功，创建所有表

- [ ] **Step 3: 创建超级用户**

```bash
python manage.py createsuperuser
```

Expected: 成功创建管理员用户

- [ ] **Step 4: Commit**

```bash
git add django_service/
git commit -m "feat: 完成数据库迁移"
```

---

## Task 14: 集成测试

**Files:**
- Create: `tests/integration/test_api.py`

- [ ] **Step 1: 创建集成测试目录**

```bash
mkdir -p tests/integration
```

- [ ] **Step 2: 创建 test_api.py**

```python
import requests
import json

BASE_URL_DJANGO = "http://localhost:8000"
BASE_URL_FASTAPI = "http://localhost:8001"

def test_django_api():
    """测试 Django API"""
    # 测试登录
    login_data = {
        "username": "admin",
        "password": "admin123"
    }
    response = requests.post(f"{BASE_URL_DJANGO}/api/auth/login/", json=login_data)
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 200
    token = data["data"]["token"]
    
    # 测试获取用户信息
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{BASE_URL_DJANGO}/api/auth/info/", headers=headers)
    assert response.status_code == 200
    
    # 测试创建知识库
    kb_data = {
        "kb_name": "测试知识库",
        "description": "这是一个测试知识库"
    }
    response = requests.post(f"{BASE_URL_DJANGO}/api/knowledge/", json=kb_data, headers=headers)
    assert response.status_code == 200
    
    print("Django API 测试通过!")

def test_fastapi_api():
    """测试 FastAPI API"""
    # 测试健康检查
    response = requests.get(f"{BASE_URL_FASTAPI}/health/")
    assert response.status_code == 200
    
    # 测试对话接口
    chat_data = {
        "kb_id": 1,
        "question": "什么是 RAG？"
    }
    response = requests.post(f"{BASE_URL_FASTAPI}/api/ai/chat", json=chat_data)
    assert response.status_code == 200
    
    print("FastAPI API 测试通过!")

if __name__ == "__main__":
    test_django_api()
    test_fastapi_api()
    print("所有集成测试通过!")
```

- [ ] **Step 3: 运行集成测试**

```bash
python tests/integration/test_api.py
```

Expected: 所有测试通过

- [ ] **Step 4: Commit**

```bash
git add tests/
git commit -m "test: 添加集成测试"
```

---

## 执行选项

**Plan complete and saved to `docs/superpowers/plans/2026-06-04-rag-enterprise-qa-backend.md`. Two execution options:**

**1. Subagent-Driven (recommended)** - 我为每个任务调度一个新的子代理，任务间进行审查，快速迭代

**2. Inline Execution** - 在当前会话中使用 executing-plans 执行任务，批量执行并设置检查点

**选择哪种方式？**
