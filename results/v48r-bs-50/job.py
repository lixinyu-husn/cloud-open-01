import json,urllib.request,urllib.parse,re
h={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"zh-CN,zh;q=0.9,en;q=0.8"}
u="https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch=2026&format=json&srlimit=100&srnamespace=0"
kw="2026"
try:
  d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=40).read().decode("utf-8","ignore"))
  items=[{"id":str(x.get("pageid")),"title":x.get("title"),"snippet":re.sub("<[^>]+>","",x.get("snippet") or ""),"url":"https://"+u.split("/")[2]+"/wiki/"+urllib.parse.quote(x.get("title","").replace(" ","_"))} for x in ((d.get("query") or {}).get("search") or [])]
  out={"lane":50,"domain":"text_wikipedia","kw":kw,"url":u,"count":len(items),"items":items}
except Exception as e:
  out={"lane":50,"domain":"text_wikipedia","kw":kw,"url":u,"count":0,"error":str(e)[:200],"items":[]}
json.dump(out,open("BLINDSPOT_SHARD.json","w"),ensure_ascii=False)
