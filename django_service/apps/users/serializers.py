"""用户序列化器模块"""
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""

    class Meta:
        model = User
        fields = ['id', 'username', 'nickname', 'role', 'status', 'created_at']
        read_only_fields = ['id', 'created_at']


class LoginSerializer(serializers.Serializer):
    """登录序列化器"""
    username = serializers.CharField(required=True, trim_whitespace=True)
    password = serializers.CharField(required=True)


class UserCreateSerializer(serializers.ModelSerializer):
    """用户创建序列化器"""

    class Meta:
        model = User
        fields = ['username', 'password', 'nickname', 'role']
        extra_kwargs = {'password': {'write_only': True}}

    def validate_password(self, value):
        """验证密码强度"""
        validate_password(value)
        return value

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """用户更新序列化器"""

    class Meta:
        model = User
        fields = ['nickname', 'role', 'status']
