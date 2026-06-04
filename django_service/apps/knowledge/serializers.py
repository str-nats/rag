"""知识库序列化器模块"""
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