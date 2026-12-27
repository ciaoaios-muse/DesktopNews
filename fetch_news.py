import json, re, html, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from collections import defaultdict
TZ=timezone(timedelta(hours=8))
# Other sources first, CNA last as fallback. Only sources with real summaries.
SOURCES={
 "財經":[("鉅亨網","https://news.cnyes.com/rss/v1/news/category/headline"),("自由財經","https://news.ltn.com.tw/rss/business.xml"),("ETtoday","https://feeds.feedburner.com/ettoday/realtime"),("中央社","https://feeds.feedburner.com/rsscna/finance")],
 "經濟":[("自由財經","https://news.ltn.com.tw/rss/business.xml"),("Newtalk","https://newtalk.tw/rss/all"),("ETtoday","https://feeds.feedburner.com/ettoday/realtime"),("中央社","https://feeds.feedburner.com/rsscna/finance")],
 "科技":[("科技新報","https://technews.tw/feed/"),("自由時報","https://news.ltn.com.tw/rss/all.xml"),("Newtalk","https://newtalk.tw/rss/all"),("中央社","https://feeds.feedburner.com/rsscna/technology")],
 "運動":[("自由運動","https://news.ltn.com.tw/rss/sports.xml"),("ETtoday","https://feeds.feedburner.com/ettoday/realtime"),("Newtalk","https://newtalk.tw/rss/all"),("中央社","https://feeds.feedburner.com/rsscna/sport")],
 "生活":[("自由生活","https://news.ltn.com.tw/rss/life.xml"),("Newtalk","https://newtalk.tw/rss/all"),("ETtoday","https://feeds.feedburner.com/ettoday/realtime"),("中央社","https://feeds.feedburner.com/rsscna/lifehealth")],
 "國際":[("自由國際","https://news.ltn.com.tw/rss/world.xml"),("Newtalk","https://newtalk.tw/rss/all"),("ETtoday","https://feeds.feedburner.com/ettoday/realtime"),("中央社","https://feeds.feedburner.com/rsscna/intworld")],
}
PER_CAT=5; PER_SRC=2; MIN_SUMMARY=40
def clean(s): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>","",s or ""))).strip()
def fetch(url):
 req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 DesktopNews"})
 root=ET.fromstring(urllib.request.urlopen(req,timeout=20).read()); out=[]
 for it in root.iter("item"):
  t=clean(it.findtext("title")); link=clean(it.findtext("link")); desc=clean(it.findtext("description")); date=clean(it.findtext("pubDate"))
  if t and link: out.append((t,link,desc,date))
 return out
def good_summary(t,d):
 return len(d)>=MIN_SUMMARY and d!=t and "詳全文" not in d[:20]
items=[]; seen=set()
for cat,srcs in SOURCES.items():
 got=0
 for name,url in srcs:
  if got>=PER_CAT: break
  try: rows=fetch(url)
  except Exception as e: print(cat,name,e); continue
  taken=0
  for t,link,desc,date in rows:
   if got>=PER_CAT or taken>=PER_SRC: break
   key=t[:30]
   if key in seen: continue
   if not good_summary(t,desc): continue
   seen.add(key)
   items.append({"category":cat,"title":t,"summary":desc[:220],"source":name,"time":date,"url":link})
   got+=1; taken+=1
 print(cat,got)
if len(items)<12: raise SystemExit(f"too few items {len(items)}, keep old")
_g=defaultdict(list)
for _i in items: _g[_i["category"]].append(_i)
items=[_g[c][k] for k in range(max(len(v) for v in _g.values())) for c in SOURCES if k<len(_g[c])]
now=datetime.now(TZ)
json.dump({"updated_at":now.isoformat(),"edition":now.strftime("%m/%d %H:%M 更新"),"items":items},open("news.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(len(items))
