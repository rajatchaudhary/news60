import engine as e
import io, re, json, tempfile, math
from urllib.parse import urlsplit
from PIL import Image, ImageDraw, ImageOps
import sports_media as m
import soundtrack, sources

MODE=soundtrack.DEFAULT
hosts={"cdn.bsky.app","images.indianexpress.com","i.guim.co.uk","p.imgci.com","img1.hscicdn.com","ichef.bbci.co.uk","a.espncdn.com","img1.espncricinfo.com"}

def load(url):
    if not url:return
    url=url.replace("http://","https://",1)
    u=urlsplit(url)
    if u.scheme!="https" or u.hostname not in hosts or u.port not in (443,None):return
    with e.requests.get(url,stream=True,timeout=(4,8),allow_redirects=False) as r:
        if r.status_code!=200 or not r.headers.get("Content-Type","").startswith("image/"):return
        buf=io.BytesIO()
        for chunk in r.iter_content(65536):
            buf.write(chunk)
            if buf.tell()>12_000_000:return
        im=Image.open(buf)
        if im.width*im.height>26000000 or im.width<220 or im.height<120:return
        return ImageOps.exif_transpose(im).convert("RGB"),url

def gallery(row, reports=(), related=False):
    from photo_search import find
    return find(row,reports if related else (),load,social=related)

def photo(row):
    choices=gallery(row)
    return choices[0][:2] if choices else (None,None)

def rotate(photos,owner,counts):
    items=photos[owner]
    if not items:return None
    choice=items[counts[owner]%len(items)]
    counts[owner]+=1
    return choice[0]

def question(row):
    if row["section"] in sources.GENERAL:return "What happens next?"
    t=row["title"].lower()
    if re.search("injur|ruled out|miss rest",t):return "Who should step in?"
    if re.search(r"\b(vs?|preview|lineup|playing 11)\b",t):return "Who are you backing?"
    if re.search(r"\b(wins?|beat|victory|won)\b",t):return "Who changed the game?"
    if re.search("ban|decision|controvers",t):return "Fair call or not?"
    return "What's your take?"

def design(row,img,path,kind,body="",num=1,total=1):
    post=kind=="post"
    reel=kind=="reel"
    height=1350 if post else 1920
    split=590 if post else 900
    im=Image.new("RGB",(1080,height),m.navy)
    if img:
        im.paste(ImageOps.fit(img,(1080,split),centering=(.5,.36)))
    else:
        im.paste(m.base(row["section"]=="Cricket",1920).crop((0,0,1080,600)),(0,split-600))
    d=ImageDraw.Draw(im,"RGBA")
    for y in range(150):
        d.line((0,split-150+y,1080,split-150+y),fill=(9,23,39,int(255*(y/150)**1.5)))
    top=24 if post else 80
    d.rectangle((62,top,310,top+78),fill=m.navy)
    d.text((83,top+12),"NEWS / 60" if row["section"] in sources.GENERAL else "SPORT / 60",font=m.font(44,"impact.ttf"),fill=m.mint)
    if reel and total>1:
        d.rectangle((770,top,956,top+78),fill=m.navy)
        d.text((862,top+38),f"{num:02}  /  {total:02}",font=m.font(33),anchor="mm",fill=m.white)
    sport=row["section"].upper()
    y=split-65
    w=m.font(33).getlength(sport)+54
    d.polygon([(68,y),(90+w,y),(68+w,y+67),(46,y+67)],fill=m.mint)
    d.text((94,y+13),sport,font=m.font(33),fill=m.navy)
    stamp=e.dt.datetime.fromisoformat(row["date"]).strftime("%d %b  •  %H:%M").upper()
    d.text((945,y+18),stamp,font=m.font(30),anchor="ra",fill=m.white)
    content=body or row["title"]
    width=882 if reel else 936
    if re.search("[ऀ-ॿ]",content) and not post:
        im.save(path)
        e.run("node",str(e.ROOT/"caption.cjs"),str(path),content,m.white,"sports")
        im=Image.open(path).convert("RGB")
        d=ImageDraw.Draw(im)
    else:
        f,lines=m.fit(content,width,526 if post else 525,"impact.ttf",112)
        y=split+48
        for j,line in enumerate(lines):
            d.text((70,y),line,anchor="lt",font=f,fill=m.mint if j==len(lines)-1 else m.white)
            y+=round(f.size*1.18)
        detail=row.get("summary","").strip()
        room=(1200 if post else 1515)-y
        if not reel and 0<len(detail.split())<=32 and room>=140 and detail!=content and not re.search("[ऀ-ॿ]",detail):
            sub,wrap=m.fit(detail,width,room-10,"arialbd.ttf",43)
            if sub.size>=32:
                for j,line in enumerate(wrap):
                    d.text((71,y+10+round(j*sub.size*1.18)),line,font=sub,anchor="lt",fill="#d2e2ea")
    if kind=="story":
        d.rounded_rectangle((70,1660,1000,1768),radius=54,fill=m.mint)
        d.text((535,1710),question(row),font=m.font(51),fill=m.navy,anchor="mm")
    im.save(path)

def slides(rows,texts):
    slides=[]
    for i,(r,t) in enumerate(zip(rows,texts)):
        slides.append((i,r["title"]))
        if not t.strip():t=r.get("summary","")
        if t.strip() and t.strip()!=r["title"]:
            for sentence in re.split(r'(?<=[.!?।])\s+',e.clean(t)):
                words=sentence.split()
                count=math.ceil(len(words)/15)
                for j in range(count):
                    slides.append((i," ".join(words[j*len(words)//count:(j+1)*len(words)//count])))
    if len(slides)<14 and sum(len(t.split()) for _,t in slides)<200:slides.append((len(rows)-1,question(rows[-1])))
    if len(slides)>30 or sum(len(t.split()) for _,t in slides)>210:
        raise ValueError("Too much text for one minute. Trim the drafts or select fewer stories.")
    return slides

def render(rows,texts,photos,dest,progress,track=MODE):
    story=slides(rows,texts)
    weights=[max(5,len(t.split())) for _,t in story]
    # Allocate half-beats so a slow track can still fit up to 30 slides.
    units=soundtrack.TRACKS[track][0]*2
    beats=[4]*len(story)
    for _ in range(units-sum(beats)):
        beats[max(range(len(beats)),key=lambda i:weights[i]/beats[i])]+=1
    with tempfile.TemporaryDirectory(dir=e.ROOT) as tmp:
        folder=e.Path(tmp)
        progress("Scoring the Reel and timing captions…")
        soundtrack.write(folder/"stadium.wav",name=track)
        clock=0
        starts=[]
        counts=[0]*len(rows)
        with (folder/"cut.txt").open("w") as f:
            for n,(i,body) in enumerate(story):
                design(rows[i],rotate(photos,i,counts),folder/f"{n}.png","reel",body,i+1,len(rows))
                start=round(clock*1500/units)
                starts.append(start/25)
                clock+=beats[n]
                f.write(f"file '{n}.png'\nduration {(round(clock*1500/units)-start)/25:.2f}\n")
            f.write(f"file '{n}.png'\n")
        elapsed="t"+"".join(f"-{b-a:.2f}*gte(t,{b:.2f})" for a,b in zip(starts,starts[1:]))
        vf=("fps=25,split=3[full][image][type];[full]drawbox=x=0:y=902:w=iw:h=636:c=0x091727:t=fill[bg];"
            "[image]crop=1080:900:0:0,scale=1130:942,crop=1080:900:x='25+23*sin(t*.64)':y=42[photo];"
            "[bg][photo]overlay=0:0[still];[type]crop=1080:630:0:904[text];"
            f"[still][text]overlay=x='-340*pow(max(0,1-({elapsed})/.36),3)':y=904[scene];"
            "color=c=0xc6fb40:s=1080x10:r=25[bar];[scene][bar]overlay=x='-1080+18*t':y=1680,setsar=1")
        progress("Encoding 60 seconds of animated news…")
        e.run(e.FF,"-loglevel","error","-f","concat","-safe","1","-i",str(folder/"cut.txt"),"-i",str(folder/"stadium.wav"),
              "-vf",vf,"-t","60","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
              "-movflags","+faststart",str(folder/"reel.mp4"))
        (folder/"reel.mp4").replace(dest/"reel.mp4")

def export(rows,texts,voice,posts,reel,progress,stories,images,selected=None):
    music=voice in soundtrack.TRACKS
    if reel and music and any(not t.strip() for t in texts):
        progress("Reading the selected reports…")
        original=texts
        auto=sources.drafts(rows)
        texts=[t if t.strip() else a for t,a in zip(texts,auto)]
        budget=max(0,195-sum(len(r["title"].split()) for r in rows))
        remaining=sum(not t.strip() for t in original)
        budget-=sum(len(t.split()) for t in original)
        for i,row in enumerate(rows):
            if original[i].strip():continue
            limit=max(0,budget//remaining)
            if texts[i]==row["title"]:texts[i]=row.get("summary","")
            if len(texts[i].split())>limit:
                options=[texts[i],row.get("summary","")]
                trimmed=[]
                for opt in options:
                    part=[]
                    for chunk in re.split(r'(?<=[.?!।]) +',opt):
                        if len(" ".join(part+[chunk]).split())>limit:break
                        part.append(chunk)
                    trimmed.append(" ".join(part))
                texts[i]=max(trimmed,key=len) or row["title"]
            if texts[i]!=row["title"]:budget-=len(texts[i].split())
            remaining-=1
    if reel and music:slides(rows,texts)
    dest=m.OUT/e.dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest.mkdir(parents=True)
    progress("Checking source photos…")
    selected=selected or {}
    def collect(row):
        if not images:return []
        if row["link"] in selected:return selected[row["link"]]
        return gallery(row)
    with e.futures.ThreadPoolExecutor(4) as pool:
        assets=list(pool.map(collect,rows))
    meta=dict(stories=[dict(r,image_used=a[0][1] if a else None,
              image_choices=[dict(url=url,article=report["link"],publisher=report["source"]) for _,url,report in a])
              for r,a in zip(rows,assets)],scripts=texts if reel else [],sound=voice if reel else None)
    e.record_path(dest).write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")
    for i,(r,options) in enumerate(zip(rows,assets),1):
        im=options[0][0] if options else None
        if posts:design(r,im,dest/f"post-{i:02}.png","post")
        if stories:design(r,im,dest/f"story-{i:02}.png","story")
    if reel:
        if music:render(rows,texts,assets,dest,progress,voice)
        else:m.make_reel(rows,texts,voice,dest,progress,assets)
    return dest
