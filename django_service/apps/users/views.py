"""用户视图模块"""
import logging
import redis
from django.conf import settings
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.db.models import Q
from .models import User
from .serializers import (
    UserSerializer,
    LoginSerializer,
    UserCreateSerializer,
    UserUpdateSerializer
)
from utils.response import APIResponse

logger = logging.getLogger(__name__)

# Redis 客户端用于 JWT 黑名单
redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)


class LoginView(generics.GenericAPIView):
    """登录视图"""
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer
    throttle_scope = 'anon'

    def post(self, request) -> Response:
        """处理登录请求

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 包含 token 和用户信息的响应
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data['username']
        password = serializer.validated_data['password']

        user = authenticate(username=username, password=password)

        if user is None:
            return APIResponse.error('用户名或密码错误')

        if not user.status:
            return APIResponse.error('该账号已被禁用，请联系管理员', code=403, http_status=403)

        refresh = RefreshToken.for_user(user)
        return APIResponse.success(data={
            'token': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data
        })


class LogoutView(generics.GenericAPIView):
    """登出视图 - 将 Token 加入黑名单"""
    permission_classes = [IsAuthenticated]

    def post(self, request) -> Response:
        """处理登出请求，将 Token 加入黑名单

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 登出成功响应
        """
        try:
            token = request.auth
            if token:
                # 获取 Token 的过期时间
                from rest_framework_simplejwt.tokens import AccessToken
                access_token = AccessToken(str(token))
                exp = access_token['exp']

                # 计算剩余有效期（秒）
                from datetime import datetime
                now = datetime.utcnow().timestamp()
                ttl = max(int(exp - now), 60)  # 至少保留 60 秒

                # 将 Token 加入黑名单
                token_key = f'jwt_blacklist:{str(token)}'
                redis_client.setex(token_key, ttl, '1')
                logger.info(f"Token 已加入黑名单: user_id={request.user.id}")

            return APIResponse.success(message='登出成功')
        except Exception as e:
            logger.error(f"登出失败: {e}")
            return APIResponse.error('登出失败', code=500)


class UserInfoView(generics.GenericAPIView):
    """用户信息视图"""
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request) -> Response:
        """获取当前用户信息

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 包含用户信息的响应
        """
        return APIResponse.success(data=UserSerializer(request.user).data)


class UserListView(generics.ListCreateAPIView):
    """用户列表视图"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]
    pagination_class = PageNumberPagination

    def get_serializer_class(self):
        """根据请求方法返回对应的序列化器"""
        if self.request.method == 'POST':
            return UserCreateSerializer
        return UserSerializer

    def get_queryset(self):
        """获取查询集，支持搜索和过滤"""
        queryset = super().get_queryset()

        # 搜索用户名或昵称
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) | Q(nickname__icontains=search)
            )

        # 按角色过滤
        role = self.request.query_params.get('role', None)
        if role and role in dict(User.ROLE_CHOICES):
            queryset = queryset.filter(role=role)

        # 按状态过滤
        status_param = self.request.query_params.get('status', None)
        if status_param is not None:
            if status_param.lower() == 'true':
                queryset = queryset.filter(status=True)
            elif status_param.lower() == 'false':
                queryset = queryset.filter(status=False)
            else:
                # 无效的 status 值，返回空结果
                queryset = queryset.none()

        return queryset

    def list(self, request, *args, **kwargs) -> Response:
        """获取用户列表

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 包含用户列表的响应
        """
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return APIResponse.success(data=serializer.data)

    def create(self, request, *args, **kwargs) -> Response:
        """创建用户

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 创建成功的响应
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return APIResponse.success(
            data=UserSerializer(user).data,
            message='用户创建成功'
        )


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    """用户详情视图"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminUser]

    def get_serializer_class(self):
        """根据请求方法返回对应的序列化器"""
        if self.request.method in ['PUT', 'PATCH']:
            return UserUpdateSerializer
        return UserSerializer

    def retrieve(self, request, *args, **kwargs) -> Response:
        """获取用户详情

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 包含用户详情的响应
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return APIResponse.success(data=serializer.data)

    def update(self, request, *args, **kwargs) -> Response:
        """更新用户信息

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
        return APIResponse.success(message='用户更新成功')

    def destroy(self, request, *args, **kwargs) -> Response:
        """删除用户

        Args:
            request: HTTP 请求对象

        Returns:
            Response: 删除成功的响应
        """
        instance = self.get_object()

        # 防止删除自己
        if instance == request.user:
            return APIResponse.error('不能删除当前登录用户', code=400)

        # 防止删除最后一个管理员
        if instance.role == 'admin' and User.objects.filter(role='admin').count() <= 1:
            return APIResponse.error('不能删除最后一个管理员', code=400)

        instance.delete()
        return APIResponse.success(message='用户删除成功')
