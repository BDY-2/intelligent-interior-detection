def test_mcp_server_has_no_stale_project_path_or_plaintext_secret(project_root):
    source = (project_root / "mcp_server.py").read_text(encoding="utf-8")
    assert "intelligent-interior-detection-master" not in source
    assert 'config", "api_key.json' not in source


def test_mcp_statistics_do_not_assume_class_id_semantics(project_root):
    source = (project_root / "mcp_server.py").read_text(encoding="utf-8")
    assert "WHEN class_id = 1" not in source
    assert "WHEN class_id = 0" not in source
