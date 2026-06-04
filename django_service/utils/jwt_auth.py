"""自定义 JWT 认证后端，支持 Token 黑名单"""
import logging
import redis
from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken

logger = logging.getLogger(__name__)

# Redis 客户端
redis_client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)


class BlacklistJWTAuthentication(JWTAuthentication):
    """支持黑名单的 JWT 认证后端"""

    def authenticate(self, request):
        """认证请求，检查 Token 是否在黑名单中"""
        result = super().authenticate(request)

        if result is not None:
            user, token = result
            token_str = str(token)

            # 检查 Token 是否在黑名单中
            try:
                if redis_client.get(f'jwt_blacklist:{token_str}'):
                    logger.warning(f"Token 已被加入黑名单: user_id={user.id}")
                    raise InvalidToken('Token 已失效')
            except redis.RedisError as e:
                # Redis 连接失败时记录日志，但不阻止认证
                logger.error(f"Redis 检查失败: {e}")

        return result
