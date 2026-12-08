"""compsweep (compilation contents): parsing rules and the committed rows' sources."""
import csv
from pathlib import Path

from playable.harvest import compsweep as cs

OUT = Path(__file__).resolve().parents[1] / "data" / "sources" / "compsweep"


def test_pack_rows_read_dlc_notes():
    text = """{| class="wikitable"
! Title !! Notes
|-
! scope="row" | ''[[Atari Video Cube]]''
| Included in "The Wider World of Atari" DLC and "Expanded Edition" release
|-
! scope="row" | ''[[Asteroids (video game)|Asteroids]]''
|
|}"""
    p = cs.pack_rows(text)
    assert p["wider world of atari"] == ["Atari Video Cube"]
    assert not any("Asteroids" in v for v in p.values())


def test_sibling_subsection_is_cut():
    text = "==Overview==\n===''A Stadium''===\nkeep\n===''A 2nd Stadium''===\ndrop\n==Reception==\nx"
    out, cut = cs.drop_sibling_sections(text, "A Stadium", {"a stadium", "a 2nd stadium"})
    assert cut == 1 and "keep" in out and "drop" not in out and "Reception" in out


def test_lead_count():
    assert cs.lead_count("It contains eight different ''Castlevania'' games.\n==Games==") == 8
    assert cs.lead_count("A collection.\n==Games==\nIt has 12 games") is None


def test_every_row_cites_a_page():
    for name in ("works.csv", "releases.csv", "release_of.csv", "runs_on.csv", "sells.csv"):
        path = OUT / name
        if not path.exists():
            continue
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                assert r["source"].startswith("https://"), (name, r)


def test_addon_releases_run_on_pc_from_their_store_date():
    with (OUT / "runs_on.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if "+dlc" in r["release"]:
                assert r["platform"] == "pc" and r["from"] == r["release"].split("+")[1]
