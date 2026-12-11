"""Every number in the README's "For judges" section is rebuilt from its result file (tools/check_claims.py)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_every_claim_in_the_readme_matches_its_result_file():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "check_claims.py"), "--check"],
                       capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
