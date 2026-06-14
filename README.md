# YOLO 目标检测系统

基于 Django + Vue 3 的 YOLOv8/v11 目标检测平台，集成 AI 大模型智能分析。

## 快速启动

### 前置条件
- Python 3.9+, Node.js 18+, Redis 7.0+

### 1. 后端

```bash
# 创建虚拟环境并安装依赖
python -m venv venv
source venv/Scripts/activate    # Windows
pip install -r requirements.txt

# 初始化数据库
python manage.py migrate
python manage.py createsuperuser

# 启动 (需先启动 Redis)
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

### 2. 前端

```bash
cd yolo-detection-frontend
npm install
npm run dev            # 开发模式 — http://localhost:5173
```

### 3. Celery Worker（可选，用于视频检测和 AI 分析）

```bash
celery -A config worker -l info -P gevent
```

### 4. 环境变量

复制 `.env` 并配置 `OPENAI_API_KEY`（否则 AI 功能不可用）。

## 服务一览

| 服务 | 端口 | 用途 |
|------|------|------|
| 后端 API | 8000 | REST API + WebSocket |
| 前端 | 5173 | 浏览器访问 |
| Redis | 6379 | 消息队列 + 缓存 |

## 测试

```bash
npx playwright test --project=chromium
```

## 技术栈

**后端**: Django 4.2 + DRF + Channels + Celery + Ultralytics  
**前端**: Vue 3 + TypeScript + Element Plus + Pinia + Vite  
**数据库**: SQLite（开发）/ PostgreSQL（生产）
