# 基于 Django+Vue3 的 YOLO 系列目标检测系统（含 AI 大模型分析） — 技术文档

## 1. 概述
本文档为全栈目标检测系统的技术实现参考，系统支持 YOLOv8/v11 等多模型动态切换，集成大语言模型（LLM）实现检测结果智能分析与问答。后端基于 Django 4.2+ 与 Django REST Framework，前端使用 Vue 3 + TypeScript + Element Plus，推理引擎采用 Ultralytics，异步任务由 Celery + Redis 驱动，实时通信基于 Django Channels。文档涵盖架构设计、环境搭建、核心模块实现、接口规范及生产部署。

## 2. 系统架构

### 2.1 整体架构图
```
┌──────────────────┐          HTTP/HTTPS          ┌───────────────────────────┐        WebSocket        ┌────────────────┐
│  Vue3 前端        │ ◄──────────────────────────► │  Django 后端 (ASGI/WSGI)  │ ◄──────────────────────► │  YOLO 模型      │
│  (Nginx 静态服务) │      REST API / JWT          │  - 认证/检测 API           │    实时摄像头检测结果      │  (单例缓存)     │
│                  │                              │  - Channels WebSocket      │                         │                │
└──────────────────┘                              │  - Celery 异步任务          │                         └────────────────┘
                                                  │  - LLM 智能服务            │
                                                  └──────┬──────────┬─────────┘
                                                         │          │
                                                  ┌──────┴──┐ ┌─────┴──────┐
                                                  │  Redis  │ │  Celery    │
                                                  │(消息/缓存)│ │  Worker    │
                                                  └─────────┘ └────────────┘
                                                         │
                                                  ┌──────┴──────────┐
                                                  │  大模型 API      │
                                                  │ (OpenAI/本地)   │
                                                  └─────────────────┘
```

### 2.2 技术栈明细

| 层级 | 技术 | 版本 | 用途 |
|------|------|------|------|
| 前端框架 | Vue | 3.4+ | 组合式 API + TypeScript |
| UI 组件 | Element Plus | 2.6+ | 界面组件 |
| HTTP 客户端 | Axios | 1.6+ | 与后端 REST 通信 |
| 构建工具 | Vite | 5.x | 开发与打包 |
| 后端框架 | Django | 4.2 | Web 服务 |
| REST API | Django REST Framework | 3.14+ | API 序列化、视图 |
| JWT 认证 | djangorestframework-simplejwt | 5.3+ | 用户认证 |
| WebSocket | Django Channels | 4.0+ | 实时通信 |
| ASGI 服务器 | Daphne | 4.0+ | 异步协议处理 |
| 异步任务 | Celery | 5.3+ | 视频检测、LLM 调用 |
| 消息代理 | Redis | 7.0+ | Celery broker + Channels layer |
| 推理引擎 | Ultralytics | 8.3+ (含 YOLOv8/v11) | 目标检测 |
| 图像处理 | OpenCV-Python | 4.9+ | 帧处理与标注绘制 |
| LLM 客户端 | openai (Python) | 1.x | 调用大模型 API |
| 数据库 | SQLite / PostgreSQL | 3 / 14+ | 数据存储 |

## 3. 环境搭建

### 3.1 基础环境
- Python 3.9+
- Node.js 18+
- Redis 7.0+ (Windows 可用 Memurai 或 WSL)
- （可选）NVIDIA GPU + CUDA 11.8+ 用于 GPU 推理

### 3.2 后端初始化

```bash
git clone <repo_url>
cd yolo_detection
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

**requirements.txt 核心内容**：
```
Django>=4.2,<5.0
djangorestframework
djangorestframework-simplejwt
django-cors-headers
channels
daphne
celery
redis
ultralytics
opencv-python
Pillow
openai
```

### 3.3 前端初始化

```bash
cd yolo-detection-frontend
npm install
```

### 3.4 配置环境变量

创建 `config/.env` 或直接修改 `settings.py`：

```env
SECRET_KEY=your-secret-key
DEBUG=True
REDIS_URL=redis://127.0.0.1:6379/0
# 大模型配置
LLM_BACKEND=openai
OPENAI_API_KEY=sk-xxxx
LLM_MODEL=gpt-4o
```

### 3.5 数据库迁移

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

### 3.6 启动开发服务

**确保 Redis 已启动**。

```bash
# 终端1: ASGI 服务器（HTTP + WebSocket）
daphne -b 0.0.0.0 -p 8000 config.asgi:application

# 终端2: Celery Worker
celery -A config worker -l info -P gevent

# 终端3: 前端
cd yolo-detection-frontend
npm run dev
```

## 4. 项目结构详解

### 4.1 后端目录结构

```
yolo_detection/
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── celery.py
│   └── routing.py          # 全局 WebSocket 路由
├── apps/
│   ├── accounts/           # 用户扩展、序列化器、视图
│   ├── detection/          # 检测核心
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── consumers.py    # 摄像头 WebSocket 消费者
│   │   ├── tasks.py        # 视频异步、LLM 异步
│   │   └── routing.py
│   ├── model_manager/      # 多模型管理
│   │   └── model_loader.py
│   └── llm_agent/          # 大模型封装
│       ├── llm_service.py
│       └── views.py
├── weights/                # YOLO 权重文件目录
├── media/                  # 上传文件与标注结果
├── utils/
│   ├── detection_utils.py  # 边界框绘制等
│   └── file_utils.py
├── manage.py
└── requirements.txt
```

### 4.2 前端目录结构

```
yolo-detection-frontend/
├── src/
│   ├── api/                # API 封装
│   │   ├── request.ts      # Axios 实例、拦截器
│   │   ├── auth.ts
│   │   ├── detection.ts
│   │   ├── models.ts
│   │   └── llm.ts
│   ├── components/
│   │   ├── DetectionCanvas.vue
│   │   ├── ImageUploader.vue
│   │   ├── VideoPlayer.vue
│   │   ├── CameraStream.vue
│   │   └── AIChatPanel.vue
│   ├── composables/
│   │   └── useWebSocket.ts
│   ├── router/
│   ├── stores/
│   ├── views/
│   │   ├── Login.vue
│   │   ├── Dashboard.vue
│   │   ├── ImageDetection.vue
│   │   ├── VideoDetection.vue
│   │   ├── CameraDetection.vue
│   │   ├── History.vue
│   │   └── Profile.vue
│   ├── App.vue
│   └── main.ts
├── .env.development
├── .env.production
└── package.json
```

## 5. 核心配置

### 5.1 Django settings.py 关键配置

```python
import os
from datetime import timedelta

# --- 基础 ---
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key')
DEBUG = os.environ.get('DEBUG', 'True') == 'True'
ALLOWED_HOSTS = ['*']

# --- 应用注册 ---
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'channels',
    'apps.accounts',
    'apps.detection',
    'apps.model_manager',
    'apps.llm_agent',
]

# --- 中间件 ---
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]

# --- 数据库 ---
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# --- 媒体与静态 ---
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# --- DRF ---
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 10,
}

# --- JWT ---
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(hours=2),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
}

# --- CORS ---
CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOWED_ORIGINS = [] if not DEBUG else ['http://localhost:5173']

# --- Channels ---
ASGI_APPLICATION = 'config.asgi.application'
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [os.environ.get('REDIS_URL', 'redis://127.0.0.1:6379/0')],
        },
    },
}

# --- Celery ---
CELERY_BROKER_URL = os.environ.get('REDIS_URL', 'redis://127.0.0.1:6379/0')
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_WORKER_MAX_TASKS_PER_CHILD = 100

# --- LLM 配置 ---
LLM_BACKEND = os.environ.get('LLM_BACKEND', 'openai')
LLM_CONFIG = {
    'openai': {
        'api_key': os.environ.get('OPENAI_API_KEY'),
        'base_url': 'https://api.openai.com/v1',
        'model': os.environ.get('LLM_MODEL', 'gpt-4o'),
        'temperature': 0.3,
        'max_tokens': 1024,
    },
    'ollama': {
        'base_url': 'http://localhost:11434/v1',
        'model': 'llama3',
        'temperature': 0.1,
    }
}
```

### 5.2 ASGI 路由配置

**config/asgi.py**:
```python
import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from config.routing import websocket_urlpatterns

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
    "websocket": AuthMiddlewareStack(
        URLRouter(websocket_urlpatterns)
    ),
})
```

**config/routing.py**:
```python
from django.urls import re_path
from apps.detection.consumers import CameraDetectionConsumer

websocket_urlpatterns = [
    re_path(r'ws/camera/$', CameraDetectionConsumer.as_asgi()),
]
```

### 5.3 Celery 配置

**config/celery.py**:
```python
import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
app = Celery('yolo_detection')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
```

## 6. 核心模块实现

### 6.1 多模型管理器

**apps/model_manager/model_loader.py**:
```python
import threading
from ultralytics import YOLO
import torch

class ModelManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.models = {}
                    cls._instance.model_paths = {
                        'yolov8n': 'weights/yolov8n.pt',
                        'yolov8s': 'weights/yolov8s.pt',
                        'yolov11n': 'weights/yolo11n.pt',
                        'yolov11s': 'weights/yolo11s.pt',
                    }
        return cls._instance

    def get_model(self, model_name='yolov11n'):
        if model_name not in self.model_paths:
            raise ValueError(f"Unsupported model: {model_name}")
        if model_name not in self.models:
            path = self.model_paths[model_name]
            print(f"Loading model {model_name} from {path}")
            model = YOLO(path)
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
            model.to(device)
            self.models[model_name] = model
        return self.models[model_name]

    def predict(self, image, model_name='yolov11n', conf=0.5, iou=0.45):
        model = self.get_model(model_name)
        results = model(image, conf=conf, iou=iou, verbose=False)
        return self._format_results(results[0])

    def _format_results(self, results):
        detections = []
        if results.boxes:
            for box in results.boxes:
                detections.append({
                    'label': self.model.names[int(box.cls)],
                    'confidence': round(float(box.conf), 4),
                    'bbox': box.xyxy.tolist()[0]  # [x1,y1,x2,y2]
                })
        return detections

    def get_available_models(self):
        return [{'name': name, 'path': path} for name, path in self.model_paths.items()]
```

### 6.2 检测 API（图片与视频）

**apps/detection/views.py** (核心部分)：
```python
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from django.core.files.storage import default_storage
import cv2, numpy as np, uuid
from .models import DetectionHistory
from apps.model_manager.model_loader import ModelManager
from utils.detection_utils import draw_bboxes

class ImageDetectionView(APIView):
    parser_classes = [MultiPartParser]
    def post(self, request):
        image_file = request.FILES['image']
        model_name = request.data.get('model', 'yolov11n')
        conf = float(request.data.get('conf', 0.5))
        iou = float(request.data.get('iou', 0.45))

        ext = image_file.name.split('.')[-1]
        filename = f"images/{uuid.uuid4()}.{ext}"
        saved_path = default_storage.save(filename, image_file)
        full_path = default_storage.path(saved_path)

        img = cv2.imread(full_path)
        manager = ModelManager()
        detections = manager.predict(img, model_name=model_name, conf=conf, iou=iou)

        annotated_img = draw_bboxes(img.copy(), detections)
        annotated_filename = f"annotated/{uuid.uuid4()}.jpg"
        annotated_full = default_storage.path(
            default_storage.save(annotated_filename,
                                 cv2.imencode('.jpg', annotated_img)[1].tobytes()))

        history = DetectionHistory.objects.create(
            user=request.user,
            detection_type='image',
            file_name=image_file.name,
            file_path=saved_path,
            result_json=detections,
            annotated_image=annotated_filename,
            confidence_threshold=conf,
            iou_threshold=iou,
            status='completed'
        )
        return Response({
            'detections': detections,
            'count': len(detections),
            'history_id': history.id,
            'annotated_url': default_storage.url(annotated_filename),
        })

class VideoDetectionView(APIView):
    parser_classes = [MultiPartParser]
    def post(self, request):
        video_file = request.FILES['video']
        model_name = request.data.get('model', 'yolov11n')
        conf = float(request.data.get('conf', 0.5))
        iou = float(request.data.get('iou', 0.45))

        filename = f"videos/{uuid.uuid4()}.{video_file.name.split('.')[-1]}"
        saved_path = default_storage.save(filename, video_file)

        history = DetectionHistory.objects.create(
            user=request.user,
            detection_type='video',
            file_name=video_file.name,
            file_path=saved_path,
            confidence_threshold=conf,
            iou_threshold=iou,
            status='pending'
        )
        from .tasks import process_video_detection
        process_video_detection.delay(history.id, model_name=model_name)
        return Response({
            'detection_id': history.id,
            'status': 'pending'
        })
```

**异步任务** `apps/detection/tasks.py`:
```python
from celery import shared_task
from django.core.files.storage import default_storage
from .models import DetectionHistory
from apps.model_manager.model_loader import ModelManager

@shared_task
def process_video_detection(detection_id, model_name='yolov11n'):
    history = DetectionHistory.objects.get(id=detection_id)
    history.status = 'processing'; history.save()
    try:
        video_path = default_storage.path(history.file_path)
        manager = ModelManager()
        model = manager.get_model(model_name)
        results = model(video_path, stream=True,
                        conf=history.confidence_threshold,
                        iou=history.iou_threshold, verbose=False)
        frames_data = []
        for idx, r in enumerate(results):
            frame_dets = []
            if r.boxes:
                for box in r.boxes:
                    frame_dets.append({
                        'frame': idx,
                        'label': model.names[int(box.cls)],
                        'confidence': float(box.conf),
                        'bbox': box.xyxy.tolist()[0]
                    })
            frames_data.append(frame_dets)
        history.result_json = frames_data
        history.status = 'completed'
    except Exception as e:
        history.status = 'failed'
        history.result_json = {'error': str(e)}
    history.save()
```

### 6.3 摄像头 WebSocket

**apps/detection/consumers.py**:
```python
import json, base64, cv2, numpy as np
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from apps.model_manager.model_loader import ModelManager

class CameraDetectionConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.accept()
        self.manager = await sync_to_async(ModelManager)()

    async def receive(self, text_data):
        data = json.loads(text_data)
        frame_b64 = data.get('frame')
        model_name = data.get('model', 'yolov11n')
        conf = float(data.get('conf', 0.5))

        if frame_b64:
            img_bytes = base64.b64decode(frame_b64.split(',')[1])
            nparr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            detections = await sync_to_async(self.manager.predict)(
                frame, model_name=model_name, conf=conf)
            await self.send(json.dumps({
                'detections': detections,
                'count': len(detections)
            }))
```

### 6.4 AI 大模型服务

**apps/llm_agent/llm_service.py**:
```python
import openai
from django.conf import settings

class LLMService:
    def __init__(self):
        backend = settings.LLM_BACKEND
        config = settings.LLM_CONFIG[backend]
        self.client = openai.OpenAI(
            api_key=config.get('api_key', 'not-needed'),
            base_url=config.get('base_url')
        )
        self.model = config['model']
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 1024)

    def chat(self, messages):
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens
        )
        return resp.choices[0].message.content
```

**异步任务示例** (`apps/llm_agent/tasks.py`):
```python
from celery import shared_task
from apps.detection.models import DetectionHistory
from .llm_service import LLMService

@shared_task
def generate_summary(detection_id, language='zh'):
    history = DetectionHistory.objects.get(id=detection_id)
    detections = history.result_json

    # 构造简洁的上下文
    if history.detection_type == 'image':
        context = f"检测到 {len(detections)} 个目标: " + \
                  ", ".join([f"{d['label']}({d['confidence']:.2f})" for d in detections])
    else:
        all_labels = [d['label'] for frame in detections for d in frame]
        label_counts = {l: all_labels.count(l) for l in set(all_labels)}
        context = f"共{len(detections)}帧，目标统计: {label_counts}"

    prompt = f"用{language}简短总结以下目标检测结果：\n{context}\n总结："
    llm = LLMService()
    reply = llm.chat([{"role": "user", "content": prompt}])
    history.ai_summary = reply
    history.save()
    return reply

@shared_task
def answer_question(user_id, question):
    # 示例：检索最近50条记录并让LLM回答
    from django.contrib.auth import get_user_model
    User = get_user_model()
    user = User.objects.get(id=user_id)
    recent = DetectionHistory.objects.filter(user=user).order_by('-created_at')[:50]
    # 构建上下文JSON
    data = []
    for h in recent:
        data.append({
            'id': h.id, 'type': h.detection_type, 'created': str(h.created_at),
            'summary': f"{len(h.result_json) if isinstance(h.result_json, list) else 0} objects"
        })
    prompt = f"用户问题: {question}\n历史记录摘要: {json.dumps(data, ensure_ascii=False)}\n根据数据回答，如无法回答请说明。"
    llm = LLMService()
    return llm.chat([{"role": "user", "content": prompt}])
```

**LLM 视图** (`apps/llm_agent/views.py`):
```python
from rest_framework.views import APIView
from rest_framework.response import Response
from .tasks import generate_summary, answer_question

class SummaryView(APIView):
    def post(self, request):
        detection_id = request.data.get('detection_id')
        lang = request.data.get('language', 'zh')
        task = generate_summary.delay(detection_id, lang)
        return Response({'task_id': task.id, 'status': 'processing'})

class QAView(APIView):
    def post(self, request):
        question = request.data.get('question')
        task = answer_question.delay(request.user.id, question)
        return Response({'task_id': task.id, 'status': 'processing'})
```

### 6.5 前端 API 封装与组件

**模型列表 API** (`src/api/models.ts`):
```typescript
import request from './request';
export const modelApi = {
  getModels: () => request.get('/models/')
};
```

**AI 总结 API** (`src/api/llm.ts`):
```typescript
import request from './request';
export const llmApi = {
  getSummary: (detectionId: number) => request.post('/llm/summary/', { detection_id: detectionId }),
  askQuestion: (question: string) => request.post('/llm/qa/', { question })
};
```

**摄像头组件** (关键帧发送逻辑)：
```typescript
// 发送时带上当前选择的模型
socket.send(JSON.stringify({
  frame: canvas.toDataURL('image/jpeg', 0.6),
  model: selectedModel.value,
  conf: confidence.value
}));
```

## 7. API 接口规范

| 端点 | 方法 | 请求参数 | 成功响应 |
|------|------|----------|----------|
| `/api/auth/register/` | POST | `{username, password, email}` | `{user, access, refresh}` |
| `/api/auth/login/` | POST | `{username, password}` | `{access, refresh}` |
| `/api/user/profile/` | GET/PUT | — / `{profile: {default_confidence, ...}}` | `{id, username, email, profile}` |
| `/api/models/` | GET | — | `[{name, path}, ...]` |
| `/api/detection/image/` | POST | `image` (file), `model`, `conf`, `iou` | `{detections, count, history_id, annotated_url}` |
| `/api/detection/video/` | POST | `video` (file), `model`, `conf`, `iou` | `{detection_id, status}` |
| `/ws/camera/` | WebSocket | `{frame, model, conf}` | `{detections, count}` |
| `/api/detection/history/` | GET | `?page=&type=` | `{count, next, results[]}` |
| `/api/detection/history/{id}/` | DELETE | — | 204 |
| `/api/llm/summary/` | POST | `{detection_id, language}` | `{task_id, status}` |
| `/api/llm/qa/` | POST | `{question}` | `{task_id, status}` |
| `/api/llm/report/` | POST | `{start_date, end_date, type}` | `{task_id, status}` |

> LLM 相关接口均为异步，返回 `task_id` 后可通过轮询任务状态获取结果（或扩展 WebSocket 推送完成通知）。

## 8. 部署指南

### 8.1 生产环境架构
```
Nginx → Daphne (ASGI) / Gunicorn (WSGI) → Django
       → Redis
       → Celery Worker
静态文件 /media、/static 由 Nginx 直接处理
```

### 8.2 Docker Compose 编排（推荐）

```yaml
version: '3.8'
services:
  redis:
    image: redis:7-alpine
  db:
    image: postgres:14
    environment:
      POSTGRES_DB: yolo
      POSTGRES_USER: yolo
      POSTGRES_PASSWORD: secret
    volumes:
      - pgdata:/var/lib/postgresql/data
  web:
    build: ./backend
    command: daphne -b 0.0.0.0 -p 8000 config.asgi:application
    volumes:
      - ./media:/app/media
      - ./weights:/app/weights
    depends_on:
      - redis
      - db
    environment:
      - DATABASE_URL=postgres://yolo:secret@db:5432/yolo
      - REDIS_URL=redis://redis:6379/0
      - OPENAI_API_KEY=${OPENAI_API_KEY}
  celery:
    build: ./backend
    command: celery -A config worker -l info
    depends_on:
      - redis
      - db
    volumes:
      - ./media:/app/media
      - ./weights:/app/weights
    environment:
      - DATABASE_URL=postgres://yolo:secret@db:5432/yolo
      - REDIS_URL=redis://redis:6379/0
      - OPENAI_API_KEY=${OPENAI_API_KEY}
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
      - ./dist:/usr/share/nginx/html
volumes:
  pgdata:
```

### 8.3 关键优化
- **模型预加载**：启动时可通过管理命令预先加载常用模型到内存。
- **Celery 并发**：使用 `-c 2` 限制 Worker 并发，并为 LLM 调用单独队列避免阻塞视频检测。
- **前端缓存**：模型列表等不频繁变更的数据可本地缓存。
- **安全**：生产环境关闭 `DEBUG`，限制 `ALLOWED_HOSTS`，JWT 密钥使用强密码，API 密钥仅后端使用。

本技术文档覆盖了从开发到部署的全链路技术细节，团队可据此快速搭建、二次开发和维护系统。