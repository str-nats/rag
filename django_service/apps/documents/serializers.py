"""文档序列化器模块"""
from rest_framework import serializers
from .models import Document


class DocumentSerializer(serializers.ModelSerializer):
    """文档序列化器"""
    class Meta:
        model = Document
        fields = ['id', 'kb', 'file_name', 'file_size', 'file_type', 'chunk_count', 'status', 'created_at']
        read_only_fields = ['id', 'file_size', 'file_type', 'chunk_count', 'status', 'created_at']


class DocumentUploadSerializer(serializers.Serializer):
    """文档上传序列化器"""
    kb = serializers.IntegerField(required=True, help_text='知识库 ID')
    file = serializers.FileField(required=True, help_text='上传文件')
