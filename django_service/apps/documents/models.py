"""文档模型模块"""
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
        ordering = ['-created_at']

    def __str__(self):
        return self.file_name

    def __repr__(self):
        return f'<Document: {self.file_name}>'
