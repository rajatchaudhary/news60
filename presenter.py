import asyncio,sys,wave
from pathlib import Path
if sys.prefix == sys.base_prefix:
    sys.path.insert(0,str(Path(__file__).parent/"speechlibs"))
import edge_tts

async def record(folder,text,voice):
    spans=[]
    with (folder/"live.mp3").open("wb") as f:
        async for item in edge_tts.Communicate(text,voice,rate="+12%",pitch="+3Hz",boundary="SentenceBoundary").stream():
            if item["type"]=="audio":
                f.write(item["data"])
            elif item["type"]=="SentenceBoundary":
                spans.append((item["offset"]/1e7,item["text"]))
    return spans

def online(folder,parts,voice,run,ff):
    text=" ".join(parts)
    spans=asyncio.run(record(folder,text,voice))
    run(ff,"-loglevel","error","-i",str(folder/"live.mp3"),"-c:a","pcm_s16le",str(folder/"whole.wav"))
    with wave.open(str(folder/"whole.wav"),"rb") as audio:
        rate=audio.getframerate()
        duration=audio.getnframes()/rate
        # Preserve original captions even when speech normalizes punctuation or numbers.
        if len(parts)==1:
            spans=[(0,text)]
        if len(spans)==len(parts):
            starts=[0]+[s[0] for s in spans[1:]]+[duration]
        else:
            total=sum(len(p.split()) for p in parts)
            starts=[0]
            for p in parts:
                starts.append(starts[-1]+duration*len(p.split())/total)
        for i,end in enumerate(starts[1:]):
            with wave.open(str(folder/f"clip{i}.wav"),"wb") as w:
                w.setparams(audio.getparams())
                w.writeframes(audio.readframes(round(end*rate)-audio.tell()))
