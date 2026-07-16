from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import psutil

from camera.camera_types import CameraSettings
from camera.mock_camera import MockCamera


def ensure_source(source: Path, temporary: Path) -> Path:
    import cv2
    import numpy as np

    if source.is_dir() and any(source.glob("*.png")): return source
    temporary.mkdir(parents=True, exist_ok=True)
    for index, value in enumerate((30, 110, 220)):
        cv2.imwrite(str(temporary / f"frame-{index}.png"), np.full((480, 640, 3), value, np.uint8))
    return temporary


def is_report_healthy(report: dict) -> bool:
    return (
        not report["errors"]
        and report["end_threads"] <= report["start_threads"] + 1
        and report["rss_growth_percent"] <= 10.0
    )


def main(argv=None):
    parser = argparse.ArgumentParser(); parser.add_argument("--source", type=Path, required=True); parser.add_argument("--minutes", type=float, default=30); parser.add_argument("--cycle-count", type=int, default=20); parser.add_argument("--report", type=Path, required=True); args = parser.parse_args(argv)
    # ONNX Runtime must load before OpenCV on this Windows distribution to avoid
    # a native DLL initialization conflict.
    from inference_engine import InferenceEngine

    process = psutil.Process(); start_threads = threading.active_count(); frames = inferences = 0; errors = []; started_at = time.monotonic()
    with tempfile.TemporaryDirectory() as temp:
        source = ensure_source(args.source, Path(temp))
        for _ in range(args.cycle_count):
            camera = MockCamera(source); camera.configure(CameraSettings(mock_fps=60)); camera.open("mock-folder"); camera.start_grabbing(); camera.read_frame(1000); camera.stop_grabbing(); camera.close()
        camera = MockCamera(source); camera.configure(CameraSettings(mock_fps=60)); camera.open("mock-folder"); camera.start_grabbing(); engine = InferenceEngine(str(ROOT / "models" / "best.onnx"))
        warm_frame = camera.read_frame(1000); engine.predict(warm_frame.image)
        start_rss = process.memory_info().rss; peak_rss = start_rss
        deadline = time.monotonic() + args.minutes * 60; next_inference = 0.0
        try:
            while time.monotonic() < deadline:
                frame = camera.read_frame(1000); frames += 1; now = time.monotonic()
                if now >= next_inference: engine.predict(frame.image); inferences += 1; next_inference = now + 1.0
                peak_rss = max(peak_rss, process.memory_info().rss)
        except Exception as exc: errors.append(str(exc))
        finally: camera.stop_grabbing(); camera.close()
    end_rss = process.memory_info().rss; report = {"requested_minutes": args.minutes, "elapsed_seconds": round(time.monotonic() - started_at, 2), "elapsed_complete": not errors, "frames": frames, "inferences": inferences, "cycle_count": args.cycle_count, "start_threads": start_threads, "end_threads": threading.active_count(), "start_rss": start_rss, "end_rss": end_rss, "peak_rss": peak_rss, "rss_growth_percent": round((end_rss-start_rss)/max(start_rss,1)*100,2), "errors": errors}
    args.report.parent.mkdir(parents=True, exist_ok=True); args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"); print(json.dumps(report, ensure_ascii=False)); return 0 if is_report_healthy(report) else 1


if __name__ == "__main__": raise SystemExit(main())
