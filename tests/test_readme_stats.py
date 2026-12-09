"""The README's figures are the store's own counts (tools/readme_stats.py writes them; this fails if they drift)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_readme_figures_match_store():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "readme_stats.py"), "--check"],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
