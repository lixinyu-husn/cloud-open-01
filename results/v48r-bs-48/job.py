import json,urllib.request,urllib.parse,re
h={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"zh-CN,zh;q=0.9,en;q=0.8"}
u="https://weibo.com/ajax/side/hotSearch"
kw="影视"
try:
  t=urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=25).read().decode("utf-8","ignore")
  try:
    d=json.loads(t); raw=(d.get("data") or {}).get("realtimeband") or (d.get("data") or {}).get("hotgovs") or (d.get("data") or {}).get("cards") or []
    items=[{"id":str(x.get("mid") or x.get("word") or x.get("mblog",{}).get("id") or ""),"title":x.get("word") or x.get("note") or x.get("mblog",{}).get("text") or "","author":(x.get("mblog") or {}).get("user",{}).get("screen_name") or ""} for x in raw]
  except Exception:
    items=[{"id":m,"title":m} for m in list(dict.fromkeys(re.findall(r'"word":"([^"]{2,80})"',t)))[:60]]
  out={"lane":48,"domain":"video_weibo","kw":kw,"url":u,"count":len(items),"items":items}
except Exception as e:
  out={"lane":48,"domain":"video_weibo","kw":kw,"url":u,"count":0,"error":str(e)[:200],"items":[]}
json.dump(out,open("BLINDSPOT_SHARD.json","w"),ensure_ascii=False)
