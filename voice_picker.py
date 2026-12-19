"""In-app voice auditions with separate public and metered playback."""
import tempfile
import tkinter as tk
from tkinter import ttk, messagebox
import webbrowser
import winsound
import engine as e
from engine import sarvam as sv

class VoicePicker:
    def __init__(self, parent, selected, apply, script, pool):
        self.selected=selected
        self.apply=apply
        self.script=script
        self.pool=pool
        self.temp=tempfile.TemporaryDirectory(dir=e.ROOT,ignore_cleanup_errors=True)
        self.folder=e.Path(self.temp.name)
        self.win=win=tk.Toplevel(parent)
        win.title("Sport 60   /   Sarvam voices")
        win.configure(bg="#091727")
        win.resizable(True,True)
        win.withdraw()
        win.protocol("WM_DELETE_WINDOW",self.close)
        self.pending=None
        self.serial=0
        self.name=tk.StringVar(value=next(iter(sv.VOICES)))
        self.name.trace_add("write",self.pick)
        def band(pad=3):
            f=tk.Frame(win,bg="#091727")
            f.pack(fill="x",padx=20,pady=pad)
            return f
        def label(w,text,color="white",size=10):
            l=tk.Label(w,text=text,fg=color,bg="#091727",anchor="w",font=("Segoe UI",size,"bold"))
            l.pack(side="left")
            return l
        def btn(w,text,action,side="left",accent=False):
            b=ttk.Button(w,text=text,command=action,style="Main.TButton" if accent else "TButton")
            b.pack(side=side,padx=3)
            return b
        head=band(9)
        label(head,"SARVAM   /   VOICES","#c6fb40",16)
        btn(head,"Stop",self.stop,"right")
        btn(head,"Voice catalogue",lambda:webbrowser.open(sv.CATALOG),"right")
        label(band(),"Official samples use no API credits. Choose a voice to try it with your own script.","#b8d5ee")
        self.buttons={}
        for name,code in sv.VOICES.items():
            f=band(1)
            tk.Radiobutton(f,text=name,value=name,variable=self.name,activebackground="#1b3954",
                selectcolor="#183852",activeforeground="white",bg="#091727",fg="white",
                width=27,anchor="w",font=("Segoe UI",10,"bold")).pack(side="left")
            label(f,"Bulbul V3" if code=="ratan" else "Bulbul V4 Flash","#aac4d3")
            if code in sv.SAMPLES:
                self.buttons[name]=btn(f,"Play sample",lambda n=name:self.sample(n),"right",True)
            else:
                tk.Label(f,text="Key required",fg="#ffda95",bg="#091727").pack(side="right",padx=12)
        ttk.Separator(win).pack(fill="x",padx=20,pady=7)
        f=band()
        label(f,"YOUR PREVIEW","#c6fb40",11)
        btn(f,"Use story opening",self.story,"right")
        btn(f,"Cricket example",self.reset,"right")
        self.editor=tk.Text(win,height=3,width=62,wrap="word",font=("Nirmala UI",11),padx=8,pady=5)
        self.editor.pack(fill="both",expand=True,padx=20,pady=4)
        label(band(),"Custom audio sends text to Sarvam and may use credits. Keys last for this session.","#b8d5ee")
        f=band()
        label(f,"API key   ")
        self.entry=ttk.Entry(f,show="*",width=21)
        self.entry.pack(side="left",fill="x",expand=True)
        self.entry.bind("<Return>",lambda event:self.use_key())
        btn(f,"Use key",self.use_key)
        btn(f,"Clear",self.clear_key)
        btn(f,"Get key",lambda:webbrowser.open("https://indus.sarvam.ai/key-management"))
        self.info=label(band(),"","#ffda95")
        self.info.config(wraplength=590,justify="left")
        f=band(9)
        self.generate=btn(f,"Preview text",self.custom)
        btn(f,"Use in Sport 60",self.use,"right",True)
        btn(f,"Close",self.close,"right")
        self.reset()
        self.key_status()
    def show(self):
        if self.selected.get() in sv.VOICES:
            self.name.set(self.selected.get())
        self.win.deiconify()
        self.win.update_idletasks()
        self.win.lift()
        self.win.grab_set()
        self.win.focus_set()
    def close(self):
        self.stop()
        self.entry.delete(0,"end")
        self.win.grab_release()
        self.win.withdraw()
    def use(self):
        self.selected.set(self.name.get())
        self.apply()
        self.close()
    def pick(self,*args):
        if self.editor.get("1.0","end-1c") in sv.EXAMPLES.values():
            self.reset()
        self.key_status()
    def reset(self):
        self.editor.delete("1.0","end")
        self.editor.insert("1.0",sv.example(self.name.get()))
    def story(self):
        text=self.script().strip()
        if not text:
            self.info.config(text="Choose a story and build a draft in Sport 60 first.")
            return
        self.editor.delete("1.0","end")
        self.editor.insert("1.0"," ".join(text.split()[:24]))
    def key_status(self):
        self.info.config(text="Key loaded for this session." if sv.configured() else "No API key. Play a public sample above, or enter a key for custom speech.")
    def use_key(self):
        if not self.entry.get().strip():
            self.info.config(text="Paste your Sarvam API key into the masked field first.")
            return
        try:
            sv.set_key(self.entry.get())
        except ValueError as exc:
            self.info.config(text=str(exc))
            return
        self.entry.delete(0,"end")
        self.key_status()
    def clear_key(self):
        self.entry.delete(0,"end")
        sv.set_key("")
        self.key_status()
    def stop(self):
        self.serial+=1
        winsound.PlaySound(None,0)
        self.key_status()
    def sample(self,name):
        self.name.set(name)
        self.start(lambda:sv.sample(name,self.folder,e.run,e.FF),"Official sample • "+name)
    def custom(self):
        if not sv.configured():
            self.info.config(text="Enter your API key and click Use key to generate the cricket example or your text.")
            self.entry.focus_set()
            return
        text=e.clean(self.editor.get("1.0","end-1c"))
        if not 1<=len(text)<=400:
            self.info.config(text="Use 1–400 characters for the text preview.")
            return
        voice=self.name.get()
        def work():
            with tempfile.TemporaryDirectory(dir=self.folder) as d:
                folder=e.Path(d)
                e.speak(folder,[text],voice)
                path=self.folder/"custom.wav"
                (folder/"clip0.wav").replace(path)
                return path
        self.start(work,"Text preview • "+voice)
    def start(self,work,title):
        if self.pending is not None:
            self.info.config(text="Please wait for the current recording to finish loading.")
            return
        self.stop()
        sid=self.serial
        self.info.config(text="Loading…  "+title)
        self.pending=self.pool.submit(work)
        for b in [*self.buttons.values(),self.generate]:
            b.config(state="disabled")
        def poll():
            if not self.pending.done():
                self.win.after(100,poll)
                return
            job,self.pending=self.pending,None
            for b in [*self.buttons.values(),self.generate]: b.config(state="normal")
            if sid!=self.serial:return
            try:
                path=job.result()
                winsound.PlaySound(str(path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
                self.info.config(text=title)
            except Exception as exc:
                self.info.config(text="Could not play this recording.")
                messagebox.showerror("Sarvam voices",str(exc),parent=self.win)
        self.win.after(100,poll)
