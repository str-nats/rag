"""对话历史模型模块"""
from django.db import models
from apps.users.models import User
from apps.knowledge.models import KnowledgeBase


class ChatHistory(models.Model):
    """对话历史模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    kb = models.ForeignKey(KnowledgeBase, on_delete=models.CASCADE, verbose_name='知识库')
    session_id = models.CharField('会话ID', max_length=100, blank=True, null=True)
    question = models.TextField('问题')
    answer = models.TextField('回答')
    source_docs = models.JSONField('参考文档', default=list, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        db_table = 't_chat_history'
        verbose_name = '对话历史'
        verbose_name_plural = '对话历史'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username}: {self.question[:50]}"
