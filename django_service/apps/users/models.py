"""用户模型模块"""
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """用户模型"""
    ROLE_CHOICES = [
        ('user', '普通用户'),
        ('admin', '管理员'),
    ]

    nickname = models.CharField('昵称', max_length=50, blank=True, default='')
    role = models.CharField('角色', max_length=20, choices=ROLE_CHOICES, default='user')
    status = models.BooleanField('状态', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)

    class Meta:
        db_table = 't_user'
        verbose_name = '用户'
        verbose_name_plural = '用户'

    def __str__(self):
        return self.username

    def __repr__(self):
        return f'<User: {self.username}>'
