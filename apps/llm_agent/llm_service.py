import json
import logging
from openai import OpenAI
from django.conf import settings

logger = logging.getLogger(__name__)


class LLMService:
    """大模型服务封装，支持 OpenAI / DeepSeek / Ollama 等多种后端。"""

    def __init__(self, backend=None):
        self.backend = backend or settings.LLM_BACKEND
        config = settings.LLM_CONFIG.get(self.backend, settings.LLM_CONFIG['openai'])
        self.client = OpenAI(
            api_key=config.get('api_key', 'not-needed'),
            base_url=config.get('base_url', 'https://api.openai.com/v1'),
        )
        self.model = config.get('model', 'gpt-4o')
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 1024)

    def chat(self, messages, stream=False):
        """Send a chat completion request.

        Args:
            messages: list of dicts with 'role' and 'content'
            stream: whether to stream the response

        Returns:
            Response text string
        """
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=stream,
            )

            if stream:
                full_content = ''
                for chunk in resp:
                    if chunk.choices[0].delta.content:
                        full_content += chunk.choices[0].delta.content
                return full_content.strip()

            return resp.choices[0].message.content.strip()

        except Exception as e:
            logger.exception(f'LLM API 调用失败: {e}')
            return f'AI 服务暂时不可用，请稍后重试。（错误: {str(e)}）'

    def generate_summary(self, detections, detection_type='image', language='zh'):
        """Generate a natural language summary of detection results."""
        if detection_type == 'image':
            if not detections:
                context = '图片中未检测到任何目标。'
            else:
                labels = [f"{d['label']}(置信度:{d['confidence']:.2f})" for d in detections]
                context = f"检测到 {len(detections)} 个目标: {', '.join(labels)}"
        else:
            if not detections:
                context = '视频中未检测到任何目标。'
            else:
                all_labels = [d['label'] for frame in detections for d in frame]
                label_counts = {}
                for l in all_labels:
                    label_counts[l] = label_counts.get(l, 0) + 1
                stats = ', '.join([f"{k}: {v}个" for k, v in label_counts.items()])
                context = f"共处理 {len(detections)} 帧，目标统计: {stats}"

        prompt = f"""你是一个目标检测系统的 AI 分析助手。请用{language}对以下检测结果进行简洁流畅的总结。

检测结果：
{context}

请用一段话总结画面中检测到了什么，注意指出主要目标和数量。如果未检测到目标，请礼貌告知。"""

        return self.chat([{"role": "user", "content": prompt}])

    def answer_question(self, question, history_data):
        """Answer a question based on historical detection data."""
        prompt = f"""你是一个目标检测系统的 AI 问答助手。用户根据其检测历史提出了一个问题。

用户问题：{question}

用户的检测历史数据摘要（JSON格式）：
{json.dumps(history_data, ensure_ascii=False, indent=2)}

请根据以上数据回答用户的问题。如果数据不足以回答，请如实说明。回答要简洁准确，基于数据事实，不要编造信息。"""

        return self.chat([{"role": "user", "content": prompt}])

    def generate_report(self, report_data, language='zh'):
        """Generate an analysis report based on aggregated detection data."""
        prompt = f"""你是一个目标检测系统的 AI 分析师。请用{language}根据以下数据生成一份专业的检测分析报告。

分析数据：
{json.dumps(report_data, ensure_ascii=False, indent=2)}

请生成包含以下章节的报告：
1. **总体概况** - 检测总览和关键指标
2. **目标分布分析** - 检测到的各类目标数量和比例
3. **时间趋势分析** - 检测活动的时间分布特征
4. **结论与建议** - 基于数据的总结和建议

使用 Markdown 格式输出。请基于数据客观分析，不要编造数据。"""

        return self.chat([{"role": "user", "content": prompt}])

    def generate_alert(self, detections, alert_rules=None):
        """Generate an alert description for camera detection scenarios."""
        if not detections:
            return None

        labels = [d['label'] for d in detections]
        label_summary = ', '.join(set(labels))

        prompt = f"""你是一个实时监控系统的 AI 助手。摄像头当前检测到以下目标：{label_summary}（共{len(detections)}个目标）。

请根据检测结果生成一条简短（不超过50字）的中文告警或状态描述。如果是常见场景（如行人、车辆）则用中性语气描述即可；如果检测到异常或危险目标再提示注意。

告警描述："""

        return self.chat([{"role": "user", "content": prompt}])
