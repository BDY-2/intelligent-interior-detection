from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RuntimePaths:
    root: Path
    config_dir: Path
    data_dir: Path
    model_path: Path
    logs_dir: Path

    @classmethod
    def from_root(cls, root: str | Path) -> "RuntimePaths":
        resolved = Path(root).resolve()
        return cls(
            root=resolved,
            config_dir=resolved / "config",
            data_dir=resolved / "data",
            model_path=resolved / "models" / "best.onnx",
            logs_dir=resolved / "logs",
        )
