A connection opened with `read_only=True` refuses an autocommit write at once, but inside an explicit transaction the same write is accepted, and later reads in that transaction see it. Only `COMMIT` refuses it.

**Repro** (relate-db 1.5.0, Python 3.11, Windows; script below):

```
1. autocommit CREATE: refused -> OperationalError semantic error: WriteOnReadOnlyAccessDatabase: No write operations are allowed on this database. ...
2. CREATE inside a transaction: accepted; the transaction now sees [{'n': 2}]
3. COMMIT: refused -> OperationalError semantic error: WriteOnReadOnlyAccessDatabase: ...
```

```python
import os, tempfile, relate
path = os.path.join(tempfile.mkdtemp(), "store.rl")
w = relate.connect(path); w.execute("CREATE (:Item {name: 'a'})"); w.close()

ro = relate.connect(path, read_only=True)
ro.autocommit = False
ro.execute("CREATE (:Item {name: 'txn'})")                         # accepted
print(ro.execute("MATCH (i:Item) RETURN count(i) AS n").fetchall())  # [{'n': 2}]
ro.commit()                                                         # WriteOnReadOnlyAccessDatabase
```

**Why it matters:** the Python README describes read-only as "load once, refuse writes and checkpoints", and the autocommit path does refuse at the statement. In a transaction, a caller (or an agent driving the connection) gets a successful write and sees its own result, and only learns at commit that nothing could be kept. If it rolls back instead of committing, it never finds out.

I can see this matches ADR-0136 §4 (the fence is at `try_wal_commit` / checkpoint), so this may be intended. If so, a sentence in the Python README would settle it. If not, refusing the write statement itself on a read-only connection would make the two paths consistent.

We rely on the current behaviour in one place: a "what if this were delisted" query that writes inside a read-only transaction and always rolls back, so the engine itself guarantees the change can't be kept. If you change it, we fall back to a temporary copy, so please don't keep it on our account.

Found while building a hackathon entry on Relate 1.5.0.
