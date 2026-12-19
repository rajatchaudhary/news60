"""Read recent original Bluesky posts from known publisher identities."""
import time
import re
import datetime as dt
from urllib.parse import urlsplit
import requests
from concurrent.futures import ThreadPoolExecutor

FEED="https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
ACCOUNTS={
    "reuters.com":("Reuters","did:plc:jbvnehrrdqoulco4rf5gxg5r"),
    "apnews.com":("AP","did:plc:a67zdrt4nl2tv2qojpngogbq"),
    "theguardian.com":("The Guardian","did:plc:vovinwhtulbsx4mwfw26r5ni"),
    "sport.theguardian.com":("Guardian Sport","did:plc:z3t2ll64zqmjdr5hrx3odj4k"),
    "thehindu.com":("The Hindu","did:plc:ppvk7zgqniviafvy46nl6op3"),
    "indianexpress.com":("Indian Express","did:plc:ijtcyrk5avr4kphwlkdk5y3z"),
}
_cache={}
def posts(handle):
    name,did=ACCOUNTS[handle]
    now=time.monotonic()
    if handle in _cache and now-_cache[handle][0]<600:
        return _cache[handle][1]
    try:
        response=requests.get(FEED,params=dict(actor=handle,limit=100,filter="posts_no_replies"),timeout=(4,8))
        response.raise_for_status()
        feed=response.json()["feed"]
    except (requests.RequestException,ValueError,TypeError,KeyError):
        return []
    result=[]
    for item in feed:
        try:
            p=item["post"]
            author=p["author"]
            if item.get("reason") or item.get("reply") or author["did"]!=did or author["handle"]!=handle:continue
            key=p["uri"].rsplit("/",1)[-1]
            if not re.fullmatch("[a-z0-9]+",key):continue
            embed=p.get("embed") or {}
            embed=embed.get("media",embed)
            ext=embed.get("external") or {}
            urls=[i.get("fullsize") or i.get("thumb") for i in embed.get("images",[])]
            urls.append(ext.get("thumb"))
            urls=[u for u in urls if u and u.startswith("https://cdn.bsky.app/img/") and f"/{did}/" in u]
            if not urls:continue
            rec=p["record"]
            result.append(dict(source=name,social=True,link=f"https://bsky.app/profile/{handle}/post/{key}",
                title=ext.get("title") or rec.get("text",""),summary=rec.get("text",""),
                date=rec["createdAt"],article=ext.get("uri",""),photos=urls))
        except (TypeError,AttributeError,KeyError):continue
    _cache[handle]=(now,result)
    return result

def canonical(url):
    parsed=urlsplit(url)
    return (parsed.hostname or "").removeprefix("www.")+parsed.path.rstrip("/")

def candidates(row):
    from photo_search import tokens
    title=tokens(row["title"])
    words=title|tokens(row.get("summary","")[:250])
    published=dt.datetime.fromisoformat(row["date"])
    matches=[]
    with ThreadPoolExecutor(6) as pool:
        for group in pool.map(posts,ACCOUNTS):
            for p in group:
                try:
                    if abs(dt.datetime.fromisoformat(p["date"])-published)>dt.timedelta(hours=36):continue
                    exact=canonical(row["link"])==canonical(p["article"])
                except (TypeError,ValueError):continue
                post=tokens(p["title"]+" "+p["summary"])
                hits=len(title&post)
                overlap=len(words&post)
                if exact or hits>=3 or (hits>=2 and overlap>=5):
                    matches.append((100*exact+hits*2+overlap,p))
    return [p for score,p in sorted(matches,key=lambda pair:-pair[0])[:5]]
