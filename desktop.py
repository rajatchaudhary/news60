"""Native preview playback and file opening for the desktop app."""
import atexit
import os
from pathlib import Path
import subprocess
import sys

_player = None


def stop():
    global _player
    if sys.platform == "win32":
        import winsound
        winsound.PlaySound(None, 0)
    elif _player is not None:
        if _player.poll() is None:
            _player.terminate()
        _player.wait()
        _player = None


def play(path):
    global _player
    stop()
    if sys.platform == "win32":
        import winsound
        winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    else:
        _player = subprocess.Popen(["/usr/bin/afplay", str(path)])


def open_path(path):
    if sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.Popen(["/usr/bin/open", str(path)])


def font_path(face):
    if sys.platform.startswith("linux") and not Path(face).is_absolute():
        folder = Path("/usr/share/fonts/truetype/dejavu")
        condensed = folder / "DejaVuSansCondensed-Bold.ttf"
        if face == "impact.ttf" and condensed.exists():
            return str(condensed)
        return str(folder / "DejaVuSans-Bold.ttf")
    if sys.platform != "darwin":
        return face
    folder = Path("/System/Library/Fonts/Supplemental")
    if face == "impact.ttf" and (folder / "Impact.ttf").exists():
        return str(folder / "Impact.ttf")
    if (folder / "Arial Bold.ttf").exists():
        return str(folder / "Arial Bold.ttf")
    return "/System/Library/Fonts/Helvetica.ttc"


if sys.platform == "darwin":
    atexit.register(stop)
