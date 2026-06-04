"""请求日志中间件模块"""
import time
import logging
from django.http import HttpRequest, HttpResponse
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(MiddlewareMixin):
    """请求日志中间件，记录请求方法、路径、用户、IP、状态码、耗时"""

    def process_request(self, request: HttpRequest) -> None:
        """记录请求开始时间"""
        request.start_time = time.time()

    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """记录请求日志，包含方法、路径、用户、IP、状态码、耗时"""
        try:
            # 计算处理时间
            if hasattr(request, 'start_time'):
                duration = time.time() - request.start_time
                duration_str = f"{duration:.3f}s"
            else:
                duration_str = "N/A"

            # 获取请求信息
            method = request.method
            path = request.path
            user_id = request.user.id if request.user.is_authenticated else 'anonymous'
            ip = self.get_client_ip(request)
            status_code = response.status_code

            # 记录日志
            logger.info(
                "请求: %s %s | 用户: %s | IP: %s | 状态码: %s | 耗时: %s",
                method, path, user_id, ip, status_code, duration_str
            )
        except Exception:
            logger.exception("记录请求日志时发生异常")

        return response

    def get_client_ip(self, request: HttpRequest) -> str:
        """获取客户端 IP 地址

        Args:
            request: Django 请求对象

        Returns:
            str: 客户端 IP 地址，如果无法获取则返回 'unknown'
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR', 'unknown')
        return ip
