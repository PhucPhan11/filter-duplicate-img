---
name: "photo-dedupe"
description: "Find duplicate/near-duplicate photos in a folder (events, workshops, bursts), keep the best shot per group in 'duplicate/', and move blurry or out-of-focus shots into 'out focus/'. Use for 'remove duplicate photos', 'filter blurry photos', 'lọc ảnh trùng' or 'lọc ảnh mờ'."
---

# Photo dedupe — remove duplicate photos, keep the best shot

Goal: in a folder of photos (usually event photos shot in quick succession), find groups of photos taken of the same moment/scene, keep **the 1 best shot** of each group, and **move** (never delete) the rest into a `duplicate/` subfolder inside that same folder. Then filter out the blurry shots (camera shake, subject motion, missed focus) and move them into an `out focus/` subfolder so the user can review and discard them later. Photos that are neither duplicates nor blurry stay where they are.

Reply to the user in the language they use (often Vietnamese).

## 1. Accessing the folder

- If the folder is on the user's machine (a path like `C:\...` or `~/...`): use the `mcp__remote-devices__*` tools. Call `device_request_folder_access` for exactly that folder (once), then work with `device_bash` — the folder is mounted at `$HOME/mnt/<folder-name>`.
- If the user attached photos directly: work in the workspace, then send the results back.
- Count the photos, formats and total size first (`ls | wc -l`, `du -sh`). Only process JPG/JPEG/PNG; if there are RAW/HEIC files, tell the user they are skipped (PIL cannot read them).

## 2. Environment — PIL + numpy only

The shell on the user's machine usually **cannot install packages** (pip is blocked by a proxy), and has neither `imagehash` nor `opencv`. Pillow + numpy are usually available, so the scripts below use only those two libraries. Quick check: `python3 -c "import PIL, numpy"`.

The `device_bash` VM may be reset between turns (files in `$HOME/work` are lost). So write a script and run it in the **same command**, and save intermediate results (`cand.json`) somewhere they can be regenerated from.

## 3. Analyse + group photos + build contact sheets (one script)

Run this script (set `D` to the real folder). It reads the EXIF capture time, computes a dHash + a downscaled colour vector to compare similarity, computes sharpness (Laplacian variance, taking the max over a 4×4 grid of tiles because the photos have blurred backgrounds), groups consecutive photos, then draws each group as 1 contact sheet for visual review.

```python
import os, json, datetime, numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
D = os.path.expanduser("~/mnt/<folder>")
O = D + "/_preview_tmp"           # temporary, deleted at the end
EXT = (".JPG", ".JPEG", ".PNG")
F, TH = {}, {}
def lapvar(g):
    g = g.astype(np.float32)
    l = -4*g[1:-1,1:-1] + g[:-2,1:-1] + g[2:,1:-1] + g[1:-1,:-2] + g[1:-1,2:]
    return float(l.var())
for i, f in enumerate(sorted(os.listdir(D))):
    if not f.upper().endswith(EXT): continue
    im = Image.open(os.path.join(D, f)); ex = im.getexif(); sub = ex.get_ifd(0x8769)
    W, H = im.size; im.draft("RGB", (W//4, H//4)); im = ImageOps.exif_transpose(im).convert("RGB")
    g = np.asarray(im.convert("L").resize((1200, int(1200*im.size[1]/im.size[0]))))
    h, w = g.shape
    tiles = [lapvar(g[a*h//4:(a+1)*h//4, b*w//4:(b+1)*w//4]) for a in range(4) for b in range(4)]
    s = np.asarray(im.convert("L").resize((17, 16)), dtype=np.int16)
    dt = sub.get(36867) or ex.get(306)
    try: t = datetime.datetime.strptime(str(dt), "%Y:%m:%d %H:%M:%S").timestamp() + int(sub.get(37521) or 0)/100
    except Exception: t = os.path.getmtime(os.path.join(D, f))
    F[f] = dict(t=t, sharp=max(tiles), dh=(s[:,1:] > s[:,:-1]).flatten(),
                col=np.asarray(im.resize((8, 8)), dtype=float).flatten(),
                g96=np.asarray(im.convert("L").resize((96, 64)), dtype=np.float32))
    th = im.copy(); th.thumbnail((480, 480)); TH[f] = th
N = sorted(F, key=lambda f: (F[f]["t"], f))
hd = lambda a, b: int((F[a]["dh"] != F[b]["dh"]).sum())
cd = lambda a, b: float(np.abs(F[a]["col"] - F[b]["col"]).mean())
def ncc(a, b):
    a = a - a.mean(); b = b - b.mean(); return float((a*b).sum() / np.sqrt((a*a).sum()*(b*b).sum() + 1e-6))
def shiftsim(x, y):   # similarity that tolerates slight reframing / zoom (dHash does not)
    best = -1.0
    for A, B in ((x, y), (y, x)):
        ca = F[A]["g96"][12:52, 18:78]
        for sc in (0.9, 1.0, 1.1):
            w, h = int(96*sc), int(64*sc)
            b = np.asarray(Image.fromarray(F[B]["g96"]).resize((w, h)), dtype=np.float32)
            cy, cx = (h-40)//2, (w-60)//2
            for dy in range(-8, 9, 2):
                for dx in range(-12, 13, 2):
                    y0, x0 = cy+dy, cx+dx
                    if 0 <= y0 and 0 <= x0 and y0+40 <= h and x0+60 <= w:
                        best = max(best, ncc(ca, b[y0:y0+40, x0:x0+60]))
    return best
groups = [[N[0]]]
for a, b in zip(N, N[1:]):
    g = groups[-1]
    if abs(F[b]["t"] - F[a]["t"]) <= 20 and any((hd(x, b) <= 90 and cd(x, b) <= 25) or shiftsim(x, b) >= 0.85
                                                for x in g[-3:]):
        g.append(b)
    else:
        groups.append([b])
G = [g for g in groups if len(g) > 1]
json.dump({"groups": G, "sharp": {f: F[f]["sharp"] for f in N}}, open(os.path.expanduser("~/cand.json"), "w"))
os.makedirs(O, exist_ok=True); TW = 480; fnt = ImageFont.load_default(size=22)
for k, g in enumerate(G):
    cols = min(len(g), 4); rows = (len(g) + cols - 1)//cols
    S = Image.new("RGB", (cols*TW, rows*(TW+30)), "white"); d = ImageDraw.Draw(S)
    for i, f in enumerate(g):
        x = (i % cols)*TW; y = (i//cols)*(TW+30)
        S.paste(TH[f], (x, y+30)); d.text((x+5, y+4), f"{f}  sharp={F[f]['sharp']:.0f}", fill="black", font=fnt)
    S.save(f"{O}/g{k:02d}.jpg", quality=78)
print(len(N), "images,", len(G), "candidate groups,", sum(map(len, G)), "images in groups")
```

Why these thresholds: ≤ 20s between two consecutive shots + dHash Hamming distance ≤ 90/256 + mean colour difference ≤ 25 catches both bursts and re-shots of the same scene a few seconds later, while rarely merging different scenes. Comparing against the last 3 photos of the group (not just the previous one) keeps long bursts from breaking apart.

dHash is very sensitive to the frame shifting or zooming slightly. Real example: 3 shots of the same room through a doorway, 5–8s apart, had Hamming distances of 91–129 and were missed. Hence the fallback condition `shiftsim` (normalised correlation on a 96×64 greyscale image, trying shifts of ±8/±12px and 3 zoom levels). Those three shots scored 0.89–0.92. Two different people photographed against the same photobooth backdrop score about 0.85, while two completely different scenes score only about 0.3. The 0.85 threshold will add a few "same backdrop, different people" groups; the visual review step removes them (`skip`). `shiftsim` only runs when dHash doesn't match, and takes about 0.05s per pair. These are only **candidates** — the visual review makes the decision.

For a folder of a few hundred photos at ~24MB each, the script takes about 1 minute; set `timeout_ms` to 180000.

## 4. Review the contact sheets visually

Contact sheets must be inside the connected folder to be staged back (hence writing them to `_preview_tmp/`). If `get_device_info` reports a `scratchFolder` (`$HOME/mnt/outputs`), write the sheets there instead of `_preview_tmp/`: they can still be staged, are deleted automatically at the end of the session, and you don't need to ask for delete permission in step 6. The path to stage is the folder's path on the machine (e.g. `C:\...\<folder>`) plus `\_preview_tmp\gNN.jpg`. Use `device_stage_files` to stage all `g*.jpg` (at most 50 files per call), then `Read` each sheet (send several Reads at once for speed).

For each group, decide:

1. **Is it really a duplicate?** Same setting but different people/content (a different person receiving a gift, an extra object in the frame, a different important slide) → **not a duplicate**, keep them all. Only treat as duplicates when the viewer needs just 1 shot.
   - **Photobooth / posed portraits:** each different pose (pouting or smiling, V-sign or hand on cheek, standing straight or leaning) is a separate shot. Only filter shots of the same pose.
   - One candidate group may contain several poses or moments. Then keep the 1 best shot for **each** pose/moment, so a group may keep 2 or more shots; don't force it down to exactly 1.
2. **Which shot is best?** In order of priority:
   - Expression: the main person looking at the camera/smiling, eyes open, clearly interacting (handing over a mic, giving a gift).
   - Unobstructed: no blurry hand/head/arm blocking the front, nobody looking down.
   - Composition: subject complete, minimally cropped, level (e.g. note board straight, standee fully in frame).
   - Sharpness (`sharp`) — use it as a tie-breaker when shots are equal on the points above; don't pick the sharpest shot if its expression is clearly worse.
   - **Scenery / empty rooms / decorations** (the subject is the space, not people): shots that differ only slightly in angle or zoom are still duplicates. Keep exactly **1**, the cleanest. A person intruding at the edge of the frame, half their face hidden by a door frame, or only their hair/glasses visible is a **flaw**, not different content. Keep the shot without that person, then the one with the most balanced composition and the fewest obstructions (door leaves, handles). Real example the user chose: TVU04977 (a person with half their face hidden), TVU04978 (clean) and TVU04979 (almost identical, with the edge of a person at the border) → keep only TVU04978.
3. **Large group photos / long bursts:** a 480px thumbnail is not enough to see who has their eyes closed. Make additional zoomed images: crop the same face region from each original in the group, about 1600px wide, one file per shot (don't combine them, because `Read` shrinks tall images and loses detail):

   ```python
   def zoom(f, out, box=(0.0, 0.15, 1.0, 0.65), W=1600):   # box = fractions (left, top, right, bottom)
       im = Image.open(os.path.join(D, f)); im.draft("RGB", (im.width//2, im.height//2))
       im = ImageOps.exif_transpose(im).convert("RGB"); w, h = im.size
       c = im.crop((int(box[0]*w), int(box[1]*h), int(box[2]*w), int(box[3]*h)))
       c.resize((W, int(W*c.height/c.width))).save(out, quality=82)
   ```

   Adjust `box` to where people stand in the contact sheet, stage the `z_*.jpg` files back and compare eyes/expressions. If still unsure, pick the sharpest shot and **tell the user to double-check this group themselves**.

Record the keep list (`keep`) and the list of skipped groups (`skip`, not duplicates).

## 5. Moving files

```python
import json, os, shutil
D = os.path.expanduser("~/mnt/<folder>")
G = json.load(open(os.path.expanduser("~/cand.json")))["groups"]
keep = {...}   # file names to keep: ≥1 per group (1 per distinct pose/moment)
skip = {...}   # first file name of each group that is NOT a duplicate
os.makedirs(D + "/duplicate", exist_ok=True); n = 0
for g in G:
    if g[0] in skip: continue
    assert sum(f in keep for f in g) >= 1, g
    for f in g:
        if f not in keep:
            shutil.move(os.path.join(D, f), os.path.join(D, "duplicate", f)); n += 1
print("moved", n)
```

Only **move**, never delete original photos — the user must be able to drag back any shot they like. The `assert` guarantees no group accidentally loses all its photos. If `cand.json` was lost to a VM reset, rerun step 3 (without the sheet-drawing part) to regenerate it — the groups will be identical since the data hasn't changed.

After moving, check: photos remaining + photos in `duplicate/` = original total.

## 5b. Filtering blurry photos → `out focus/`

Do this after step 5, only on the photos remaining in the main folder.

**Don't use a `sharp` threshold to decide.** The metric takes the sharpest tile in the frame, so the background fools it. Real example: a shot of a person holding a kettle with obvious motion blur still had `sharp=135` (about 0.57× the folder median) because the fan and door frame behind were sharp. Conversely, shots of people holding a mic in a dark room had `sharp` of only 30–60 and were still usable. So `sharp` is only for **narrowing the candidates**: take every photo with `sharp` below the median, sort from lowest to highest, then review visually.

```python
import os, json, numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont
D = os.path.expanduser("~/mnt/<folder>"); O = D + "/_preview_tmp"
S = json.load(open(os.path.expanduser("~/cand.json")))["sharp"]
left = [f for f in S if os.path.exists(os.path.join(D, f))]   # skip photos already in duplicate/
med = float(np.median([S[f] for f in left]))
C = sorted([f for f in left if S[f] < med], key=lambda f: S[f])
json.dump(C, open(os.path.expanduser("~/blur_cand.json"), "w"))
os.makedirs(O, exist_ok=True); TW = 640; fnt = ImageFont.load_default(size=24)
for k in range(0, len(C), 6):
    part = C[k:k+6]; sh = Image.new("RGB", (3*TW, 2*(TW+34)), "white"); d = ImageDraw.Draw(sh)
    for i, f in enumerate(part):
        im = Image.open(os.path.join(D, f)); im.draft("RGB", (im.width//4, im.height//4))
        im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((TW, TW))
        x, y = (i % 3)*TW, (i//3)*(TW+34)
        sh.paste(im, (x, y+34)); d.text((x+5, y+5), f"{f}  sharp={S[f]:.0f}", fill="black", font=fnt)
    sh.save(f"{O}/b{k//6:02d}.jpg", quality=80)
print(len(left), "images remaining, median sharp", round(med), "->", len(C), "candidates,", (len(C)+5)//6, "sheets")
```

Each sheet holds 6 shots (640px thumbnails). Stage the `b*.jpg` files back (at most 50 files per call) and skim them to catch heavily blurred shots.

**Thumbnails are not enough to see moderate blur.** In a real run, 9 of 12 blurry shots still looked fine at 640px thumbnails and only showed up when zoomed in. So for every candidate with `sharp` < 0.25× the median (< 60 in that folder), make a **separate zoomed image for each shot** before deciding. Crop the area with people from the original at 1/2 resolution, scale it to about 1300px, one file per shot:

```python
for f in low:   # candidates with sharp < 0.25×median
    im = Image.open(os.path.join(D, f)); im.draft("RGB", (im.width//2, im.height//2))
    im = ImageOps.exif_transpose(im).convert("RGB"); w, h = im.size
    c = im.crop((int(.1*w), int(.05*h), int(.9*w), int(.7*h))) if h > w else im.crop((int(.15*w), 0, int(.85*w), int(.8*h)))
    c.thumbnail((1300, 1300)); c.save(f"{O}/z_{f}", quality=85)
```

For the remaining candidates, if a thumbnail looks suspicious (face slightly soft, hair edges smeared), zoom in the same way.

Move to `out focus/` when the **main subject** (face, the person being photographed) is clearly blurred, whether from camera shake, the person moving, or focus landing on the background. Keep it if:
- only the background or secondary people are blurred (bokeh, someone walking past behind);
- the photo is dark or noisy but the subject is still clear (stage scenes, candlelight);
- you're unsure (slight blur, only visible when zoomed). List these in the report for the user to decide.

```python
import os, shutil
D = os.path.expanduser("~/mnt/<folder>")
blur = {...}   # file names confirmed blurry
os.makedirs(D + "/out focus", exist_ok=True)
for f in blur: shutil.move(os.path.join(D, f), os.path.join(D, "out focus", f))
print("moved", len(blur))
```

If a blurry shot is the only one of an important moment (gift-giving, group photo), still move it to `out focus/` but name it in the report. At the end of this step check: photos remaining + `duplicate/` + `out focus/` = original total.

## 6. Cleanup

If you used `scratchFolder`, skip this step. Otherwise, delete `_preview_tmp/` (which you created). Deleting on the user's machine needs permission: call `device_request_delete_permission` for the root folder with a clear reason ("only deleting the temporary preview folder, not any original photos"), then `rm -r` exactly that folder. If the user declines, leave it and tell them to delete it themselves.

## 7. Report to the user

Briefly:
- Total photos, number moved to `duplicate/`, number moved to `out focus/`, number remaining.
- Selection criteria (sharpness, expression, unobstructed).
- What they should double-check: group photos/long bursts, and "similar but different content" groups that you merged anyway or where you kept both — name the specific files.
- Slightly blurry shots you weren't sure about and left in place, and blurry shots of important moments that you moved to `out focus/`. Name the specific files.
- Remind them that to keep any extra shot, they can drag it back out of `duplicate/` or `out focus/`.
