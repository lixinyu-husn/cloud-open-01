import json,urllib.request,urllib.parse,re
h={"User-Agent":"OmniIntelResearch/1.0 (https://github.com/lixinyu-husn/ai-24x7-cloud-loop; research bot)","Accept":"application/json"}
urls=["https://api.wikimedia.org/core/v1/wikipedia/%s/search/page?q=%s&limit=100",
      "https://%s.wikipedia.org/w/api.php?action=query&list=search&srsearch=%s&format=json&srlimit=100"]
lang=zh; kw=科技
items=[]
for tpl in urls:
  try:
    u=tpl%(lang,urllib.parse.quote(kw))
    t=urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=25).read().decode("utf-8","ignore")
    d=json.loads(t)
    if "pages" in d:
      items=[{"id":str(x.get("key") or x.get("title")),"title":x.get("title") or x.get("key"),"url":x.get("url") or ("https://"+lang+".wikipedia.org/wiki/"+urllib.parse.quote(str(x.get("key") or ""))),"snippet":str(x.get("description") or "")[:160]} for x in (d.get("pages") or [])]
    else:
      items=[{"id":str(x.get("pageid")),"title":x.get("title"),"snippet":re.sub("<[^>]+>","",x.get("snippet") or ""),"url":"https://"+lang+".wikipedia.org/wiki/"+urllib.parse.quote(str(x.get("title") or "").replace(" ","_"))} for x in ((d.get("query") or {}).get("search") or [])]
    if items: break
  except Exception as e:
    err=str(e)[:120]
if not items:
  out={"lane":10,"domain":"text_wikipedia","count":0,"error":err if 'err' in dir() else "empty","items":[]}
else:
  out={"lane":10,"domain":"text_wikipedia","count":len(items),"items":items}
json.dump(out,open("BLINDSPOT_SHARD.json","w"),ensure_ascii=False)
