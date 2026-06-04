"""向量化接口模块，处理文档向量化和向量集合管理"""
import os
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import logging

from services.vector_service import vector_service

logger = logging.getLogger(__name__)

router = APIRouter()

# 允许的文件目录白名单
_BASE_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
_PROJECT_ROOT = os.path.normpath(os.path.join(_BASE_DIR, ".."))
ALLOWED_DIRS = [
    os.path.normpath(os.path.join(_BASE_DIR, "uploads")),
    os.path.normpath(os.path.join(_PROJECT_ROOT, "django_service", "media")),
    os.path.normpath(os.path.join(_PROJECT_ROOT, "test_docs")),
]

class VectorRequest(BaseModel):
    """向量化请求模型"""
    kb_id: int = Field(..., gt=0, description="知识库 ID")
    doc_id: int = Field(..., gt=0, description="文档 ID")
    file_path: str = Field(..., min_length=1, description="文件路径")
    file_type: str = Field(..., min_length=1, description="文件类型")

class VectorResponse(BaseModel):
    """向量化响应模型"""
    code: int
    message: str
    data: Optional[dict] = None

def _validate_file_path(file_path: str) -> str:
    """验证并规范化文件路径，防止路径遍历攻击

    Args:
        file_path: 原始文件路径

    Returns:
        str: 规范化后的绝对路径

    Raises:
        ValueError: 路径不在允许的目录内
    """
    abs_path = os.path.normpath(os.path.abspath(file_path))
    abs_path_lower = os.path.normcase(abs_path)

    for allowed_dir in ALLOWED_DIRS:
        allowed_lower = os.path.normcase(allowed_dir)
        if abs_path_lower.startswith(allowed_lower + os.sep) or abs_path_lower == allowed_lower:
            return abs_path

    raise ValueError(f"文件路径不在允许的目录内: {file_path}")

def _read_file(file_path: str, file_type: str) -> str:
    """读取文件内容（内部函数）

    Args:
        file_path: 文件路径（已验证）
        file_type: 文件类型

    Returns:
        str: 文件内容

    Raises:
        ValueError: 不支持的文件类型
        FileNotFoundError: 文件不存在
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"文件不存在: {file_path}")

    if file_type == "pdf":
        import pypdf
        with open(file_path, 'rb') as f:
            pdf_reader = pypdf.PdfReader(f)
            text_parts = []
            for page in pdf_reader.pages:
                text_parts.append(page.extract_text())
            return "\n".join(text_parts)

    elif file_type == "docx":
        import docx
        doc = docx.Document(file_path)
        return "\n".join([paragraph.text for paragraph in doc.paragraphs])

    elif file_type == "xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(file_path)
        text_parts = []
        for sheet in wb.worksheets:
            for row in sheet.iter_rows(values_only=True):
                text_parts.append(" ".join([str(cell) if cell else "" for cell in row]))
        return "\n".join(text_parts)

    elif file_type in ["txt", "md", "csv"]:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()

    else:
        raise ValueError(f"不支持的文件类型: {file_type}")

@router.post("/vector")
async def vectorize_document(request: VectorRequest) -> VectorResponse:
    """文档向量化接口

    Args:
        request: 向量化请求，包含 kb_id, doc_id, file_path, file_type

    Returns:
        VectorResponse: 包含 chunk_count 的响应
    """
    try:
        # 验证文件路径
        validated_path = _validate_file_path(request.file_path)

        # 读取文件内容
        file_content = _read_file(validated_path, request.file_type)

        # 向量化
        chunk_count = vector_service.add_documents(
            kb_id=request.kb_id,
            documents=[file_content],
            metadatas=[{"doc_id": request.doc_id, "file_path": validated_path}]
        )

        return VectorResponse(
            code=200,
            message="向量化成功",
            data={"chunk_count": chunk_count}
        )

    except (ValueError, RuntimeError) as e:
        logger.warning(f"向量化业务错误: kb_id={request.kb_id}, doc_id={request.doc_id}, error={e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"向量化系统错误: kb_id={request.kb_id}, doc_id={request.doc_id}, error={e}", exc_info=True)
        raise HTTPException(status_code=500, detail="向量化服务异常")

@router.delete("/vector/{kb_id}")
async def delete_vector_collection(kb_id: int) -> VectorResponse:
    """删除知识库向量集合

    Args:
        kb_id: 知识库 ID

    Returns:
        VectorResponse: 删除结果响应
    """
    try:
        vector_service.delete_collection(kb_id)

        return VectorResponse(
            code=200,
            message="删除成功"
        )

    except (ValueError, RuntimeError) as e:
        logger.warning(f"删除向量集合业务错误: kb_id={kb_id}, error={e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"删除向量集合系统错误: kb_id={kb_id}, error={e}", exc_info=True)
        raise HTTPException(status_code=500, detail="删除服务异常")
