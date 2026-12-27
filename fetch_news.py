import json, re, html, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
TZ=timezone(timedelta(hours=8))
def gnews(q): return "https://news.google.com/rss/search?q="+urllib.parse.quote(q+" when:2d")+"&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"
SOURCES={
 "財經":[("鉅亨網","https://news.cnyes.com/rss/v1/news/category/headline"),("Google新聞",gnews("台股 財經"))],
 "經濟":[("中央社","https://feeds.feedburner.com/rsscna/finance"),("Google新聞",gnews("site:money.udn.com OR site:ctee.com.tw 經濟"))],
 "科技":[("中央社","https://feeds.feedburner.com/rsscna/technology"),("Google新聞",gnews("AI 科技 台灣"))],
 "運動":[("中央社","https://feeds.feedburner.com/rsscna/sport"),("Google新聞",gnews("健康 運動科學"))],
 "生活":[("中央社","https://feeds.feedburner.com/rsscna/lifehealth"),("Google新聞",gnews("台灣 生活 旅遊"))],
 "國際":[("中央社","https://feeds.feedburner.com/rsscna/intworld"),("Google新聞",gnews("國際大事"))],
}
def clean(s): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>","",s or ""))).strip()
def fetch(url):
 req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 DesktopNews"})
 data=urllib.request.urlopen(req,timeout=20).read()
 root=ET.fromstring(data); out=[]
 for it in root.iter("item"):
  t=clean(it.findtext("title")); link=clean(it.findtext("link")); desc=clean(it.findtext("description")); date=clean(it.findtext("pubDate"))
  src=it.find("source"); sname=clean(src.text) if src is not None else ""
  if t and link: out.append((t,link,desc,date,sname))
 return out
items=[]; seen=set()
for cat,srcs in SOURCES.items():
 got=0
 for name,url in srcs:
  try: rows=fetch(url)
  except Exception as e: print(cat,name,e); continue
  for t,link,desc,date,sname in rows:
   key=t[:30]
   if key in seen: continue
   seen.add(key)
   summary=desc[:220] if desc and desc!=t else t
   items.append({"category":cat,"title":t,"summary":summary,"source":sname or name,"time":date,"url":link})
   got+=1
   if got>=5: break
  if got>=5: break
if len(items)<6: raise SystemExit(f"too few items {len(items)}, keep old")
# interleave categories for carousel variety
from collections import defaultdict
_g=defaultdict(list)
for _i in items: _g[_i["category"]].append(_i)
items=[_g[c][k] for k in range(max(len(v) for v in _g.values())) for c in SOURCES if k<len(_g[c])]
now=datetime.now(TZ)
json.dump({"updated_at":now.isoformat(),"edition":now.strftime("%m/%d %H:%M 更新"),"items":items},open("news.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(len(items))
