from django.urls import re_path
from apps.detection.consumers import CameraDetectionConsumer

websocket_urlpatterns = [
    re_path(r'ws/camera/$', CameraDetectionConsumer.as_asgi()),
]
