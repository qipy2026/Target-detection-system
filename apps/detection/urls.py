from django.urls import path
from . import views

urlpatterns = [
    path('image/', views.ImageDetectionView.as_view(), name='detection-image'),
    path('video/', views.VideoDetectionView.as_view(), name='detection-video'),
    path('history/', views.HistoryListView.as_view(), name='detection-history'),
    path('history/batch_delete/', views.BatchDeleteView.as_view(), name='detection-history-batch-delete'),
    path('history/stats/', views.DetectionStatsView.as_view(), name='detection-stats'),
    path('history/<int:pk>/', views.HistoryDetailView.as_view(), name='detection-history-detail'),
]
