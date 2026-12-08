"""tools/audit_store_match.py: store listings that may name a same-title reboot or remake stay reviewed.

Every high-risk row (another work with the same title came out years later and the listing is dated near it) has a
verdict in data/sources/fixes2/store_match_reviewed.csv. A new source that adds such a match fails here until
someone reads the row and records a verdict (and removes or reassigns it when it is wrong).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import audit_store_match as audit  # noqa: E402

HIGH_UNREVIEWED_MAX = 0  # raise only with a reason in the commit message


def test_high_risk_store_matches_are_reviewed():
    s = audit.summary()
    rows = ["\t".join(str(f[k]) for k in ("table", "seller", "release", "work", "title", "listed", "why"))
            for f in s["high_unreviewed"]]
    assert len(rows) <= HIGH_UNREVIEWED_MAX, "unreviewed high-risk store matches:\n" + "\n".join(rows)


def test_rows_reviewed_as_wrong_are_gone():
    rv = audit.reviewed()
    left = [f for f in audit.audit() if rv.get((f["table"], f["seller"], f["release"], f["work"]), {}).get("verdict")
            == "wrong" and f["risk"] == "high"]
    assert not left, "rows reviewed as wrong are back (a harvester re-run?): " + repr(left[:5])


def test_audit_flags_a_known_reboot(tmp_path):
    """The audit itself still catches the PS Store 'Tomb Raider' (2013 reboot) matched to the 1996 game."""
    src = tmp_path / "s"
    (src / "a").mkdir(parents=True)
    files = {
        "works.csv": "work,title,year,orig_platforms,mobygames_id,source\nQ317620,Tomb Raider,1996,,,x\n"
                     "Q1757876,Tomb Raider,2013,,,x\n",
        "releases.csv": "release,title,kind,year,source\nQ317620@ps4,Tomb Raider,port,,x\n",
        "release_of.csv": "release,work,via,source\nQ317620@ps4,Q317620,direct,x\n",
        "runs_on.csv": "release,platform,mode,from,until,source\nQ317620@ps4,ps4,native,,,x\n",
        "sells.csv": "store,release,from,until,source\nps-store,Q317620@ps4,2014-01-18,,x\n",
    }
    for name, text in files.items():
        (src / "a" / name).write_text(text, encoding="utf-8")
    flags = audit.audit(src)
    assert [f["risk"] for f in flags] == ["high"]
