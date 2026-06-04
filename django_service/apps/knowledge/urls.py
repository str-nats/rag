"""知识库 URL 配置模块"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.KnowledgeBaseListView.as_view(), name='kb-list'),
    path('<int:pk>/', views.KnowledgeBaseDetailView.as_view(), name='kb-detail'),
]