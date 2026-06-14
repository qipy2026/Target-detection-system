from datetime import datetime
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from celery.result import AsyncResult
from .tasks import generate_summary, answer_question, generate_report


class SummaryView(APIView):
    """Generate AI summary for a detection record."""

    def post(self, request):
        detection_id = request.data.get('detection_id')
        language = request.data.get('language', 'zh')

        if not detection_id:
            return Response(
                {'error': '请提供 detection_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        task = generate_summary.delay(detection_id, language)
        return Response({
            'task_id': task.id,
            'status': 'processing',
            'message': 'AI 总结正在生成中...',
        })


class QAView(APIView):
    """Answer questions about detection history."""

    def post(self, request):
        question = request.data.get('question')

        if not question:
            return Response(
                {'error': '请输入问题'},
                status=status.HTTP_400_BAD_REQUEST
            )

        task = answer_question.delay(request.user.id, question)
        return Response({
            'task_id': task.id,
            'status': 'processing',
            'message': 'AI 正在思考中...',
        })


class ReportView(APIView):
    """Generate an analysis report."""

    def post(self, request):
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        detection_type = request.data.get('type')
        language = request.data.get('language', 'zh')

        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            except ValueError:
                return Response(
                    {'error': '日期格式错误，应为 YYYY-MM-DD'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            except ValueError:
                return Response(
                    {'error': '日期格式错误，应为 YYYY-MM-DD'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        task = generate_report.delay(
            request.user.id,
            start_date=str(start_date) if start_date else None,
            end_date=str(end_date) if end_date else None,
            detection_type=detection_type,
            language=language,
        )

        return Response({
            'task_id': task.id,
            'status': 'processing',
            'message': '报告正在生成中...',
        })


class TaskStatusView(APIView):
    """Check the status of an async task."""

    def get(self, request, task_id):
        result = AsyncResult(task_id)

        response = {
            'task_id': task_id,
            'status': result.status,
        }

        if result.ready():
            if result.successful():
                response['result'] = result.result
            else:
                response['error'] = str(result.result)

        return Response(response)
