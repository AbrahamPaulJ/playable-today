"""The README's commands and their expected output, in docs/expected/, so the docs cannot drift from the code.

    python -I tools/expected_outputs.py            # print each command and its output
    python -I tools/expected_outputs.py --write    # rewrite docs/expected/*.txt
    python -I tools/expected_outputs.py --check    # fail if any output differs (tests/test_expected.py does this)

Every `playable ...` and `relate query ...` command in README.md (in its bash blocks, and inline in backticks) is run
from the repo root exactly as written: `playable` as `python -m playable.cli`, `relate` as the relate CLI, `< file` as
stdin. Commands that do not give a date run as of PINNED ($PLAYABLE_ASOF), so the files stay true while the nightly
job adds later joins and leaves (an edge dated after the pinned day never changes the answer for that day).
Relate's per-run `timings:` and `planCache:` lines are left out. One file per command: `$ <command>` then its output.
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
OUT = ROOT / "docs" / "expected"
STORE = ROOT / "data" / "playable.rl"
PINNED = "2026-12-07"


def relate_bin() -> str | None:
    for c in (os.environ.get("RELATE_BIN"), shutil.which("relate"), str(Path.home() / ".local" / "bin" / "relate.exe"),
              str(Path.home() / ".local" / "bin" / "relate")):
        if c and Path(c).exists():
            return c
    return None


def commands(readme: str | None = None) -> list[str]:
    """The README's runnable commands, in order: lines of ```bash blocks that start with `playable ` or
    `relate query `, without a trailing `# comment`, and inline `relate query ...` spans in backticks."""
    text = readme if readme is not None else README.read_text(encoding="utf-8")
    found: list[tuple[int, str]] = []
    for m in re.finditer(r"```bash\n(.*?)```", text, re.S):
        for line in m.group(1).splitlines():
            line = line.strip()
            if line.startswith(("playable ", "relate query ")):
                cmd = re.sub(r"\s+#[^'\"]*$", "", line).strip()
                found.append((m.start() + m.group(0).index(line), cmd))
    for m in re.finditer(r"`(relate query [^`]+)`", text):
        found.append((m.start(), " ".join(m.group(1).split())))
    seen, out = set(), []
    for _, cmd in sorted(found):
        norm = " ".join(cmd.split())
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def slug(i: int, cmd: str) -> str:
    words = re.sub(r"[^a-z0-9]+", "-", cmd.lower().replace("data/playable.rl", "").replace("--database", "")
                   .replace("--read-only", "").replace("--param", "")).strip("-")
    return f"{i:02d}-{words[:60].rstrip('-')}.txt"


def run(cmd: str, store: Path = STORE) -> str:
    """Run one README command from the repo root; its output as the file records it."""
    args = shlex.split(cmd)
    stdin = None
    if "<" in args:
        k = args.index("<")
        stdin = (ROOT / args[k + 1]).read_text(encoding="utf-8")
        args = args[:k] + args[k + 2:]
    if args[0] == "playable":
        args = [sys.executable, "-m", "playable.cli", *args[1:], "--store", str(store)]
    elif args[0] == "relate":
        exe = relate_bin()
        if not exe:
            raise FileNotFoundError("no relate CLI")
        args = [exe, *[str(store) if a == "data/playable.rl" else a for a in args[1:]]]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PLAYABLE_ASOF": PINNED}
    p = subprocess.run(args, input=stdin, capture_output=True, text=True, encoding="utf-8", cwd=ROOT, env=env,
                       timeout=300)
    out = p.stdout.replace("\r\n", "\n")
    out = re.split(r"(?m)^timings:$", out)[0]  # relate query: per-run timings and plan cache, not the answer
    lines = [l.rstrip() for l in out.rstrip("\n").splitlines()]
    if p.returncode:
        lines += [f"[exit {p.returncode}]"] + [l.rstrip() for l in p.stderr.splitlines()]
    return "\n".join(lines)


def render(cmd: str, output: str) -> str:
    return f"$ {cmd}\n{output}\n"


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    cmds = commands()
    want = {slug(i, c): c for i, c in enumerate(cmds, 1)}
    if "--write" in sys.argv:
        OUT.mkdir(parents=True, exist_ok=True)
        for old in OUT.glob("*.txt"):
            if old.name not in want:
                old.unlink()
        for name, cmd in want.items():
            (OUT / name).write_text(render(cmd, run(cmd)), encoding="utf-8", newline="\n")
            print(f"wrote docs/expected/{name}")
        return 0
    bad = 0
    for name, cmd in want.items():
        text = render(cmd, run(cmd))
        if "--check" in sys.argv:
            ok = (OUT / name).exists() and (OUT / name).read_text(encoding="utf-8") == text
            bad += not ok
            print(("ok    " if ok else "DIFFERS ") + name)
        else:
            print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
