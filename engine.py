import desktop
import concurrent.futures as futures
import datetime as dt
import email.utils
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave
import webbrowser
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
if sys.prefix == sys.base_prefix:
    sys.path.insert(0, str(ROOT.parent / ".deps"))
import requests
from bs4 import BeautifulSoup
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FEEDS = {
    "India": "https://indianexpress.com/section/india/feed/",
    "World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "Business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "Tech": "https://feeds.bbci.co.uk/news/technology/rss.xml",
}
FF = imageio_ffmpeg.get_ffmpeg_exe()
OUT = ROOT / "Videos"


def record_path(dest):
    # Keep review material outside the shareable export directories.
    folder=ROOT/"Review records"
    folder.mkdir(exist_ok=True)
    return folder/(dest.name+".json")


def get(url):
    response = requests.get(url, timeout=(5, 12))
    response.raise_for_status()
    return response.content


def clean(value):
    return " ".join(value.split())


def feed(section, rolling):
    now = dt.datetime.now().astimezone()
    start = now - dt.timedelta(days=1) if rolling else now.replace(hour=0, minute=0, second=0, microsecond=0)
    result = []
    for item in ET.fromstring(get(FEEDS[section])).findall(".//item"):
        try:
            stamp = email.utils.parsedate_to_datetime(item.findtext("pubDate")).astimezone()
        except (TypeError, ValueError):
            continue
        url = item.findtext("link", "").strip()
        parsed = urlsplit(url)
        if not start <= stamp <= now or parsed.scheme != "https" or parsed.hostname not in (
            "indianexpress.com", "www.indianexpress.com", "www.bbc.com", "www.bbc.co.uk"):
            continue
        result.append(dict(section=section, source="Indian Express" if section=="India" else "BBC News",
                           date=stamp.isoformat(), title=clean(item.findtext("title","")),
                           link=url, summary=clean(BeautifulSoup(item.findtext("description",""),"html.parser").get_text(" "))))
    return result


def headlines(rolling):
    rows, errors = {}, []
    with futures.ThreadPoolExecutor(4) as pool:
        jobs = {k:pool.submit(feed,k,rolling) for k in FEEDS}
        for section, job in jobs.items():
            try:
                for row in job.result():
                    rows.setdefault(row["title"].casefold(), row)
            except Exception:
                errors.append(section)
    return sorted(rows.values(),key=lambda r:r["date"],reverse=True), errors


def draft(row):
    try:
        soup = BeautifulSoup(get(row["link"]), "html.parser")
        nodes = soup.select("#pcl-full-content p, .story_details p") if row["section"]=="India" else soup.select('article [data-component="text-block"] p')
        if not nodes:
            nodes = soup.select("article p")
        lines = []
        for p in nodes:
            line = clean(p.get_text(" ",strip=True))
            if len(line)<45 or re.search(r"subscribe|also read|sign up|click here|follow us|newsletter|advertisement",line,re.I):
                continue
            for sentence in re.split(r'(?<=[!?\.]) +(?=[A-Z0-9])',line):
                if sentence not in lines and len(sentence.split())>=4:
                    lines.append(sentence)
                if len(" ".join(lines).split())>=152:
                    break
            if len(" ".join(lines).split())>=152:
                break
        if lines:
            return " ".join(lines), "Article excerpts • Rewrite in your own words and verify against the source."
    except requests.RequestException:
        pass
    return row["summary"], "Feed preview only • Add verified details from the source before rendering."


def run(*args):
    result = subprocess.run(args,capture_output=True,creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace")[-600:] or "Media command failed")


def card(row, words, index, count, path):
    dark = index%3 != 1
    paper, ink, accent = ("#0a2033","#f5f4ea","#63ebbd") if dark else ("#f5f4ea","#0a2033","#006955")
    im = Image.new("RGB",(720,1280),paper)
    d = ImageDraw.Draw(im)
    def font(size):
        return ImageFont.truetype(desktop.font_path("arialbd.ttf"),size)
    d.rounded_rectangle((52,88,87,123),radius=8,fill=accent)
    d.text((103,89),"MINUTE  /  NEWS",font=font(30),fill=ink)
    d.text((660,92),f"{index+1:02}   /   {count:02}",font=font(25),anchor="ra",fill=ink)
    d.line((52,164,663,164),fill=ink,width=2)
    d.text((52,210),row["section"].upper(),font=font(28),fill=accent)
    mixed=bool(re.search("[ऀ-ॿ]",words))
    body=words if mixed else None
    if mixed: words=""
    for size in range(65,17,-1):
        f = font(size)
        lines = [""]
        for word in words.split():
            candidate = (lines[-1]+" "+word).strip()
            if f.getlength(candidate)>590:
                lines.append(word)
            else:
                lines[-1]=candidate
        if max(map(f.getlength,lines))<=590 and len(lines)*size*1.19<685:
            break
    else:
        raise ValueError("Shorten long words or remove URLs.")
    y=636-len(lines)*size*.595
    for line in lines:
        d.text((52,y),line,font=f,fill=ink)
        y+=size*1.19
    d.line((52,1040,663,1040),fill=ink,width=2)
    d.text((663,1073),dt.datetime.fromisoformat(row["date"]).strftime("%d %b %Y"),font=font(25),anchor="ra",fill=ink)
    im.save(path)
    if mixed: run("node",str(ROOT/"caption.cjs"),str(path),body,ink)


INDIA={"Neerja • Indian English":"en-IN-NeerjaNeural","Prabhat • Indian English":"en-IN-PrabhatNeural","Swara • Hinglish":"hi-IN-SwaraNeural","Madhur • Hinglish":"hi-IN-MadhurNeural"}
import sarvam_voice as sarvam
VOICES={**INDIA,**sarvam.VOICES,"Heart • Warm":"af_heart","Puck • Bright":"am_puck","Bella • Lively":"af_bella","Michael • Clear":"am_michael"}

def speak(folder,parts,voice):
    if voice in sarvam.VOICES:
        return sarvam.synthesize(folder,parts,voice,run,FF)
    if voice in INDIA:
        from presenter import online
        return online(folder,parts,INDIA[voice],run,FF)
    (folder/"lines.txt").write_text("\n".join(parts), encoding="utf-8")
    run("node",str(ROOT/"voice.mjs"),str(folder),VOICES[voice])
    for i in range(len(parts)):
        run(FF,"-loglevel","error","-i",str(folder/f"{i}.wav"),"-c:a","pcm_s16le",str(folder/f"clip{i}.wav"))

def preview_voice(text,voice):
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        folder=Path(tmp)
        speak(folder,[" ".join(clean(text).split()[:24])],voice)
        OUT.mkdir(exist_ok=True)
        target=OUT/(VOICES[voice]+"-preview.wav")
        run(FF,"-loglevel","error","-y","-i",str(folder/"clip0.wav"),"-af","loudnorm=I=-16:TP=-1.5:LRA=8,aresample=44100",str(target))
        return target


def render(row, script, voice="Heart • Warm"):
    script=clean(script)
    if not 140<=len(script.split())<=175:
        raise ValueError("Use 140–175 spoken words. Aim for 155.")
    parts=[]
    for sentence in re.split(r'(?<=[.!?।]) +',script):
        words=sentence.split()
        n=(len(words)+31)//32
        for i in range(n):
            parts.append(" ".join(words[i*len(words)//n:(i+1)*len(words)//n]))
    if len(parts)>24:
        raise ValueError("Combine short sentences into fewer than 25 captions.")
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        folder=Path(tmp)
        speak(folder,parts,voice)
        marks=[0]
        with wave.open(str(folder/"voice.wav"),"wb") as out:
            for i,part in enumerate(parts):
                with wave.open(str(folder/f"clip{i}.wav"),"rb") as w:
                    if not i:
                        out.setparams(w.getparams())
                    out.writeframes(w.readframes(w.getnframes()))
                    marks.append(marks[-1]+w.getnframes()/w.getframerate())
                card(row,part,i,len(parts),folder/f"{i}.png")
        print("Speech seconds",marks[-1],flush=True)
        tempo=marks[-1]/59.4
        if not .70<=tempo<=1.35:
            raise ValueError(f"Voice runs {marks[-1]:.0f}s. Edit the text toward 60s.")
        # Match the image sequence to measured speech boundaries at 25 fps.
        frames=[round(t/tempo*25) for t in marks]
        frames[-1]=1500
        with (folder/"cards.txt").open("w") as file:
            for i in range(len(parts)):
                file.write(f"file '{i}.png'\nduration {(frames[i+1]-frames[i])/25:.2f}\n")
            file.write(f"file '{len(parts)-1}.png'\n")
        run(FF,"-loglevel","error","-f","concat","-safe","1","-i",str(folder/"cards.txt"),
            "-i",str(folder/"voice.wav"),"-vf",
            "fps=25[base];color=c=0x38c798:s=720x8:r=25[bar];[base][bar]overlay=x='-720+12*t':y=1160",
            "-af",f"atempo={tempo},loudnorm=I=-16:TP=-1.5:LRA=8,aresample=44100,apad","-t","60","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",
            "-c:a","aac","-movflags","+faststart",str(folder/"minute.mp4"))
        import shutil
        dest=OUT/dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        dest.mkdir(parents=True)
        record_path(dest).write_text(json.dumps(dict(row,script=script,voice=voice),indent=2,ensure_ascii=False),encoding="utf-8")
        return Path(shutil.copy(folder/"minute.mp4",dest))
