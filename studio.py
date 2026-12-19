import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
import datetime as dt
import os
import webbrowser
from concurrent.futures import ThreadPoolExecutor
import engine

pool=ThreadPoolExecutor(1)
root=tk.Tk()
root.title("News Minute")
root.geometry("1020x740")
root.minsize(790,650)
navy="#0a2033"
green="#77efc8"
root.configure(bg=navy)
root.option_add("*Font","{Segoe UI} 10")
style=ttk.Style()
style.theme_use("clam")
style.configure("Treeview",rowheight=32,background="white",fieldbackground="white",foreground=navy)
style.map("Treeview",background=[("selected","#c1f7e7")],foreground=[("selected",navy)])
style.configure("Treeview.Heading",background="#e0e9ed",foreground=navy)
style.configure("TButton",padding=(10,6),background="#f0f4f6",foreground=navy)
style.configure("Go.TButton",background=green,font=("Segoe UI",11,"bold"))
style.map("Go.TButton",background=[("active","#afffe2")])
row=None
stories=[]
video=None
busy=False
original=""

def band():
    panel=tk.Frame(root,bg=navy)
    panel.pack(fill="x",padx=24,pady=7)
    return panel

def label(parent,text,size=11,color="white"):
    return tk.Label(parent,text=text,bg=navy,fg=color,font=("Segoe UI",size,"bold"),anchor="w")

def count(event=None):
    n=len(script.get("1.0","end-1c").split())
    valid=140<=n<=175
    listen.config(state="normal" if n and not busy else "disabled")
    counter.config(text=f"{n} words   /   target 140–175",fg=green if valid else "#ffd58b")
    create.config(state="normal" if row and valid and not busy else "disabled")
    if event:
        script.edit_modified(False)

def task(work,done,notice):
    global busy
    if busy:
        return
    busy=True
    status.config(text=notice)
    for widget in (refresh,load,create,period,listen,voices):
        widget.config(state="disabled")
    script.config(state="disabled")
    future=pool.submit(work)
    def poll():
        global busy
        if not future.done():
            root.after(100,poll)
            return
        busy=False
        for widget in (refresh,load,script):
            widget.config(state="normal")
        voices.config(state="readonly")
        period.config(state="readonly")
        try:
            done(future.result())
        except Exception as error:
            status.config(text="Could not complete this step.")
            messagebox.showerror("News Minute",str(error))
        count()
    root.after(100,poll)

def fetch():
    rolling=period.current()==1
    def populate(result):
        global stories
        stories,missing=result
        tree.delete(*tree.get_children())
        for i,s in enumerate(stories):
            tree.insert("", "end",iid=str(i),values=(dt.datetime.fromisoformat(s["date"]).strftime("%d %b %H:%M"),s["section"],s["title"]))
        if stories:
            tree.selection_set("0")
        note=f"{len(stories)} stories • Select a headline and click Load story."
        if not stories:
            note="No stories found. Try Last 24 hours or check your connection."
        if missing:
            note+="   Unavailable feeds • "+", ".join(missing)
        status.config(text=note)
    task(lambda:engine.headlines(rolling),populate,"Checking BBC News and The Indian Express…")

def choose(event=None):
    if busy or not tree.selection():
        return
    if script.get("1.0","end-1c")!=original and not messagebox.askyesno("Replace edits?","Replace your edited script with another draft?"):
        return
    selected=stories[int(tree.selection()[0])]
    def fill(result):
        global row, original
        row=selected
        original,note=result
        title.config(text=row["title"])
        script.delete("1.0","end")
        script.insert("1.0",original)
        script.edit_reset()
        source.config(state="normal")
        status.config(text=note)
        play.pack_forget()
    task(lambda:engine.draft(selected),fill,"Reading the selected article…")

def preview():
    words=script.get("1.0","end-1c")
    voice=voices.get()
    def ready(path):
        import winsound
        winsound.PlaySound(str(path),winsound.SND_FILENAME | winsound.SND_ASYNC)
        status.config(text="Previewing the opening • "+voice)
    task(lambda:engine.preview_voice(words,voice),ready,"Generating a voice preview…")

def export():
    voice=voices.get()
    words=script.get("1.0","end-1c")
    def finished(path):
        global video
        video=path
        play.pack(side="right",padx=10)
        status.config(text="Saved in Videos / "+path.parent.name+" / minute.mp4")
    play.pack_forget()
    task(lambda:engine.render(row,words,voice),finished,"Recording narration and encoding the 60-second video…")

head=band()
label(head,"MINUTE  /  NEWS",20,green).pack(side="left")
refresh=ttk.Button(head,text="Refresh",command=fetch)
refresh.pack(side="right")
period=ttk.Combobox(head,values=["Today","Last 24 hours"],width=16,state="readonly")
period.current(0)
period.pack(side="right",padx=10)
period.bind("<<ComboboxSelected>>",lambda e:fetch())
listing=band()
tree=ttk.Treeview(listing,columns=("Published","Section","Headline"),show="headings",height=6,selectmode="browse")
for key,width in zip(tree["columns"],[120,95,520]):
    tree.column(key,width=width,stretch=key=="Headline")
    tree.heading(key,text=key,anchor="w")
scroll=ttk.Scrollbar(listing,command=tree.yview)
tree.configure(yscrollcommand=scroll.set)
scroll.pack(side="right",fill="y")
tree.pack(fill="both",expand=True)
tree.bind("<Double-1>",choose)
tree.bind("<Return>",choose)
tools=band()
load=ttk.Button(tools,text="Load story",command=choose,style="Go.TButton")
load.pack(side="left")
source=ttk.Button(tools,text="Open source",command=lambda:webbrowser.open(row["link"]),state="disabled")
source.pack(side="left",padx=8)
counter=label(tools,"")
counter.pack(side="right")
title=label(band(),"Choose a story to start",12)
title.pack(fill="x")
title.bind("<Configure>",lambda e:title.config(wraplength=max(300,e.width-5)))
foot=band()
foot.pack_configure(side="bottom",pady=14)
create=ttk.Button(foot,text="Create 60s MP4",style="Go.TButton",command=export)
create.pack(side="right")
play=ttk.Button(foot,text="Play video",command=lambda:os.startfile(video))
voices=ttk.Combobox(foot,values=list(engine.VOICES),width=25,state="readonly")
voices.current(0)
voices.pack(side="left")
listen=ttk.Button(foot,text="Preview voice",command=preview)
listen.pack(side="left",padx=8)
notice=label(root,"",9,green)
notice.pack(side="bottom",fill="x",padx=24)
def voice_note(event=None):
    name=voices.get()
    hint="Online • Microsoft receives the spoken text. " if name in engine.INDIA else "Offline • Kokoro"
    if "Hinglish" in name:
        hint+="Write Hindi in देवनागरी and English in Latin letters. No automatic translation."
    notice.config(text=hint)
voices.bind("<<ComboboxSelected>>",voice_note)
voice_note()
status=label(root,"",10,"#ffdd9c")
status.pack(side="bottom",fill="x",padx=24)
script=ScrolledText(root,wrap="word",font=("Segoe UI",12),padx=12,pady=10,height=6,undo=True,fg=navy)
script.pack(fill="both",expand=True,padx=24,pady=6)
script.bind("<<Modified>>",count)
count()
if __name__=="__main__":
    fetch()
    root.mainloop()
