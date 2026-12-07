"""Every command in README.md gives the output recorded in docs/expected/ (tools/expected_outputs.py).

Runs on the committed store, and in CI also on the store rebuilt from the CSVs ($PLAYABLE_STORE): the documented
answers must come out of both. `relate query` commands are skipped without the relate CLI.
"""
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from expected_outputs import OUT, README, commands, relate_bin, render, run, slug  # noqa: E402

STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
pytestmark = pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")
CMDS = commands()


def test_every_readme_command_has_one_expected_file():
    assert len(CMDS) >= 8
    want = {slug(i, c) for i, c in enumerate(CMDS, 1)}
    have = {p.name for p in OUT.glob("*.txt")}
    assert want == have, "rerun: python tools/expected_outputs.py --write"


@pytest.mark.parametrize("i, cmd", list(enumerate(CMDS, 1)), ids=[slug(i, c)[:40] for i, c in enumerate(CMDS, 1)])
def test_readme_command_output(i, cmd):
    if cmd.startswith("relate ") and not relate_bin():
        pytest.skip("no relate CLI")
    expected = (OUT / slug(i, cmd)).read_text(encoding="utf-8")
    assert render(cmd, run(cmd, STORE)) == expected


def test_readme_shown_output_is_real():
    """The README's own `$ playable ...` block: every output line it shows is in the command's real output."""
    text = README.read_text(encoding="utf-8")
    blocks = re.findall(r"```\n\$ (playable [^\n]+)\n(.*?)```", text, re.S)
    assert blocks
    for cmd, shown in blocks:
        real = run(cmd, STORE).splitlines()
        for line in shown.splitlines():
            assert line.rstrip() in real, (cmd, line)
