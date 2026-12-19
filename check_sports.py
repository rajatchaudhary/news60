import sports as s
from types import SimpleNamespace
s.root.withdraw()
def wait():
    while s.busy:s.root.update()
    s.root.update()
s.fetch()
wait()
print(s.status["text"])
assert len(s.rows)>2
for key in ("0","1"):
    s.tree.focus(key)
    s.toggle(SimpleNamespace(keysym="space"))
assert len(s.chosen)==2
s.build()
wait()
print(s.counter["text"],s.status["text"])
assert all(s.cache[r['link']] for r in s.chosen)
s.editor.insert("end"," one")
s.root.update()
s.picker.current(1)
s.focus_story()
s.picker.current(0)
s.focus_story()
assert s.editor.get("1.0","end-1c").endswith(" one")
s.wantreel.set(False)
s.export()
wait()
print(s.output)
assert len(list(s.output.glob("*.png")))==2
s.clear()
s.root.update()
assert not s.chosen
s.root.destroy()
