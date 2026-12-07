"""Repro: opening a single-file .rl store writable and closing it with nothing written changes the file.

relate-db 1.5.0, Python. Run: python -I repro_writable_close_rewrites.py
"""
import hashlib, os, platform, tempfile, time
import relate

def state(p):
    b = open(p, "rb").read()
    return len(b), hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns

d = tempfile.mkdtemp()
path = os.path.join(d, "store.rl")
c = relate.connect(path)
c.execute("UNWIND range(1, 2000) AS i CREATE (:Item {i: i, name: 'item ' + toString(i)})")
c.close()
print("relate", getattr(relate, "__version__", "?"), platform.system())
print("after build          ", state(path))

for label, kw in [("read-only open+close ", {"read_only": True}),
                  ("writable open+close  ", {}),
                  ("writable open+close 2", {}),
                  ("writable + read only ", {})]:
    time.sleep(1.1)
    c = relate.connect(path, **kw)
    if label.startswith("writable + read"):
        c.execute("MATCH (i:Item) RETURN count(i)").fetchall()
    c.close()
    print(label, state(path))
