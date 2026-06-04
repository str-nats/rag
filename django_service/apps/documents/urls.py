"""文档 URL 配置模块"""
from django.urls import path
from . import views

urlpatterns = [
    path('<int:kb_id>/', views.DocumentListView.as_view(), name='doc-list'),
    path('upload/', views.DocumentUploadView.as_view(), name='doc-upload'),
    path('<int:pk>/delete/', views.DocumentDeleteView.as_view(), name='doc-delete'),
]
