"""统计视图模块"""
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Count
from datetime import datetime, time, timedelta
import pytz

from apps.users.models import User
from apps.knowledge.models import KnowledgeBase
from apps.documents.models import Document
from apps.chat.models import ChatHistory
from utils.response import APIResponse

# 中国时区
CHINA_TZ = pytz.timezone('Asia/Shanghai')


def get_day_range_utc(date):
    """获取指定日期（中国时区）的 UTC 时间范围"""
    day_start_china = CHINA_TZ.localize(datetime.combine(date, time.min))
    day_end_china = CHINA_TZ.localize(datetime.combine(date, time.max))
    return day_start_china.astimezone(pytz.UTC), day_end_china.astimezone(pytz.UTC)


class StatsView(APIView):
    """统计视图"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """获取统计数据"""
        try:
            # 知识库数量
            kb_count = KnowledgeBase.objects.count()

            # 文档数量
            doc_count = Document.objects.count()

            # 今日问答数（使用中国时区的时间范围查询）
            now_china = timezone.now().astimezone(CHINA_TZ)
            today_china = now_china.date()
            today_start_utc, today_end_utc = get_day_range_utc(today_china)
            today_chat_count = ChatHistory.objects.filter(
                created_at__gte=today_start_utc,
                created_at__lte=today_end_utc
            ).count()

            # 用户数量
            user_count = User.objects.count()

            # 7日问答趋势
            chat_trend = []
            for i in range(7):
                date = (now_china - timedelta(days=6-i)).date()
                day_start_utc, day_end_utc = get_day_range_utc(date)
                count = ChatHistory.objects.filter(
                    created_at__gte=day_start_utc,
                    created_at__lte=day_end_utc
                ).count()
                chat_trend.append({
                    'date': date.strftime('%m-%d'),
                    'count': count
                })

            # 知识库文档分布
            kb_docs = KnowledgeBase.objects.annotate(
                doc_num=Count('document')
            ).values('kb_name', 'doc_num')[:10]
            kb_docs = [{'kb_name': item['kb_name'], 'doc_count': item['doc_num']} for item in kb_docs]

            return APIResponse.success(data={
                'kb_count': kb_count,
                'doc_count': doc_count,
                'today_chat_count': today_chat_count,
                'user_count': user_count,
                'chat_trend': chat_trend,
                'kb_docs': list(kb_docs),
            })

        except Exception as e:
            return APIResponse.error(f'获取统计数据失败: {str(e)}', code=500)
