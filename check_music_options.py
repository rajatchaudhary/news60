import sports as s
from unittest.mock import patch
from types import SimpleNamespace
import wave
import numpy as np
s.root.withdraw()
def wait():
    while s.busy:s.root.update()
    s.root.update()
with patch.object(s.winsound,"PlaySound") as play:
    for name in s.soundtrack.TRACKS:
        s.voices.set(name)
        s.voice_note()
        s.preview()
        wait()
        with wave.open(str(play.call_args.args[0])) as audio:
            assert audio.getnframes()==audio.getframerate()*12
            data=np.frombuffer(audio.readframes(audio.getnframes()),dtype='<i2')
            assert data.std()>300
            print(name,round(data.std()))
        s.stop_audio()
s.fetch()
wait()
print(s.status["text"])
for scope in s.scope["values"]:
    s.scope.set(scope)
    s.populate(True)
    ids=s.tree.get_children()
    print(scope,len(ids))
    if scope in ("India","World"):
        assert ids and all(s.rows[int(k)]["section"]==scope for k in ids)
        s.tree.focus(ids[0])
        s.toggle(SimpleNamespace(keysym="space"))
assert len(s.chosen)==2
s.root.destroy()
