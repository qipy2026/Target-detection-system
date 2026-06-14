import json
import logging
from celery import shared_task
from django.core.files.storage import default_storage
from .models import DetectionHistory
from apps.model_manager.model_loader import ModelManager

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_video_detection(self, detection_id, model_name='yolov11n'):
    try:
        history = DetectionHistory.objects.get(id=detection_id)
    except DetectionHistory.DoesNotExist:
        logger.error(f'检测记录 {detection_id} 不存在')
        return {'error': 'Record not found'}

    history.status = 'processing'
    history.save(update_fields=['status'])

    try:
        video_path = default_storage.path(history.file_path)
        manager = ModelManager()
        model = manager.get_model(model_name)

        results = model(
            video_path,
            stream=True,
            conf=history.confidence_threshold,
            iou=history.iou_threshold,
            verbose=False
        )

        frames_data = []
        for idx, r in enumerate(results):
            frame_dets = []
            if r.boxes is not None:
                for box in r.boxes:
                    frame_dets.append({
                        'frame': idx,
                        'label': model.names[int(box.cls)],
                        'confidence': round(float(box.conf), 4),
                        'bbox': [round(coord, 2) for coord in box.xyxy.tolist()[0]],
                    })
            frames_data.append(frame_dets)

        history.result_json = frames_data
        history.status = 'completed'

    except Exception as exc:
        logger.exception(f'视频检测失败: {exc}')
        history.status = 'failed'
        history.result_json = {'error': str(exc)}
        raise self.retry(exc=exc)

    finally:
        history.save()

    return {
        'detection_id': detection_id,
        'frames': len(frames_data),
        'status': 'completed',
    }
