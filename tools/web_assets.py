"""Copy what the web page needs at runtime into web/public/, so the browser runs the same files as Python.

    python -I tools/web_assets.py

  queries/*.cypher                 -> web/public/queries/                (byte-for-byte copies, incl. routes.cypher and
                                                                          graph.cypher; no symlinks, for GitHub Pages)
  data/curated/{platforms,services}.yaml -> web/public/ids.json           (the ids, names, `current` and `included_in`
                                                                          flags the CLI's unlock logic reads)
Run it after editing either source; web/test/smoke.mjs fails if the copy of routes.cypher or graph.cypher is stale.
graph.json itself comes from `python -I -m playable.export`.
"""
import json
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "web" / "public"


def main() -> int:
    (PUB / "queries").mkdir(parents=True, exist_ok=True)
    for q in (ROOT / "queries").glob("*.cypher"):
        shutil.copyfile(q, PUB / "queries" / q.name)
        print(f"copied {q.relative_to(ROOT).as_posix()}")
    saved = PUB / "queries" / "saved"
    saved.mkdir(parents=True, exist_ok=True)
    index = []
    for q in sorted((ROOT / "queries" / "saved").glob("*.cypher")):
        shutil.copyfile(q, saved / q.name)
        lines = [l[3:] for l in q.read_text(encoding="utf-8").splitlines() if l.startswith("// ")]
        params = next((json.loads(l[len("params: "):]) for l in lines if l.startswith("params: ")), {})
        title = next((l[len("title: "):] for l in lines if l.startswith("title: ")), q.stem)
        desc = " ".join(l for l in lines if not l.startswith(("params: ", "title: ")))
        index.append({"file": q.name, "title": title, "description": desc, "params": params})
    first = ["only-inside-a-compilation.cypher", "tiers-by-catalogue.cypher", "joined-a-subscription.cypher"]
    index.sort(key=lambda x: (first.index(x["file"]) if x["file"] in first else len(first), x["file"]))
    (saved / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote web/public/queries/saved/index.json: {len(index)} saved queries")
    cur = ROOT / "data" / "curated"
    plats = yaml.safe_load((cur / "platforms.yaml").read_text(encoding="utf-8"))["platforms"]
    svcs = yaml.safe_load((cur / "services.yaml").read_text(encoding="utf-8"))["services"]
    ids = {
        "platforms": {k: {"name": v["name"], "current": bool(v.get("current"))} for k, v in plats.items()},
        "services": {k: {"name": v["name"], "platforms": v.get("platforms", []), "includes": v.get("includes", []),
                         "included_in": v.get("included_in", [])} for k, v in svcs.items()},
    }
    (PUB / "ids.json").write_text(json.dumps(ids, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote web/public/ids.json: {len(ids['platforms'])} platforms, {len(ids['services'])} services")
    return 0


if __name__ == "__main__":
    sys.exit(main())
