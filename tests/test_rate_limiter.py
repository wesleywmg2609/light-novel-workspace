import subprocess
import sys

from scripts.utils.locking import lock


def test_download_lock_is_cross_process(tmp_path):
    path = tmp_path / "downloads.lock"
    probe = """from pathlib import Path
import sys
from scripts.utils.locking import lock
try:
    with lock(Path(sys.argv[1])):
        pass
except ValueError:
    sys.exit(15)
"""
    with lock(path):
        assert subprocess.run([sys.executable, "-c", probe, str(path)], check=False).returncode == 15
    assert subprocess.run([sys.executable, "-c", probe, str(path)], check=False).returncode == 0
