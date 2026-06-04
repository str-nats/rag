"""对话历史视图模块"""
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import ChatHistory
from .serializers import ChatHistorySerializer
from utils.response import APIResponse


class ChatHistoryListView(generics.ListAPIView):
    """对话历史列表视图"""
    serializer_class = ChatHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """获取当前用户的对话历史"""
        queryset = ChatHistory.objects.filter(user=self.request.user).select_related('kb', 'user')

        # 按知识库筛选
        kb_id = self.request.query_params.get('kb_id')
        if kb_id:
            queryset = queryset.filter(kb_id=kb_id)

        return queryset

    def list(self, request, *args, **kwargs):
        """获取对话历史列表"""
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return APIResponse.success(data=serializer.data)


class ChatHistoryDeleteView(generics.DestroyAPIView):
    """删除对话历史视图"""
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """只允许删除自己的对话历史"""
        return ChatHistory.objects.filter(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        """删除对话历史"""
        instance = self.get_object()
        instance.delete()
        return APIResponse.success(message='删除成功')


class ChatHistoryCreateView(generics.CreateAPIView):
    """创建对话历史视图"""
    serializer_class = ChatHistorySerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        """保存对话历史"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return APIResponse.success(data=serializer.data, message='保存成功')
