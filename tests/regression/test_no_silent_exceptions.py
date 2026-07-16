import ast


def test_source_has_no_silent_exception_handlers(project_root):
    violations = []
    for path in (project_root / "src").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.body and all(isinstance(item, ast.Pass) for item in node.body):
                violations.append(f"{path.relative_to(project_root)}:{node.lineno}")
    assert violations == []
