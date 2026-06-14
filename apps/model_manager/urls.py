from django.urls import path
from . import views

urlpatterns = [
    path('', views.ModelListView.as_view(), name='model-list'),
]
