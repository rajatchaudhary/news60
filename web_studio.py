"""Session-owned stories and temporary media workspaces for the browser app."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from io import BytesIO
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Lock, Thread
from time import monotonic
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
log = logging.getLogger(__name__)
log.setLevel(logging.INFO)
if not log.handlers:
    log.addHandler(logging.StreamHandler())
log.propagate = False


def memory_mib(limit=False):
    """Container memory, including the encoder when running under cgroups."""
    names = ("memory.max", "memory/memory.limit_in_bytes") if limit else (
        "memory.current", "memory/memory.usage_in_bytes")
    for file in names:
        try:
            return int((Path("/sys/fs/cgroup") / file).read_text()) // (1024 * 1024)
        except (OSError, ValueError):
            continue
    return "unknown"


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
    job = uuid4().hex[:8]
    stage = "Starting export"
    started = monotonic()
    done = Event()

    def sample():
        log.info("export=%s elapsed=%.1fs stage=%s memory_mib=%s limit_mib=%s",
                 job, monotonic()-started, stage, memory_mib(), memory_mib(limit=True))

    def monitor():
        while not done.wait(3):
            sample()

    def report(message):
        nonlocal stage
        stage = message
        sample()
        progress(message)

    worker = Thread(target=monitor, daemon=True)
    if not render_slot.acquire(blocking=False):
        raise ValueError("The server is exporting another project. Try again in a minute.")
    try:
        report(stage)
        worker.start()
        with TemporaryDirectory() as tmp:
            # Resolve empty music drafts explicitly so the reviewed slides match the export.
            rows = [dict(s.row, title=s.row["title"].strip(), summary=engine.clean(s.draft)) for s in stories]
            texts = [s.draft.strip() or r["title"] for s, r in zip(stories, rows)]
            selected = {s.row["link"]: [s.photos[i] for i in s.picks] for s in stories}
            dest = matchday.export(rows, texts, sound, "Post" in formats, reel, report,
                                   "Story" in formats, True, selected, animation, workspace=Path(tmp))
            report("Preparing downloads…")
            files = {p.name: p.read_bytes() for p in sorted(dest.iterdir())
                     if p.suffix in {".png", ".mp4"}}
            log.info("export=%s complete memory_mib=%s", job, memory_mib())
            return files
    except Exception as err:
        log.error("export=%s stage=%s failed=%s memory_mib=%s",
                  job, stage, type(err).__name__, memory_mib())
        raise
    finally:
        done.set()
        render_slot.release()


def archive(files):
    buf = BytesIO()
    with ZipFile(buf, "w") as bundle:
        for name, data in files.items():
            bundle.writestr(name, data)
    return buf.getvalue()
