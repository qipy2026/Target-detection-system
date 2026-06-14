from django.db import models
from django.contrib.auth.models import User


class DetectionHistory(models.Model):
    TYPE_CHOICES = [
        ('image', '图片'),
        ('video', '视频'),
        ('camera', '摄像头'),
    ]
    STATUS_CHOICES = [
        ('pending', '等待中'),
        ('processing', '处理中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='detection_history', verbose_name='用户')
    detection_type = models.CharField(max_length=10, choices=TYPE_CHOICES, verbose_name='检测类型')
    file_name = models.CharField(max_length=255, verbose_name='文件名')
    file_path = models.CharField(max_length=500, blank=True, verbose_name='文件路径')
    annotated_image = models.CharField(max_length=500, blank=True, null=True, verbose_name='标注图路径')
    result_json = models.JSONField(default=dict, blank=True, verbose_name='检测结果')
    confidence_threshold = models.FloatField(default=0.5, verbose_name='置信度阈值')
    iou_threshold = models.FloatField(default=0.45, verbose_name='IoU阈值')
    model_name = models.CharField(max_length=50, default='yolov11n', verbose_name='检测模型')
    ai_summary = models.TextField(blank=True, null=True, verbose_name='AI总结')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '检测历史'
        verbose_name_plural = '检测历史'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.get_detection_type_display()} - {self.file_name} ({self.get_status_display()})'

    @property
    def target_count(self):
        if self.detection_type == 'image' and isinstance(self.result_json, list):
            return len(self.result_json)
        elif self.detection_type == 'video' and isinstance(self.result_json, list):
            total = sum(len(frame) for frame in self.result_json if isinstance(frame, list))
            return total
        return 0
