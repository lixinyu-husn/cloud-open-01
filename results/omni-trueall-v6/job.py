import concurrent.futures, json, os, re, ssl, time, urllib.parse, urllib.request
from pathlib import Path

CTX = ssl._create_unverified_context()
UA = "Mozilla/5.0 OmniTrueAll/6.0 (definition closure research)"
OUT = Path(os.environ.get("CLOUD_RESULT_DIR", "."))
terms = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
DEF_PAT = re.compile(r"[^。；\n]{0,40}(?:是|指|为|即|定义为|指的是|是指|称为|意味着|表示)[^。；\n]{0,220}[。；]")


def get(url, timeout=9):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.status, r.read(60000).decode("utf-8", "replace")


def sentences(text, term, limit=2):
    out = []
    for s in DEF_PAT.findall(text or ""):
        s = s.strip(" 。；:：")
        if term in s and 12 <= len(s) <= 260 and not s.startswith(("维基百科", "维基词典")):
            if s not in out:
                out.append(s)
        if len(out) >= limit:
            break
    return out


def zh_wiki(t):
    u = "https://zh.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&format=json&redirects=1&titles=" + urllib.parse.quote(t)
    st, body = get(u)
    j = json.loads(body)
    pages = (j.get("query") or {}).get("pages") or {}
    for pg in pages.values():
        if pg.get("missing") is not None:
            continue
        ex = pg.get("extract") or ""
        ss = sentences(ex, t)
        if ss:
            return [{"src": "中文维基百科《%s》" % pg.get("title", t), "text": s, "from": "cloud/zh_wiki_api"} for s in ss]
        if ex.strip():
            return [{"src": "中文维基百科《%s》" % pg.get("title", t), "text": ex.strip()[:260], "from": "cloud/zh_wiki_api"}]
    return []


def wikidata(t):
    u = "https://www.wikidata.org/w/api.php?action=wbsearchentities&search=" + urllib.parse.quote(t) + "&language=zh&format=json&limit=2"
    st, body = get(u)
    j = json.loads(body)
    hits = j.get("search") or []
    out = []
    for h in hits[:2]:
        if h.get("label") != t and t not in str(h.get("aliases") or ""):
            continue
        qid = h.get("id")
        if not qid:
            continue
        u2 = "https://www.wikidata.org/w/api.php?action=wbgetentities&ids=" + qid + "&format=json&props=descriptions|labels&languages=zh|en"
        _, b2 = get(u2)
        ent = ((json.loads(b2).get("entities") or {}).get(qid)) or {}
        desc_zh = ((ent.get("descriptions") or {}).get("zh") or {}).get("value")
        desc_en = ((ent.get("descriptions") or {}).get("en") or {}).get("value")
        label_en = ((ent.get("labels") or {}).get("en") or {}).get("value")
        if desc_zh and len(desc_zh) >= 8:
            out.append({"src": "Wikidata %s(zh描述)" % qid, "text": "%s：%s" % (t, desc_zh), "from": "cloud/wikidata"})
        if desc_en and label_en:
            out.append({"src": "Wikidata %s(en描述)" % qid, "text": "%s (%s): %s" % (label_en, t, desc_en), "from": "cloud/wikidata"})
    return out[:2]


def wiktionary(t):
    u = "https://en.wiktionary.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&format=json&redirects=1&titles=" + urllib.parse.quote(t)
    st, body = get(u)
    j = json.loads(body)
    for pg in ((j.get("query") or {}).get("pages") or {}).values():
        if pg.get("missing") is not None:
            continue
        ex = (pg.get("extract") or "").strip()
        if ex:
            return [{"src": "Wiktionary《%s》" % pg.get("title", t), "text": ex[:260], "from": "cloud/wiktionary"}]
    return []


def fetch(t):
    rec = {"term": t, "defs": [], "sources_ok": []}
    for fn, tag in [(zh_wiki, "zh_wiki"), (wikidata, "wikidata"), (wiktionary, "wiktionary")]:
        try:
            defs = fn(t)
            if defs:
                rec["defs"].extend(defs)
                rec["sources_ok"].append(tag)
        except Exception as e:
            rec.setdefault("errors", {})[tag] = str(e)[:80]
    return rec


t0 = time.time()
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    rows = list(ex.map(fetch, terms))
closed = [r["term"] for r in rows if r["defs"]]
out = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
       "total": len(rows), "closed": len(closed), "open": [r["term"] for r in rows if not r["defs"]],
       "defs": sum(len(r["defs"]) for r in rows), "sec": round(time.time() - t0, 2), "rows": rows}
(OUT / "defs_v6.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("OMNI_V6_CLOUD_OK", len(closed), "/", len(rows), "defs", out["defs"], "sec", out["sec"])
