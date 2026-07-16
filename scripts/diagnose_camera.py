from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from camera.camera_errors import CameraConnectionError, CameraDependencyError, CameraDeviceNotFound, CameraFrameError, CameraTimeoutError
from camera.camera_types import CameraSettings
from camera.hikrobot_camera import HikrobotCamera


def exit_code_for_error(error: Exception) -> int:
    if isinstance(error, CameraDependencyError): return 2
    if isinstance(error, CameraDeviceNotFound): return 3
    if isinstance(error, CameraConnectionError): return 4
    if isinstance(error, (CameraFrameError, CameraTimeoutError)): return 5
    return 5


def main(argv=None):
    parser = argparse.ArgumentParser(description="HIKROBOT camera diagnostics")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--device")
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--duration", type=float, default=0)
    args = parser.parse_args(argv)
    camera = HikrobotCamera()
    try:
        devices = camera.enumerate_devices()
        if args.list or not args.device:
            print(json.dumps([device.__dict__ for device in devices], ensure_ascii=False, default=str, indent=2))
            return 0 if devices else 3
        if not any(args.device in {device.id, device.serial_number, device.ip_address} for device in devices):
            print(f"未找到设备：{args.device}", file=sys.stderr); return 3
        camera.configure(CameraSettings())
        camera.open(args.device); camera.start_grabbing()
        started = time.monotonic(); frames = 0; timeouts = 0; last = None
        target = max(args.duration, 0.1 if args.capture else 0)
        while time.monotonic() - started < target:
            try: last = camera.read_frame(1000); frames += 1
            except Exception as exc:
                if getattr(exc, "code", "") == "MVS_TIMEOUT": timeouts += 1; continue
                raise
        if args.capture and last is not None:
            import cv2
            args.capture.parent.mkdir(parents=True, exist_ok=True)
            if not cv2.imwrite(str(args.capture), last.image): raise RuntimeError("保存图片失败")
        elapsed = max(time.monotonic() - started, .001)
        print(json.dumps({"device": args.device, "frames": frames, "fps": round(frames/elapsed,2), "timeouts": timeouts, "capture": str(args.capture or "")}, ensure_ascii=False))
        return 0
    except CameraDependencyError as exc:
        print(f"[{exc.code}] {exc.message}\n{exc.recovery}", file=sys.stderr); return 2
    except CameraDeviceNotFound as exc:
        print(exc, file=sys.stderr); return 3
    except CameraConnectionError as exc:
        print(f"[{exc.code}] {exc.message}\n{exc.recovery}", file=sys.stderr); return 4
    except (CameraFrameError, CameraTimeoutError) as exc:
        print(f"[{exc.code}] {exc.message}\n{exc.recovery}", file=sys.stderr); return 5
    except Exception as exc:
        print(f"相机诊断失败：{exc}", file=sys.stderr); return 5
    finally:
        try: camera.stop_grabbing()
        finally: camera.close()


if __name__ == "__main__": raise SystemExit(main())
