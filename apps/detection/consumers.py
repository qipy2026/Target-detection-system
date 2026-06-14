import json
import base64
import cv2
import numpy as np
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from apps.model_manager.model_loader import ModelManager


class CameraDetectionConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get('user')
        if self.user and self.user.is_authenticated:
            await self.accept()
            self.manager = await sync_to_async(ModelManager)()
            self.current_model = 'yolov11n'
            self.current_conf = 0.5
        else:
            await self.close(code=4001)

    async def disconnect(self, close_code):
        pass

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.send(json.dumps({'error': '无效的 JSON 数据'}))
            return

        msg_type = data.get('type', 'frame')

        if msg_type == 'config':
            self.current_model = data.get('model', self.current_model)
            self.current_conf = float(data.get('conf', self.current_conf))
            await self.send(json.dumps({'type': 'config_ack', 'message': '参数已更新'}))
            return

        if msg_type == 'frame':
            frame_b64 = data.get('frame')
            model_name = data.get('model', self.current_model)
            conf = float(data.get('conf', self.current_conf))

            if not frame_b64:
                return

            try:
                if ',' in frame_b64:
                    frame_b64 = frame_b64.split(',')[1]

                img_bytes = base64.b64decode(frame_b64)
                nparr = np.frombuffer(img_bytes, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                if frame is None:
                    await self.send(json.dumps({'error': '帧解码失败'}))
                    return

                detections = await sync_to_async(self.manager.predict)(
                    frame, model_name=model_name, conf=conf
                )

                await self.send(json.dumps({
                    'type': 'detection_result',
                    'detections': detections,
                    'count': len(detections),
                    'model': model_name,
                    'conf': conf,
                }))

            except Exception as e:
                await self.send(json.dumps({
                    'type': 'error',
                    'error': str(e)
                }))
