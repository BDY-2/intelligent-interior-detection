import subprocess
import sys


def test_main_imports_without_starting_event_loop(project_root):
    result = subprocess.run(
        [sys.executable, "-c", "import main; assert callable(main.main)"],
        cwd=project_root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
