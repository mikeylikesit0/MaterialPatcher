# MakerBot Material Patcher

A tiny, offline tool that lets a **MakerBot Method / Method X** print over USB when the
material you sliced for doesn't match the spool loaded in the bay.

## The problem

A `.makerbot` file has the sliced material baked into its metadata. When you print from a
USB stick, the printer compares that material against the spool in the bay and **refuses
to print if they don't match**. There's no live override on a USB print the way there is
over a network connection. So if you sliced PLA but have a different (or blank, or
third-party) spool loaded, the printer just says *no*

## What this does

It re-tags **only the model extruder's material label** in the file to match whatever the
bay reads, so the check passes. It does **not** touch:

- the **toolpath or its baked-in temperatures** — your plastic still prints at the temps
  it was sliced for;
- any **support-material slot** (e.g. `sr30`);
- the **original file** — it always writes a new `*_patched.makerbot` next to it.

> ⚠️ **Safety:** the label is cosmetic — the temperatures are not. Only ever slice with
> temperatures appropriate for the plastic **actually loaded**, and watch the first layer.
> Re-tagging a label does not make a material print correctly at the wrong temperature.

This is an interoperability / right-to-repair tool for **your own printer and your own
filament**. It is not affiliated with or endorsed by MakerBot or UltiMaker.

## How a .makerbot works

It's a ZIP archive. The relevant file is `meta.json`, which contains:

```json
"material": "pla",
"materials": ["pla", "sr30"],
```

`material` / `materials[0]` is the model extruder; the rest are support. This tool rewrites
only the model entry.

## Material codes

| Display name | Code        |
|--------------|-------------|
| PLA          | `pla`       |
| Tough        | `im-pla`    |
| ABS          | `abs`       |
| ABS-R        | `abs-wss1`  |
| ABS-CF       | `abs-cf10`  |
| Nylon        | `nylon`     |
| Nylon CF     | `nylon-cf`  |
| Nylon 12 CF  | `nylon12-cf`|
| RapidRinse   | `wss1`      |
| SR-30        | `sr30`      |

Not sure which code your spool reports? Slice any throwaway in your slicer **as that
material**, then use `copytag` (below) to copy the exact code out of it — no guessing.

## Usage

### GUI (easiest)

- **Windows:** double-click **`Patch MakerBot Material.bat`**, or build the standalone
  `.exe` (see below).
- **Any OS:** `python makerbot_material_gui.py`

Add one or more `.makerbot` files, pick the material the bay reads, click **Patch**. The
new `*_patched.makerbot` is what you copy to the USB stick.

### Command line

```
# see what's inside a file
python makerbot_material.py inspect  "part.makerbot"

# set the material to a known code
python makerbot_material.py patch    "part.makerbot" "nylon-cf"

# copy the exact code out of a file that was sliced for the loaded spool
python makerbot_material.py copytag  "part.makerbot" "reference.makerbot"
```

## USB stick notes

- Format the stick **FAT32**, **32 GB or smaller** (the Method doesn't see NTFS/exFAT).
- Put the `.makerbot` at the **root** of the drive.

## Requirements

- **Python 3.8+** — the GUI and CLI use only the standard library (Tkinter ships with
  Python on Windows/macOS; on Linux install `python3-tk`).
- **Pillow** — only to regenerate the icon (`make_spool_icon.py`).
- **PyInstaller** — only to build the standalone `.exe`.

## Build a standalone .exe (Windows, no Python needed to run)

```
pip install pyinstaller
build_exe.bat
```

This produces `dist\MakerBotMaterialPatcher.exe` — a single file that runs on any Windows
PC with no Python installed. (Build the exe yourself rather than trusting a downloaded
binary.)

## License

MIT — see [LICENSE](LICENSE).
