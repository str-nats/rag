"""JWT 工具模块"""
import jwt
import base64
import json
import logging
import os
from datetime import datetime, timedelta, timezone
from django.conf import settings
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# 保留声明列表
RESERVED_CLAIMS = {'user_id', 'username', 'exp', 'iat'}

def get_jwt_secret() -> str:
    """获取 JWT 签名密钥

    Returns:
        str: JWT 签名密钥
    """
    return os.environ.get('JWT_SECRET', settings.SECRET_KEY)

def generate_token(user_id: int, username: str, extra_data: Optional[Dict[str, Any]] = None) -> str:
    """生成 JWT token

    Args:
        user_id: 用户 ID
        username: 用户名
        extra_data: 额外数据（可选）

    Returns:
        str: JWT token 字符串

    Raises:
        ValueError: extra_data 包含保留声明
    """
    # 检查是否包含保留声明
    if extra_data and RESERVED_CLAIMS & extra_data.keys():
        raise ValueError(f"extra_data 包含保留声明: {RESERVED_CLAIMS & extra_data.keys()}")

    payload = {
        'user_id': user_id,
        'username': username,
        'exp': datetime.now(timezone.utc) + timedelta(days=1),
        'iat': datetime.now(timezone.utc),
    }

    if extra_data:
        payload.update(extra_data)

    return jwt.encode(payload, get_jwt_secret(), algorithm='HS256')

def verify_token(token: str) -> Dict[str, Any]:
    """验证 JWT token

    Args:
        token: JWT token 字符串

    Returns:
        dict: token 负载数据

    Raises:
        ValueError: token 无效或已过期
    """
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token 已过期")
        raise ValueError('Token 已过期')
    except jwt.InvalidTokenError as e:
        logger.warning(f"无效的 Token: {e}")
        raise ValueError('无效的 Token')

def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """解码 JWT token（不验证签名和过期时间）

    Args:
        token: JWT token 字符串

    Returns:
        dict: token 负载数据，解码失败返回 None
    """
    try:
        # 分割 token
        parts = token.split('.')
        if len(parts) != 3:
            return None

        # 解码 payload
        payload = parts[1]
        # 添加 padding
        payload += '=' * (4 - len(payload) % 4)

        decoded = base64.urlsafe_b64decode(payload)
        return json.loads(decoded)
    except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
        return None

def get_user_id_from_token(token: str) -> Optional[int]:
    """从 token 中获取用户 ID

    Args:
        token: JWT token 字符串

    Returns:
        int: 用户 ID，获取失败返回 None
    """
    try:
        payload = verify_token(token)
        return payload.get('user_id')
    except ValueError:
        return None
