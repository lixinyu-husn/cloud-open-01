import json, os, ssl, time, urllib.parse, urllib.request
from pathlib import Path
CTX = ssl._create_unverified_context()
UA = "Mozilla/5.0 OmniTrueAll/6.0"
URLS = {
 "zh_wiki_rest": "https://zh.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote("信息"),
 "zh_wiki_api": "https://zh.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&format=json&titles=" + urllib.parse.quote("信息"),
 "en_wiki_rest": "https://en.wikipedia.org/api/rest_v1/page/summary/Information",
 "en_wiki_api": "https://en.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&format=json&titles=Information",
 "wikidata": "https://www.wikidata.org/w/api.php?action=wbgetentities&ids=Q420&format=json&props=descriptions&languages=zh|en",
 "wiktionary": "https://en.wiktionary.org/w/api.php?action=query&prop=extracts&exintro=1&format=json&titles=information",
 "sep": "https://plato.stanford.edu/entries/information/",
 "baidu_baike": "https://baike.baidu.com/item/%E4%BF%A1%E6%81%AF",
 "zh_m_wiki": "https://zh.m.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote("信息"),
}
rows = []
for name, u in URLS.items():
    t0 = time.time()
    try:
        req = urllib.request.Request(u, headers={"User-Agent": UA})
        r = urllib.request.urlopen(req, timeout=10, context=CTX)
        body = r.read(12000).decode("utf-8", "replace")
        rows.append({"name": name, "status": r.status, "ms": int((time.time()-t0)*1000), "bytes": len(body), "sample": body[:180]})
    except Exception as e:
        rows.append({"name": name, "status": 0, "ms": int((time.time()-t0)*1000), "err": str(e)[:120]})
out = Path(os.environ.get("CLOUD_RESULT_DIR", ".")) / "source_probe.json"
out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
print("SOURCE_PROBE", [(x["name"], x["status"], x["ms"]) for x in rows])
