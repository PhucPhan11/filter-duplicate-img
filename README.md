# filter-duplicate-img

A Windows desktop app that finds duplicate images, shows each set side by side, and sends the ones you reject to the Recycle Bin.

It catches byte-identical copies and near-duplicates: the same picture resized, recompressed, rotated via EXIF, or saved in another format.

Supported files: JPEG, PNG, WebP, BMP, GIF, TIFF, HEIC, and camera RAW (ARW, CR2, CR3, NEF, DNG, RAF, ORF, RW2, PEF, SRW). RAW files are compared through their embedded preview, so a RAW and the JPEG of the same shot land in one group, with the RAW suggested as the keeper.

## Run

### Windows .exe, no Python needed

1. Sign in to GitHub, open the latest green run of [CI on `main`](https://github.com/PhucPhan11/filter-duplicate-img/actions/workflows/ci.yml?query=branch%3Amain+is%3Asuccess), and download **dupimg-windows** at the bottom of its page. GitHub keeps each download for 90 days.
2. Unzip it, keep the `dupimg` folder together, and double-click `dupimg.exe` inside.
3. Windows may say it protected your PC, because the file is not signed. **More info**, then **Run anyway** starts it.

It does everything except [AI analysis](#ai-analysis-optional), which needs the version below. The licences of the software inside are in its `licenses` folder.

### With Python

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python -m dupimg
```

### Using it

1. **Add folder…** for each folder to search (subfolders are included), then **Scan**.
2. Pick a group on the left. The suggested keeper (highest resolution, then lossless format, larger file, older file) is marked **Keep**; the rest are marked **Remove**. Click a button to flip it, or **Keep all in this group** to skip the group. **Compare closely…** shows every photo of the group side by side: scroll to zoom and drag to move, and all of them follow, so you can check eyes and focus on the same spot.
3. **Move to Recycle Bin** removes everything marked. Files can be restored from the Recycle Bin.
4. Optionally, **Watermark kept photos…** opens every photo you keep (everything not marked **Remove**) in the **Watermark** tab.

The **Similarity tolerance** slider sets how many of the 64 perceptual-hash bits may differ (0 = strictest, 16 = loosest, default 6). Moving it regroups without rescanning.

**Group burst shots** (on by default) also groups photos taken up to 20 seconds apart that show the same view, even when the frame moved or zoomed a little, which the hash alone misses. Each burst shot is a separate photo, so only true copies are marked **Remove**; you choose the rest. Groups joined this way never span more than two minutes.

Hashes are cached in `%LOCALAPPDATA%\dupimg\cache.db`, so later scans only read new or changed files.

## Watermark tab

Stamps your logo and/or a line of text on any images, like Lightroom's export watermark. No scan is needed.

1. **Add images…**, **Add folder…** (subfolders included), or drop files and folders onto the tab.
2. Tick **Logo watermark**, **Text watermark**, or both. Each has its own size, opacity, margin and one of nine positions, so you can put the logo in one corner and the text in another; if both use the same position, the logo sits above the text. Pick a logo from the list, or **Choose logo…** for any other file (a PNG with transparency works best); type the text and pick its colour. Click an image in the list to preview the result on it.

   **Logo presets:** the list starts with the logos that come with the app. **Save as preset** adds the logo you chose by copying it to `%LOCALAPPDATA%\dupimg\logos`, so it still works if the original file moves; **Remove preset** sends that copy to the Recycle Bin. A preset is only the logo: size, opacity, margin and position stay as you set them.
3. Optionally rename the copies under **File names**: pick a preset or type your own pattern, and set the number to start at. The example shows the result. Patterns mix your own text with:
   - `{name}`: the original file name
   - `{n}`: a sequence number in list order (`001`, `002`…, more digits when needed)
   - `{date}` / `{time}`: when the photo was taken (`2026-11-20` / `140509`), or the file's modified time if unknown
   - `{folder}`: the original's folder name

   For example `Wedding_{date}_{n}` gives `Wedding_2026-11-20_001.jpg`. Only the copies get the new names.
4. Choose where to save the copies, then **Export**.

Copies keep each image's format, resolution, EXIF and colour profile. Camera RAW files are developed and saved as JPEG, and animated GIF/WebP files are skipped. Originals are never changed, and existing files are never overwritten (a name already taken gets ` (2)`). The settings and output folder are remembered in `%LOCALAPPDATA%\dupimg\watermark.json`.

## AI analysis (optional)

```bash
uv sync --extra ai
```

Tick **AI analysis** before scanning. Everything runs offline on your computer; the first scan downloads about 90 MB of models to `%LOCALAPPDATA%\dupimg\models`.

- **Better keeper:** each photo is scored for focus, exposure, closed eyes (MediaPipe face landmarks) and looks (LAION aesthetic score on CLIP). In a group, the best shot is suggested as the keeper, and the review pane shows each photo's score and problems ("blurry", "eyes closed", "overexposed", "too dark").
- **Same-scene groups:** photos taken within two minutes of each other that CLIP sees as alike (burst shots, small changes of angle or pose) are grouped even when their hashes differ. These are different shots, so only the clearly worse ones are marked **Remove** by default. The **Same-scene similarity** slider (0.80–0.99, default 0.92) sets how alike they must be.
- **Blurry photos:** photos in no group that are much softer (below 35%) than the photos taken within two minutes of them are listed last, as **Blurry photos**, softest first. Nothing there is marked: sharpness alone cannot tell a ruined shot from a dark or soft one worth keeping, so mark the ones to remove yourself.

## Command-line preview

Prints the groups without opening the GUI or touching any file:

```bash
uv run python -m dupimg.core "C:\path\to\photos" --threshold 6
uv run python -m dupimg.core "C:\path\to\photos" --ai --scene-similarity 0.92
uv run python -m dupimg.core "C:\path\to\photos" --no-bursts
```

## Tests

```bash
uv run pytest
uv run --extra ai pytest --cov    # with coverage, which must be above 95% (needs the AI packages)
```

GitHub runs them for every pull request and every push to `main` ([`ci.yml`](.github/workflows/ci.yml)), on Windows with Python 3.11 and 3.14. It also builds the Python package and the `.exe`, and checks that each one scans, exports and opens.

To build the `.exe` yourself, into `dist/dupimg/`:

```bash
uv run --group build pyinstaller packaging/dupimg.spec
```

## Layout

`src/dupimg/core/` is the engine and never imports the GUI; `src/dupimg/ui/` is the PySide6 window. Each is split by feature:

- `core/imaging/` finding image files, decoding them (HEIC, camera RAW, EXIF rotation) and hashing them
- `core/dedupe/` grouping, keeper ranking, the scan pipeline and its cache, review state, the Recycle Bin action and the command-line preview
- `core/ai/` the optional AI analysis
- `core/watermark/` watermark settings, file naming, drawing and export
- `ui/common/` thumbnails, message boxes and shared widgets
- `ui/dedupe/` the Find duplicates tab
- `ui/watermark/` the Watermark tab
- `ui/main_window.py` the window holding both tabs
