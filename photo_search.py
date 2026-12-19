"""Find article photos and related coverage from the current feed list."""
import re
from urllib.parse import urljoin
import engine as e
from PIL import Image
import numpy as np

STOP=set("this that with will would what after from over amid against when where about into have their been before first more says could than england india indian cricket test match news live updates today watch world team sports latest highlights series time score day second third final".split())

def tokens(text):
    return set(re.findall(r"[a-z]{4,}|[0-9]{3,}",text.lower()))-STOP

def related(row,reports):
    def key(r):
        return tokens(r["title"]),tokens(r["title"]+" "+r.get("summary","")[:300])
    head,all_words=key(row)
    scored=[]
    for item in reports:
        if item["link"]==row["link"]:continue
        if item["section"]!=row["section"] and {item["section"],row["section"]}!={"World","India"}:continue
        title,words=key(item)
        hit=len(title&head)
        overlap=len(all_words&words)
        if hit>=3 or (hit>=1 and overlap>=4) or (hit>=2 and overlap>=3):
            scored.append((hit*2+overlap+(item["source"]!=row["source"]),item))
    return [r for _,r in sorted(scored,key=lambda v:-v[0])[:3]]

def article_urls(row):
    if row.get("social"):return row["photos"]
    urls=list(row.get("photos",[]))[:3]
    try:
        doc=e.BeautifulSoup(e.get(row["link"]),"html.parser")
        urls[:0]=[n["content"] for n in doc.select('meta[property="og:image"][content],meta[name="twitter:image"][content]')]
        for tag in doc.select("aside,nav,footer,.related-articles,.paywall,header"):tag.decompose()
        for img in doc.select('article figure img, #pcl-full-content img, .story_details figure img, [data-component="image-block"] img, #maincontent figure img'):
            src=img.get("data-lazy-src") or img.get("data-src") or img.get("src","")
            if not src or re.search(r"logo|avatar|sprite|placeholder|author|icon|advert",src,re.I):continue
            urls.append(urljoin(row["link"],src))
    except (e.requests.RequestException,ValueError):pass
    return list(dict.fromkeys(urls))[:9]

def find(row,reports,load,social=False):
    found=[]
    seen=set()
    def gather(report,limit):
        for url in article_urls(report):
            if url in seen:continue
            seen.add(url)
            try:pair=load(url)
            except (e.requests.RequestException,OSError,ValueError,Image.DecompressionBombError):continue
            if not pair:continue
            im,link=pair
            small=np.asarray(im.convert("L").resize((17,16)),dtype=float)
            sig=small[:,1:]>small[:,:-1]
            if small.std()<5:continue
            duplicate=next((i for i,a in enumerate(found) if np.mean(a[3]!=sig)<.105),None)
            size=im.width*im.height
            im.thumbnail((1400,1120))
            entry=(im,link,report,sig,size)
            if duplicate is None:found.append(entry)
            elif found[duplicate][2]==report and found[duplicate][4]<size:found[duplicate]=entry
            if len(found)>=limit:break
    gather(row,4 if reports or social else 6)
    articles=related(row,reports)
    posts=[]
    if social:
        from social_photos import candidates
        posts=candidates(row)
    # Reserve one slot for related reporting and favour different publishers.
    if articles and len(found)<6:
        gather(articles.pop(0),len(found)+1)
    publishers=set()
    for post in posts:
        if len(found)>=6:break
        if post["source"] in publishers:continue
        before=len(found)
        gather(post,before+1)
        if len(found)>before:publishers.add(post["source"])
    for report in articles+posts:
        if len(found)>=6:break
        gather(report,min(6,len(found)+2))
    return [a[:3] for a in found]
