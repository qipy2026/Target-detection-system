import json
import logging
from celery import shared_task
from django.contrib.auth.models import User
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta

from apps.detection.models import DetectionHistory
from .llm_service import LLMService

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def generate_summary(self, detection_id, language='zh'):
    """Generate AI summary for a detection record."""
    try:
        history = DetectionHistory.objects.get(id=detection_id)
    except DetectionHistory.DoesNotExist:
        return {'error': f'检测记录 {detection_id} 不存在'}

    try:
        detections = history.result_json
        llm = LLMService()
        summary = llm.generate_summary(detections, history.detection_type, language)

        history.ai_summary = summary
        history.save(update_fields=['ai_summary'])

        return {'detection_id': detection_id, 'summary': summary, 'status': 'completed'}

    except Exception as exc:
        logger.exception(f'AI 总结生成失败: {exc}')
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=2)
def answer_question(self, user_id, question):
    """Answer a user's question about their detection history."""
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return {'error': '用户不存在'}

    try:
        recent = DetectionHistory.objects.filter(
            user=user
        ).order_by('-created_at')[:50]

        history_data = []
        for h in recent:
            entry = {
                'id': h.id,
                'type': h.get_detection_type_display(),
                'file_name': h.file_name,
                'status': h.get_status_display(),
                'created': h.created_at.strftime('%Y-%m-%d %H:%M'),
            }

            if h.detection_type == 'image' and isinstance(h.result_json, list):
                entry['targets'] = len(h.result_json)
                labels = [d['label'] for d in h.result_json if isinstance(d, dict)]
                entry['labels'] = list(set(labels))
                entry['details'] = h.result_json
            elif h.detection_type == 'video' and isinstance(h.result_json, list):
                total = sum(len(frame) for frame in h.result_json if isinstance(frame, list))
                entry['targets'] = total
                entry['frames'] = len(h.result_json)

            history_data.append(entry)

        llm = LLMService()
        answer = llm.answer_question(question, history_data)

        return {
            'user_id': user_id,
            'question': question,
            'answer': answer,
            'status': 'completed',
        }

    except Exception as exc:
        logger.exception(f'AI 问答失败: {exc}')
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=2)
def generate_report(self, user_id, start_date=None, end_date=None, detection_type=None, language='zh'):
    """Generate an analysis report for a user's detection history."""
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return {'error': '用户不存在'}

    try:
        filters = {'user': user}
        if start_date:
            filters['created_at__gte'] = start_date
        if end_date:
            filters['created_at__lte'] = end_date + timedelta(days=1)
        if detection_type:
            filters['detection_type'] = detection_type

        queryset = DetectionHistory.objects.filter(**filters)

        total_count = queryset.count()
        completed_count = queryset.filter(status='completed').count()
        failed_count = queryset.filter(status='failed').count()

        type_stats = queryset.values('detection_type').annotate(
            count=Count('id')
        ).order_by('-count')

        type_distribution = {item['detection_type']: item['count'] for item in type_stats}

        daily_stats = queryset.extra(
            {'date': "date(created_at)"}
        ).values('date').annotate(
            count=Count('id')
        ).order_by('-date')[:30]

        model_stats = queryset.values('model_name').annotate(
            count=Count('id')
        ).order_by('-count')

        all_labels = []
        completed_records = queryset.filter(status='completed', detection_type='image')
        for h in completed_records:
            if isinstance(h.result_json, list):
                for d in h.result_json:
                    if isinstance(d, dict) and 'label' in d:
                        all_labels.append(d['label'])

        label_distribution = {}
        for l in all_labels:
            label_distribution[l] = label_distribution.get(l, 0) + 1
        sorted_labels = sorted(label_distribution.items(), key=lambda x: -x[1])

        report_data = {
            'period': {
                'start': str(start_date) if start_date else '全部',
                'end': str(end_date) if end_date else '全部',
                'type': detection_type or '全部',
            },
            'overview': {
                'total_detections': total_count,
                'completed': completed_count,
                'failed': failed_count,
                'success_rate': round(completed_count / total_count * 100, 1) if total_count else 0,
            },
            'type_distribution': type_distribution,
            'top_labels': [{'label': l, 'count': c} for l, c in sorted_labels[:10]],
            'model_usage': list(model_stats),
            'daily_activity': list(daily_stats),
        }

        llm = LLMService()
        report = llm.generate_report(report_data, language)

        return {
            'user_id': user_id,
            'report': report,
            'report_data': report_data,
            'status': 'completed',
        }

    except Exception as exc:
        logger.exception(f'AI 报告生成失败: {exc}')
        raise self.retry(exc=exc)
