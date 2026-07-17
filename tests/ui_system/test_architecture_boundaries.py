import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
UI_SYSTEM = ROOT / "src" / "ui_system"
FORBIDDEN_ROOTS = {"ui", "services", "camera", "database", "runtime", "security"}


def imported_roots(node):
    if isinstance(node, ast.Import):
        return {alias.name.split(".", 1)[0] for alias in node.names}
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
        return {node.module.split(".", 1)[0]}
    return set()


def test_ui_system_has_no_application_or_business_dependencies():
    violations = []
    for path in sorted(UI_SYSTEM.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            forbidden = imported_roots(node) & FORBIDDEN_ROOTS
            if forbidden:
                violations.append(
                    f"{path.relative_to(ROOT)}:{node.lineno}: {sorted(forbidden)}"
                )
    assert violations == []
