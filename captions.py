"""Caption boundaries and animation shared by narrated and music Reels."""
import re

STYLES = ("Slide left", "Slide right", "Rise", "Fade in", "Static")
DEFAULT = "Rise"
ABBREVIATION = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|No|Rs|Gen|Capt|Ltd)|\b[A-Z]|(?:[A-Za-z]\.)+[A-Za-z])\.$", re.I)
END = re.compile(r"""[.!?।]+["'”’)]*(?=\s|$)""")
CLAUSE = re.compile(r"(?<=[,;:—])\s+|\s+(?=(?:but|while|whereas|although|because|after|before|and|लेकिन|जबकि|और|क्योंकि)\s)",re.I)


def split_long(sentence):
    while len(sentence.split()) > 26 or len(sentence) > 170:
        breaks = []
        for boundary in CLAUSE.finditer(sentence):
            left = sentence[:boundary.start()]
            right = sentence[boundary.end():]
            if min(len(left.split()),len(right.split())) < 5:
                continue
            if len(left.split()) <= 26 and len(left) <= 170:
                penalty = 0 if left[-1] in ",;:—" else 25
                breaks.append((abs(len(left)-min(130,len(sentence)/2))+penalty, left, right))
        if not breaks:
            break
        _, first, sentence = min(breaks)
        yield first
    yield sentence


def captions(text, row=None):
    """Respect explicit lines. For a paragraph, favour complete sentences."""
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if len(lines) != 1 or (row and row.get("manual_caption_text")==text.strip()):
        return lines
    paragraph = lines[0]
    result = []
    start = 0
    for end in END.finditer(paragraph):
        sentence = paragraph[start:end.end()].strip()
        if ABBREVIATION.search(sentence) or paragraph[end.end():].lstrip().startswith(("said ", "says ")):
            continue
        result.extend(split_long(sentence))
        start = end.end()
    tail = paragraph[start:].strip()
    if tail:
        result.extend(split_long(tail))
    return result


def validate(parts):
    if any(len(text)>245 or len(text.split())>40 for _,text in parts):
        raise ValueError("A caption is too long. Use Preview captions and press Enter where the thought changes, or shorten the headline.")


def video_filter(style, starts):
    if style not in STYLES:
        raise ValueError("Choose a text animation.")
    elapsed = "t" + "".join(f"-{b-a:.3f}*gte(t,{b:.3f})" for a,b in zip(starts,starts[1:]))
    ease = f"pow(max(0,1-({elapsed})/0.32),3)"
    x, y = "0", "904"
    effect = ""
    if style == "Slide left":
        x = f"260*{ease}"
    elif style == "Slide right":
        x = f"-260*{ease}"
    elif style == "Rise":
        y = f"904+72*{ease}"
    elif style == "Fade in":
        effect = ",format=yuva420p" + "".join(
            f",fade=t=in:st={t:.3f}:d=0.28:alpha=1:enable='between(t,{t:.3f},{t+.30:.3f})'"
            for t in starts)
    return (
        "fps=25,split=3[full][image][type];[full]drawbox=x=0:y=902:w=iw:h=636:c=0x091727:t=fill[bg];"
        "[image]crop=1080:900:0:0,scale=1130:942,crop=1080:900:x='25+23*sin(t*.64)':y=42[photo];"
        "[bg][photo]overlay=0:0[still];[type]crop=1080:630:0:904"+effect+"[text];"
        f"[still][text]overlay=x='{x}':y='{y}'[scene];"
        "color=c=0xc6fb40:s=1080x10:r=25[bar];[scene][bar]overlay=x='-1080+18*t':y=1680,setsar=1"
    )
