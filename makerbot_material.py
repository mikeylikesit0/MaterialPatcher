#!/usr/bin/env python3
"""
makerbot_material.py  --  inspect / re-tag the material in a MakerBot .makerbot file.

A .makerbot is a ZIP. The printer blocks a print when the material declared in the
file's metadata (meta.json) does not match the spool in the bay. This tool sets the
MODEL extruder's declared material to whatever the bay reads, so the match-check passes.
The toolpath -- and its baked-in temperatures -- is left untouched, so (for example) a
PLA slice re-tagged as another material still prints at the original PLA temps. Any
support-material entry (e.g. sr30) is preserved.

Nothing is overwritten in place: patch/copytag write a new *_patched.makerbot alongside.

Usage:
  Inspect (see entries + the metadata JSON):
      python makerbot_material.py inspect  "file.makerbot"

  Copytag -- copy the model material code out of a reference file that WAS sliced for
  the loaded spool, into your file:
      python makerbot_material.py copytag "your_part.makerbot" "reference.makerbot"

  Patch -- set the model material tag to a code you already know:
      python makerbot_material.py patch "file.makerbot" "<exact-code>"

See README.md for the list of material codes.
"""
import sys, os, json, zipfile

MATERIAL_KEYS = {"material", "materials", "material_name", "materialname"}

def iter_json(z):
    for n in z.namelist():
        if n.lower().endswith(".json"):
            try:
                yield n, json.loads(z.read(n))
            except Exception:
                pass

def model_material(path):
    """The model extruder's material code = top-level 'material', else materials[0]."""
    with zipfile.ZipFile(path) as z:
        meta = json.loads(z.read("meta.json"))
    m = meta.get("material")
    if not m:
        ms = meta.get("materials")
        m = ms[0] if isinstance(ms, list) and ms else None
    return m

def inspect(path):
    with zipfile.ZipFile(path) as z:
        print("ENTRIES:")
        for n in z.namelist():
            print(f"  {n:40s} {z.getinfo(n).file_size} bytes")
        for n, data in iter_json(z):
            print(f"\n----- {n} -----")
            txt = json.dumps(data, indent=2)
            print(txt if len(txt) < 8000 else txt[:8000] + "\n... (truncated)")

def retag(obj, newmat, oldmat, hits):
    """Replace only values equal to oldmat under any material key (preserves others)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in MATERIAL_KEYS and isinstance(v, str):
                if v == oldmat:
                    hits.append((k, v)); obj[k] = newmat
            elif k.lower() in MATERIAL_KEYS and isinstance(v, list):
                nv = [newmat if x == oldmat else x for x in v]
                if nv != v:
                    hits.append((k, list(v))); obj[k] = nv
            else:
                retag(v, newmat, oldmat, hits)
    elif isinstance(obj, list):
        for v in obj:
            retag(v, newmat, oldmat, hits)

def patch(path, newmat, oldmat=None):
    if oldmat is None:
        oldmat = model_material(path)
    if not oldmat:
        print("Could not read the current model material from meta.json. Run 'inspect'."); return
    out = os.path.splitext(path)[0] + "_patched.makerbot"
    hits_all = []
    with zipfile.ZipFile(path) as z:
        entries = z.namelist()
        patched = {}
        for n in entries:
            if n.lower().endswith(".json"):
                try:
                    data = json.loads(z.read(n)); hits = []
                    retag(data, newmat, oldmat, hits)
                    if hits:
                        patched[n] = json.dumps(data).encode("utf-8")
                        hits_all += [(n, k, v) for (k, v) in hits]
                except Exception:
                    pass
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
            for n in entries:
                zo.writestr(n, patched.get(n, z.read(n)))
    print(f"Model material: {oldmat!r} -> {newmat!r}")
    for n, k, v in hits_all:
        print(f"  {n}: {k}: {v!r} -> replaced")
    if not hits_all:
        print("WARNING: nothing changed -- the old material string wasn't found.")
    print("Wrote:", out)

def copytag(src, ref):
    code = model_material(ref)
    if not code:
        print(f"Could not read a material code from {ref}. Run 'inspect' on it."); return
    print(f"Reference model material code = {code!r}  (from {os.path.basename(ref)})")
    patch(src, code)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    mode = sys.argv[1].lower()
    if mode == "inspect":
        inspect(sys.argv[2])
    elif mode == "copytag":
        if len(sys.argv) < 4:
            print('copytag needs: copytag "part.makerbot" "reference.makerbot"'); sys.exit(1)
        copytag(sys.argv[2], sys.argv[3])
    elif mode == "patch":
        if len(sys.argv) < 4:
            print('patch needs a code: patch "file.makerbot" "<exact-code>"'); sys.exit(1)
        patch(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
