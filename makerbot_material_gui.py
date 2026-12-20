#!/usr/bin/env python3
"""
MakerBot Material Patcher  --  offline GUI (pure stdlib / Tkinter).

A .makerbot file is a ZIP whose meta.json declares the material. A MakerBot Method
refuses to print over USB when that material doesn't match the spool in the bay. This
tool re-tags the MODEL extruder's material to whatever you pick, so the match-check
passes. The toolpath (and its baked-in temperatures) and any support entry (e.g. SR-30)
are left untouched -- so a PLA slice re-tagged as another material still prints at the
original PLA temps.

Originals are never changed: each patch writes a new  <name>_patched.makerbot  alongside.

Run:  python makerbot_material_gui.py     (or double-click "Patch MakerBot Material.bat")
"""
import os, sys, json, zipfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

# Material name -> internal code, as used in a .makerbot meta.json.
MATERIALS = {
    "PLA":          "pla",
    "Tough":        "im-pla",
    "ABS":          "abs",
    "ABS-R":        "abs-wss1",
    "ABS-CF":       "abs-cf10",
    "Nylon":        "nylon",
    "Nylon CF":     "nylon-cf",
    "Nylon 12 CF":  "nylon12-cf",
    "RapidRinse":   "wss1",
    "SR-30":        "sr30",
}
CODE_TO_NAME = {v: k for k, v in MATERIALS.items()}
MATERIAL_KEYS = {"material", "materials", "material_name", "materialname"}

# ---------------- patch logic ----------------
def model_material(path):
    with zipfile.ZipFile(path) as z:
        meta = json.loads(z.read("meta.json"))
    m = meta.get("material")
    if not m:
        ms = meta.get("materials")
        m = ms[0] if isinstance(ms, list) and ms else None
    return m

def _retag(obj, newcode, oldcode, hits):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in MATERIAL_KEYS and isinstance(v, str):
                if v == oldcode:
                    obj[k] = newcode; hits.append(1)
            elif k.lower() in MATERIAL_KEYS and isinstance(v, list):
                nv = [newcode if x == oldcode else x for x in v]
                if nv != v:
                    obj[k] = nv; hits.append(1)
            else:
                _retag(v, newcode, oldcode, hits)
    elif isinstance(obj, list):
        for v in obj:
            _retag(v, newcode, oldcode, hits)

def patch_file(path, newcode):
    old = model_material(path)
    if not old:
        raise ValueError("couldn't read the current material from meta.json")
    out = os.path.splitext(path)[0] + "_patched.makerbot"
    patched, hits = {}, []
    with zipfile.ZipFile(path) as z:
        entries = z.namelist()
        for n in entries:
            if n.lower().endswith(".json"):
                try:
                    d = json.loads(z.read(n)); h = []
                    _retag(d, newcode, old, h)
                    if h:
                        patched[n] = json.dumps(d).encode("utf-8"); hits += h
                except Exception:
                    pass
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
            for n in entries:
                zo.writestr(n, patched.get(n, z.read(n)))
    return old, out, len(hits)

# ---------------- GUI ----------------
class App(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.grid(sticky="nsew")
        master.columnconfigure(0, weight=1); master.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.files = []

        ttk.Label(self, text="MakerBot Material Patcher",
                  font=("Segoe UI", 14, "bold")).grid(row=0, column=0, sticky="w")
        ttk.Label(self, foreground="#666",
                  text="Re-tags a .makerbot so the Method accepts it over USB. "
                       "Temps + support entry are left alone; originals are kept.").grid(
                      row=1, column=0, sticky="w", pady=(0, 10))

        # files
        fr = ttk.LabelFrame(self, text="1.  .makerbot files", padding=8)
        fr.grid(row=2, column=0, sticky="nsew"); fr.columnconfigure(0, weight=1)
        self.lst = tk.Listbox(fr, height=5, activestyle="none")
        self.lst.grid(row=0, column=0, columnspan=3, sticky="nsew")
        self.lst.bind("<<ListboxSelect>>", self.show_current)
        ttk.Button(fr, text="Add files\u2026", command=self.add_files).grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Button(fr, text="Remove", command=self.remove_sel).grid(row=1, column=1, sticky="w", pady=(6, 0), padx=4)
        ttk.Button(fr, text="Clear", command=self.clear).grid(row=1, column=2, sticky="w", pady=(6, 0))
        self.cur = ttk.Label(fr, foreground="#06c", text="")
        self.cur.grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))

        # target material
        mr = ttk.LabelFrame(self, text="2.  Set material to (match the loaded spool)", padding=8)
        mr.grid(row=3, column=0, sticky="ew", pady=10); mr.columnconfigure(1, weight=1)
        ttk.Label(mr, text="Material:").grid(row=0, column=0, sticky="w")
        self.mat = tk.StringVar(value="Nylon CF")
        cb = ttk.Combobox(mr, textvariable=self.mat, state="readonly",
                          values=list(MATERIALS.keys()))
        cb.grid(row=0, column=1, sticky="w", padx=6)
        self.codelbl = ttk.Label(mr, foreground="#666", text="")
        self.codelbl.grid(row=0, column=2, sticky="w")
        cb.bind("<<ComboboxSelected>>", self.show_code); self.show_code()

        # action
        ttk.Button(self, text="Patch  \u2192  write *_patched.makerbot",
                   command=self.do_patch).grid(row=4, column=0, sticky="ew")

        self.log = scrolledtext.ScrolledText(self, height=9, width=74, font=("Consolas", 9),
                                             state="disabled", wrap="word")
        self.log.grid(row=5, column=0, sticky="nsew", pady=(10, 0))
        self.rowconfigure(5, weight=1)
        self.write("Add one or more .makerbot files, pick the material the bay reads, then Patch.\n"
                   "The new *_patched.makerbot is what you copy to the USB stick.\n")

    # helpers
    def write(self, s):
        self.log.configure(state="normal"); self.log.insert("end", s); self.log.see("end")
        self.log.configure(state="disabled")

    def show_code(self, *_):
        self.codelbl.configure(text="code:  " + MATERIALS[self.mat.get()])

    def add_files(self):
        paths = filedialog.askopenfilenames(title="Choose .makerbot files",
                                            filetypes=[("MakerBot print", "*.makerbot"), ("All files", "*.*")])
        for p in paths:
            if p not in self.files:
                self.files.append(p); self.lst.insert("end", os.path.basename(p))

    def remove_sel(self):
        for i in reversed(self.lst.curselection()):
            self.lst.delete(i); del self.files[i]
        self.cur.configure(text="")

    def clear(self):
        self.lst.delete(0, "end"); self.files.clear(); self.cur.configure(text="")

    def show_current(self, *_):
        sel = self.lst.curselection()
        if not sel:
            return
        try:
            code = model_material(self.files[sel[0]])
            name = CODE_TO_NAME.get(code, "?")
            self.cur.configure(text=f"current material:  {code}  ({name})")
        except Exception as e:
            self.cur.configure(text=f"could not read: {e}")

    def do_patch(self):
        if not self.files:
            messagebox.showinfo("Nothing to do", "Add at least one .makerbot file first."); return
        code = MATERIALS[self.mat.get()]
        self.write(f"\n--- Patching to {self.mat.get()}  ({code}) ---\n")
        ok = 0
        for p in list(self.files):
            try:
                old, out, n = patch_file(p, code)
                if n:
                    self.write(f"  OK  {os.path.basename(p)}:  {old} -> {code}\n"
                               f"      wrote {os.path.basename(out)}\n"); ok += 1
                else:
                    self.write(f"  --  {os.path.basename(p)}: already '{code}', nothing to change\n")
            except Exception as e:
                self.write(f"  ERR {os.path.basename(p)}: {e}\n")
        self.write(f"Done. {ok} file(s) patched.\n")
        if ok and self.files:
            folder = os.path.dirname(self.files[0])
            if messagebox.askyesno("Done", f"Patched {ok} file(s).\nOpen the output folder?"):
                try: os.startfile(folder)
                except Exception: pass

def resource_path(name):
    """Path to a bundled resource, whether run as a script or a PyInstaller exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)

def main():
    root = tk.Tk()
    root.title("MakerBot Material Patcher")
    root.minsize(560, 520)
    try:
        root.iconbitmap(resource_path("spool.ico"))
    except Exception:
        pass
    try:
        ttk.Style().theme_use("vista")
    except Exception:
        pass
    App(root)
    root.mainloop()

if __name__ == "__main__":
    main()
