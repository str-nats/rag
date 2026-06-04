# RAG 企业知识库问答系统 - 设计文档

## 1. 项目概述

基于 RAG 技术栈构建的企业内部知识库问答系统，采用 Django + FastAPI 双服务架构。

### 1.1 核心需求
- 文档上传、解析、向量化
- RAG 问答检索与 SSE 流式输出
- 用户认证与知识库管理
- 统计面板与对话历史

### 1.2 技术栈
| 层级 | 选型 | 说明 |
|------|------|------|
| 业务后端 | Django 5 + DRF | 用户认证、知识库/文档管理 |
| AI 服务 | FastAPI + LangChain | RAG 链路、SSE 流式输出 |
| 向量库 | ChromaDB | 本地文件存储 |
| LLM | 千问 API (qwen-plus) | OpenAI 兼容格式 |
| 前端 | Vue 3 + Element Plus | 流式渲染 + Markdown |

---

## 2. 整体架构

```
┌─────────────────┐    ┌─────────────────┐
│   Vue 3 前端    │    │   浏览器/客户端  │
│   (端口 3000)   │    │                 │
└────────┬────────┘    └─────────────────┘
         │
         ▼
┌─────────────────┐    ┌─────────────────┐
│  Django 业务服务 │    │  FastAPI AI 服务 │
│   (端口 8000)   │◄──►│   (端口 8001)   │
└────────┬────────┘    └────────┬────────┘
         │                      │
         ▼                      ▼
┌─────────────────┐    ┌─────────────────┐
│     MySQL       │    │    ChromaDB     │
│   (端口 3306)   │    │   (本地文件)    │
└─────────────────┘    └─────────────────┘
```

### 2.1 职责划分
- **Django**：用户认证、知识库管理、文档管理、统计
- **FastAPI**：RAG 链路、文档解析、向量化、SSE 流式输出
- **通信方式**：Django 通过 Redis 消息队列调用 FastAPI

---

## 3. 组件设计

### 3.1 FastAPI 组件

```
fastapi_service/
├── main.py                 # FastAPI 入口
├── config.py               # 配置（千问 API Key、ChromaDB 路径）
├── services/
│   ├── rag_service.py      # RAG 链路
│   └── vector_service.py   # 文档向量化
├── routers/
│   ├── chat.py             # /api/ai/chat (SSE 流式)
│   ├── vector.py           # /api/ai/vector (文档向量化)
│   └── health.py           # /health (健康检查)
└── middleware/
    └── logging.py          # 请求日志中间件
```

### 3.2 Django 组件

```
django_service/
├── manage.py
├── config/
│   ├── settings.py         # Django 配置
│   ├── urls.py             # 总路由
│   └── celery.py           # Celery 配置（可选）
├── apps/
│   ├── users/              # 用户认证
│   ├── knowledge/          # 知识库管理
│   └── documents/          # 文档管理
└── utils/
    ├── auth.py             # JWT 工具
    ├── response.py         # 统一响应
    └── middleware.py        # 请求日志中间件
```

---

## 4. 数据流设计

### 4.1 RAG 问答流程

```
1. 用户提问 → Vue 前端
2. 前端发送请求 → FastAPI /api/ai/chat
3. FastAPI 检索 ChromaDB → 获取相关文档片段
4. 拼接上下文 + 用户问题 → 调用千问 API
5. SSE 流式返回 → 前端逐字显示
```

### 4.2 文档向量化流程

```
1. 用户上传文档 → Django /api/documents/upload
2. Django 保存文件 → 创建 DB 记录（status=uploading）
3. Django 发送消息 → Redis 队列（任务类型：vectorize）
4. FastAPI 消费消息 → 解析文档 → 分块 → Embedding
5. 存储到 ChromaDB → 更新 DB 记录（status=vectorized）
```

### 4.3 数据模型

```sql
-- 用户表
CREATE TABLE t_user (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE,
    password VARCHAR(255),
    nickname VARCHAR(50),
    role VARCHAR(20),
    status TINYINT
);

-- 知识库表
CREATE TABLE t_knowledge_base (
    id INT PRIMARY KEY AUTO_INCREMENT,
    kb_name VARCHAR(100),
    description TEXT,
    creator_id INT,
    doc_count INT DEFAULT 0,
    status TINYINT,
    created_at DATETIME
);

-- 文档表
CREATE TABLE t_document (
    id INT PRIMARY KEY AUTO_INCREMENT,
    kb_id INT,
    file_name VARCHAR(255),
    file_path VARCHAR(500),
    file_size BIGINT,
    file_type VARCHAR(20),
    chunk_count INT DEFAULT 0,
    status VARCHAR(20),
    created_at DATETIME
);
```

---

## 5. 错误处理设计

### 5.1 FastAPI 错误处理

```python
# 全局异常处理器
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误", "data": None}
    )
```

### 5.2 Django 错误处理

```python
# 统一响应格式
class APIResponse:
    @staticmethod
    def success(data=None, message="操作成功"):
        return Response({"code": 200, "message": message, "data": data})
    
    @staticmethod
    def error(message="操作失败", code=400):
        return Response({"code": code, "message": message, "data": None}, status=code)
```

### 5.3 Redis 消息队列错误处理

```python
# 消息队列消费者
async def consume_vectorize_task(message):
    try:
        doc_id = message['doc_id']
        await update_doc_status(doc_id, 'processing')
        await vector_service.vectorize(doc_id)
        await update_doc_status(doc_id, 'vectorized')
    except Exception as e:
        logger.error(f"向量化错误: {e}")
        await update_doc_status(doc_id, 'failed')
```

---

## 6. 测试设计

### 6.1 单元测试

```python
# FastAPI RAG 服务测试
def test_rag_chain():
    docs = await vector_service.search("测试问题", kb_id=1)
    assert len(docs) > 0
    response = await call_llm("测试问题", docs)
    assert "answer" in response

# Django 用户认证测试
def test_user_login():
    response = client.post('/api/auth/login', {
        'username': 'admin',
        'password': '123456'
    })
    assert response.status_code == 200
    assert 'token' in response.data
```

### 6.2 集成测试

```python
# RAG 问答流程测试
def test_rag_question_flow():
    token = login('admin', '123456')
    upload_document('test.pdf', token)
    wait_for_vectorization()
    response = ask_question('测试问题', token)
    assert response.status_code == 200
```

### 6.3 测试工具
- **pytest**：单元测试和集成测试
- **httpx**：异步 HTTP 测试
- **Selenium/Playwright**：端到端测试

---

## 7. 实现阶段

### 阶段 1：FastAPI RAG 服务
- 实现 RAG 链路
- 实现文档向量化
- 实现 SSE 流式输出

### 阶段 2：Django 业务服务
- 实现用户认证
- 实现知识库管理
- 实现文档管理

### 阶段 3：集成与测试
- 集成 Django 和 FastAPI
- 端到端测试
- 性能优化

---

## 8. 验证方式

1. 启动 Django：`python manage.py runserver 8000`
2. 启动 FastAPI：`uvicorn main:app --port 8001`
3. 启动 Redis：`redis-server`
4. 启动前端：`npm run dev`
5. 测试流程：
   - 用 admin 登录
   - 创建知识库
   - 上传 PDF/Word/TXT/Excel 等文档（验证异步向量化）
   - 进入对话界面提问（验证流式输出 + Markdown 渲染）
