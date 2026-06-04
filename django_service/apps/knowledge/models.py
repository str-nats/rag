"""知识库模型模块"""
from django.db import models
from apps.users.models import User


class KnowledgeBase(models.Model):
    """知识库模型"""
    kb_name = models.CharField('知识库名称', max_length=100)
    description = models.TextField('描述', blank=True, default='')
    creator = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='创建者')
    doc_count = models.IntegerField('文档数量', default=0)
    status = models.BooleanField('状态', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 't_knowledge_base'
        verbose_name = '知识库'
        verbose_name_plural = '知识库'
        ordering = ['-created_at']

    def __str__(self):
        return self.kb_name

    def __repr__(self):
        return f'<KnowledgeBase: {self.kb_name}>'