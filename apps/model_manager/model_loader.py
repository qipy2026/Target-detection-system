import os
import threading
from pathlib import Path
from ultralytics import YOLO
import torch

BASE_DIR = Path(__file__).resolve().parent.parent.parent
WEIGHTS_DIR = BASE_DIR / 'weights'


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
                        'yolov8n': str(WEIGHTS_DIR / 'yolov8n.pt'),
                        'yolov8s': str(WEIGHTS_DIR / 'yolov8s.pt'),
                        'yolov11n': str(WEIGHTS_DIR / 'yolo11n.pt'),
                        'yolov11s': str(WEIGHTS_DIR / 'yolo11s.pt'),
                    }
                    cls._instance._device = 'cuda' if torch.cuda.is_available() else 'cpu'
                    print(f"[ModelManager] Using device: {cls._instance._device}")
                    cls._instance._check_weights()
        return cls._instance

    def _check_weights(self):
        """Check which weight files exist on disk."""
        for name, path in self.model_paths.items():
            if os.path.exists(path):
                print(f"[ModelManager] Found weights: {name} ({path})")
            else:
                print(f"[ModelManager] Weights not found: {name} ({path}) - will download on first use")

    def get_model(self, model_name='yolov11n'):
        if model_name not in self.model_paths:
            available = list(self.model_paths.keys())
            raise ValueError(f"不支持的模型: {model_name}。可用模型: {available}")

        if model_name not in self.models:
            path = self.model_paths[model_name]
            print(f"[ModelManager] Loading model {model_name} from {path}")
            try:
                model = YOLO(path)
                model.to(self._device)
                self.models[model_name] = model
                print(f"[ModelManager] Model {model_name} loaded successfully")
            except Exception as e:
                print(f"[ModelManager] Failed to load model {model_name}: {e}")
                raise
        return self.models[model_name]

    def predict(self, image, model_name='yolov11n', conf=0.5, iou=0.45):
        model = self.get_model(model_name)
        results = model(image, conf=conf, iou=iou, verbose=False)
        return self._format_results(results[0], model)

    def _format_results(self, results, model):
        detections = []
        if results.boxes is not None:
            for box in results.boxes:
                cls_id = int(box.cls)
                detections.append({
                    'label': model.names[cls_id] if cls_id in model.names else f'class_{cls_id}',
                    'confidence': round(float(box.conf), 4),
                    'bbox': [round(coord, 2) for coord in box.xyxy.tolist()[0]],
                })
        return detections

    def get_available_models(self):
        available = []
        for name, path in self.model_paths.items():
            loaded = name in self.models
            available.append({
                'name': name,
                'path': path,
                'loaded': loaded,
                'exists': os.path.exists(path),
            })
        return available

    def unload_model(self, model_name):
        if model_name in self.models:
            del self.models[model_name]
            import gc
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            return True
        return False

    def preload_models(self, model_names=None):
        if model_names is None:
            model_names = ['yolov11n']
        for name in model_names:
            self.get_model(name)
        return [name for name in model_names if name in self.models]
