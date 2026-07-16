from pathlib import Path

from runtime.paths import RuntimePaths
from runtime.preflight import MODEL_SHA256, REQUIRED_MODULES, run_preflight


def _create_model(root: Path, data: bytes = b"model") -> RuntimePaths:
    (root / "models").mkdir(parents=True)
    (root / "models" / "best.onnx").write_bytes(data)
    return RuntimePaths.from_root(root)


def test_base_preflight_rejects_missing_model(tmp_path):
    report = run_preflight(RuntimePaths.from_root(tmp_path), check_imports=False)
    assert not report.ok
    assert any(issue.code == "MODEL_MISSING" for issue in report.errors)


def test_base_preflight_includes_mcp_runtime():
    assert "mcp" in REQUIRED_MODULES


def test_base_preflight_reports_hash_mismatch(tmp_path):
    report = run_preflight(_create_model(tmp_path), check_imports=False)
    issue = next(issue for issue in report.errors if issue.code == "MODEL_HASH_MISMATCH")
    assert MODEL_SHA256 in issue.recovery


def test_base_preflight_does_not_require_mvs(tmp_path, monkeypatch):
    paths = _create_model(tmp_path)
    monkeypatch.setattr("runtime.preflight._sha256", lambda _: MODEL_SHA256)
    report = run_preflight(paths, mode="base", check_imports=False)
    assert report.ok
    assert all(issue.code != "MVS_MISSING" for issue in report.errors)


def test_hikrobot_preflight_explains_mvs_installation(tmp_path, monkeypatch):
    paths = _create_model(tmp_path)
    monkeypatch.setattr("runtime.preflight._sha256", lambda _: MODEL_SHA256)
    monkeypatch.setattr("runtime.preflight.find_mvs_sdk", lambda: None)
    report = run_preflight(paths, mode="hikrobot", check_imports=False)
    issue = next(issue for issue in report.errors if issue.code == "MVS_MISSING")
    assert "MVS" in issue.recovery
