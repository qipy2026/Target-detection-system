from rest_framework import serializers
from .models import DetectionHistory


class DetectionHistoryListSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetectionHistory
        fields = [
            'id', 'detection_type', 'file_name', 'target_count',
            'status', 'model_name', 'created_at'
        ]


class DetectionHistoryDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetectionHistory
        fields = '__all__'


class ImageDetectionInputSerializer(serializers.Serializer):
    model = serializers.CharField(default='yolov11n', required=False)
    conf = serializers.FloatField(default=0.5, required=False)
    iou = serializers.FloatField(default=0.45, required=False)


class VideoDetectionInputSerializer(serializers.Serializer):
    model = serializers.CharField(default='yolov11n', required=False)
    conf = serializers.FloatField(default=0.5, required=False)
    iou = serializers.FloatField(default=0.45, required=False)


class BatchDeleteSerializer(serializers.Serializer):
    ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=False
    )
