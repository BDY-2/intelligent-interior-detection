from scripts.capture_ui_baseline import CAPTURE_PAGES, parse_size


def test_capture_matrix_covers_every_admin_workspace():
    assert CAPTURE_PAGES == (
        "detection",
        "data",
        "statistics",
        "users",
        "ai",
        "knowledge",
    )
    assert parse_size("1366x768") == (1366, 768)
    assert parse_size("1920x1080") == (1920, 1080)
