"""Nintendo eShop (US) harvester: is each Switch / Switch 2 release in the checklists sold on nintendo.com/us?

Input: data/checklists/eshop-switch.csv and eshop-switch2.csv (release,title,year,kind,platforms,work,released).
Method: nintendo.com's store search is Algolia. The public search-only app id and key are read from the site's own
search-page JavaScript (cached in data/raw/eshop/algolia.json), then the US game index `store_game_en_us` is
queried once per distinct title (GET, cached by common.get, only the needed fields retrieved). Every hit is a
product that is visible in the US store now; delisted products are not in the index.

Decision per checklist row (platform = "Nintendo Switch" or "Nintendo Switch 2" in the hit's corePlatforms):
- listed: one full-game hit (not DLC, not a bundle, not an upgrade pack, not a cloud version, purchasable) whose
  title equals the release title after normalising case, punctuation, (TM)/(R), edition suffixes ("Nintendo Switch
  Edition", "Deluxe", "Complete Edition", ...) and single-game reissue prefixes ("Arcade Archives", "ACA NEOGEO",
  "SEGA AGES", ...). -> sells.csv (from = the store release date).
- unsure: several different strong matches, or only a near match (similar title, upgrade pack, cloud version, demo,
  not yet purchasable, or for a Switch 2 release only the Switch 1 product). -> no row, listed in report.md.
- not listed: the search answered and nothing plausibly matches. -> not_listed.csv.
Hits whose title is itself another checklist release on the same platform (e.g. "BioShock Remastered" when checking
"BioShock") belong to that release and are ignored for this one.

    python -m playable.harvest.eshop
"""
from __future__ import annotations

import csv
import datetime as dt
import difflib
import json
import re
import unicodedata
from collections import Counter
from urllib.parse import quote

from .common import RAW, ROOT, SOURCES, get, write_csv

H = "eshop"
TODAY = dt.date.today().isoformat()
CHECKLISTS = {"eshop-switch": ("eshop-switch.csv", "Nintendo Switch"),
              "eshop-switch2": ("eshop-switch2.csv", "Nintendo Switch 2")}
INDEX = "store_game_en_us"
SITE = "https://www.nintendo.com"
FIELDS = ["title", "corePlatforms", "url", "releaseDate", "dlcType", "topLevelCategoryCode",
          "eshopDetails.productType", "eshopDetails.isPurchasable", "isUpgrade", "editions", "availability"]

SUFFIXES = [
    "nintendo switch 2 edition", "nintendo switch edition", "switch 2 edition", "switch edition",
    "for nintendo switch 2", "for nintendo switch", "nintendo switch 2", "nintendo switch",
    "deluxe edition", "deluxe", "complete edition", "definitive edition", "ultimate edition", "standard edition",
    "digital edition", "game of the year edition", "goty edition", "enhanced edition", "special edition",
    "digital deluxe edition", "remastered edition",
]
EDITION_RE = re.compile(r" (?:the )?(?:\w+ )?edition$| (?:the )?(?:directors|final) cut$| complete story$")
ROMAN = {r: str(i) for i, r in enumerate(
    "i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx".split(), 1)}
PREFIXES = ["arcade archives 2", "arcade archives", "aca neogeo", "sega ages", "console archives", "eggconsole",
            "egg console", "johnny turbos arcade"]
# EGGCONSOLE titles end with the original computer ("... PC-8801mkIISR"); QUByte reissues with "(QUByte Classics)"
TAIL_RE = re.compile(r" (?:pc \d{4}\w*|msx2?|x1|fm 7|fm77av|x68000|mz 2500|qubyte classics)$")


def norm(s: str) -> str:
    s = re.sub("[™®©℠]", "", s)  # before NFKD, which turns (TM) into "TM"
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ").replace("’", "'").replace("'", "")
    words = [ROMAN.get(w, w) for w in re.sub(r"[^a-z0-9]+", " ", s).split() if w != "and"]
    # the classic-system apps were renamed "... - Nintendo Classics"; the Genesis one still has the old name
    return " ".join(words).replace("nintendo switch online", "nintendo classics")


def core(n: str) -> str:
    changed = True
    while changed:
        changed = False
        for suf in SUFFIXES:
            if n.endswith(" " + suf):
                n = n[: -len(suf) - 1].strip()
                changed = True
        m = EDITION_RE.search(n)
        if m and m.start() > 0:
            n = n[: m.start()].strip()
            changed = True
    return n


def unwrap(n: str) -> str:
    for p in PREFIXES:
        if n.startswith(p + " "):
            return TAIL_RE.sub("", n[len(p) + 1:])
    return TAIL_RE.sub("", n)


def algolia_keys() -> tuple[str, str]:
    """The public search-only Algolia app id and key, as shipped in nintendo.com's search page JS."""
    path = RAW / "eshop" / "algolia.json"
    if path.exists():
        d = json.loads(path.read_text(encoding="utf-8"))
        return d["appId"], d["appKey"]
    html = get(f"{SITE}/us/search/", cache=False, as_json=False)
    js = re.search(r'src="(/us/_next/static/chunks/pages/search-[0-9a-f]+\.js)"', html).group(1)
    text = get(SITE + js, cache=False, as_json=False)
    m = re.search(r'appId:"([A-Z0-9]+)",appKey:"([0-9a-f]{32})"', text)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"appId": m.group(1), "appKey": m.group(2), "from": SITE + js, "read": TODAY}),
                    encoding="utf-8")
    return m.group(1), m.group(2)


def endpoint(app: str) -> str:
    return f"https://{app}-dsn.algolia.net/1/indexes/{INDEX}"


def search(app: str, key: str, query: str) -> list[dict]:
    d = get(endpoint(app), {
        "query": query, "hitsPerPage": "40", "attributesToRetrieve": json.dumps(FIELDS),
        "attributesToHighlight": "[]", "attributesToSnippet": "[]",
        "x-algolia-application-id": app, "x-algolia-api-key": key}, min_interval=0.6)
    return d["hits"]


def query_text(title: str) -> str:
    return re.sub("[™®©]", "", title).strip()


def gone(h: dict) -> bool:
    """A product page that is still indexed but has no availability and cannot be bought (no longer sold)."""
    return not h.get("availability") and not (h.get("eshopDetails") or {}).get("isPurchasable")


def flaw(h: dict) -> str | None:
    """Why a same-title hit is not a clean listing (None = clean)."""
    t = norm(h["title"])
    ed = h.get("editions") or []
    if gone(h):
        return "no longer sold"
    if h.get("isUpgrade") or "Upgrade pack" in ed or "upgrade pack" in t:
        return "upgrade pack"
    if "cloud version" in t:
        return "cloud version"
    if re.search(r"\bdemo\b", t):
        return "demo"
    if not (h.get("eshopDetails") or {}).get("isPurchasable"):
        return "not purchasable now"
    return None


def is_game(h: dict) -> bool:
    """A full game product. "ROM Bundle" = the game itself sold with its DLC (often the only way it is sold);
    "Bundle" = several products together; "Individual" = DLC."""
    return h.get("dlcType") in (None, "ROM Bundle") and h.get("topLevelCategoryCode", "GAMES") == "GAMES"


def shared_names() -> set[str]:
    """Normalised titles that name two or more different works in any harvester's works.csv (e.g. Tomb Raider
    1996 and 2013): for these an edition-stripped match ("Tomb Raider: Definitive Edition") may be the other game."""
    by: dict[str, set[str]] = {}
    for path in (ROOT / "data" / "sources").glob("*/works.csv"):
        with path.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("work") and r.get("title"):
                    by.setdefault(norm(r["title"]), set()).add(r["work"])
    return {t for t, ws in by.items() if len(ws) > 1}


def decide(row: dict, hits: list[dict], platform: str, siblings: set[str], shared: set[str] = frozenset()):
    """Return (decision, hit or None, note). decision in listed / unsure / not."""
    want = norm(row["title"])
    want_c = core(want)
    strong, near = [], []
    for h in hits:
        t = norm(h["title"])
        tc = core(unwrap(t))
        if not is_game(h):
            if t == want or tc == want_c:  # e.g. "Expeditions: ... - Year 1 Pass" is indexed as DLC
                near.append((h, f"same title but the store lists it as {h.get('dlcType')}"))
            continue
        if t != want and (t in siblings or tc in siblings) and tc != want_c:
            # this product is another checklist release; but if its title is a shorter form of ours (store
            # "Sam & Max: Beyond Time and Space" vs our "... Remastered"), it may really be ours: unsure
            if want_c.startswith(tc + " ") or (want_c == "vs " + tc and t.startswith("arcade archives ")):
                near.append((h, "store title is a shorter form, also a separate release in the checklist"))
            continue
        exact = t == want or tc == want_c or core(t) == want_c
        if exact and t.startswith("arcade archives ") and "vs " + want_c in siblings:
            # "Arcade Archives EXCITEBIKE" is the arcade (Vs.) version; the checklist has both
            near.append((h, "Arcade Archives release may be the Vs. arcade version, also in the checklist"))
            continue
        if want_c.startswith("vs ") and t.startswith("arcade archives ") and tc == want_c[3:]:
            near.append((h, "Arcade Archives release without the Vs. prefix"))
            continue
        yearless = re.sub(r" (19|20)\d\d$", "", tc)
        if exact:
            strong.append(h)
        elif yearless == want_c:
            near.append((h, "title with a year in brackets"))
        elif (want_c and (tc.startswith(want_c + " ") or want_c.startswith(tc + " ") or tc.endswith(" " + want_c))
              or difflib.SequenceMatcher(None, tc, want_c).ratio() >= 0.85):
            near.append((h, "similar title"))
    on = [h for h in strong if platform in (h.get("corePlatforms") or [])]
    clean = [h for h in on if not flaw(h)]
    if len(clean) > 1 and len({core(norm(h["title"])) for h in clean}) == 1 and all(
            unwrap(norm(h["title"])) == norm(h["title"]) for h in clean):
        # "X" and "X Deluxe Edition" (editions of one game): take the exact title, else the shortest
        exact = [h for h in clean if norm(h["title"]) == want]
        clean = exact[:1] or [min(clean, key=lambda h: len(h["title"]))]
    if clean and want in shared and all(unwrap(norm(h["title"])) != want for h in clean):
        return "unsure", None, "title names several works; only an edition-suffixed match: " + clean[0]["title"]
    if len({norm(h["title"]) for h in clean}) == 1 and not any(
            n[1] == "title with a year in brackets" and platform in (n[0].get("corePlatforms") or []) for n in near):
        return "listed", clean[0], ""
    if len(clean) > 1:
        return "unsure", None, "several matches: " + " | ".join(h["title"] for h in clean)
    if clean:
        return "unsure", None, "exact match " + clean[0]["title"] + " but also " + " | ".join(
            n[0]["title"] for n in near if platform in (n[0].get("corePlatforms") or []))
    if on and all(flaw(h) == "no longer sold" for h in on) and not [
            n for n in near if platform in (n[0].get("corePlatforms") or [])]:
        return "gone", on[0], "page exists, no longer sold"
    if on:
        return "unsure", None, "; ".join(f"{h['title']} ({flaw(h)})" for h in on)
    if strong and platform == "Nintendo Switch 2":
        return "unsure", None, "only on Switch 1: " + " | ".join(h["title"] for h in strong)
    near_on = [n for n in near if platform in (n[0].get("corePlatforms") or [])]
    if near_on:
        return "unsure", None, "near: " + " | ".join(f"{h['title']} ({why})" for h, why in near_on[:4])
    return "not", None, ""


SPOT = "## Spot-check"


def write_report(counts: Counter, log: list[dict], app: str) -> None:
    """report.md: method, counts, unsure and delisted lists. A hand-written section starting with SPOT is kept."""
    path = SOURCES / H / "report.md"
    kept = ""
    if path.exists():
        old = path.read_text(encoding="utf-8")
        if SPOT in old:
            kept = old[old.index(SPOT):]
    by = Counter((x["store"], x["decision"]) for x in log)
    lines = [
        "# Nintendo eShop (US) harvester report", "",
        f"Run: {TODAY}. Source: the nintendo.com/us store search, which is Algolia (app `{app}`, index `{INDEX}`; the "
        "public search-only key is read from nintendo.com's own search-page JavaScript). Only facts are stored: product "
        "URL, release date, listed or not.", "",
        "## Method", "",
        "- Input: `data/checklists/eshop-switch.csv` (Switch releases) and `eshop-switch2.csv` (Switch 2 releases).",
        "- One query per release title (GET, cached in `data/raw/http/`, only the needed fields), 0.6 s apart. Every "
        "hit is a product in the US store index; a hit is on a platform when `corePlatforms` names it.",
        "- **listed** (`sells.csv`): exactly one full game product on the release's platform whose title matches after "
        "normalising case, punctuation, (TM)/(R), Roman numerals, \"&\"/\"and\", edition suffixes (\"Nintendo Switch "
        "(2) Edition\", \"Deluxe\", \"Gold Edition\", \"Director's Cut\", ...) and single-game reissue prefixes "
        "(Arcade Archives, ACA NEOGEO, SEGA AGES, Console Archives, EGGCONSOLE). The product must be purchasable now "
        "(`eshopDetails.isPurchasable`). \"ROM Bundle\" products count (the game sold with its DLC; for some games the "
        "only way it is sold); multi-product \"Bundle\"s, DLC, upgrade packs, cloud versions and demos do not. "
        "`from` = the store's release date.",
        "- **not listed** (`not_listed.csv`): the search answered and nothing plausibly matches on that platform, or "
        "the only match is a product page with no availability and no price (no longer sold; `source` is then that "
        "page). For a release whose remaster is its own checklist row (BioShock vs BioShock Remastered), the "
        "remaster's product belongs to the remaster, so the original port is not listed.",
        "- **unsure** (no row): several different matches, a near match only, a cloud version or upgrade pack, a "
        "product not yet purchasable, a Switch 2 release whose game is only sold as the Switch 1 product, or a title "
        "that names several works where the match is only an edition-suffixed title.", "",
        "## Counts", "",
        "| store | rows read | listed | not listed (no match) | not listed (page, no longer sold) | unsure |",
        "|---|---|---|---|---|---|",
    ]
    for store in CHECKLISTS:
        lines.append(f"| {store} | {counts[f'{store}: rows read']} | {by[(store, 'listed')]} | {by[(store, 'not')]} | "
                     f"{by[(store, 'gone')]} | {by[(store, 'unsure')]} |")
    n = sum(1 for x in log if x["decision"] == "listed" and unwrap(norm(x["store_title"])) != norm(x["store_title"]))
    lines += ["", f"Listed under a reissue prefix (Arcade Archives, ACA NEOGEO, SEGA AGES, ...): {n}.", "",
              "## No longer sold (product page exists, no price or availability)", ""]
    lines += [f"- {x['store']} `{x['release']}` {x['title']}: {x['url']}" for x in log if x["decision"] == "gone"]
    lines += ["", "## Unsure (no row written)", ""]
    lines += [f"- {x['store']} `{x['release']}` {x['title']}: {x['note']}" for x in log if x["decision"] == "unsure"]
    path.write_text("\n".join(lines) + "\n\n" + (kept or SPOT + "\n\n(not done yet)\n"), encoding="utf-8")


def main() -> None:
    app, key = algolia_keys()
    shared = shared_names()
    counts: Counter = Counter()
    sells, not_listed, unsure, log = [], [], [], []
    for store, (fname, platform) in CHECKLISTS.items():
        with (ROOT / "data" / "checklists" / fname).open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        titles = {norm(r["title"]) for r in rows}
        for r in rows:
            counts[f"{store}: rows read"] += 1
            q = query_text(r["title"])
            hits = search(app, key, q)
            if re.match(r"(?i)vs\.? ", q):  # "Vs. Excitebike": the store may sell it without the "Vs."
                hits += search(app, key, re.sub(r"(?i)^vs\.? ", "", q))
            siblings = {core(t) for t in titles if t != norm(r["title"])} | (titles - {norm(r["title"])})
            dec, hit, note = decide(r, hits, platform, siblings, shared)
            twin = [o["release"] for o in rows if o is not r and norm(o["title"]) == norm(r["title"])
                    and "@" not in o["release"]]
            if dec == "listed" and "@" in r["release"] and twin:
                # e.g. Final Fantasy VI (SNES, Q535940@switch) vs the Pixel Remaster (Q110493189): the store
                # product is the release with its own item, so the port row stays unchecked
                dec, hit, note = "unsure", None, f"same title as {twin[0]}, which gets the store product"
            counts[f"{store}: {dec}"] += 1
            log.append({"store": store, "release": r["release"], "title": r["title"], "decision": dec,
                        "store_title": hit["title"].strip() if hit else "", "url": SITE + hit["url"] if hit else "",
                        "note": note, "query": q})
            if dec == "listed":
                sells.append({"store": store, "release": r["release"],
                              "from": (hit.get("releaseDate") or "")[:10], "until": "",
                              "source": SITE + hit["url"]})
                if unwrap(norm(hit["title"])) != norm(hit["title"]):
                    counts[f"{store}: listed under a reissue prefix (Arcade Archives etc.)"] += 1
            elif dec == "gone":
                not_listed.append({"store": store, "release": r["release"], "checked": TODAY, "query": q,
                                   "source": SITE + hit["url"]})
            elif dec == "not":
                not_listed.append({"store": store, "release": r["release"], "checked": TODAY, "query": q,
                                   "source": f"{endpoint(app)}?query={quote(q)}"})
            else:
                unsure.append((store, r["release"], r["title"], note))
    write_csv(H, "sells.csv", ["store", "release", "from", "until", "source"], sells)
    write_csv(H, "not_listed.csv", ["store", "release", "checked", "query", "source"], not_listed)
    out = RAW / "eshop" / "decisions.json"
    out.write_text(json.dumps({"counts": counts, "unsure": unsure, "log": log}, indent=1), encoding="utf-8")
    write_report(counts, log, app)
    for k in sorted(counts):
        print(f"{k}: {counts[k]}")


if __name__ == "__main__":
    main()
