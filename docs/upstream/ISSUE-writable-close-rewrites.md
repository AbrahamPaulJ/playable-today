Opening a single-file `.rl` store writable and closing it, with no statement run, rewrites the file: same size, different bytes and a new mtime, every time. A read-only open leaves it untouched.

**Repro** (relate-db 1.5.0, Python 3.11, Windows; `size, sha256[:12], mtime_ns` after each step):

```
after build           (311296, '319b87b28edc', 1796664410340053900)
read-only open+close  (311296, '319b87b28edc', 1796664410340053900)
writable open+close   (311296, '324192bee04e', 1796664412668494400)
writable open+close 2 (311296, '33f7676c7bcf', 1796664413831256300)
writable + read only  (311296, '70cc443b1258', 1796664415009170900)
```

```python
import hashlib, os, tempfile, time, relate
def state(p):
    b = open(p, "rb").read(); return len(b), hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns
path = os.path.join(tempfile.mkdtemp(), "store.rl")
c = relate.connect(path)
c.execute("UNWIND range(1, 2000) AS i CREATE (:Item {i: i})"); c.close()
print(state(path))
time.sleep(1.1); relate.connect(path).close()     # writable, nothing written
print(state(path))                                  # new bytes, new mtime
```

ADR-0136 notes that "a handle checkpoints on close", so I expect this is the checkpoint-on-close. The request is to skip that checkpoint when nothing was committed since the store was opened (or since the last checkpoint).

**Why it matters:** projects that commit a `.rl` store to git, as the hackathon asks ("a saved Relate store judges can open"), see the store as modified after any writable open: `relate.connect("store.rl")` in a REPL, or a tool that opens writable by default. The diff is a binary change with no change in content, and checksums of a published store stop matching. Opening with `read_only=True` avoids it, which is what we do now.

On a copy of a larger store (about 2 MB) the first writable open+close also grew the file by about 72 KB, then stayed stable on later opens; I haven't reduced that to a small repro.

Found while building a hackathon entry on Relate 1.5.0.
