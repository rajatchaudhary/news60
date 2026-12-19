import numpy as np
import wave
from functools import lru_cache

@lru_cache(1)
def stadium():
    """Original 120 BPM instrumental, 30 bars in D minor."""
    sr=44100
    rng=np.random.default_rng(90)
    track=np.zeros((60*sr,2),np.float32)
    tau=np.pi*2
    def time(sec):return np.arange(int(sr*sec))/sr
    def hit(beat,x,gain,pan=0):
        i=round(beat*sr/2)
        n=min(len(x),len(track)-i)
        if n>0:
            track[i:i+n]+=x[:n,None]*np.array([1-pan,1+pan])*gain
    t=time(.43)
    kick=np.sin(tau*(48*t+2.9*(1-np.exp(-52*t))))*np.exp(-9*t)
    t=time(.24)
    noise=rng.normal(size=len(t))
    snare=(np.diff(noise,prepend=0)*.24+np.sin(tau*188*t)*.44)*np.exp(-16*t)
    hat=np.diff(noise,prepend=0)*np.exp(-59*t)
    t=time(1.95)
    crash=np.diff(rng.normal(size=len(t)),prepend=0)*np.exp(-2.6*t)
    for bar in range(30):
        b=bar*4
        root=[38,34,41,36][bar%4] if bar<28 else [36,38][bar-28]
        f=440*2**((root-69)/12)
        if bar in [0,4,12,16,24,29]: hit(b,crash,.07)
        if bar in [3,11,15,23,28]:hit(b,crash[::-1],.045)
        sparse=bar in (0,1,12,13,28,29)
        for beat in ([0,2.5] if sparse else [0,1.5,2,3.5]):
            hit(b+beat,kick,.79)
            t=time(.38 if beat%1 else .58)
            env=np.minimum(t*90,1)*np.exp(-4*t)*np.clip((t[-1]-t)*28,0,1)
            hit(b+beat,(np.sin(tau*f*t)+.26*np.sin(2*tau*f*t))*env,.41)
        if bar<29:
            for beat in (1,3):
                hit(b+beat,snare,.64)
                hit(b+beat+.04,snare,.22,.35)
            for j in range(4 if sparse else 8):
                hit(b+j*(1 if sparse else .5),hat,.05 if j%2 else .028,(-1)**j*.36)
            if bar%4==3:
                for j in range(3):hit(b+3.25+.25*j,snare,.22+j*.09)
        pattern=[(0,0),(1.5,7),(2,12),(2.75,7)] if bar%2==0 else [(0,0),(.75,7),(2,12),(3,14)]
        for beat,n in (pattern[:1] if sparse else pattern):
            t=time(.82)
            freq=f*4*2**(n/12)
            env=(1-np.exp(-110*t))*np.exp(-6*t)
            x=env*sum(np.sin(tau*freq*k*t)/k for k in [1,2,3,4])
            hit(b+beat,x,.19,-.15)
            hit(b+beat+.75,x,.066,.55)
        if 4<=bar<12 or 16<=bar<=29:
            t=time(1.9)
            for interval in [0,7,12]:
                freq=f*2*2**(interval/12)
                hit(b,np.sin(tau*freq*t)*np.sin(np.pi*t/1.9)**.5,.068,(interval-6)/13)
    track[-sr:]*=np.linspace(1,0,sr)[:,None]
    return (np.tanh(track*1.35)*30000).astype("<i2").tobytes()

DEFAULT="Music only • Stadium"
TRACKS={
    DEFAULT:(120,"High energy • Match highlights and rivalries"),
    "Victory • Uplifting":(128,"Bright brass and claps • Wins and milestones"),
    "Bulletin • Breaking":(136,"Urgent electronic pulse • Breaking news"),
    "Briefing • Neutral":(104,"Soft keys and steady drums • India and world roundups"),
    "Tension • Dramatic":(92,"Low strings and ticking percussion • Investigations and close finishes"),
    "Reflection • Calm":(72,"Gentle piano and sustained chords • Sensitive reports and human stories"),
}
# Each score uses its own chord progression, melody, instrumentation and beat.
def score(name,seconds):
    sr=44100
    bpm=TRACKS[name][0]
    beat=60/bpm
    mode=name.split(" • ")[0]
    roots,steps,pattern={
      "Victory":([38,45,47,43],[0,4,7,12],[(0,0),(.75,1),(1,2),(2,3),(3.5,2)]),
      "Bulletin":([40,40,36,38],[0,3,7,12],[(0,0),(.5,2),(1.5,3),(2,0),(2.5,2),(3,1),(3.5,2)]),
      "Briefing":([41,43,40,45],[0,4,7,14],[(0,0),(1.5,2),(2.5,3)]),
      "Tension":([38,38,34,33],[0,1,7,12],[(0,0),(1.5,2),(2,1),(3.5,0)]),
      "Reflection":([48,43,45,41],[0,4,7,14],[(0,2),(1,3),(2.5,1)])}[mode]
    track=np.zeros((seconds*sr,2),np.float32)
    rng=np.random.default_rng(bpm)
    def put(b,x,level,pan=0):
        i=round(sr*b*beat)
        n=min(len(track)-i,len(x))
        if n>0:track[i:i+n]+=x[:n,None]*np.array([1-pan,1+pan])*level
    def note(b,pitch,dur,volume,kind,pan=0):
        t=np.arange(round(dur*beat*sr))/sr
        phase=2*np.pi*440*2**((pitch-69)/12)*t
        x=np.sin(phase)
        if kind=="pad":
            x=(x+np.sin(phase*1.003))*.5*np.sin(np.linspace(0,np.pi,len(t)))**.6
        elif kind=="brass":
            x=sum(np.sin(k*phase)/k for k in range(1,7))*np.exp(-2*t)
        elif kind=="keys":
            x=(x+.26*np.sin(phase*2.002)+.1*np.sin(phase*3))*np.exp(-2.5*t)
        elif kind=="pluck":
            x=np.sin(phase+1.3*np.sin(phase*2)*np.exp(-20*t))*np.exp(-11*t)
        else:x=(x+.2*np.sin(phase*2))*np.exp(-2*t)
        put(b,x*np.minimum(t*95,1)*np.minimum((t[-1]-t)*32,1),volume,pan)
    t=np.arange(sr//3)/sr
    kick=np.sin(2*np.pi*(53*t+2.2*(1-np.exp(-62*t))))*np.exp(-11*t)
    noise=np.diff(rng.standard_normal(len(t)),prepend=0)
    clap=noise*np.exp(-22*t)
    tick=noise*np.exp(-90*t)
    for bar in range(bpm//4):
        b=bar*4
        root=roots[bar%4]
        third=3 if (mode,root) in {("Victory",47),("Reflection",45),("Briefing",40),("Briefing",45),("Bulletin",40),("Tension",38)} else 4
        for j,k in enumerate([0,third,7]):
            note(b,root+12+k,4.4,.11,"pad",(j-1)*.4)
        if mode=="Reflection":
            note(b,root,3,.25,"keys")
        else:
            fast=mode in ("Victory","Bulletin")
            for off in ([0,1,2,3] if fast else [0,2.5]):
                put(b+off,kick,.5 if fast else .24)
                note(b+off,root,.85,.25,"bass")
            for j in range(8):
                put(b+j/2,tick,(.025 if j%2 else .013)*(.6 if mode=="Briefing" else 1),.25*(-1)**j)
            if mode!="Tension":
                for off in [1,3]:put(b+off,clap,.105 if fast else .046)
        for off,degree in pattern:
            if bar%8==6 and off>1:continue
            interval=third if degree==1 and mode!="Tension" else steps[degree]
            pitch=root+interval+(12 if mode in ("Reflection","Tension") else 24)
            if bar%4==3 and degree==3:pitch-=5
            if mode=="Tension":pitch-=12
            kind={"Victory":"brass","Bulletin":"pluck","Tension":"pluck"}.get(mode,"keys")
            note(b+off,pitch,2.3 if kind=="keys" else .72,.28,kind,-.18)
            note(b+off+.75,pitch,1,.062,kind,.55)
    track*=.18/max(.01,float(np.mean(track**2))**.5)
    track[-sr:]*=np.linspace(1,0,sr)[:,None]
    return (np.tanh(track)*30000).astype("<i2").tobytes()

def write(path,preview=False,name=DEFAULT):
    seconds=12 if preview else 60
    audio=stadium()[:44100*4*seconds] if name==DEFAULT else score(name,seconds)
    with wave.open(str(path),"wb") as fp:
        fp.setparams((2,2,44100,0,"NONE",""))
        fp.writeframes(audio)
