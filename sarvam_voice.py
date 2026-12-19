"""Sarvam voices for Sport 60. Session keys never enter the export metadata."""
import base64
import binascii
from functools import lru_cache
import os
import re
from urllib.parse import urljoin, urlsplit
import wave

from bs4 import BeautifulSoup
import requests

CATALOG = "https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices"
API = "https://api.sarvam.ai/text-to-speech"
ASHWIN = "https://assets.sarvam.ai/Pages/tts/bulbul-v4/audio/deck-sports-ashwin.mp3"
VOICES = {
    "Ashwin • English sports": "ashwin_en_sports",
    "Shubh • Hinglish": "shubh_enhi_companion",
    "Ishita • Hinglish": "ishita_enhi_companion",
    "Ashok • Hindi news": "ashok_hi_news",
    "Ratan • V3 general": "ratan",
    "Ratan • Hindi sports": "ratan_hi_sports",
    "Ashwin • Energetic": "ashwin_en_sports_energetic",
}
SAMPLES = {"ashwin_en_sports","shubh_enhi_companion","ishita_enhi_companion","ashok_hi_news","ratan"}
EXAMPLES = {
    "English": "Six to win. One ball left. He goes straight down the ground… and it's over the rope! What a finish!",
    "Hindi": "जीत के लिए आखिरी गेंद पर छह रन चाहिए थे। और ये देखिए, सीधा मैदान के बाहर! क्या शानदार छक्का!",
    "Hinglish": "आखिरी ball पर चाहिए थे छह रन। और ये क्या! सीधे स्टैंड्स में! क्या finish है यार!",
}
_key = (os.getenv("SARVAM_API_KEY") or os.getenv("SARVAM_API_SUBSCRIPTION_KEY") or "").strip()

def configured():
    return bool(_key)

def set_key(key):
    global _key
    key = key.strip()
    if key and (not key.isascii() or not key.isprintable() or any(c.isspace() for c in key)):
        raise ValueError("Check the key for spaces or invalid characters.")
    _key = key

def example(voice):
    code = VOICES[voice]
    lang = "Hinglish" if "enhi" in code else "Hindi" if "_hi_" in code else "English"
    return EXAMPLES[lang]

@lru_cache(maxsize=1)
def sample_urls():
    page = requests.get(CATALOG, timeout=(5,12))
    page.raise_for_status()
    urls = {}
    for player in BeautifulSoup(page.content, "html.parser").select("audio[src]"):
        url = urljoin(CATALOG, player["src"])
        loc = urlsplit(url)
        if loc.scheme == "https" and loc.hostname == "docs.sarvam.ai" and loc.path.endswith(".mp3"):
            name = loc.path.rsplit("/",1)[-1][:-4]
            if name in SAMPLES:
                urls[name] = url
    return urls

def sample(voice, folder, run, ff):
    """Play the public catalogue clip only. It is never used for Reel narration."""
    speaker = VOICES[voice]
    if speaker not in SAMPLES:
        raise ValueError("This sports style needs an API key. Choose a public sample to compare other voices.")
    target = folder / (speaker + "-demo.wav")
    if target.is_file():
        return target
    try:
        url = ASHWIN if speaker == "ashwin_en_sports" else sample_urls()[speaker]
        response = requests.get(url, timeout=(6,18))
        response.raise_for_status()
    except (requests.RequestException, KeyError):
        raise RuntimeError("The Sarvam sample is unavailable. Check your connection or open the voice catalogue.") from None
    raw = folder / (speaker + ".mp3")
    raw.write_bytes(response.content)
    decoded = folder / "sample-tmp.wav"
    run(ff,"-loglevel","error","-y","-f","mp3","-i",str(raw),"-ar","44100","-ac","1","-c:a","pcm_s16le",str(decoded))
    decoded.replace(target)
    return target

def generate(text, voice):
    if not _key:
        raise ValueError("Add your key in Sarvam voices to generate custom narration.")
    if not 1 <= len(text) <= 2500:
        raise ValueError("Sarvam accepts 1–2,500 characters per recording.")
    speaker = VOICES[voice]
    payload = dict(model="bulbul:v3" if speaker=="ratan" else "bulbul:v4-flash",
                   speaker=speaker, text=text, language_code="hi-IN" if re.search("[ऀ-ॿ]", text) else "en-IN",
                   pace=1.04, speech_sample_rate=24000, output_audio_codec="wav", enable_preprocessing=True)
    try:
        r = requests.post(API, json=payload, headers={"api-subscription-key":_key},
                          timeout=(8,90), allow_redirects=False)
    except requests.RequestException:
        raise RuntimeError("Could not reach Sarvam. Check your connection before retrying.") from None
    if r.status_code != 200:
        reason = {400:"Check the script and voice selection.", 401:"Check your API key.",
                  402:"Check your API credit balance.",403:"Check the key and model access.",
                  422:"Check the script language and voice.",429:"Rate or usage limit reached."}
        raise RuntimeError(f"Sarvam returned {r.status_code}. " + reason.get(r.status_code,"Please try again later."))
    try:
        audio = base64.b64decode(r.json()["audios"][0],validate=True)
        if audio[:4]!=b"RIFF" or audio[8:12]!=b"WAVE":
            raise ValueError
        return audio
    except (KeyError,IndexError,TypeError,ValueError,binascii.Error):
        raise RuntimeError("Sarvam did not return a usable WAV recording.") from None

def synthesize(folder, parts, voice, run, ff):
    # One continuous read preserves the delivery across caption boundaries.
    raw = folder / "sarvam.wav"
    raw.write_bytes(generate(" ".join(parts),voice))
    whole = folder / "speech.wav"
    run(ff,"-loglevel","error","-i",str(raw),"-ac","1","-ar","24000","-c:a","pcm_s16le",str(whole))
    if len(parts)==1:
        whole.replace(folder / "clip0.wav")
        return
    # The REST response has no word timestamps. Snap estimated caption changes
    # to nearby low-energy gaps without cutting, stretching or dropping audio.
    import numpy as np
    with wave.open(str(whole),"rb") as audio:
        pcm=audio.readframes(audio.getnframes())
        rate=audio.getframerate()
    samples=np.frombuffer(pcm,dtype="<i2")
    block=rate//50
    count=len(samples)//block
    if count < len(parts)*3:
        raise ValueError("Recording too short for these captions.")
    energy=np.abs(samples[:count*block].astype(float).reshape(count,block)).mean(axis=1)
    weights=[max(1,len(p.split())+.35*len(re.findall(r"[,.?!।]",p))) for p in parts]
    marks=[0]
    for i,frac in enumerate(np.cumsum(weights)[:-1]/sum(weights)):
        center=int(frac*count)
        lo=max(marks[-1]+3,center-32)
        hi=min(count-3*(len(parts)-i-1),center+32)
        if hi<lo:
            lo=hi=max(marks[-1]+3,min(center,count-3*(len(parts)-i-1)))
        region=np.arange(lo,hi+1)
        cost=energy[region]+np.median(energy)*.012*abs(region-center)
        marks.append(int(region[cost.argmin()]))
    points=[b*block for b in marks]+[len(samples)]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        with wave.open(str(folder/f"clip{i}.wav"),"wb") as out:
            out.setparams((1,2,rate,0,"NONE","not compressed"))
            out.writeframes(pcm[a*2:b*2])
