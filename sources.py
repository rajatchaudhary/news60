import engine as e
feeds={"ESPNcricinfo":"https://www.espncricinfo.com/rss/content/story/feeds/0.xml","BBC Cricket":"https://feeds.bbci.co.uk/sport/cricket/rss.xml","Express Cricket":"https://indianexpress.com/section/sports/cricket/feed/","BBC Sport":"https://feeds.bbci.co.uk/sport/rss.xml","Express Sport":"https://indianexpress.com/section/sports/feed/","Guardian Cricket":"https://www.theguardian.com/sport/cricket/rss"}
feeds.update({"India": e.FEEDS["India"], "World": e.FEEDS["World"]})
GENERAL={"India":"Indian Express","World":"BBC News"}
def visible(section,scope):
    if scope=="All news":return True
    if scope in GENERAL:return section==scope
    if section in GENERAL:return False
    return scope=="All sports" or (section=="Cricket" if scope=="Cricket only" else section!="Cricket")

import re
from html import unescape
from urllib.parse import urlsplit

def text(raw):
    return e.clean(e.BeautifulSoup(raw or "", "html.parser").get_text(" ",strip=True)).replace("Continue reading…","").strip()

def read(name,rolling,timezone=None):
    now=e.dt.datetime.now().astimezone(timezone)
    start=now-e.dt.timedelta(days=1) if rolling else now.replace(hour=0,minute=0,second=0,microsecond=0)
    rows=[]
    for item in e.ET.fromstring(e.get(feeds[name])).findall(".//item"):
        try:
            stamp=e.email.utils.parsedate_to_datetime(item.findtext("pubDate") or "").astimezone(timezone)
        except (ValueError,TypeError,OverflowError):
            continue
        link=(item.findtext("url") or item.findtext("link") or "").strip()
        url=urlsplit(link)
        if url.scheme!="https" or url.hostname not in {"www.bbc.com","www.bbc.co.uk","www.theguardian.com","www.cricinfo.com","www.espncricinfo.com","indianexpress.com"} or not start<=stamp<=now:
            continue
        title=e.clean(unescape(item.findtext("title") or ""))
        if not title: continue
        sport="Cricket" if name.endswith("Cricket") or name=="ESPNcricinfo" or "/cricket/" in link else "Sport"
        if sport=="Sport":
            match=re.search(r'/sports?/(football|tennis|hockey|badminton|chess|rugby|golf|formula1|basketball|athletics|boxing|kabaddi|wrestling)',link)
            if match: sport=match[1].title()
        source={"Express":"Indian Express","BBC":"BBC Sport","Guardian":"The Guardian"}.get(name.split()[0],name)
        if name in GENERAL:
            sport,source=name,GENERAL[name]
        photos=[n.get("url") for n in item if n.get("url") and n.tag.split("}")[-1] in ("thumbnail","content","enclosure")]
        if item.findtext("coverImages"): photos.append(item.findtext("coverImages"))
        rows.append(dict(photos=list(dict.fromkeys(reversed(photos))),title=title,source=source,section=sport,link=link,date=stamp.isoformat(),summary=text(item.findtext("description"))))
    return rows

def fetch(rolling=False,timezone=None):
    seen=set()
    rows=[]
    missing=[]
    with e.futures.ThreadPoolExecutor(6) as pool:
        jobs={k:pool.submit(read,k,rolling,timezone) for k in feeds}
        for name,job in jobs.items():
            try: items=job.result()
            except Exception:
                missing.append(name)
                continue
            for row in items:
                keys={row["link"].split("?")[0],re.sub(r'\W+','',row["title"].casefold())}
                if keys & seen: continue
                seen.update(keys)
                rows.append(row)
    rows.sort(key=lambda r:r["date"],reverse=True)
    rows.sort(key=lambda r:r["section"]!="Cricket")
    return rows,missing

def excerpt(row):
    lines=[]
    if row["source"]!="ESPNcricinfo":
        try:
            soup=e.BeautifulSoup(e.get(row["link"]),"html.parser")
            for n in soup.select("aside,nav,footer,script,.related-articles,.paywall,figure"):
                n.decompose()
            nodes=soup.select('#pcl-full-content p, .story_details p, article [data-component="text-block"] p, #maincontent p') or soup.select("article p")
            for p in nodes:
                line=e.clean(p.get_text(" ",strip=True))
                if len(line)>40 and not re.search(r"subscribe|also read|click here|sign up|follow us|newsletter|advertisement|copyright|premium story",line,re.I):
                    lines.append(line)
        except e.requests.RequestException:
            pass
    return " ".join(lines) or row["summary"] or row["title"]

def drafts(rows):
    with e.futures.ThreadPoolExecutor(5) as pool:
        articles=list(pool.map(excerpt,rows))
    # Allocate the minute across stories, preserving sentence endings when possible.
    # Short feed previews leave room for longer reports elsewhere in the roundup.
    choices={0:(0,[])}
    target=157/len(rows)
    for row,article in zip(rows,articles):
        options={}
        prefix=[]
        for sentence in re.split(r'(?<=[.?!]) +(?=[A-Z0-9“‘"])',article):
            if sentence in prefix: continue
            prefix.append(sentence)
            chunk=" ".join(prefix)
            n=len(chunk.split())
            if n>175:break
            options[n]=chunk
        for alt in (row["summary"],row["title"]):
            n=len(alt.split())
            if 0<n<=175: options.setdefault(n,alt)
        candidates={}
        for total,(cost,parts) in choices.items():
            for n,chunk in options.items():
                if total+n>175:continue
                score=cost+(n-target)**2
                if total+n not in candidates or score<candidates[total+n][0]:
                    candidates[total+n]=(score,parts+[chunk])
        if not candidates:
            return [item["title"] for item in rows]
        choices=candidates
    best=min(choices,key=lambda n:(n<140,choices[n][0]+8*(157-n)**2))
    return choices[best][1]
