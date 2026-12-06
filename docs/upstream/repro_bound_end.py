"""A quantified pattern whose right end is already bound is expanded from its unbound left end.

    pip install relate-db==1.5.0 && python repro_bound_end.py
"""
import time
import relate

N = 20000  # nodes; each points to node i // 2, so chains are short and fan-in is low
c = relate.connect(":memory:")
c.execute("CREATE INDEX n_k FOR (n:N) ON (n.k)").fetchall()
c.execute("UNWIND range(0, $n - 1) AS i CREATE (:N {k: i})", {"n": N}).fetchall()
c.execute("MATCH (a:N), (b:N {k: a.k / 2}) WHERE a.k > 0 CREATE (a)-[:R]->(b)").fetchall()

QUERIES = {
    "right end bound, pattern written left to right": "MATCH (w:N {k: $k}) MATCH (v:N)-[:R]->{0,3}(w) RETURN count(v) AS n",
    "same pattern written from the bound end":       "MATCH (w:N {k: $k}) MATCH (w)<-[:R]-{0,3}(v:N) RETURN count(v) AS n",
    "right end bound inline":                         "MATCH (v:N)-[:R]->{0,3}(w:N {k: $k}) RETURN count(v) AS n",
    "var-length *0..3, right end bound":              "MATCH (w:N {k: $k}) MATCH (v:N)-[:R*0..3]->(w) RETURN count(v) AS n",
}
for name, q in QUERIES.items():
    c.execute(q, {"k": 7}).fetchall()  # warm up
    t = time.perf_counter()
    for _ in range(10):
        n = c.execute(q, {"k": 7}).fetchall()[0]["n"]
    print(f"{(time.perf_counter() - t) / 10 * 1000:8.2f} ms  n={n}  {name}")
