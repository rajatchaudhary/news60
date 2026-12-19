"""Cricket-first dashboard. Run with python sports.py."""
import desktop
import custom_news
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
import webbrowser,queue
from voice_picker import VoicePicker
import matchday, soundtrack
import captions as cc
import sources
import sports_media as media
import engine as e

root=tk.Tk()
root.title("News 60   /   Sports, India & World")
root.geometry("1130x800")
root.minsize(900,660)
navy="#091727"
lime=media.mint
root.configure(bg=navy)
root.option_add("*Font","{Segoe UI} 10")
style=ttk.Style()
style.theme_use("clam")
style.configure("Treeview",rowheight=32,background="#f8fbff",foreground=navy,fieldbackground="#f8fbff")
style.map("Treeview",background=[("selected","#dff4a4")],foreground=[("selected",navy)])
style.configure("Treeview.Heading",background="#dbe7ef",foreground=navy)
style.configure("TButton",padding=(9,5),background="#e8eff6",foreground=navy)
style.configure("Main.TButton",background=lime,font=("Segoe UI",10,"bold"))
style.map("Main.TButton",background=[("active","#e0ff8f")])
pool=e.futures.ThreadPoolExecutor(1)
updates=queue.Queue()
busy=False
rows=[]
chosen=[]
cache={}
current=None
output=media.OUT
def bar(side="top",pad=5):
    b=tk.Frame(root,bg=navy)
    b.pack(side=side,fill="x",padx=20,pady=pad)
    return b
def label(b,text,color="white",size=10):
    w=tk.Label(b,text=text,bg=navy,fg=color,font=("Segoe UI",size,"bold"),anchor="w")
    w.pack(side="left",padx=(0,8))
    return w
def button(b,text,cmd,main=False,right=False):
    w=ttk.Button(b,text=text,command=cmd,style="Main.TButton" if main else "TButton")
    w.pack(side="right" if right else "left",padx=4)
    return w
def combo(b,items,width,callback=None):
    w=ttk.Combobox(b,values=items,state="readonly",width=width)
    w.current(0)
    w.pack(side="left",padx=4)
    if callback:w.bind("<<ComboboxSelected>>",callback)
    return w
def save():
    if current:
        cache[current["link"]]=editor.get("1.0","end-1c")
def recount(event=None):
    save()
    n=sum(len(cache.get(r["link"],"").split()) for r in chosen)
    counter.config(text=f"{len(chosen)} selected    /    {n} words",fg=lime if voices.get() in soundtrack.TRACKS or 140<=n<=175 else "#ffdb92")
    if event:editor.edit_modified(False)
def focus_story(event=None):
    global current
    save()
    current=chosen[picker.current()] if chosen and picker.current()>=0 else None
    editor.config(state="normal")
    editor.delete("1.0","end")
    if current:
        editor.insert("1.0",cache.get(current["link"],""))
        heading.config(text=current["title"])
    else:
        heading.config(text="Click a headline to select it. Click again to remove it.")
        editor.config(state="disabled")
    custom=bool(current and current.get("custom"))
    source.config(text="Edit story" if custom else "Open source")
    related_btn.config(text="Edit images" if custom else "Related photos")
    editor.edit_reset()
    recount()
def refresh_selection(index=0):
    picker["values"]=[f"{i+1}. {r['title'][:50]}" for i,r in enumerate(chosen)]
    if chosen:picker.current(min(index,len(chosen)-1))
    else:picker.set("")
    focus_story()
def task(work,done,note):
    global busy
    if busy:return
    busy=True
    save()
    status.config(text=note)
    for w in controls:w.config(state="disabled")
    future=pool.submit(work)
    def poll():
        global busy
        while not updates.empty():status.config(text=updates.get_nowait())
        if not future.done():
            root.after(100,poll)
            return
        busy=False
        for w in controls:w.config(state="readonly" if isinstance(w,ttk.Combobox) else "normal")
        if not current:editor.config(state="disabled")
        try:done(future.result())
        except Exception as exc:
            status.config(text="Could not complete the operation. Your edits are still available.")
            messagebox.showerror("Sports studio",str(exc))
    root.after(100,poll)
def populate(event=None):
    tree.delete(*tree.get_children())
    for i,r in enumerate(rows):
        if scope.get()=="Custom":
            if not r.get("custom"):continue
        elif not sources.visible(r["section"],scope.get()):continue
        stamp=e.dt.datetime.fromisoformat(r["date"]).strftime("%d %b %H:%M")
        tree.insert("","end",iid=str(i),values=("[x]" if any(a["link"]==r["link"] for a in chosen) else "[ ]",stamp,r["section"],r["source"],r["title"]),tags=("picked",) if any(a["link"]==r["link"] for a in chosen) else ())
    if event:
        status.config(text=f"{len(tree.get_children())} stories in {scope.get()} • Picks stay selected across sections. Clear picks to start fresh.")
def fetch(event=None):
    rolling=period.current()==1
    def ready(result):
        global rows
        incoming,missing=result
        rows=[r for r in rows if r.get("custom")]+incoming
        populate()
        status.config(text=f"{len(tree.get_children())} shown   •   " + "   /   ".join(f"{name} {sum(r['section']==name for r in rows)}" for name in ("Cricket","India","World"))+
            ("   Missing feeds  "+", ".join(missing) if missing else "")+(" Try Last 24 hours." if not rows else ""))
    task(lambda:sources.fetch(rolling),ready,"Fetching cricket, other sports, India and world news…")
def toggle(event):
    if busy:return "break"
    key=tree.focus() if event.keysym=="space" else tree.identify_row(event.y)
    if not key:return
    tree.focus(key)
    r=rows[int(key)]
    old=next((x for x in chosen if x["link"]==r["link"]),None)
    if old:chosen.remove(old)
    else:chosen.append(r)
    tree.set(key,"Pick","[ ]" if old else "[x]")
    tree.item(key,tags=() if old else ("picked",))
    refresh_selection(len(chosen)-1 if chosen else 0)
    status.config(text="Use Related photos to review images for the active headline, or Build drafts to edit text.")
    return "break"
def clear():
    chosen.clear()
    refresh_selection()
    populate()
def build():
    if not chosen:return status.config(text="Select one or more headlines first.")
    save()
    feeds=[r for r in chosen if not r.get("custom")]
    if not feeds:return status.config(text="Edit your custom draft directly below.")
    if any(cache.get(r["link"],"").strip() for r in feeds) and not messagebox.askyesno("Build drafts","Replace selected scripts with fresh article excerpts?"):return
    def filled(texts):
        global current
        current=None
        cache.update({r["link"]:t for r,t in zip(feeds,texts)})
        refresh_selection()
        status.config(text="Review and shorten the source excerpts. Keep the on-screen text concise." if voices.get() in soundtrack.TRACKS else "Review each excerpt using the story menu. Rewrite and verify. Add detail if short. Target 140–175 words total.")
    task(lambda:sources.drafts(feeds),filled,"Preparing one editable excerpt per headline…")
def preview():
    save()
    if voices.get() in soundtrack.TRACKS:
        track=voices.get()
        bpm,hint=soundtrack.TRACKS[track]
        desktop.stop()
        def play_music():
            path=picker_window.folder/f"music-{list(soundtrack.TRACKS).index(track)}.wav"
            if not path.exists():soundtrack.write(path,True,track)
            return path
        def ready(path):
            desktop.play(path)
            status.config(text=f"Playing 12 seconds • {track} • {bpm} BPM")
        task(play_music,ready,"Preparing the music preview…")
        return
    if voices.get() in e.sarvam.VOICES and (not e.sarvam.configured() or not current or not cache[current["link"]].strip()):
        picker_window.show()
        return
    desktop.stop()
    if not current or not cache[current["link"]].strip():return status.config(text="Load or write a script first.")
    text=cache[current["link"]]
    voice=voices.get()
    def play(path):
        desktop.play(path)
        status.config(text="Playing the opening with "+voice)
    task(lambda:e.preview_voice(text,voice),play,"Recording preview…")
photo_choices={}
def custom_form(row=None):
    save()
    def apply(item,draft,images):
        global current
        current=None
        key=item["link"]
        if row is None:
            rows.insert(0,item)
            chosen.append(item)
        cache[key]=draft
        photo_choices[key]=images
        if images:wantimages.set(True)
        scope.set("All news")
        refresh_selection(chosen.index(item))
        populate()
        tree.see(str(rows.index(item)))
        status.config(text=f"Custom story selected • {len(images)} images • {len(chosen)} stories selected for export")
    key=row["link"] if row else None
    custom_news.edit(root,apply,row,cache.get(key,""),photo_choices.get(key,[]))

def open_source():
    if current and current.get("custom"):
        custom_form(current)
    elif current:
        webbrowser.open(current["link"])

def browse_photos():
    if current and current.get("custom"):
        return custom_form(current)
    if not current:
        status.config(text="Select a headline first, then choose Related photos.")
        return
    row=current
    def display(items):
        from PIL import ImageTk,ImageOps
        if not items:
            status.config(text="No matching photos available. The illustrated layout is still available.")
            return
        win=tk.Toplevel(root)
        win.title("Related photos")
        win.configure(bg=navy)
        win.transient(root)
        win.grab_set()
        key=row["link"]
        saved=photo_choices.get(key)
        selected={a[1] for a in saved} if saved is not None else {a[1] for a in items if a[2]["link"]==key}
        items.sort(key=lambda a:0 if saved and a[1]==saved[0][1] else 1)
        tk.Label(win,text=row["title"],wraplength=750,bg=navy,fg="white",font=("Segoe UI",12,"bold")).pack(padx=10,pady=6)
        tk.Label(win,text="Check the original post and photo rights before sharing. Bluesky matches are optional.",bg=navy,fg=lime).pack()
        grid=tk.Frame(win,bg=navy)
        grid.pack(padx=8,pady=6)
        flags=[]
        lead=tk.IntVar(value=next((i for i,it in enumerate(items) if it[1] in selected),-1))
        def cover(i):
            flags[i].set(True)
            lead.set(i)
        for i,(im,url,report) in enumerate(items):
            card=tk.Frame(grid,bg="#193149")
            card.grid(row=i//3,column=i%3,padx=4,pady=4)
            pic=ImageTk.PhotoImage(ImageOps.contain(im,(236,128)))
            thumb=tk.Label(card,image=pic,width=236,height=128,bg=navy)
            thumb.image=pic
            thumb.pack()
            flag=tk.BooleanVar(value=url in selected)
            flags.append(flag)
            text=report["source"]+(" • Bluesky" if report.get("social") else " • original" if key==report["link"] else " • related")
            tk.Checkbutton(card,text=text,variable=flag,fg="white",bg="#193149",selectcolor=navy).pack()
            tools=tk.Frame(card,bg="#193149")
            tools.pack(pady=3)
            tk.Radiobutton(tools,text="Cover",value=i,variable=lead,command=lambda i=i:cover(i),fg=lime,bg="#193149",selectcolor=navy).pack(side="left")
            button(tools,"View post" if report.get("social") else "View article",lambda link=report["link"]:webbrowser.open(link))
        def apply():
            picks=[i for i,f in enumerate(flags) if f.get()]
            picks.sort(key=lambda i:i!=lead.get())
            photo_choices[key]=[items[i] for i in picks]
            if picks:wantimages.set(True)
            status.config(text=f"{len(picks)} photos selected • First photo covers the post and Story. Reel captions rotate the selection." if picks else "Illustration selected for this headline.")
            win.destroy()
        button(win,"Apply selection",apply,True).pack_configure(padx=12,pady=8)
        button(win,"Cancel",win.destroy)
        tk.Label(win,text="No photos checked uses the illustration.",bg=navy,fg="white").pack(side="right",padx=10)
    task(lambda:matchday.gallery(row,[r for r in rows if not r.get("custom")],True),display,"Checking article photos, related reports and publisher posts on Bluesky…")

def preview_captions():
    save()
    if not current:
        status.config(text="Select a headline to preview its captions.")
        return
    row=current
    items=chosen.copy()
    scripts=[cache.get(item["link"],"") for item in items]
    music=voices.get() in soundtrack.TRACKS
    index=items.index(row)
    def show(texts):
        if music:
            for item,body in zip(items,texts):
                cache[item["link"]]=body
            editor.delete("1.0","end")
            editor.insert("1.0",texts[index])
            recount()
        window=tk.Toplevel(root)
        window.title("Preview captions")
        window.transient(root)
        window.grab_set()
        tk.Label(window,text=row["title"],wraplength=650,font=("Segoe UI",13,"bold")).pack(padx=15,pady=10)
        tk.Label(window,text="One caption per line. Press Enter for a new caption or remove a line break to join two.").pack()
        if music:
            tk.Label(window,text="The Reel adds the headline automatically. A closing question may follow the last story.").pack()
        box=ScrolledText(window,width=72,height=16,wrap="word",font=("Segoe UI",12),spacing1=10,spacing3=8,undo=True)
        box.pack(fill="both",expand=True,padx=14,pady=10)
        body=texts[index]
        if music and body.strip()==row["title"]:
            body=""
        box.insert("1.0","\n".join(cc.captions(body,row)))
        def apply():
            value=box.get("1.0","end-1c").strip()
            try:
                cc.validate([(index,line) for line in value.splitlines()])
            except ValueError as error:
                messagebox.showerror("Caption length",str(error),parent=window)
                return
            if not value and music:
                value=row["title"]
            editor.delete("1.0","end")
            row["manual_caption_text"]=value
            editor.insert("1.0",value)
            recount()
            window.destroy()
            status.config(text="Caption breaks saved for the selected headline.")
        button(window,"Apply captions",apply,True).pack_configure(padx=12,pady=10)
        button(window,"Cancel",window.destroy)
        status.config(text="Editing captions for the active story.")
    if music and any(not text.strip() for text in scripts):
        task(lambda:matchday.prepare_texts(items,scripts,updates.put),show,"Loading captions…")
    else:
        show(scripts)

def export():
    save()
    animation=motion.get()
    chosen_rows=chosen.copy()
    scripts=[cache.get(r["link"],"") for r in chosen_rows]
    voice,posts,reel=voices.get(),wantposts.get(),wantreel.get()
    stories,images=wantstories.get(),wantimages.get()
    if not chosen_rows or not (posts or reel or stories):return status.config(text="Select headlines and at least one output.")
    if reel and any(r.get("custom") and not t.strip() for r,t in zip(chosen_rows,scripts)):
        return status.config(text="Add a draft to each custom story for a Reel, or untick Reel for images only.")
    if reel and voice not in soundtrack.TRACKS and (not all(t.strip() for t in scripts) or not 140<=len(" ".join(scripts).split())<=175):
        return status.config(text="Build or edit each script to reach 140–175 words total. For posts alone, untick Reel.")
    if reel and voice in e.sarvam.VOICES and not e.sarvam.configured():
        picker_window.show()
        picker_window.info.config(text="Add a key for Sarvam Reel narration, or choose an offline voice in Sport 60.")
        return
    def complete(path):
        global output
        output=path
        meta=e.json.loads(e.record_path(path).read_text(encoding="utf8"))
        count=sum(len(r["image_choices"]) for r in meta["stories"])
        status.config(text=f"Saved {path.name}   •   {len(chosen_rows) if posts else 0} posts   /   {len(chosen_rows) if stories else 0} Stories   /   {int(reel)} Reel   •   {count} source photos")
    task(lambda:matchday.export(chosen_rows,scripts,voice,posts,reel,updates.put,stories,images,photo_choices,animation),complete,"Starting export…")
def stop_audio():
    desktop.stop()
    status.config(text="Playback stopped.")
def voice_note(event=None):
    if event:desktop.stop()
    listen.config(text="Preview music" if voices.get() in soundtrack.TRACKS else "Preview voice")
    recount()
    if voices.get() in soundtrack.TRACKS:
        bpm,hint=soundtrack.TRACKS[voices.get()]
        notice.config(text=f"{bpm} BPM   /   {hint}   •   One track per Reel. Verify photo rights before sharing.")
        return
    if voices.get() in e.sarvam.VOICES:
        notice.config(text="Sarvam AI • Preview text and Reel audio send the script to Sarvam and may use credits. Select Sarvam voices for demos.")
        return
    notice.config(text=("Microsoft receives spoken text. " if voices.get() in e.INDIA else "Offline • Kokoro. ")+
        ("Write Hindi in देवनागरी and English in Latin letters. No auto-translation." if "Hinglish" in voices.get() else "Use the story menu to edit each script. Target 140–175 words across all selections."))
def edit_title():
    if not current:return
    from tkinter.simpledialog import askstring
    title=askstring("Edit headline","Headline for the image and Reel",initialvalue=current["title"],parent=root)
    if title and title.strip():
        current["title"]=e.clean(title)
        refresh_selection(picker.current())
        populate()
def open_folder():
    output.mkdir(exist_ok=True,parents=True)
    desktop.open_path(output)

top=bar(pad=10)
label(top,"NEWS  /  60",lime,20)
period=combo(top,["Today","Last 24 hours"],14,fetch)
scope=combo(top,["All news","India","World","All sports","Cricket only","Other sports","Custom"],15,populate)
custom_btn=button(top,"Custom news",custom_form,True)
reload_btn=button(top,"Refresh",fetch)
button(top,"Open exports",open_folder,right=True)
sarvam_btn=button(top,"Sarvam voices",lambda:picker_window.show(),True,True)
listing=bar()
tree=ttk.Treeview(listing,columns=("Pick","Local time","Section","Source","Headline"),show="headings",height=6,selectmode="none")
for key,width in zip(tree["columns"],[50,118,100,130,425]):
    tree.column(key,width=width,stretch=key=="Headline",anchor="w")
    tree.heading(key,text=key,anchor="w")
tree.tag_configure("picked",background="#def5a2")
scroll=ttk.Scrollbar(listing,command=tree.yview)
tree.configure(yscrollcommand=scroll.set)
scroll.pack(side="right",fill="y")
tree.pack(fill="x")
tree.bind("<Button-1>",toggle)
tree.bind("<space>",toggle)
tools=bar()
build_btn=button(tools,"Build drafts",build,True)
clear_btn=button(tools,"Clear picks",clear)
picker=combo(tools,["Select stories"],24,focus_story)
edit_btn=button(tools,"Edit title",edit_title)
source=button(tools,"Open source",open_source)
counter=label(tools,"",lime)
heading=label(bar(),"",size=11)
heading.pack_configure(fill="x",expand=True)
heading.bind("<Configure>",lambda event:heading.config(wraplength=max(400,event.width-8)))
footer=bar("bottom",10)
wantstories=tk.BooleanVar(value=True)
wantimages=tk.BooleanVar(value=True)
wantposts=tk.BooleanVar(value=True)
wantreel=tk.BooleanVar(value=True)
def check(title,flag):
    w=tk.Checkbutton(footer,text=title,variable=flag,fg="white",bg=navy,selectcolor="#244561",activebackground=navy,activeforeground=lime)
    w.pack(side="left")
    return w
post_btn=check("Post",wantposts)
story_btn=check("Story",wantstories)
photo_btn=check("Source photos",wantimages)
related_btn=button(footer,"Related photos",browse_photos)
reel_btn=check("60s Reel",wantreel)
audio_row=bar("bottom",3)
label(audio_row,"Soundtrack",lime)
voices=combo(audio_row,[*soundtrack.TRACKS,*e.VOICES],26,voice_note)
listen=button(audio_row,"Preview voice",preview)
stop_btn=button(audio_row,"Stop",stop_audio)
label(audio_row,"Text",lime)
motion=combo(audio_row,cc.STYLES,12)
motion.set(cc.DEFAULT)
caption_btn=button(audio_row,"Preview captions",preview_captions)
create=button(footer,"Export",export,True,True)
status=label(bar("bottom"),"",color="#ffda95")
notice=label(bar("bottom"),"",color=lime)
editor=ScrolledText(root,wrap="word",font=("Segoe UI",12),padx=12,pady=10,height=4,undo=True,fg=navy)
editor.pack(fill="both",expand=True,padx=20,pady=5)
editor.bind("<<Modified>>",recount)
picker_window=VoicePicker(root,voices,voice_note,lambda:editor.get("1.0","end-1c"),pool)
controls=[custom_btn,motion,caption_btn,related_btn,stop_btn,story_btn,photo_btn,sarvam_btn,period,scope,reload_btn,clear_btn,build_btn,picker,edit_btn,source,editor,post_btn,reel_btn,voices,listen,create]
refresh_selection()
voice_note()
if __name__=="__main__":
    fetch()
    if "--voices" in e.sys.argv:
        root.after(200,picker_window.show)
    root.mainloop()
