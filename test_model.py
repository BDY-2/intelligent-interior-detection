"""用 Ultralytics 官方库验证 ONNX 模型"""
import sys, os
from ultralytics import YOLO

model = YOLO("models/best.onnx", task="classify")

for folder, expected in [("offset", 0), ("standard", 1)]:
    print(f"\n=== {folder} (expect class {expected}) ===")
    imgs = sorted([
        f for f in os.listdir(folder)
        if f.lower().endswith((".jpg", ".png", ".jpeg", ".bmp"))
    ])[:5]
    correct = 0
    for fname in imgs:
        path = os.path.join(folder, fname)
        results = model(path, verbose=False)
        probs = results[0].probs.data.cpu().numpy()
        pred = int(probs.argmax())
        ok = pred == expected
        if ok:
            correct += 1
        print(f"  [{'OK' if ok else 'WRONG'}] {fname[:35]} probs={probs} pred={pred}")
    print(f"  Accuracy: {correct}/5")
