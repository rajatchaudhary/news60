"""Session-owned stories and temporary media workspaces for the browser app."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import uuid4
from zipfile import ZipFile

from PIL import Image, ImageOps

import captions
import engine
import matchday
import soundtrack

IST = timezone(timedelta(hours=5, minutes=30))
MAX_STORIES = 6
FORMATS = ("Post", "Story", "60s reel")
# Only one full-resolution encode at a time per server process.
render_slot = Lock()


@dataclass
class Story:
    row: dict
    draft: str = ""
    uid: str = field(default_factory=lambda: uuid4().hex)
    photos: list = field(default_factory=list)
    picks: list[int] = field(default_factory=list)

    def add_photo(self, upload):
        if len(self.photos) >= 6:
            raise ValueError("Remove a photo before adding another.")
        try:
            with Image.open(BytesIO(upload.getvalue()), formats=["JPEG", "PNG", "WEBP"]) as image:
                if image.width * image.height > 20_000_000:
                    raise ValueError("Choose a photo smaller than 20 megapixels.")
                image.thumbnail((1600, 1600))
                photo = ImageOps.exif_transpose(image).convert("RGB")
        except (OSError, Image.DecompressionBombError):
            raise ValueError("Choose a readable JPG, PNG or WebP photo.") from None
        self.picks.insert(0, len(self.photos))
        self.photos.append((photo, "upload", dict(link="", source="Your upload")))


def custom_story(title, section, draft):
    if not title.strip():
        raise ValueError("Enter a headline.")
    return Story(dict(title=title.strip(), section=section, source="Custom", custom=True,
                      date=datetime.now(IST).isoformat(), summary="", photos=[],
                      link="custom:" + uuid4().hex), draft.strip())


def script(stories, sound):
    rows = [dict(s.row, title=s.row["title"].strip(), summary=engine.clean(s.draft)) for s in stories]
    texts = [s.draft.strip() for s in stories]
    if sound in soundtrack.TRACKS:
        return matchday.slides(rows, texts)
    if not all(texts) or not 140 <= len(" ".join(texts).split()) <= 175:
        raise ValueError("For narration, fill every draft with 140–175 words in total.")
    parts = [(i, part) for i, item in enumerate(stories)
             for part in captions.captions(item.draft, item.row)]
    captions.validate(parts)
    if len(parts) > 30:
        raise ValueError("Combine some captions to fit 30 screens or fewer.")
    return parts


def preview(sound):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        if sound in soundtrack.TRACKS:
            file = folder / "preview.wav"
            soundtrack.write(file, True, sound)
        elif sound in engine.sarvam.VOICES and not engine.sarvam.configured():
            file = engine.sarvam.sample(sound, folder, engine.run, engine.FF)
        else:
            line = sample_text(sound)
            engine.speak(folder, [line], sound)
            file = folder / "clip0.wav"
        return file.read_bytes()


def sample_text(sound):
    if sound in engine.sarvam.VOICES:
        return engine.sarvam.example(sound)
    language = "Hinglish" if "Hinglish" in sound else "English"
    return engine.sarvam.EXAMPLES[language]


def create_files(stories, formats, sound, animation, progress):
    if not 1 <= len(stories) <= MAX_STORIES or not formats:
        raise ValueError("Choose stories and at least one format.")
    if any(not s.row["title"].strip() for s in stories):
        raise ValueError("Add a headline to every story.")
    reel = "60s reel" in formats
    if reel:
        script(stories, sound)
    if not render_slot.acquire(blocking=False):
        raise ValueError("The server is exporting another project. Try again in a minute.")
    try:
        with TemporaryDirectory() as tmp:
            # Resolve empty music drafts explicitly so the reviewed slides match the export.
            rows = [dict(s.row, title=s.row["title"].strip(), summary=engine.clean(s.draft)) for s in stories]
            texts = [s.draft.strip() or r["title"] for s, r in zip(stories, rows)]
            selected = {s.row["link"]: [s.photos[i] for i in s.picks] for s in stories}
            dest = matchday.export(rows, texts, sound, "Post" in formats, reel, progress,
                                   "Story" in formats, True, selected, animation, workspace=Path(tmp))
            return {p.name: p.read_bytes() for p in sorted(dest.iterdir())
                    if p.suffix in {".png", ".mp4"}}
    finally:
        render_slot.release()


def archive(files):
    buf = BytesIO()
    with ZipFile(buf, "w") as bundle:
        for name, data in files.items():
            bundle.writestr(name, data)
    return buf.getvalue()
