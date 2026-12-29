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

# General (mixed-category) feeds must prove they belong to the category:
# a keyword hit in the title (summary hits are too often incidental).
# Dedicated feeds need a title hit or two summary hits, no exclusions,
# so a stray entertainment/life item in a finance feed is dropped too.
# A category may end up with fewer than PER_CAT items; never pad it with
# off-topic stories from a general feed.
GENERAL_URLS={
 "https://feeds.feedburner.com/ettoday/realtime",
 "https://newtalk.tw/rss/all",
 "https://news.ltn.com.tw/rss/all.xml",
}
KEYWORDS={
 "財經":"股 ETF 基金 債券 匯率 新台幣 美元 央行 升息 降息 通膨 物價 營收 獲利 EPS 上市 掛牌 申購 中籤 外資 投信 期貨 油價 金價 房市 房價 銀行 保險 金融 關稅 貿易 出口 進口 景氣 消費信心 費率 違約交割 成交量 買超 賣超 指數 配息 股利 財報 投資人 資本市場".split(),
 "經濟":"經濟 景氣 GDP 成長率 通膨 物價 CPI 消費信心 就業 失業 薪資 最低工資 關稅 貿易 出口 進口 產業 製造業 供應鏈 投資 央行 利率 匯率 新台幣 財政 預算 稅收 房市 能源 電價 油價 營收 企業 貸款 民間消費 消費支出 零售 調薪 年終獎金 觀光收入 訂單 生產".split(),
 "科技":"AI 人工智慧 半導體 晶片 晶圓 台積電 輝達 NVIDIA OpenAI Google 蘋果 iPhone 手機 電腦 軟體 程式 資安 駭客 個資 機器人 無人機 資料中心 雲端 網路 5G 6G 電池 儲能 太空 NASA 衛星 量子 面板 OLED 顯示卡 伺服器 科技 數位 輸入法 演算法 模型 晶圓廠 光子 通訊 儲存 作業系統 應用程式".split(),
 "運動":"棒球 中職 洋投 投手 打者 全壘打 一軍 籃球 TPBL NBA 足球 網球 羽球 桌球 高爾夫 奧運 選手 球隊 聯賽 MVP 橄欖球 排球 馬拉松 路跑 游泳 拳擊 賽事 球員 晉級 盃賽 運動員 體育".split(),
 "生活":"天氣 氣象 冷氣團 降雨 健康 醫師 醫院 疫苗 流感 糖尿病 癌 腫塊 腫瘤 飲食 火鍋 美食 餐廳 咖啡 旅遊 觀光 連假 交通 叫車 駕照 換照 駕訓 健保 藥品 展覽 美術館 文化 教育 學校 料理 辦桌 郵局 機場 咖啡豆 天文 地震 颱風 空氣品質 食安 食品安全 寵物".split(),
 "國際":"美國 川普 中國 日本 韓國 俄羅斯 烏克蘭 歐洲 歐盟 英國 法國 德國 印度 泰國 緬甸 古巴 哈瓦那 伊朗 以色列 巴勒斯坦 北韓 菲律賓 越南 印尼 澳洲 加拿大 墨西哥 巴西 國際 外交 聯合國 北約 戰爭 空襲 飛彈 停火 美軍 俄軍 烏軍 波灣 中東 孟加拉 捷克 布拉格 曼谷 東京 首爾 北京 華盛頓 倫敦 巴黎".split(),
}
EXCLUSIONS={
 "財經":"基金會 義賣 募款 賠償 叫車 洋投 棒球 中職 籃球 足球 韓劇 戲劇 影集 演唱會 女星 男星 火鍋 涮肉 麥當勞店員 縣長視察 人事案".split(),
 "經濟":"廢死 公投 殉職 賠償 食品 食安 胡椒 下架 洋投 棒球 中職 籃球 足球 韓劇 戲劇 影集 演唱會 女星 男星 火鍋 涮肉 麥當勞店員 割頸 縱火 廚神 辦桌".split(),
 "科技":"美軍 空襲 飛彈 國防部長 陸軍司令 縣長視察 縣府人事 人事案 食堂 乳房腫塊 火鍋 涮肉 洋投 棒球 演唱會 女星 男星 韓劇 景氣燈號 IPO 申購 凍資".split(),
 "運動":"出租 辦桌 帥哥 百大 美食 女星 男星 演唱會 韓劇 戲劇 再婚 離婚 火鍋 涮肉 麥當勞店員 縣長視察".split(),
 "生活":"市長 鄰長 參選 競選 選舉 洋投 棒球 中職 空襲 飛彈 美軍 縱火 割頸 政治獻金 貸款 議題覆蓋率".split(),
 "國際":"政治獻金 立委 火鍋 涮肉 麥當勞店員 縣長視察 鄰長 市長與鄰長 縱火 割頸 廚神 辦桌 獨居男".split(),
}
def _hit(text,kw):
 if kw.isascii():
  return re.search(r"(?<![A-Z0-9])"+re.escape(kw.upper())+r"(?![A-Z0-9])",text.upper()) is not None
 return kw in text
TW_LOCAL="台北 新北 桃園 台中 台南 高雄 基隆 新竹 嘉義 宜蘭 花蓮 台東 屏東 彰化 南投 雲林 苗栗 澎湖 金門 馬祖".split()
INTL_AFFAIRS="外交 大使 駐 訪問 協定 制裁 軍演 美軍 空襲 飛彈 停火 戰爭 聯合國 北約 峰會 會談".split()
def on_topic(cat,t,d,url):
 if any(_hit(t,x) for x in EXCLUSIONS[cat]): return False
 if cat=="國際" and any(x in t for x in TW_LOCAL) and not any(x in t for x in INTL_AFFAIRS): return False
 title_hits=sum(1 for kw in KEYWORDS[cat] if _hit(t,kw))
 if url in GENERAL_URLS:
  return title_hits>=1
 return title_hits>=1 or sum(1 for kw in KEYWORDS[cat] if _hit(d,kw))>=2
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
   if not on_topic(cat,t,desc,url): continue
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
