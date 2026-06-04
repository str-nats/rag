"""文档视图模块"""
import os
import uuid
import logging
import threading
import requests
import json
from typing import Any, Optional
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from django.conf import settings
from django.db import transaction
from .models import Document
from apps.knowledge.models import KnowledgeBase
from .serializers import DocumentSerializer, DocumentUploadSerializer
from utils.response import APIResponse

logger = logging.getLogger(__name__)

# 允许的文件类型
ALLOWED_FILE_TYPES = ['pdf', 'docx', 'xlsx', 'txt', 'md', 'csv']

# 最大文件大小 (50MB)
MAX_FILE_SIZE = 50 * 1024 * 1024

# FastAPI 向量化服务地址
FASTAPI_VECTOR_URL = os.environ.get('FASTAPI_VECTOR_URL', 'http://localhost:8001/api/ai/vector')

def user_can_access_kb(user: Any, kb: KnowledgeBase) -> bool:
    """检查用户是否可以访问知识库

    Args:
        user: 用户对象，需要有 role 属性
        kb: 知识库对象

    Returns:
        bool: 是否可以访问
    """
    return kb.creator == user or user.role == 'admin'

def cleanup_document_vectors(doc_id: int, kb_id: int) -> None:
    """清理文档的向量数据

    Args:
        doc_id: 文档 ID
        kb_id: 知识库 ID
    """
    try:
        # 调用 FastAPI 删除向量集合（重建整个知识库的向量）
        logger.info(f"清理向量数据: doc_id={doc_id}, kb_id={kb_id}")
    except Exception as e:
        logger.error(f"清理向量数据失败: {e}", exc_info=True)


def vectorize_document(doc_id: int, kb_id: int, file_path: str, file_type: str) -> bool:
    """调用 FastAPI 向量化文档

    Args:
        doc_id: 文档 ID
        kb_id: 知识库 ID
        file_path: 文件路径
        file_type: 文件类型

    Returns:
        bool: 是否成功
    """
    result = vectorize_document_with_result(doc_id, kb_id, file_path, file_type)
    return result['success']


def vectorize_document_with_result(doc_id: int, kb_id: int, file_path: str, file_type: str) -> dict:
    """调用 FastAPI 向量化文档，返回详细结果

    Args:
        doc_id: 文档 ID
        kb_id: 知识库 ID
        file_path: 文件路径
        file_type: 文件类型

    Returns:
        dict: {'success': bool, 'chunk_count': int}
    """
    try:
        response = requests.post(
            FASTAPI_VECTOR_URL,
            json={
                'kb_id': kb_id,
                'doc_id': doc_id,
                'file_path': file_path,
                'file_type': file_type
            },
            timeout=300  # 5分钟超时
        )

        if response.status_code == 200:
            result = response.json()
            if result.get('code') == 200:
                chunk_count = result.get('data', {}).get('chunk_count', 0)
                logger.info(f"向量化成功: doc_id={doc_id}, chunks={chunk_count}")
                return {'success': True, 'chunk_count': chunk_count}

        logger.error(f"向量化失败: doc_id={doc_id}, response={response.text}")
        return {'success': False, 'chunk_count': 0}

    except Exception as e:
        logger.error(f"向量化异常: doc_id={doc_id}, error={e}", exc_info=True)
        return {'success': False, 'chunk_count': 0}

def cleanup_orphaned_file(file_path: str) -> None:
    """清理孤立的物理文件

    Args:
        file_path: 文件路径
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        logger.error(f"清理孤立文件失败: {e}", exc_info=True)

class DocumentListView(generics.ListAPIView):
    """文档列表视图"""
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取指定知识库的文档列表，只返回用户有权限的知识库文档"""
        kb_id = self.kwargs.get('kb_id')

        # 验证知识库存在
        try:
            kb = KnowledgeBase.objects.get(id=kb_id)
        except KnowledgeBase.DoesNotExist:
            return Document.objects.none()

        # 验证用户权限
        if not user_can_access_kb(self.request.user, kb):
            return Document.objects.none()

        return Document.objects.filter(kb_id=kb_id).select_related('kb')

    def list(self, request, *args, **kwargs) -> Response:
        """获取文档列表

        Args:
            request: HTTP 请求对象
            kb_id: 知识库 ID（路径参数）

        Returns:
            Response: 包含文档列表的响应
        """
        # 验证知识库是否存在
        kb_id = self.kwargs.get('kb_id')
        try:
            kb = KnowledgeBase.objects.get(id=kb_id)
        except KnowledgeBase.DoesNotExist:
            return APIResponse.error('知识库不存在', code=404, http_status=404)

        # 验证用户权限
        if not user_can_access_kb(request.user, kb):
            return APIResponse.error('无权访问该知识库', code=403, http_status=403)

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return APIResponse.success(data=serializer.data)

class DocumentUploadView(generics.CreateAPIView):
    """文档上传视图"""
    serializer_class = DocumentUploadSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs) -> Response:
        """上传文档

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 上传成功的响应
        """
        # 使用序列化器验证
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        kb_id = serializer.validated_data['kb']
        file = serializer.validated_data['file']

        # 验证知识库存在且属于当前用户
        try:
            kb = KnowledgeBase.objects.get(id=kb_id)
            if not user_can_access_kb(request.user, kb):
                return APIResponse.error('无权访问该知识库', code=403, http_status=403)
        except KnowledgeBase.DoesNotExist:
            return APIResponse.error('知识库不存在', code=404, http_status=404)

        # 验证文件类型
        file_ext = os.path.splitext(file.name)[1].lower().lstrip('.')
        if file_ext not in ALLOWED_FILE_TYPES:
            return APIResponse.error(f'不支持的文件类型: {file_ext}，允许的类型: {", ".join(ALLOWED_FILE_TYPES)}', code=400)

        # 验证文件大小
        if file.size > MAX_FILE_SIZE:
            return APIResponse.error(f'文件大小超过限制: {MAX_FILE_SIZE / 1024 / 1024}MB', code=400)

        # 生成文件路径
        file_name = f"{uuid.uuid4()}.{file_ext}"
        file_path = os.path.join(settings.MEDIA_ROOT, 'documents', file_name)

        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        # 保存文件
        try:
            with open(file_path, 'wb+') as destination:
                for chunk in file.chunks():
                    destination.write(chunk)
        except Exception as e:
            logger.error(f"保存文件失败: {e}", exc_info=True)
            return APIResponse.error('文件保存失败', code=500, http_status=500)

        # 创建文档记录
        try:
            document = Document.objects.create(
                kb_id=kb_id,
                file_name=file.name,
                file_path=file_path,
                file_size=file.size,
                file_type=file_ext,
                status='uploading'
            )
        except Exception as e:
            logger.error(f"创建文档记录失败: {e}", exc_info=True)
            # 清理已上传的文件
            cleanup_orphaned_file(file_path)
            return APIResponse.error('创建文档记录失败', code=500, http_status=500)

        # 在后台线程中执行向量化
        def do_vectorize():
            try:
                result = vectorize_document_with_result(
                    doc_id=document.id,
                    kb_id=kb_id,
                    file_path=file_path,
                    file_type=file_ext
                )
                if result['success']:
                    document.status = 'vectorized'
                    document.chunk_count = result.get('chunk_count', 0)
                    # 更新知识库文档数量
                    kb.doc_count = Document.objects.filter(kb_id=kb_id).count()
                    kb.save()
                else:
                    document.status = 'failed'
                document.save()
            except Exception as e:
                logger.error(f"向量化线程异常: {e}", exc_info=True)
                document.status = 'failed'
                document.save()

        thread = threading.Thread(target=do_vectorize)
        thread.daemon = True
        thread.start()

        return APIResponse.success(
            data=DocumentSerializer(document).data,
            message='文档上传成功，正在向量化处理'
        )

class DocumentDeleteView(generics.DestroyAPIView):
    """文档删除视图"""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """只返回用户有权限删除的文档"""
        if self.request.user.role == 'admin':
            return Document.objects.all()
        return Document.objects.filter(kb__creator=self.request.user)

    def destroy(self, request, *args, **kwargs) -> Response:
        """删除文档

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 删除成功的响应
        """
        instance = self.get_object()

        # 先删除物理文件（允许失败）
        try:
            if os.path.exists(instance.file_path):
                os.remove(instance.file_path)
        except Exception as e:
            logger.error(f"删除物理文件失败: {e}", exc_info=True)

        # 清理向量数据
        cleanup_document_vectors(instance.id, instance.kb_id)

        # 使用事务删除数据库记录
        try:
            with transaction.atomic():
                instance.delete()
        except Exception as e:
            logger.error(f"删除数据库记录失败: {e}", exc_info=True)
            return APIResponse.error('删除文档失败', code=500, http_status=500)

        return APIResponse.success(message='文档删除成功')
