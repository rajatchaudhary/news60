import sports as s
from matchday import *
from PIL import ImageChops
from unittest.mock import patch
s.root.withdraw()
r=dict(title="Cricket report",section="Cricket",source="BBC Sport",link="https://www.bbc.com",date=e.dt.datetime.now().isoformat())
with tempfile.TemporaryDirectory(dir=e.ROOT) as d:
    p=e.Path(d)/"frame.png"
    for func in [lambda n,t:design(r,None,p,"reel","Caption",n,t),lambda n,t:m.artwork(r,p,"Caption",n,t)]:
        frames=[]
        for n,t in [(1,1),(2,1),(1,2),(2,2)]:
            func(n,t)
            frames.append(Image.open(p).copy())
        assert not ImageChops.difference(*frames[:2]).getbbox()
        assert ImageChops.difference(*frames[2:]).getbbox()
        assert ImageChops.difference(frames[0],frames[2]).getbbox()
s.current=r
items=[(Image.new("RGB",(500,300),c),c,dict(r,link=r["link"]+str(i) if i else r["link"])) for i,c in enumerate(["red","blue","green"])]
assert [rotate([items],0,counts).getpixel((0,0)) for counts in [[0],[1],[2],[3]]]==[(255,0,0),(0,0,255),(0,128,0),(255,0,0)]
with patch.object(s.matchday,"gallery",return_value=items),patch.object(s.messagebox,"showerror",side_effect=AssertionError):
    s.browse_photos()
    while s.busy:s.root.update()
    win=next(w for w in s.root.winfo_children() if isinstance(w,s.tk.Toplevel) and w.title()=="Related photos")
    def descendants(w):
        for item in w.winfo_children():
            yield item
            yield from descendants(item)
    buttons=list(descendants(win))
    [b for b in buttons if isinstance(b,s.tk.Radiobutton)][1].invoke()
    next(b for b in buttons if isinstance(b,s.ttk.Button) and b["text"]=="Apply selection").invoke()
    assert [it[1] for it in s.photo_choices[r["link"]]]==["blue","red"]
print("PASS: music and narrated counter layouts, photo rotation, picker, manual cover")
s.root.destroy()
