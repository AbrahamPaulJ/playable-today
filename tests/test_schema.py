"""The graph type (queries/schema.cypher) is enforced by Relate: writes that break it are refused by the engine."""
import os
import shutil
from pathlib import Path

import pytest
import relate

from playable.build import SCHEMA, build

ROOT = Path(__file__).resolve().parents[1]
STORE = Path(os.environ.get("PLAYABLE_STORE", ROOT / "data" / "playable.rl"))
SHOW = "SHOW CURRENT GRAPH TYPE YIELD specification RETURN specification"


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    out = tmp_path_factory.mktemp("schema") / "fixture.rl"
    build(out, ROOT / "tests" / "fixtures" / "sources")
    return out


def spec_of_schema_file(tmp_path) -> str:
    c = relate.connect(str(tmp_path / "empty.rl"))
    try:
        c.execute(SCHEMA.read_text(encoding="utf-8")).fetchall()
        return c.execute(SHOW).fetchall()[0]["specification"]
    finally:
        c.rollback()
        c.close()


def test_the_build_sets_the_graph_type(store, tmp_path):
    c = relate.connect(str(store), read_only=True)
    try:
        spec = c.execute(SHOW).fetchall()[0]["specification"]
    finally:
        c.close()
    assert spec == spec_of_schema_file(tmp_path)
    for part in ("(:`Work` =>", "(:`Release` =>)-[:`RELEASE_OF` =>", "]->(:`Work` =>)", "`from` :: DATE",
                 "REQUIRE (`n`.`key`) IS KEY"):
        assert part in spec, part


REFUSED = [
    ("a work without its key", "CREATE (:Work {title: 'No key', source: 'test'})"),
    ("a second work with the same key", "CREATE (:Work {key: 'Q639955', title: 'Duplicate', source: 'test'})"),
    ("a year that is a string", "CREATE (:Work {key: 'Qtest', title: 'T', year: '2001', source: 'test'})"),
    ("a date that is a string",
     "MATCH (s:Store {id: 'eshop-switch'}), (r:Release {key: 'Q_3DAS'}) "
     "CREATE (s)-[:SELLS {from: '2020-09-18', source: 'test'}]->(r)"),
    ("a store listing without a source",
     "MATCH (s:Store {id: 'eshop-switch'}), (r:Release {key: 'Q_3DAS'}) CREATE (s)-[:SELLS {from: date()}]->(r)"),
    ("RELEASE_OF from a work to a work",
     "MATCH (a:Work {key: 'Q639955'}), (b:Work {key: 'Q_3DAS'}) CREATE (a)-[:RELEASE_OF {via: 'direct', source: 'test'}]->(b)"),
    ("a same-game link with no `same` flag",
     "MATCH (a:Work {key: 'Q_3DAS'}), (b:Work {key: 'Q639955'}) CREATE (a)-[:DERIVED_FROM {kind: 'port', source: 'test'}]->(b)"),
]


@pytest.mark.parametrize("why, cypher", REFUSED, ids=[r[0] for r in REFUSED])
def test_a_write_that_breaks_the_graph_type_is_refused(store, tmp_path, why, cypher):
    copy = tmp_path / "copy.rl"  # never write to the module's store: each case starts from the built fixture
    shutil.copy(store, copy)
    c = relate.connect(str(copy))
    try:
        with pytest.raises(Exception, match="ConstraintValidationFailed"):
            c.execute(cypher).fetchall()
        # A write that keeps to the graph type is accepted in the same session.
        c.execute("CREATE (:Work {key: 'Qok', title: 'Fine', year: 2001, source: 'test'})").fetchall()
        assert c.execute("MATCH (w:Work {key: 'Qok'}) RETURN count(*) AS n").fetchall() == [{"n": 1}]
    finally:
        c.rollback()
        c.close()


@pytest.mark.skipif(not STORE.exists(), reason=f"no store at {STORE}")
def test_the_committed_store_carries_the_current_graph_type(tmp_path):
    c = relate.connect(str(STORE), read_only=True)
    try:
        spec = c.execute(SHOW).fetchall()[0]["specification"]
    finally:
        c.close()
    assert spec == spec_of_schema_file(tmp_path), "rebuild the store: python -m playable.build"
