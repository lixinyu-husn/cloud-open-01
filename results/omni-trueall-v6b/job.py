import concurrent.futures, json, os, re, ssl, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

CTX = ssl._create_unverified_context()
UA = "OmniTrueAllResearch/6.0 (https://github.com/lixinyu-husn/ai-24x7-cloud-loop; definition-closure)"
OUT = Path(os.environ.get("CLOUD_RESULT_DIR", "."))
terms = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
VERB = re.compile(r"(是|指|为|即|定义为|指的是|是指|称为|意味着|表示|包括|属于)")


def get(url, timeout=20):
    last = ""
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                return json.loads(r.read(200000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            last = "HTTP %d" % e.code
            if e.code in (429, 503):
                time.sleep(1.5 * (2 ** attempt))
                continue
            return {"__err": last}
        except Exception as e:
            last = str(e)[:80]
            time.sleep(0.8 * (attempt + 1))
    return {"__err": last}


def extract_defs(title, text, term):
    ss = [x.strip(" \t。；:：\n") for x in re.split(r"(?<=[。；\n])", text or "") if x.strip()]
    out = []
    for s in ss:
        if len(s) < 18 or len(s) > 300:
            continue
        if term in s or title in s:
            if VERB.search(s) and not s.startswith(("维基百科", "维基词典", "本条目")):
                if s not in out:
                    out.append(s)
        if len(out) >= 2:
            break
    if not out:
        body = " ".join(s for s in ss if len(s) >= 12)[:260]
        if body:
            out = [body]
    return out


def batch_wiki(chunk):
    titles = "|".join(chunk)
    u = ("https://zh.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1"
         "&format=json&redirects=1&titles=" + urllib.parse.quote(titles, safe="|"))
    j = get(u)
    if "__err" in j:
        return {t: {"err": j["__err"]} for t in chunk}
    norm = {x["to"]: x["from"] for x in ((j.get("query") or {}).get("redirects") or [])}
    pages = (j.get("query") or {}).get("pages") or {}
    by_title = {}
    for pg in pages.values():
        title = pg.get("title", "")
        orig = norm.get(title, title)
        ex = pg.get("extract") or ""
        by_title[orig] = {"title": title, "extract": ex, "missing": pg.get("missing") is not None}
    out = {}
    for t in chunk:
        pg = by_title.get(t)
        if not pg or pg["missing"] or not pg["extract"].strip():
            out[t] = {"defs": [], "status": "missing" if (not pg or pg["missing"]) else "empty"}
            continue
        ss = extract_defs(pg["title"], pg["extract"], t)
        out[t] = {"defs": [{"src": "中文维基百科《%s》" % pg["title"], "text": s,
                            "from": "cloud/zh_wiki_batch"} for s in ss],
                  "status": "ok"}
    return out


chunks = [terms[i:i + 20] for i in range(0, len(terms), 20)]
t0 = time.time()
merged = {}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    for res in ex.map(batch_wiki, chunks):
        merged.update(res)
        time.sleep(0.5)
# 串行补抓 429/missing 的高价值核心词（单请求，带退避）
CORE = ["全知", "信息", "知识", "含义", "不确定性", "熵", "数据", "信号", "载体", "客观世界", "运动",
        "决策", "视角", "内容", "消息", "意义", "本体论", "认识论", "宇宙", "意识", "语义", "定义", "解释"]
retry_terms = [t for t in CORE if not merged.get(t, {}).get("defs")]
for t in retry_terms:
    r = batch_wiki([t])
    merged.update(r)
    time.sleep(0.35)

rows = []
for t in terms:
    ds = merged.get(t, {}).get("defs", [])
    rows.append({"term": t, "defs": ds, "status": merged.get(t, {}).get("status", "miss")})
closed = [r["term"] for r in rows if r["defs"]]
out = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "total": len(rows), "closed": len(closed), "open": [r["term"] for r in rows if not r["defs"]],
       "defs": sum(len(r["defs"]) for r in rows), "sec": round(time.time() - t0, 2), "rows": rows}
(OUT / "defs_v6.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("OMNI_V6B_CLOUD_OK", len(closed), "/", len(rows), "defs", out["defs"], "sec", out["sec"])
