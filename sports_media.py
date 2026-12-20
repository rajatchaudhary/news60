import captions as cc
import desktop
import engine as e
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import math,re,json,tempfile,wave
from functools import lru_cache

OUT=e.ROOT/"Sports exports"
mint="#c6fb40"
white="#fbfaf1"
navy="#091727"

def font(size,face="arialbd.ttf"):
    return ImageFont.truetype(desktop.font_path(face),size)

@lru_cache(1)
def ball():
    y,x=np.mgrid[-240:241,-240:241]/240
    z=np.sqrt(np.maximum(0,1-x*x-y*y))
    light=np.clip(.69*z-.36*x-.56*y,0,1)
    rng=np.random.default_rng(6)
    spec=90*light**18+55*(1-z)**4+rng.normal(0,3,z.shape)
    rgb=np.stack([87+160*light+spec,6+39*light+spec,28+26*light+spec],axis=-1)
    seam=x*.79+y*.56-z*.25
    rgb[abs(seam)<.105]*=.72
    for i in (-.084,-.052,-.022,.022,.052,.084):
        stitch=(abs(seam-i)<.008)&((np.arctan2(.56*x-.79*y,z)*28%1)<.71)
        rgb[stitch]=[255,222,170]
    return Image.fromarray(np.dstack([np.clip(rgb,0,255),255*(z>0)]).astype('uint8'))

@lru_cache(8)
def base(cricket,height):
    im=Image.new('RGB',(1080,height),navy)
    d=ImageDraw.Draw(im)
    for i in range(640):
        k=math.sin(math.pi*i/640)
        d.line((0,i,1080,i),fill=(9,23+int(37*k),39+int(49*k)))
    for i in range(10):
        d.arc((-550-i*28,180-i*18,1580+i*28,940+i*14),180,355,fill="#23617a",width=2)
    for i in range(6):
        x=40+i*62
        d.polygon([(x,550),(x+35,550),(x+378,190),(x+343,190)],fill="#12506a")
    if cricket:
        for x in [142,205,268]:
            d.line((x,526,x+72,206),fill="#f2ba75",width=26)
            d.line((x+5,499,x+66,220),fill="#ffe4ae",width=6)
        d.line((205,190,347,190),fill=white,width=14)
        for i in range(4):
            d.polygon([(300,497+i*25),(765,288+i*55),(750,316+i*55)],fill=mint)
        b=ball().resize((442,442),Image.Resampling.LANCZOS)
        im.paste(b,(520,136),b)
    else:
        for i in range(7):
            d.arc((-500+i*68,150+i*39,976-i*55,930-i*34),245,362,fill=white if i else mint,width=10)
        for j in range(3):
            x=290+j*148
            d.polygon([(x,335),(x+82,335),(x+173,439),(x+82,543),(x,543),(x+90,439)],fill=mint)
    return im

def fit(words,width,space,face="impact.ttf",maximum=109):
    for size in range(maximum,16,-2):
        f=font(size,face)
        lines=[""]
        for w in words.split():
            trial=(lines[-1]+" "+w).strip()
            if f.getlength(trial)>width: lines.append(w)
            else: lines[-1]=trial
        if len(lines)*size*1.18<=space and all(f.getlength(t)<=width for t in lines):
            return f,lines
    raise ValueError("Shorten the headline or remove long links.")

def artwork(row,path,body=None,ordinal=1,total=1):
    reel=body is not None
    height=1920 if reel else 1350
    im=base(row["section"]=="Cricket",height).copy()
    d=ImageDraw.Draw(im)
    left=78
    right=927 if reel else 1002
    date=e.dt.datetime.fromisoformat(row['date']).strftime('%d %b %Y').upper()
    d.text((left,56),"NEWS  /  60" if row["section"] in ("India","World") else "SPORT  /  60",font=font(42,"impact.ttf"),fill=mint)
    d.text((right,64),date,font=font(32),fill=white,anchor="ra")
    label=row["section"].upper()
    d.rounded_rectangle((left,607,left+font(32).getlength(label)+46,668),8,fill=mint)
    d.text((left+23,618),label,font=font(32),fill=navy)
    if reel and total>1:
        d.text((right,618),f"STORY   {ordinal:02} / {total:02}",anchor="ra",font=font(30),fill=white)
    heading=row["title"]
    f,lines=fit(heading,right-left,255 if reel else 495,maximum=68 if reel else 110)
    y=705
    for line in lines:
        d.text((left,y),line,font=f,fill=white,anchor="lt")
        y+=int(f.size*1.18)
    if reel:
        d.line((left,986,right,986),fill="#426177",width=3)
        if not re.search("[ऀ-ॿ]",body):
            f,lines=fit(body,right-left,510,"arialbd.ttf",62)
            for j,line in enumerate(lines):
                d.text((left,1030+j*f.size*1.18),line,font=f,fill=white,anchor="lt")
    y=1580 if reel else 1220
    d.line((left,y,right,y),fill=mint,width=5)
    d.text((right,y+31),e.dt.datetime.fromisoformat(row["date"]).strftime("%H:%M %Z"),font=font(28),fill="#b1cfda",anchor="ra")
    im.save(path)
    if reel and re.search("[ऀ-ॿ]",body):
        e.run("node",str(e.ROOT/"caption.cjs"),str(path),body,white,"sports")

def export(rows,texts,voice,posts,reel,progress=lambda s:None):
    if not rows or not (posts or reel): raise ValueError("Choose a headline and an output.")
    if reel and (len(texts)!=len(rows) or not all(t.strip() for t in texts) or not 140<=len(" ".join(texts).split())<=175):
        raise ValueError("Include a script for every story, 140–175 words in total.")
    dest=OUT/e.dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    dest.mkdir(parents=True)
    e.record_path(dest).write_text(json.dumps(dict(stories=rows,scripts=texts,voice=voice if reel else None),ensure_ascii=False,indent=2),encoding="utf-8")
    if posts:
        for i,row in enumerate(rows,1):
            progress(f"Designing post {i} of {len(rows)}")
            artwork(row,dest/f"post-{i:02}.png")
    if reel:
        try:
            make_reel(rows,texts,voice,dest,progress)
        except Exception as err:
            raise RuntimeError(f"{err}\nSaved files are in {dest}") from err
    return dest

def make_reel(rows,texts,voice,dest,progress,photos=None,animation=cc.DEFAULT,low_memory=False):
    counts=[0]*len(rows)
    lines=[]
    owners=[]
    for index,text in enumerate(texts):
        for caption in cc.captions(text,rows[index]):
            lines.append(caption)
            owners.append(index)
    cc.validate(list(zip(owners,lines)))
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        folder=e.Path(tmp)
        progress("Recording the sports roundup…")
        e.speak(folder,lines,voice)
        marks=[0]
        with wave.open(str(folder/"audio.wav"),"wb") as audio:
            for i,line in enumerate(lines):
                with wave.open(str(folder/f"clip{i}.wav"),"rb") as w:
                    if not i: audio.setparams(w.getparams())
                    audio.writeframes(w.readframes(w.getnframes()))
                    marks.append(marks[-1]+w.getnframes()/w.getframerate())
                owner=owners[i]
                from matchday import rotate,design
                img=rotate(photos,owner,counts) if photos else None
                design(rows[owner],img,folder/f"{i}.png","reel",line,owner+1,len(rows))
        tempo=marks[-1]/59.4
        if not .70<=tempo<=1.40: raise ValueError(f"Narration runs {marks[-1]:.0f}s. Adjust the script toward 60 seconds.")
        frames=[round(t*25/tempo) for t in marks]
        frames[-1]=1500
        with (folder/"frames.txt").open("w") as fp:
            for i in range(len(lines)):
                write_slide(fp, i, frames[i+1]-frames[i], low_memory)
            fp.write(f"file '{len(lines)-1}.png'\n")
        progress("Encoding 1080 × 1920 Reel…")
        vf=cc.video_filter(animation,[frame/25 for frame in frames[:-1]])
        encode_reel(folder/"frames.txt", folder/"audio.wav", dest/"reel.mp4", vf, low_memory,
                    f"atempo={tempo},loudnorm=I=-16:TP=-1.5:LRA=8,aresample=44100,apad")


def write_slide(manifest, index, frame_count, low_memory):
    # Keep the fps filter's input timestamps close together on hosted exports.
    # Repeat the file reference only. Animation uses the original slide times.
    while frame_count > 0:
        step = min(frame_count, 10) if low_memory else frame_count
        manifest.write(f"file '{index}.png'\nduration {step/25:.2f}\n")
        frame_count -= step


def encode_reel(frames, audio, target, vf, low_memory, audio_filter=None):
    # PNG decoding and H.264 encoding have independent frame queues.
    decoder = ["-threads", "1"] if low_memory else []
    encoder = (["-threads", "1", "-preset", "superfast", "-tune", "zerolatency"]
               if low_memory else ["-threads", "2", "-preset", "veryfast"])
    audio_args = ["-af", audio_filter] if audio_filter else ["-b:a", "192k"]
    temp = frames.parent / "reel.mp4"
    e.run(e.FF, "-loglevel", "error", "-filter_threads", "1" if low_memory else "2",
          "-f", "concat", "-safe", "1", *decoder, "-i", str(frames), "-i", str(audio),
          "-vf", vf, "-t", "60", "-c:v", "libx264", *encoder, "-pix_fmt", "yuv420p",
          "-c:a", "aac", *audio_args, "-movflags", "+faststart", str(temp))
    temp.replace(target)
