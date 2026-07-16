from __future__ import annotations

import hashlib
import importlib
import os
from dataclasses import dataclass
from pathlib import Path

from .paths import RuntimePaths


MODEL_SHA256 = "C0E23A5D5987D2E484B79284F4551979639E77C86ACC6051F5B0F8CA919B62FB"
REQUIRED_MODULES = (
    "onnxruntime",
    "cv2",
    "numpy",
    "PyQt5",
    "openai",
    "requests",
    "chromadb",
    "openpyxl",
    "bcrypt",
    "keyring",
    "mcp",
)


@dataclass(frozen=True)
class PreflightIssue:
    code: str
    message: str
    recovery: str


@dataclass(frozen=True)
class PreflightReport:
    errors: tuple[PreflightIssue, ...] = ()
    warnings: tuple[PreflightIssue, ...] = ()

    @property
    def ok(self) -> bool:
        return not self.errors

    def format_for_user(self) -> str:
        sections = []
        for issue in self.errors:
            sections.append(f"[{issue.code}] {issue.message}\n处理方法：{issue.recovery}")
        return "\n\n".join(sections)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def find_mvs_sdk() -> Path | None:
    candidates: list[Path] = []
    env_path = os.environ.get("MVCAM_COMMON_RUNENV")
    if env_path:
        candidates.append(Path(env_path))
    candidates.extend(
        [
            Path(r"C:\Program Files (x86)\MVS\Development\Samples\Python"),
            Path(r"C:\Program Files (x86)\Common Files\MVS\Runtime\Win64_x64"),
            Path(r"C:\Program Files\MVS\Development\Samples\Python"),
        ]
    )
    return next((path for path in candidates if path.exists()), None)


def run_preflight(
    paths: RuntimePaths,
    mode: str = "base",
    *,
    check_imports: bool = True,
) -> PreflightReport:
    if mode not in {"base", "hikrobot"}:
        raise ValueError(f"Unsupported preflight mode: {mode}")

    errors: list[PreflightIssue] = []
    if check_imports:
        for module_name in REQUIRED_MODULES:
            try:
                importlib.import_module(module_name)
            except Exception as exc:
                errors.append(
                    PreflightIssue(
                        "DEPENDENCY_MISSING",
                        f"必需依赖 {module_name} 无法加载：{exc}",
                        r"运行 D:\python\python.exe -m pip install -r requirements.txt",
                    )
                )

    if not paths.model_path.is_file():
        errors.append(
            PreflightIssue(
                "MODEL_MISSING",
                f"模型文件不存在：{paths.model_path}",
                "将已验收的 best.onnx 放入 models 目录后重新启动",
            )
        )
    elif _sha256(paths.model_path) != MODEL_SHA256:
        errors.append(
            PreflightIssue(
                "MODEL_HASH_MISMATCH",
                "模型文件与 v0.3 验收基线不一致",
                f"使用 SHA-256 为 {MODEL_SHA256} 的 best.onnx",
            )
        )

    if mode == "hikrobot" and find_mvs_sdk() is None:
        errors.append(
            PreflightIssue(
                "MVS_MISSING",
                "未检测到海康 MVS SDK",
                "安装 HIKROBOT MVS 后重启；安装前仍可使用图片和模拟相机模式",
            )
        )
    return PreflightReport(tuple(errors))
