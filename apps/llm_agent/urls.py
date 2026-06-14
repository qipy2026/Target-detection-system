from django.urls import path
from . import views

urlpatterns = [
    path('summary/', views.SummaryView.as_view(), name='llm-summary'),
    path('qa/', views.QAView.as_view(), name='llm-qa'),
    path('report/', views.ReportView.as_view(), name='llm-report'),
    path('task/<str:task_id>/', views.TaskStatusView.as_view(), name='llm-task-status'),
]
