"""An equality lookup through a RANGE index costs O(label size) and is slower than no index (Relate 1.5.0).

    pip install relate-db==1.5.0 && python repro_index_seek.py

For each N, builds :A (indexed on key) and :C (no index) with N nodes each, then times 200 single-node lookups by key,
one statement each, and 200 lookups in one UNWIND.
"""
import time

import relate


def ms(f):
    t = time.perf_counter()
    f()
    return 1000 * (time.perf_counter() - t)


print(f"{'N':>7} | {'200 x MATCH (a:A {key:$k}) indexed':>36} | {'same, :C unindexed':>19} | {'UNWIND 200 indexed':>18} | {'UNWIND 200 unindexed':>20}")
for n in (5_000, 20_000, 40_000, 80_000):
    c = relate.connect(":memory:")
    c.execute("CREATE INDEX a_key IF NOT EXISTS FOR (n:A) ON (n.key)").fetchall()
    c.execute("UNWIND range(0, $n - 1) AS i CREATE (:A {key: 'k' + i}), (:C {key: 'k' + i})", {"n": n}).fetchall()
    c.commit()
    ks = [f"k{(i * 7919) % n}" for i in range(200)]
    a = ms(lambda: [c.execute("MATCH (a:A {key: $k}) RETURN a.key AS k", {"k": k}).fetchall() for k in ks])
    b = ms(lambda: [c.execute("MATCH (a:C {key: $k}) RETURN a.key AS k", {"k": k}).fetchall() for k in ks])
    u = ms(lambda: c.execute("UNWIND $ks AS k MATCH (a:A {key: k}) RETURN count(a) AS n", {"ks": ks}).fetchall())
    v = ms(lambda: c.execute("UNWIND $ks AS k MATCH (a:C {key: k}) RETURN count(a) AS n", {"ks": ks}).fetchall())
    print(f"{n:>7} | {a:>33.0f} ms | {b:>16.0f} ms | {u:>15.0f} ms | {v:>17.0f} ms")
    c.close()
