"""知识库视图模块"""
import logging
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q
from .models import KnowledgeBase
from .serializers import (
    KnowledgeBaseSerializer,
    KnowledgeBaseCreateSerializer,
    KnowledgeBaseUpdateSerializer
)
from utils.response import APIResponse

logger = logging.getLogger(__name__)


class KnowledgeBaseListView(generics.ListCreateAPIView):
    """知识库列表视图"""
    serializer_class = KnowledgeBaseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取查询集，支持搜索和过滤

        Query Parameters:
            search: 搜索知识库名称或描述
            status: 按状态过滤 (true/false)
        """
        # 普通用户只能看到自己创建的知识库
        if self.request.user.role == 'admin':
            queryset = KnowledgeBase.objects.all()
        else:
            queryset = KnowledgeBase.objects.filter(creator=self.request.user)

        # 搜索知识库名称或描述
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(kb_name__icontains=search) | Q(description__icontains=search)
            )

        # 按状态过滤
        status_param = self.request.query_params.get('status', None)
        if status_param is not None:
            if status_param.lower() == 'true':
                queryset = queryset.filter(status=True)
            elif status_param.lower() == 'false':
                queryset = queryset.filter(status=False)
            else:
                queryset = queryset.none()

        return queryset

    def get_serializer_class(self):
        """根据请求方法返回对应的序列化器"""
        if self.request.method == 'POST':
            return KnowledgeBaseCreateSerializer
        return KnowledgeBaseSerializer

    def list(self, request, *args, **kwargs) -> Response:
        """获取知识库列表

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 包含知识库列表的响应
        """
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return APIResponse.success(data=serializer.data)

    def create(self, request, *args, **kwargs) -> Response:
        """创建知识库

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 创建成功的响应，包含新知识库信息
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(creator=request.user)
        return APIResponse.success(
            data=KnowledgeBaseSerializer(serializer.instance).data,
            message='知识库创建成功'
        )


class KnowledgeBaseDetailView(generics.RetrieveUpdateDestroyAPIView):
    """知识库详情视图"""
    queryset = KnowledgeBase.objects.all()
    serializer_class = KnowledgeBaseSerializer
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        """根据请求方法返回对应的序列化器"""
        if self.request.method in ['PUT', 'PATCH']:
            return KnowledgeBaseUpdateSerializer
        return KnowledgeBaseSerializer

    def retrieve(self, request, *args, **kwargs) -> Response:
        """获取知识库详情

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 包含知识库详情的响应
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return APIResponse.success(data=serializer.data)

    def update(self, request, *args, **kwargs) -> Response:
        """更新知识库信息

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 更新成功的响应
        """
        instance = self.get_object()
        partial = request.method == 'PATCH'
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return APIResponse.success(message='知识库更新成功')

    def destroy(self, request, *args, **kwargs) -> Response:
        """删除知识库

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 删除成功的响应
        """
        instance = self.get_object()

        # 检查是否是知识库创建者或管理员
        if instance.creator != request.user and request.user.role != 'admin':
            return APIResponse.error('只能删除自己创建的知识库', code=403, http_status=403)

        # 检查知识库是否有文档
        if instance.doc_count > 0:
            return APIResponse.error('知识库中还有文档，请先删除文档', code=400)

        instance.delete()
        return APIResponse.success(message='知识库删除成功')