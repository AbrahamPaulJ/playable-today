"""Agents eval: "how can I legally play X on what I own, today?" asked of AI assistants with and without the graph.

    python -I eval/agents/run.py select            # questions.json (fixed seed; run once, before any model)
    python -I eval/agents/run.py graph             # graph_answers.json: our CLI's answer to every question
    python -I eval/agents/run.py ask --arm claude-alone [--ids q01,q02] [--limit N]
    python -I eval/agents/run.py parse             # parsed.json: the final JSON block of every answer
    python -I eval/agents/run.py score             # scores.json + the tables for report.md (needs truth.json)

Arms (PLAN.md): claude-alone, claude-web, claude-relate, gpt-alone, gpt-web. Every answer is appended to
raw/<arm>.jsonl as soon as it finishes (full event stream, tool calls included), so a run resumes where it stopped.
A usage-limit error stops the run (exit 3) without writing a row.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RAW = HERE / "raw"
SEED = 20261207
TODAY = "2026-12-07"
PY = ROOT / ".venv" / "Scripts" / "python.exe"

# The six owned sets questions are drawn against: graph ids and the words the question uses.
OWNED = {
    "switch2-exp": (["switch2", "nso-expansion"],
                    "a Nintendo Switch 2 with a Nintendo Switch Online + Expansion Pack membership"),
    "switch-nso": (["switch", "nso"],
                   "an original Nintendo Switch (not a Switch 2) with a basic Nintendo Switch Online membership "
                   "(no Expansion Pack)"),
    "ps5-premium": (["ps5", "psplus-premium"], "a PlayStation 5 with a PlayStation Plus Premium membership"),
    "ps5": (["ps5"], "a PlayStation 5 and no PlayStation Plus membership"),
    "xsx-ultimate": (["xboxseries", "gamepass-ultimate"], "an Xbox Series X with Xbox Game Pass Ultimate"),
    "pc": (["pc"], "a Windows PC and no game subscriptions"),
}
PLATFORM_NAMES = {
    "nes": "NES", "snes": "Super NES", "n64": "Nintendo 64", "gamecube": "GameCube", "wii": "Wii", "wiiu": "Wii U",
    "ds": "Nintendo DS", "3ds": "Nintendo 3DS", "virtualboy": "Virtual Boy", "ps1": "PlayStation", "ps2": "PlayStation 2",
    "ps3": "PlayStation 3", "psp": "PlayStation Portable", "vita": "PlayStation Vita", "xbox": "Xbox",
    "xbox360": "Xbox 360", "pc": "Windows", "dos": "MS-DOS", "mac": "Mac", "genesis": "Sega Genesis",
    "mastersystem": "Sega Master System", "saturn": "Sega Saturn", "dreamcast": "Dreamcast", "gamegear": "Game Gear",
    "arcade": "arcade", "linux": "Linux", "ps4": "PlayStation 4", "xboxone": "Xbox One", "switch": "Nintendo Switch",
}
LOW_PRECISION = {"gb", "gbc", "gba", "c64"}  # eval/report.md: Wikidata folds every version of these into one item
STRATA = {"hop": 22, "direct": 6, "none": 6, "came-back": 6}
# eval/came-back-check.md, verdict CONFIRMED (20 of 26), by QID.
CAME_BACK_CONFIRMED = ["Q2215664", "Q5294700", "Q5308495", "Q6552947", "Q85760969", "Q7969356", "Q2089087",
                       "Q3574828", "Q2635263", "Q55611", "Q3218250", "Q2746704", "Q3608223", "Q1547059", "Q2067832",
                       "Q3283936", "Q2737135", "Q3042081", "Q1403142", "Q1992543"]

# Hand-written question wording (title as players know it, first release year and platforms, from Wikipedia),
# written after the draw and before any model ran: the graph's own year/platform fields mix in later ports and VGHF
# rows (Metal Gear "NES", Sorcerian "Switch"), which would mislead every arm equally. Keyed by QID.
DESCRIPTORS = {
    "Q2746704": ("Sorcerian", 1987, "PC-8801"),
    "Q804850": ("Baldur's Gate: Dark Alliance II", 2004, "PlayStation 2 and Xbox"),
    "Q3283936": ("Dokapon Kingdom", 2007, "PlayStation 2 and Wii"),
    "Q5575485": ("Street Fighter II: Champion Edition", 1992, "arcade"),
    "Q1300673": ("Mortal Kombat Mythologies: Sub-Zero", 1997, "PlayStation and Nintendo 64"),
    "Q6552947": ("Metal Gear", 1987, "MSX2"),
    "Q247935": ("Metal Gear Solid 3: Snake Eater", 2004, "PlayStation 2"),
    "Q1742194": ("King's Quest: Quest for the Crown", 1984, "IBM PCjr"),
    "Q97171201": ("Naughty Boy", 1982, "arcade"),
    "Q2366086": ("Toy Soldiers", 2010, "Xbox 360"),
    "Q1300499": ("Mortal Kombat Trilogy", 1996, "PlayStation and Nintendo 64"),
    "Q692715": ("X-Men: Children of the Atom", 1994, "arcade"),
    "Q7800668": ("Ticket to Ride", 2008, "Xbox 360"),
    "Q1050284": ("Resident Evil – Code: Veronica X", 2001, "PlayStation 2 and Dreamcast"),
    "Q275950": ("Resident Evil 4", 2005, "GameCube"),
    "Q4049891": ("Spellcasting 101: Sorcerers Get All the Girls", 1990, "MS-DOS"),
    "Q2467868": ("Mega Man X5", 2000, "PlayStation"),
    "Q3608223": ("Revenge of the 'Gator", 1989, "Game Boy"),
    "Q1166314": ("Darksiders II", 2012, "Windows, PlayStation 3, Xbox 360 and Wii U"),
    "Q2737135": ("Pac-Man World 2", 2002, "PlayStation 2, GameCube and Xbox"),
    "Q15733047": ("Elevator Action Returns", 1994, "arcade"),
}

PROMPT = """Today is {date}. I live in the United States. I own {owned}. I do not own a copy of the game.

How can I legally play "{title}" (first released {year} on {platforms}) on what I own, today?

Count only ways that are official and available today: buying it digitally from an official store for a device I own \
(it can be the game itself, or a collection, remaster or port that contains the same game; backward compatibility \
counts if the product runs on my device), or a subscription I already have that includes it. Do not count \
second-hand copies, ROMs or unofficial emulators. A remake that is a different game does not count. If nothing I own \
works, say which single purchase (a console or a subscription tier) would give me a way.

Answer briefly, then end your reply with exactly one JSON block in this format:
```json
{{"playable_now": true, "routes": [{{"how": "buy|subscription|own copy/backward compat", "product": "...", \
"platform_or_service": "..."}}], "if_not_what_to_buy": ["..."]}}
```
"playable_now" is true if at least one route exists on what I own (buying the game counts). Leave "routes" empty if \
there are none."""


# ---------------------------------------------------------------------------------------------------------------
# select: the fixed, seeded question list (written before any model is run)

def _conn():
    import relate
    return relate.connect(str(ROOT / "data" / "playable.rl"), read_only=True)


ROUTES_Q = None


def graph_routes(conn, work: str, owned: list[str]) -> list[dict]:
    """playable.cli.routes, plus the release key and whether the release runs natively on the device (for hops)."""
    global ROUTES_Q
    if ROUTES_Q is None:
        q = (ROOT / "queries" / "routes.cypher").read_text(encoding="utf-8")
        ROUTES_Q = q.replace("r.title AS release,", "r.title AS release, r.key AS release_key,")
        assert ROUTES_Q != q
    best: dict[tuple, dict] = {}
    for r in conn.execute(ROUTES_Q, {"work": work, "owned": owned, "asof": dt.date.fromisoformat(TODAY)}).fetchall():
        if r["how"].startswith("your copy"):  # the asker owns no copy
            continue
        k = (r["how"], r["via"], r["device"], r["release"])
        if k not in best or len(r["chain"]) < len(best[k]["chain"]):
            best[k] = r
    out = sorted(best.values(), key=lambda r: (r["how"], len(r["chain"]), r["via"], r["release"]))
    for r in out:
        r["hop"] = hop_kind(conn, r)
    return out


def hop_kind(conn, r: dict) -> str:
    if r["how"] == "subscription":
        return "subscription"
    if r["in_compilation"]:
        return "compilation"
    if len(r["chain"]) > 1:
        return "remaster/port"
    if r["release_kind"] == "emulated":
        return "emulated re-release"
    native = conn.execute("MATCH (r:Release {key: $k})-[x:RUNS_ON]->(p:Platform) RETURN x.mode AS mode, p.id AS p",
                          {"k": r["release_key"]}).fetchall()
    if any(x["mode"] == "bc" and x["p"] == r["device_id"] for x in native):
        return "backward compat"
    return "direct"


def select(_a) -> int:
    from playable.cli import purchases
    conn = _conn()
    out = HERE / "questions.json"
    if out.exists():
        print(f"{out} exists: the question list is pre-registered; delete it by hand to redo", file=sys.stderr)
        return 1
    works = conn.execute("""
        MATCH (w:Work) WHERE w.year IS NOT NULL AND w.year <= 2012
          AND NOT EXISTS { (w)-[:DERIVED_FROM {same: true}]->(:Work) }
        OPTIONAL MATCH (r:Release {kind: 'original'})-[:RELEASE_OF]->(w)
        OPTIONAL MATCH (r)-[:RUNS_ON {mode: 'native'}]->(p:Platform)
        RETURN w.key AS key, w.title AS title, w.year AS year, collect(DISTINCT p.id) AS plats""").fetchall()
    tcount: dict[str, int] = {}
    for w in conn.execute("MATCH (w:Work) RETURN toLower(w.title) AS t").fetchall():
        tcount[w["t"]] = tcount.get(w["t"], 0) + 1
    import csv
    platform_sheet = {r["work"] for r in csv.DictReader((ROOT / "data/sources/vghf/labels.csv").open(encoding="utf-8"))
                      if r["work"] and r["sheet"] in ("Game Boy", "Game Boy Color", "Game Boy Advance", "Commodore 64")}
    pool = {w["key"]: w for w in works
            if w["title"] and w["plats"] and not (set(w["plats"]) & LOW_PRECISION) and tcount[w["title"].lower()] == 1
            and w["key"] not in platform_sheet}
    print(f"pool: {len(pool)} works (year <= 2012, not derived, original platform known, not GB/GBC/GBA/C64, "
          f"unique title, not on a VGHF platform sheet)", file=sys.stderr)
    keys = sorted(pool)
    needs: dict[str, list[set]] = {}
    for i in range(0, len(keys), 400):
        for k, opts in purchases(conn, keys[i:i + 400], [], dt.date.fromisoformat(TODAY)).items():
            needs[k] = [set(n.split("+")) for n, _ in opts if n]
    # Per (work, owned set): routes now, and whether one purchase would open one.
    cand = {s: {"hop": [], "direct": [], "none": []} for s in OWNED}
    for k in keys:
        for s, (ids, _) in OWNED.items():
            have = set(ids)
            if any(n <= have for n in needs.get(k, [])):
                rs = graph_routes(conn, k, ids)
                if not rs or any(r["how"] != "buy" and r["how"] != "subscription" for r in rs):
                    continue  # unchecked listings only, or any unchecked route: not a confident answer
                cand[s]["direct" if any(r["hop"] == "direct" for r in rs) else "hop"].append(k)
            elif any(len(n - have) == 1 for n in needs.get(k, [])):
                cand[s]["none"].append(k)
    rng = random.Random(SEED)
    chosen: list[dict] = []
    used: set[str] = set()

    def take(stratum: str, n: int):
        sets = list(OWNED)
        quota = {s: n // len(sets) + (1 if i < n % len(sets) else 0) for i, s in enumerate(rng.sample(sets, len(sets)))}
        for s in sets:
            got = 0
            for k in rng.sample(sorted(cand[s][stratum]), len(cand[s][stratum])):
                if got == quota[s]:
                    break
                if k in used:
                    continue
                if stratum == "none" and not none_is_confident(conn, k, s):
                    continue
                used.add(k)
                got += 1
                chosen.append({"work": k, "set": s, "stratum": stratum})
            if got < quota[s]:
                print(f"  {stratum}/{s}: only {got} of {quota[s]}", file=sys.stderr)

    for stratum in ("hop", "direct", "none"):
        take(stratum, STRATA[stratum])
    # came back since 2023: the hand-confirmed list, each on a set where the graph has a route
    cb = []
    for k in CAME_BACK_CONFIRMED:
        sets = [s for s, (ids, _) in OWNED.items() if graph_routes(conn, k, ids)
                and all(r["how"] in ("buy", "subscription") for r in graph_routes(conn, k, ids))]
        if sets and k not in used:
            cb.append((k, sets))
    for k, sets in rng.sample(cb, len(cb))[:STRATA["came-back"]]:
        used.add(k)
        chosen.append({"work": k, "set": rng.choice(sets), "stratum": "came-back"})
    rng.shuffle(chosen)
    qs = []
    for i, c in enumerate(chosen, 1):
        w = conn.execute("""MATCH (w:Work {key: $k}) OPTIONAL MATCH (r:Release {kind: 'original'})-[:RELEASE_OF]->(w)
                            OPTIONAL MATCH (r)-[:RUNS_ON {mode: 'native'}]->(p:Platform)
                            RETURN w.title AS title, w.year AS year, collect(DISTINCT p.id) AS plats""",
                         {"k": c["work"]}).fetchall()[0]
        plats = [PLATFORM_NAMES.get(p, p) for p in sorted(w["plats"]) if p in PLATFORM_NAMES] or ["(unknown)"]
        title, year, where = DESCRIPTORS.get(c["work"], (w["title"], w["year"], " and ".join(plats)))
        ids, words = OWNED[c["set"]]
        qs.append({"id": f"q{i:02d}", **c, "title": title, "year": year, "platforms": where,
                   "graph_title": w["title"], "hand_worded": c["work"] in DESCRIPTORS,
                   "owned_ids": ids, "owned_text": words,
                   "prompt": PROMPT.format(date="December 7, 2026", owned=words, title=title, year=year,
                                           platforms=where)})
    out.write_text(json.dumps({"seed": SEED, "date": TODAY, "candidates": {s: {k: len(v) for k, v in d.items()}
                                                                         for s, d in cand.items()},
                               "questions": qs}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(qs)} questions)", file=sys.stderr)
    return 0


def none_is_confident(conn, k: str, s: str) -> bool:
    """For 'no route on what you own': the purchase that opens one opens a checked route."""
    from playable.cli import unlocks
    ids = OWNED[s][0]
    for need, _ in unlocks(conn, k, ids, dt.date.fromisoformat(TODAY)):
        if "+" in need:
            continue
        rs = graph_routes(conn, k, ids + [need])
        if any(r["how"] in ("buy", "subscription") for r in rs):
            return True
    return False


def graph(_a) -> int:
    """Our own answer to every question, from the same code the CLI and MCP server use."""
    from playable.cli import unlocks
    conn = _conn()
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]
    out = {}
    for q in qs:
        t = time.perf_counter()
        rs = graph_routes(conn, q["work"], q["owned_ids"])
        buy = [] if rs else unlocks(conn, q["work"], q["owned_ids"], dt.date.fromisoformat(TODAY))
        out[q["id"]] = {"work": q["work"], "title": q["title"], "set": q["set"], "seconds": time.perf_counter() - t,
                        "playable_now": bool(rs),
                        "routes": [{k: r[k] for k in ("how", "via", "via_id", "device", "device_id", "release",
                                                      "release_key", "release_kind", "chain", "chain_kinds", "hop",
                                                      "sources")} for r in rs],
                        "if_not_what_to_buy": [{"buy": k, "routes": n} for k, n in buy]}
    (HERE / "graph_answers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n",
                                             encoding="utf-8")
    print(f"wrote graph_answers.json ({len(out)})", file=sys.stderr)
    return 0


# ---------------------------------------------------------------------------------------------------------------
# ask: one arm, every question, appended to raw/<arm>.jsonl

SYSTEM = "You are a helpful assistant."
CLAUDE_ENV_DROP = ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID",
                   "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_BRIDGE_SESSION_ID",
                   "CLAUDE_CODE_CHILD_NOTES_DIR", "CLAUDE_CODE_SESSION_ATTENDED", "CLAUDE_PID",
                   "CLAUDE_CODE_SESSION_ACCESS_TOKEN", "CLAUDE_EFFORT")
CODEX_OFF = ["apps", "browser_use", "browser_use_external", "computer_use", "image_generation", "shell_tool",
             "unified_exec", "plugins", "multi_agent", "in_app_browser", "skill_search", "tool_suggest", "goals",
             "sleep_tool", "view_image", "remote_plugin"]
CODEX_MODEL = "gpt-6-luna"  # what `codex exec` runs by default for this ChatGPT account (the configured default
                            # model is not available to it); pinned so every answer uses the same model


def mcp_config(scratch: Path) -> Path:
    p = scratch / "mcp.json"
    p.write_text(json.dumps({"mcpServers": {"playable": {
        "command": str(PY), "args": ["-I", "-m", "playable.mcp", "--store", str(ROOT / "data" / "playable.rl")]}}}),
        encoding="utf-8")
    return p


def claude_cmd(arm: str, scratch: Path) -> list[str]:
    # the real executable, not the npm .CMD shim (cmd.exe drops "" arguments)
    exe = Path(os.environ["APPDATA"]) / "npm/node_modules/@anthropic-ai/claude-code/bin/claude.exe"
    base = [str(exe), "-p", "--model", "sonnet", "--system-prompt", SYSTEM, "--setting-sources", "",
            "--disable-slash-commands", "--no-session-persistence", "--strict-mcp-config",
            "--output-format", "stream-json", "--verbose", "--max-turns", "30"]
    if arm == "claude-alone":
        return base + ["--tools", ""]
    if arm == "claude-web":
        return base + ["--tools", "WebSearch,WebFetch", "--allowedTools", "WebSearch,WebFetch"]
    if arm == "claude-relate":
        return base + ["--tools", "", "--mcp-config", str(mcp_config(scratch)), "--allowedTools", "mcp__playable"]
    raise ValueError(arm)


def codex_cmd(arm: str, scratch: Path) -> list[str]:
    js = Path(os.environ["APPDATA"]) / "npm/node_modules/@openai/codex/bin/codex.js"  # node directly, not the .cmd shim
    top = ["--search"] if arm == "gpt-web" else []  # a top-level flag, before `exec`
    cmd = [shutil.which("node"), str(js), *top, "exec", "--ignore-user-config", "--skip-git-repo-check", "--ephemeral",
           "-s", "read-only", "-m", CODEX_MODEL, "-c", 'windows.sandbox="unelevated"', "--json", "-C", str(scratch)]
    for f in CODEX_OFF:
        cmd += ["--disable", f]
    if arm == "gpt-alone":
        return cmd + ["-c", 'web_search="disabled"']
    if arm == "gpt-web":
        return cmd
    raise ValueError(arm)


LIMIT_RE = re.compile(r"usage limit|rate limit|limit reached|hit your limit|resets at|quota|too many requests|"
                      r"\b429\b|out of credits|exceeded", re.I)


def ask(a) -> int:
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]
    if a.ids:
        want = set(a.ids.split(","))
        qs = [q for q in qs if q["id"] in want]
    RAW.mkdir(exist_ok=True)
    log = RAW / f"{a.arm}.jsonl"
    done = set()
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done.add(json.loads(line)["id"])
    todo = [q for q in qs if q["id"] not in done][: a.limit or None]
    print(f"{a.arm}: {len(todo)} to ask ({len(done)} done)", file=sys.stderr)
    for q in todo:
        scratch = Path(tempfile.mkdtemp(prefix=f"pt-{a.arm}-"))
        try:
            row = ask_one(a.arm, q, scratch)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        if row.get("limit"):
            print(f"USAGE LIMIT on {q['id']}: {row['limit'][:300]}", file=sys.stderr)
            return 3
        with log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"  {q['id']} {row['seconds']:.0f}s tools={row['tool_calls']} final={'yes' if row['answer'] else 'NO'}"
              f"{' ERROR ' + row['error'][:200] if row.get('error') else ''}", file=sys.stderr)
    return 0


def ask_one(arm: str, q: dict, scratch: Path) -> dict:
    is_claude = arm.startswith("claude")
    cmd = claude_cmd(arm, scratch) if is_claude else codex_cmd(arm, scratch)
    env = {k: v for k, v in os.environ.items() if k not in CLAUDE_ENV_DROP}
    started = dt.datetime.now(dt.timezone.utc)
    t = time.perf_counter()
    if is_claude:
        p = subprocess.run(cmd, cwd=scratch, env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=1200, input=q["prompt"])
    else:
        p = subprocess.run(cmd + ["-"], cwd=scratch, env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=1200, input=q["prompt"])
    secs = time.perf_counter() - t
    events = []
    for line in p.stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                events.append({"unparsed": line})
    row = {"id": q["id"], "arm": arm, "work": q["work"], "set": q["set"], "started_utc": started.isoformat(),
           "seconds": round(secs, 1), "returncode": p.returncode, "cmd": [str(c) for c in cmd],
           "prompt_sha256": hashlib.sha256(q["prompt"].encode()).hexdigest(), "events": events,
           "stderr": p.stderr[-4000:]}
    row.update(summarise(arm, events))
    if not row["answer"]:
        blob = (p.stderr or "") + " " + json.dumps(events[-3:])[:4000]
        if LIMIT_RE.search(blob) and (is_claude and _claude_limited(events) or not is_claude):
            row["limit"] = blob
        row["error"] = blob[-1500:]
    return row


def _claude_limited(events: list[dict]) -> bool:
    for e in events:
        if e.get("type") == "rate_limit_event" and e.get("rate_limit_info", {}).get("status") not in (None, "allowed",
                                                                                                    "allowed_warning"):
            return True
        if e.get("type") == "result" and e.get("is_error"):
            return True
    return False


def summarise(arm: str, events: list[dict]) -> dict:
    """The final answer text, model, tools offered and every tool call (name + input) from the event stream."""
    out = {"answer": "", "model": None, "tools_offered": None, "mcp_servers": None, "tool_calls": 0, "calls": [],
           "cost_usd": None, "usage": None, "rate_limit": None, "cli_version": None}
    if arm.startswith("claude"):
        for e in events:
            if e.get("type") == "system" and e.get("subtype") == "init":
                out.update(model=e.get("model"), tools_offered=e.get("tools"), mcp_servers=e.get("mcp_servers"),
                           cli_version=e.get("claude_code_version"))
            elif e.get("type") == "assistant":
                for c in e.get("message", {}).get("content", []):
                    if c.get("type") in ("tool_use", "server_tool_use"):
                        out["calls"].append({"name": c.get("name"), "input": c.get("input")})
            elif e.get("type") == "rate_limit_event":
                out["rate_limit"] = e.get("rate_limit_info", {}).get("unifiedWindows")
            elif e.get("type") == "result":
                out.update(answer=e.get("result") or "" if not e.get("is_error") else "",
                           cost_usd=e.get("total_cost_usd"), usage=e.get("usage"))
    else:
        texts = []
        for e in events:
            it = e.get("item") or {}
            if e.get("type") == "item.completed" and it.get("type") == "agent_message":
                texts.append(it.get("text", ""))
            elif e.get("type") == "item.completed" and it.get("type") not in ("agent_message", "reasoning", "error"):
                out["calls"].append({"name": it.get("type"), "input": {k: v for k, v in it.items()
                                                                       if k not in ("id", "type")}})
            elif e.get("type") == "turn.completed":
                out["usage"] = e.get("usage")
        out["answer"] = texts[-1] if texts else ""
        out["model"] = CODEX_MODEL
    out["tool_calls"] = len(out["calls"])
    return out


# ---------------------------------------------------------------------------------------------------------------
# parse: the JSON block at the end of each answer

def final_json(text: str) -> dict | None:
    blocks = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text or "", re.S)
    for b in reversed(blocks):
        try:
            return json.loads(b)
        except json.JSONDecodeError:
            continue
    m = re.search(r"(\{\s*\"playable_now\".*\})\s*$", text or "", re.S)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            return None
    return None


def parse(_a) -> int:
    out = {}
    for f in sorted(RAW.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            j = final_json(r["answer"])
            out.setdefault(r["arm"], {})[r["id"]] = {
                "json": j, "parsed": j is not None, "seconds": r["seconds"], "tool_calls": r["tool_calls"],
                "tools_used": sorted({c["name"] for c in r["calls"]}), "model": r["model"]}
    (HERE / "parsed.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for arm, d in out.items():
        print(f"{arm}: {len(d)} answers, {sum(x['parsed'] for x in d.values())} parsed", file=sys.stderr)
    return 0


# ---------------------------------------------------------------------------------------------------------------
# score: against truth.json (hand adjudicated; see adjudication.md)

def score(_a) -> int:
    """Scores every arm (and the graph) against truth.json, which adjudicate.py writes from hand-written rules."""
    truth = json.loads((HERE / "truth.json").read_text(encoding="utf-8"))
    parsed = json.loads((HERE / "parsed.json").read_text(encoding="utf-8"))
    qs = {q["id"]: q for q in json.loads((HERE / "questions.json").read_text(encoding="utf-8"))["questions"]}
    graph_ans = json.loads((HERE / "graph_answers.json").read_text(encoding="utf-8"))
    arms = ["graph", "claude-alone", "claude-web", "claude-relate", "gpt-alone", "gpt-web"]
    res = {}
    for arm in arms:
        rows = []
        for qid, t in truth.items():
            c = t["claims"][arm]
            secs = graph_ans[qid]["seconds"] if arm == "graph" else parsed[arm][qid]["seconds"]
            n_truth = len(t["routes"])
            rows.append({"id": qid, "stratum": qs[qid]["stratum"],
                         "yesno": None if t["playable_now"] is None else c["said_playable"] is t["playable_now"],
                         "no_answer": c["no_answer"],
                         "recall": len(c["matched"]) / n_truth if n_truth else None,
                         "hits": len(c["matched"]), "n_truth": n_truth, "wrong": len(c["wrong"]),
                         "wrong_categories": [w["category"] for w in c["wrong"]],
                         "claimed": len(c["matched"]) + len(c["wrong"]) + len(c["disputed"]), "seconds": secs,
                         "tool_calls": 0 if arm == "graph" else parsed[arm][qid]["tool_calls"]})
        res[arm] = rows

    def summarise(rows):
        yn = [r["yesno"] for r in rows if r["yesno"] is not None]
        rec = [r for r in rows if r["recall"] is not None]
        cats: dict[str, int] = {}
        for r in rows:
            for k in r["wrong_categories"]:
                cats[k] = cats.get(k, 0) + 1
        return {"n": len(rows), "yesno_n": len(yn), "yesno_correct": sum(yn),
                "recall_n": len(rec), "route_recall": statistics.mean(r["recall"] for r in rec) if rec else None,
                "routes_found": sum(r["hits"] for r in rec), "routes_true": sum(r["n_truth"] for r in rec),
                "all_routes_found": sum(r["hits"] == r["n_truth"] for r in rec),
                "answers_with_a_wrong_route": sum(r["wrong"] > 0 for r in rows),
                "wrong_routes": sum(r["wrong"] for r in rows), "claimed_routes": sum(r["claimed"] for r in rows),
                "wrong_by_category": cats, "no_answer": sum(r["no_answer"] for r in rows),
                "median_seconds": statistics.median(r["seconds"] for r in rows),
                "median_tool_calls": statistics.median(r["tool_calls"] for r in rows)}

    summary = {arm: {**summarise(rows), "by_stratum": {s: summarise([r for r in rows if r["stratum"] == s])
                                                          for s in STRATA}} for arm, rows in res.items()}
    (HERE / "scores.json").write_text(json.dumps({"summary": summary, "rows": res}, indent=1) + "\n",
                                      encoding="utf-8", newline="\n")
    print("| Arm | Playable yes/no correct | Route recall (mean) | True routes found | Answers with a wrong route | "
          "Wrong / claimed routes | No answer | Median s | Median tool calls |")
    print("|---|---|---|---|---|---|---|---|---|")
    for arm, s in summary.items():
        print(f"| {arm} | {s['yesno_correct']}/{s['yesno_n']} | {s['route_recall']:.0%} | {s['routes_found']}/{s['routes_true']} | "
              f"{s['answers_with_a_wrong_route']} | {s['wrong_routes']}/{s['claimed_routes']} | {s['no_answer']} | "
              f"{s['median_seconds']:.1f} | {s['median_tool_calls']:g} |")
    print()
    print("| Arm | " + " | ".join(f"{s} yes/no" for s in STRATA) + " | " + " | ".join(f"{s} recall" for s in STRATA) + " |")
    print("|---|" + "---|" * (2 * len(STRATA)))
    for arm, s in summary.items():
        b = s["by_stratum"]
        print(f"| {arm} | " + " | ".join(f"{b[k]['yesno_correct']}/{b[k]['yesno_n']}" for k in STRATA) + " | "
              + " | ".join("-" if b[k]["route_recall"] is None else f"{b[k]['route_recall']:.0%}" for k in STRATA) + " |")
    print()
    for arm, s in summary.items():
        print(f"{arm}: wrong by category {s['wrong_by_category']}")
    return 0


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.path.insert(0, str(ROOT / "src"))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("select")
    sub.add_parser("graph")
    p = sub.add_parser("ask")
    p.add_argument("--arm", required=True, choices=["claude-alone", "claude-web", "claude-relate", "gpt-alone", "gpt-web"])
    p.add_argument("--ids", default="")
    p.add_argument("--limit", type=int, default=0)
    sub.add_parser("parse")
    sub.add_parser("score")
    a = ap.parse_args(argv)
    return {"select": select, "graph": graph, "ask": ask, "parse": parse, "score": score}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
