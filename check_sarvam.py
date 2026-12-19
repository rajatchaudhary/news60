"""Offline wiring checks. No credentials, audio playback or service calls required."""
import base64,io,wave,tempfile
from unittest.mock import patch,Mock
import sports as s
import engine as e
from pathlib import Path

def check():
    sv=e.sarvam
    s.root.withdraw()
    p=s.picker_window
    p.clear_key()
    p.custom()
    assert "API key" in p.info["text"]
    p.entry.insert(0,"test")
    p.use_key()
    assert sv.configured() and not p.entry.get()
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setparams((1,2,24000,0,"NONE","not compressed"))
        w.writeframes(bytes(48000*4))
    response=Mock(status_code=200)
    response.json.return_value={"audios":[base64.b64encode(buf.getvalue()).decode()]}
    with patch.object(sv.requests,"post",return_value=response) as api,patch.object(s.winsound,"PlaySound") as play:
        for voice,code in sv.VOICES.items():
            p.name.set(voice)
            p.reset()
            with tempfile.TemporaryDirectory(dir=e.ROOT) as tmp:
                d=Path(tmp)
                e.speak(d,[sv.example(voice),"Second line.","End."],voice)
                assert api.call_args.kwargs["json"]["speaker"]==code
                samples=0
                for i in range(3):
                    with wave.open(str(d/f"clip{i}.wav"),"rb") as w:
                        assert w.getnframes()>0
                        samples+=w.getnframes()
                assert samples==4*24000
        p.custom()
        while p.pending:s.root.update()
        assert play.call_args.args[0].endswith("custom.wav")
        p.use()
        assert s.voices.get()==voice
        response.status_code=401
        try:sv.generate("Test",voice)
        except RuntimeError as ex: assert "API key" in str(ex)
        else:raise AssertionError("Expected a rejected key")
    p.clear_key()
    s.root.destroy()
    print("PASS: 7 voices, session key controls, custom preview, API errors, caption audio continuity")
if __name__=="__main__":check()
