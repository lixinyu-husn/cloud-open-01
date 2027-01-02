import concurrent.futures, json, os, re, ssl, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

CTX = ssl._create_unverified_context()
UA = "OmniTrueAllResearch/7.0 (https://github.com/lixinyu-husn/ai-24x7-cloud-loop; definition-closure)"
OUT = Path(os.environ.get("CLOUD_RESULT_DIR", "."))
terms = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
VERB = re.compile(r"(是|指|为|即|定义为|指的是|是指|称为|意味着|表示|包括|属于|研究|描述)")


def get(url, timeout=20, raw=False):
    last = ""
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                b = r.read(250000).decode("utf-8", "replace")
                return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            last = "HTTP %d" % e.code
            if e.code in (429, 503):
                time.sleep(1.2 * (2 ** attempt))
                continue
            return {"__err": last}
        except Exception as e:
            last = str(e)[:80]
            time.sleep(0.6 * (attempt + 1))
    return {"__err": last}


def extract_defs(title, text, term, tag):
    ss = [x.strip(" \t。；:：\n") for x in re.split(r"(?<=[。；\n])", text or "") if x.strip()]
    out = []
    for s in ss:
        if 14 <= len(s) <= 300 and (term in s or title in s) and VERB.search(s):
            if not s.startswith(("维基百科", "维基词典", "本条目")) and s not in out:
                out.append(s)
        if len(out) >= 2:
            break
    if not out:
        body = " ".join(s for s in ss if len(s) >= 10)[:250]
        if body:
            out = [body]
    return [{"src": tag % title, "text": s, "from": "cloud/v7"} for s in out]


# 1) 中文维基批量（20词/请求）
def zh_wiki_chunk(chunk):
    u = ("https://zh.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1"
         "&format=json&redirects=1&titles=" + urllib.parse.quote("|".join(chunk), safe="|"))
    j = get(u)
    if "__err" in j:
        return {t: [] for t in chunk}
    norm = {x["to"]: x["from"] for x in ((j.get("query") or {}).get("redirects") or [])}
    res = {}
    for pg in ((j.get("query") or {}).get("pages") or {}).values():
        title = pg.get("title", "")
        orig = norm.get(title, title)
        ex = pg.get("extract") or ""
        res[orig] = extract_defs(title, ex, orig, "中文维基百科《%s》") if (not pg.get("missing") and ex.strip()) else []
    return {t: res.get(t, []) for t in chunk}


t0 = time.time()
found = {}
chunks = [terms[i:i + 20] for i in range(0, len(terms), 20)]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    for r in ex.map(zh_wiki_chunk, chunks):
        found.update(r)
        time.sleep(0.4)

# 2) 对未命中词走 Wikidata 批量搜索+描述（低并发2+退避）
open1 = [t for t in terms if not found.get(t)]
def wd_one(t):
    u = ("https://www.wikidata.org/w/api.php?action=wbsearchentities&search=" +
         urllib.parse.quote(t) + "&language=zh&format=json&limit=2")
    j = get(u)
    out = []
    for h in (j.get("search") or [])[:2]:
        if h.get("label") != t and t not in str(h.get("aliases") or ""):
            continue
        qid = h.get("id")
        if not qid:
            continue
        e = get("https://www.wikidata.org/w/api.php?action=wbgetentities&ids=" + qid +
                "&format=json&props=descriptions|labels&languages=zh|en")
        ent = ((e.get("entities") or {}).get(qid)) or {}
        dz = ((ent.get("descriptions") or {}).get("zh") or {}).get("value")
        de = ((ent.get("descriptions") or {}).get("en") or {}).get("value")
        le = ((ent.get("labels") or {}).get("en") or {}).get("value")
        if dz and len(dz) >= 6:
            out.append({"src": "Wikidata %s (zh描述)" % qid, "text": "%s：%s" % (t, dz), "from": "cloud/v7"})
        if de and le:
            out.append({"src": "Wikidata %s (en: %s)" % (qid, le), "text": "%s (%s): %s" % (le, t, de), "from": "cloud/v7"})
    return t, out[:2]

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    for t, ds in ex.map(wd_one, open1[:90]):
        if ds:
            found[t] = ds
        time.sleep(0.25)

# 3) 哲学核心词走 SEP 首段
SEP_TERMS = {"知识": "knowledge", "本体论": "ontology", "认识论": "epistemology",
             "意识": "consciousness", "意义": "meaning", "信息": "information",
             "真理": "truth", "存在": "existence", "确定性": "determinism"}
for t, slug in SEP_TERMS.items():
    if found.get(t):
        continue
    html = get("https://plato.stanford.edu/entries/%s/" % slug, raw=True)
    if isinstance(html, str) and "<p>" in html:
        m = re.search(r"<p>(.{60,500}?)</p>", html, re.S)
        if m:
            txt = re.sub(r"<[^>]+>", "", m.group(1)).strip()
            found[t] = [{"src": "Stanford Encyclopedia of Philosophy: %s" % slug,
                         "text": "%s: %s" % (t, txt[:280]), "from": "cloud/v7"}]

rows = [{"term": t, "defs": found.get(t, [])} for t in terms]
closed = [r["term"] for r in rows if r["defs"]]
out = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "total": len(rows), "closed": len(closed), "open": [r["term"] for r in rows if not r["defs"]],
       "defs": sum(len(r["defs"]) for r in rows), "sec": round(time.time() - t0, 2), "rows": rows}
(OUT / "defs_v7.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("OMNI_V7_CLOUD_OK", len(closed), "/", len(rows), "defs", out["defs"], "sec", out["sec"])
