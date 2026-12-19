"""Edit user-provided news and local media before adding them to the selection."""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from pathlib import Path
from uuid import uuid4

import engine as e
from PIL import Image, ImageOps, ImageTk


def read_photo(path):
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        image.thumbnail((1800, 1800))
        return image.convert("RGB")


def edit(parent, on_save, row=None, draft="", photos=()):
    window = tk.Toplevel(parent)
    window.title("Edit custom news" if row else "Add custom news")
    window.transient(parent)
    window.grab_set()
    panel = ttk.Frame(window, padding=16)
    panel.pack(expand=True, fill="both")
    panel.columnconfigure(0, weight=1)
    panel.rowconfigure(3, weight=1)
    ttk.Label(panel, text="Headline").grid(row=0, column=0, sticky="w")
    ttk.Label(panel, text="Section").grid(row=0, column=1, sticky="w")
    title = ttk.Entry(panel, width=55)
    title.grid(row=1, column=0, sticky="ew", padx=(0, 10))
    title.insert(0, row["title"] if row else "")
    section = ttk.Combobox(panel, values=["India", "World", "Cricket", "Sport"], state="readonly", width=15)
    section.grid(row=1, column=1)
    section.set(row["section"] if row else "India")
    ttk.Label(panel, text="Draft for the Reel • Press Enter to set caption breaks").grid(
        row=2, column=0, columnspan=2, sticky="w", pady=(12, 4))
    body = ScrolledText(panel, height=9, width=62, wrap="word", undo=True)
    body.grid(row=3, column=0, columnspan=2, sticky="nsew")
    body.insert("1.0", draft)
    ttk.Label(panel, text="Images • The first image is the cover. The Reel rotates through the list.").grid(
        row=4, column=0, columnspan=2, sticky="w", pady=(12, 4))
    entries = [(im, path) for im, path, _ in photos]
    listing = tk.Listbox(panel, height=5, exportselection=False)
    listing.grid(row=5, column=0, sticky="nsew")
    preview = ttk.Label(panel)
    preview.grid(row=5, column=1)
    actions = ttk.Frame(panel)
    actions.grid(row=6, column=0, columnspan=2, sticky="ew", pady=10)

    def show(event=None):
        selected = listing.curselection()
        preview.image = ImageTk.PhotoImage(ImageOps.contain(entries[selected[0]][0], (120, 88))) if selected else None
        preview.configure(image=preview.image or "")

    def refresh(index=0):
        listing.delete(0, "end")
        for i, (_, path) in enumerate(entries):
            listing.insert("end", ("Cover • " if i == 0 else "") + Path(path).name)
        if entries:
            listing.selection_set(index)
            listing.see(index)
        show()

    def add():
        paths = filedialog.askopenfilenames(parent=window, title="Choose local images",
            filetypes=[("Images", "*.jpg *.jpeg *.png *.webp *.bmp"), ("All files", "*")])
        for path in paths:
            if any(existing == path for _, existing in entries):
                continue
            try:
                entries.append((read_photo(path), path))
            except (OSError, ValueError, Image.DecompressionBombError) as exc:
                messagebox.showerror("Cannot read image", f"{Path(path).name}\n{exc}", parent=window)
        refresh(max(0, len(entries)-1))

    def change(cover):
        if listing.curselection():
            item = entries.pop(listing.curselection()[0])
            if cover:
                entries.insert(0, item)
            refresh()

    def submit():
        headline = e.clean(title.get())
        if not headline:
            title.focus_set()
            messagebox.showerror("Custom news", "Enter a headline.", parent=window)
            return
        item = row if row is not None else dict(custom=True, link="custom:"+uuid4().hex,
            source="Custom", date=e.dt.datetime.now().astimezone().isoformat(), summary="")
        item.update(title=headline, section=section.get())
        on_save(item, body.get("1.0","end-1c").strip(), [(im,path,item) for im,path in entries])
        window.destroy()

    listing.bind("<<ListboxSelect>>", show)
    refresh()
    for text, action in [("Add images",add), ("Make cover",lambda:change(True)), ("Remove",lambda:change(False))]:
        ttk.Button(actions,text=text,command=action).pack(side="left",padx=2)
    ttk.Button(actions,text="Save story" if row else "Add story",command=submit,style="Main.TButton").pack(side="right")
    ttk.Button(actions,text="Cancel",command=window.destroy).pack(side="right",padx=4)
    ttk.Label(panel,text="Stories stay in this session. Use Export in the main window when ready.").grid(
        row=7,column=0,columnspan=2,sticky="w")
    title.focus_set()
