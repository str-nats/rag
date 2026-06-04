"""对话历史序列化器模块"""
from rest_framework import serializers
from .models import ChatHistory
from apps.knowledge.serializers import KnowledgeBaseSerializer


class ChatHistorySerializer(serializers.ModelSerializer):
    """对话历史序列化器"""
    kb_name = serializers.CharField(source='kb.kb_name', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ChatHistory
        fields = ['id', 'user', 'username', 'kb', 'kb_name', 'session_id',
                  'question', 'answer', 'source_docs', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']
