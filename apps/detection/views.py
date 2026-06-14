import uuid
import cv2
import numpy as np
from django.core.files.storage import default_storage
from django.shortcuts import get_object_or_404
from io import BytesIO
from django.core.files.base import ContentFile
from rest_framework import status, generics, filters
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend

from .models import DetectionHistory
from .serializers import (
    DetectionHistoryListSerializer, DetectionHistoryDetailSerializer,
    ImageDetectionInputSerializer, VideoDetectionInputSerializer,
    BatchDeleteSerializer
)
from apps.model_manager.model_loader import ModelManager
from utils.detection_utils import draw_bboxes


class ImageDetectionView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        image_file = request.FILES.get('image')
        if not image_file:
            return Response({'error': '请上传图片文件'}, status=status.HTTP_400_BAD_REQUEST)

        ext = image_file.name.split('.')[-1].lower()
        if ext not in ['jpg', 'jpeg', 'png', 'bmp']:
            return Response({'error': '仅支持 JPG/PNG/BMP 格式'}, status=status.HTTP_400_BAD_REQUEST)

        if image_file.size > 10 * 1024 * 1024:
            return Response({'error': '图片大小不能超过 10MB'}, status=status.HTTP_400_BAD_REQUEST)

        model_name = request.data.get('model', request.user.profile.default_model)
        conf = float(request.data.get('conf', request.user.profile.default_confidence))
        iou = float(request.data.get('iou', request.user.profile.default_iou))

        filename = f"images/{uuid.uuid4()}.{ext}"
        saved_path = default_storage.save(filename, image_file)
        full_path = default_storage.path(saved_path)

        img = cv2.imread(full_path)
        if img is None:
            return Response({'error': '图片读取失败，请检查文件是否损坏'}, status=status.HTTP_400_BAD_REQUEST)

        manager = ModelManager()
        detections = manager.predict(img, model_name=model_name, conf=conf, iou=iou)

        annotated_img = draw_bboxes(img.copy(), detections)
        annotated_filename = f"annotated/{uuid.uuid4()}.jpg"
        _, buffer = cv2.imencode('.jpg', annotated_img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        default_storage.save(annotated_filename, ContentFile(buffer.tobytes()))

        history = DetectionHistory.objects.create(
            user=request.user,
            detection_type='image',
            file_name=image_file.name,
            file_path=saved_path,
            annotated_image=annotated_filename,
            result_json=detections,
            confidence_threshold=conf,
            iou_threshold=iou,
            model_name=model_name,
            status='completed'
        )

        return Response({
            'detections': detections,
            'count': len(detections),
            'history_id': history.id,
            'annotated_url': request.build_absolute_uri(
                default_storage.url(annotated_filename)
            ),
            'created_at': history.created_at.isoformat(),
        })


class VideoDetectionView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        video_file = request.FILES.get('video')
        if not video_file:
            return Response({'error': '请上传视频文件'}, status=status.HTTP_400_BAD_REQUEST)

        ext = video_file.name.split('.')[-1].lower()
        if ext not in ['mp4', 'avi', 'mov', 'mkv']:
            return Response({'error': '仅支持 MP4/AVI/MOV 格式'}, status=status.HTTP_400_BAD_REQUEST)

        if video_file.size > 500 * 1024 * 1024:
            return Response({'error': '视频大小不能超过 500MB'}, status=status.HTTP_400_BAD_REQUEST)

        model_name = request.data.get('model', request.user.profile.default_model)
        conf = float(request.data.get('conf', request.user.profile.default_confidence))
        iou = float(request.data.get('iou', request.user.profile.default_iou))

        saved_name = f"videos/{uuid.uuid4()}.{ext}"
        saved_path = default_storage.save(saved_name, video_file)

        history = DetectionHistory.objects.create(
            user=request.user,
            detection_type='video',
            file_name=video_file.name,
            file_path=saved_path,
            confidence_threshold=conf,
            iou_threshold=iou,
            model_name=model_name,
            status='pending'
        )

        from .tasks import process_video_detection
        try:
            process_video_detection.delay(history.id, model_name=model_name)
        except Exception:
            # Celery/Redis unavailable — record saved as pending, process later
            pass

        return Response({
            'detection_id': history.id,
            'status': 'pending',
            'message': '视频已提交处理，请稍后在历史记录中查看结果',
        })


class HistoryListView(generics.ListAPIView):
    serializer_class = DetectionHistoryListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['detection_type', 'status']
    search_fields = ['file_name']
    ordering_fields = ['created_at', 'target_count']
    ordering = ['-created_at']

    def get_queryset(self):
        return DetectionHistory.objects.filter(user=self.request.user)


class HistoryDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'GET':
            return DetectionHistoryDetailSerializer
        return DetectionHistoryDetailSerializer

    def get_queryset(self):
        return DetectionHistory.objects.filter(user=self.request.user)

    def perform_destroy(self, instance):
        default_storage.delete(instance.file_path)
        if instance.annotated_image:
            default_storage.delete(instance.annotated_image)
        instance.delete()


class BatchDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = BatchDeleteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        ids = serializer.validated_data['ids']
        records = DetectionHistory.objects.filter(id__in=ids, user=request.user)
        deleted_count = 0

        for record in records:
            default_storage.delete(record.file_path)
            if record.annotated_image:
                default_storage.delete(record.annotated_image)
            record.delete()
            deleted_count += 1

        return Response({
            'deleted_count': deleted_count,
            'message': f'成功删除 {deleted_count} 条记录',
        })


class DetectionStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from django.utils import timezone
        user = request.user
        total_count = DetectionHistory.objects.filter(user=user).count()
        today = timezone.now().date()
        today_count = DetectionHistory.objects.filter(
            user=user, created_at__date=today
        ).count()
        image_count = DetectionHistory.objects.filter(
            user=user, detection_type='image', status='completed'
        ).count()
        video_count = DetectionHistory.objects.filter(
            user=user, detection_type='video'
        ).count()

        total_targets = 0
        completed = DetectionHistory.objects.filter(
            user=user, detection_type='image', status='completed'
        )
        for h in completed:
            if isinstance(h.result_json, list):
                total_targets += len(h.result_json)

        return Response({
            'total_detections': total_count,
            'today_detections': today_count,
            'image_detections': image_count,
            'video_detections': video_count,
            'total_targets': total_targets,
        })
