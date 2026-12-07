"""Repro: a read_only connection accepts writes inside an explicit transaction; only COMMIT refuses.

relate-db 1.5.0, Python. Run: python -I repro_readonly_txn_write.py
"""
import os, platform, tempfile
import relate

d = tempfile.mkdtemp()
path = os.path.join(d, "store.rl")
w = relate.connect(path)
w.execute("CREATE (:Item {name: 'a'})")
w.close()

ro = relate.connect(path, read_only=True)
print("relate", getattr(relate, "__version__", "?"), platform.system())

# 1. autocommit write on a read-only connection: refused at once (expected)
try:
    ro.execute("CREATE (:Item {name: 'auto'})")
    print("1. autocommit CREATE: accepted")
except relate.Error as e:
    print("1. autocommit CREATE: refused ->", type(e).__name__, e)

# 2. the same write inside an explicit transaction
ro.autocommit = False
try:
    ro.execute("CREATE (:Item {name: 'txn'})")
    n = ro.execute("MATCH (i:Item) RETURN count(i) AS n").fetchall()
    print("2. CREATE inside a transaction: accepted; the transaction now sees", n)
except relate.Error as e:
    print("2. CREATE inside a transaction: refused ->", type(e).__name__, e)
try:
    ro.commit()
    print("3. COMMIT: accepted")
except relate.Error as e:
    print("3. COMMIT: refused ->", type(e).__name__, e)
ro.close()
