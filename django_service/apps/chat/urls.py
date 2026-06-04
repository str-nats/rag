"""对话历史路由配置"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.ChatHistoryListView.as_view(), name='chat-history-list'),
    path('create/', views.ChatHistoryCreateView.as_view(), name='chat-history-create'),
    path('<int:pk>/delete/', views.ChatHistoryDeleteView.as_view(), name='chat-history-delete'),
]
