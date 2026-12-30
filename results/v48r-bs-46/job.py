import json,urllib.request,urllib.parse,re
h={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"zh-CN,zh;q=0.9,en;q=0.8"}
u="https://channels.weixin.qq.com/"
kw="美食"
try:
  t=urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=30).read().decode("utf-8","ignore")
  ids=list(dict.fromkeys(re.findall(r'"(?:noteId|note_id|photo_id|aweme_id|vid|qipuId|video_id|feedId)":"?([A-Za-z0-9_-]{6,32})',t)))[:150]
  titles=list(dict.fromkeys(re.findall(r'"(?:title|desc|caption|name)":"([^"\\]{4,120})"',t)))[:150]
  items=[{"id":v,"title":titles[i] if i<len(titles) else "","source":"video_shipinhao"} for i,v in enumerate(ids)] or [{"id":x,"title":x,"source":"text"} for x in titles[:80]]
  out={"lane":46,"domain":"video_shipinhao","kw":kw,"url":u,"count":len(items),"items":items}
except Exception as e:
  out={"lane":46,"domain":"video_shipinhao","kw":kw,"url":u,"count":0,"error":str(e)[:200],"items":[]}
json.dump(out,open("BLINDSPOT_SHARD.json","w"),ensure_ascii=False)
