import json,urllib.request,urllib.parse,re
h={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"zh-CN,zh;q=0.9,en;q=0.8"}
u="https://f-droid.org/repo/index-v1.json"
kw="游戏"
try:
  d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=90).read().decode("utf-8","ignore"))
  ps=d.get("packages") or []
  items=[{"id":x.get("packageName"),"title":x.get("name"),"author":",".join(x.get("authorName",[]) or []),"summary":(x.get("summary") or "")[:200],"version":(x.get("suggestedVersionName") or ""),"category":x.get("categories")} for x in ps]
  out={"lane":47,"domain":"software_fdroid","kw":kw,"url":u,"count":len(items),"items":items}
except Exception as e:
  out={"lane":47,"domain":"software_fdroid","kw":kw,"url":u,"count":0,"error":str(e)[:200],"items":[]}
json.dump(out,open("BLINDSPOT_SHARD.json","w"),ensure_ascii=False)
