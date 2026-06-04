"""统一响应工具模块"""
from rest_framework.response import Response
from typing import Any, Optional


class APIResponse:
    """统一响应格式类"""

    @staticmethod
    def success(data: Any = None, message: str = "操作成功", code: int = 200) -> Response:
        """成功响应

        Args:
            data: 响应数据
            message: 响应消息
            code: 业务状态码

        Returns:
            Response: DRF 响应对象
        """
        return Response({
            "code": code,
            "message": message,
            "data": data
        })

    @staticmethod
    def error(message: str = "操作失败", code: int = 400, data: Any = None, http_status: Optional[int] = None) -> Response:
        """错误响应

        Args:
            message: 错误消息
            code: 业务状态码
            data: 错误数据
            http_status: HTTP 状态码，默认使用 code

        Returns:
            Response: DRF 响应对象
        """
        return Response({
            "code": code,
            "message": message,
            "data": data
        }, status=http_status or code)
