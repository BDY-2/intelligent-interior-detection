import onnxruntime as ort
import numpy as np
import cv2


class InferenceEngine:
    """ONNX 分类模型推理引擎"""

    def __init__(self, model_path: str):
        self.session = ort.InferenceSession(
            model_path, providers=["CPUExecutionProvider"]
        )
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        self.input_shape = self.session.get_inputs()[0].shape

    def preprocess(self, image: np.ndarray) -> np.ndarray:
        """预处理：与 Ultralytics YOLO classify_transforms 严格对齐
        BGR→RGB → Resize(短边224保持比例) → CenterCrop(224) → /255.0 → CHW → batch"""
        img = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w = img.shape[:2]
        # Resize: 短边缩放到224，保持宽高比（与 T.Resize(224) 一致）
        short, long = (w, h) if w < h else (h, w)
        new_short = 224
        new_long = round(long * 224.0 / short)  # round 避免浮点精度截断
        new_w, new_h = (new_short, new_long) if w < h else (new_long, new_short)
        img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
        # CenterCrop: 从中心裁切 224×224（与 T.CenterCrop(224) 一致）
        top = (new_h - 224) // 2
        left = (new_w - 224) // 2
        img = img[top:top + 224, left:left + 224]
        # ToTensor: 归一化到 [0,1], HWC→CHW
        img = img.astype(np.float32) / 255.0
        img = np.transpose(img, (2, 0, 1))
        img = np.expand_dims(img, axis=0)
        return img

    def predict(self, image: np.ndarray) -> dict:
        """推理并返回结果"""
        import time
        start = time.perf_counter()
        input_tensor = self.preprocess(image)
        output = self.session.run([self.output_name], {self.input_name: input_tensor})
        elapsed_ms = (time.perf_counter() - start) * 1000

        probs = output[0][0]
        class_id = int(np.argmax(probs))
        confidence = float(probs[class_id])

        return {
            "class_id": class_id,
            "confidence": confidence,
            "probs": probs.tolist(),
            "inference_time_ms": round(elapsed_ms, 1),
        }
