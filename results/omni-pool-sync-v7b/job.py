import base64, gzip, hashlib, json, os, sqlite3, ssl, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

CTX = ssl._create_unverified_context()
UA = "OmniPoolSync/7.0"
OUT = Path(os.environ.get("CLOUD_RESULT_DIR", "."))
REPO = "lixinyu-husn/ai-24x7-cloud-loop"
REMOTE = "pool/pool_memory.sqlite.gz"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""


def fetch(url, timeout=45):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read()


def api(method, path, body=None):
    url = "https://api.github.com/" + path
    data = json.dumps(body).encode() if body is not None else None
    h = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if TOKEN:
        h["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=45, context=CTX) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


raw_url = "https://raw.githubusercontent.com/%s/main/%s" % (REPO, REMOTE)
raw = fetch(raw_url)
print("DOWNLOADED", len(raw), hashlib.sha256(raw).hexdigest()[:16], flush=True)
db_path = OUT / "pool_memory.sqlite"
db_path.write_bytes(gzip.decompress(raw))
con = sqlite3.connect(str(db_path))
tabs = [x[0] for x in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("TABLES", [(t, con.execute("SELECT count(*) FROM %s" % t).fetchone()[0]) for t in tabs], flush=True)
before = con.execute("SELECT count(*) FROM cards").fetchone()[0]
cols = [x[1] for x in con.execute("PRAGMA table_info(cards)")]
new_cards = json.loads((OUT / "omni_cards.json").read_text(encoding="utf-8"))
ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
for c in new_cards:
    row = {}
    for col in cols:
        if col == "uid": row[col] = c["uid"]
        elif col in ("title", "name"): row[col] = c["title"]
        elif col in ("text", "content", "body", "insight"): row[col] = c["text"]
        elif col in ("cat", "category"): row[col] = "全知闭包"
        elif col in ("tags", "tag"): row[col] = "全知,信息,闭包,RULE-347,v7"
        elif col in ("ts", "created", "created_at", "time"): row[col] = ts
        elif col in ("source", "channel"): row[col] = "omni_true_all_v7"
        elif col == "salience": row[col] = 9
    con.execute("DELETE FROM cards WHERE uid=?", (c["uid"],))
    ks = list(row.keys())
    con.execute("INSERT INTO cards (%s) VALUES (%s)" % (",".join(ks), ",".join("?" for _ in ks)), [row[k] for k in ks])
con.commit()
after = con.execute("SELECT count(*) FROM cards").fetchone()[0]
con.close()
new_raw = gzip.compress(db_path.read_bytes(), compresslevel=9)
new_sha = hashlib.sha256(new_raw).hexdigest()
report = {"utc": ts, "before_cards": before, "after_cards": after,
          "old_gz_sha256": hashlib.sha256(raw).hexdigest(), "new_gz_sha256": new_sha,
          "old_bytes": len(raw), "new_bytes": len(new_raw), "token_present": bool(TOKEN),
          "cols": cols, "status": "pending"}
try:
    blob = api("POST", "repos/%s/git/blobs" % REPO,
               {"content": base64.b64encode(new_raw).decode(), "encoding": "base64"})
    ref = api("GET", "repos/%s/git/ref/heads/main" % REPO)
    parent = ref["object"]["sha"]
    tree = api("POST", "repos/%s/git/trees" % REPO,
               {"base_tree": parent, "tree": [{"path": REMOTE, "mode": "100644",
                                               "type": "blob", "sha": blob["sha"]}]})
    commit = api("POST", "repos/%s/git/commits" % REPO,
                 {"message": "omni true-all v7 pool sync %s" % ts,
                  "tree": tree["sha"], "parents": [parent]})
    api("PATCH", "repos/%s/git/refs/heads/main" % REPO, {"sha": commit["sha"]})
    back = fetch(raw_url + "?t=" + str(int(time.time())))
    back_sha = hashlib.sha256(back).hexdigest()
    report.update({"status": "ok", "commit": commit["sha"], "readback_sha256": back_sha,
                   "sha256_match": back_sha == new_sha})
    print("POOL_CLOUD_SYNC_OK", new_sha, "cards", before, "->", after, "match", back_sha == new_sha, flush=True)
except Exception as e:
    report.update({"status": "blocked", "error": str(e)[:300]})
    # 跨仓403降级：把新权威gz按700KB分片为base64文本，走Contents API无损回传本机
    b64 = base64.b64encode(new_raw).decode()
    parts = [b64[i:i + 700000] for i in range(0, len(b64), 700000)]
    for idx, part in enumerate(parts):
        (OUT / ("patch_%02d.b64" % idx)).write_text(part, encoding="ascii")
    report["patch_parts"] = len(parts)
    report["patch_sha256"] = new_sha
    print("POOL_CLOUD_SYNC_BLOCKED", str(e)[:160], "PATCH_PARTS", len(parts), "SHA256", new_sha, flush=True)
(OUT / "pool_sync_v7.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
