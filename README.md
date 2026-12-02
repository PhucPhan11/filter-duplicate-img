# filter-duplicate-img

A Windows desktop app that finds duplicate images, shows each set side by side, and sends the ones you reject to the Recycle Bin.

It catches byte-identical copies and near-duplicates: the same picture resized, recompressed, rotated via EXIF, or saved in another format.

Supported files: JPEG, PNG, WebP, BMP, GIF, TIFF, HEIC, and camera RAW (ARW, CR2, CR3, NEF, DNG, RAF, ORF, RW2, PEF, SRW). RAW files are compared through their embedded preview, so a RAW and the JPEG of the same shot land in one group, with the RAW suggested as the keeper.

## Run

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python -m dupimg
```

1. **Add folder…** for each folder to search (subfolders are included), then **Scan**.
2. Pick a group on the left. The suggested keeper (highest resolution, then lossless format, larger file, older file) is marked **Keep**; the rest are marked **Remove**. Click a button to flip it, or **Keep all in this group** to skip the group.
3. **Move to Recycle Bin** removes everything marked. Files can be restored from the Recycle Bin.
4. Optionally, **Export with watermark…** saves copies of every photo you keep (everything not marked **Remove**) to a folder of your choice, with your logo (a PNG with transparency works best) and/or a line of text stamped on them, like Lightroom's export watermark. Pick the size, opacity, colour and one of nine positions with a live preview. Copies keep each photo's format, resolution, EXIF and colour profile; camera RAW files are developed and saved as JPEG, and animated GIF/WebP files are skipped. Originals are never changed, and existing files are never overwritten (a taken name gets ` (2)`). Your choices are remembered in `%LOCALAPPDATA%\dupimg\watermark.json`.

The **Similarity tolerance** slider sets how many of the 64 perceptual-hash bits may differ (0 = strictest, 16 = loosest, default 6). Moving it regroups without rescanning.

Hashes are cached in `%LOCALAPPDATA%\dupimg\cache.db`, so later scans only read new or changed files.

## AI analysis (optional)

```bash
uv sync --extra ai
```

Tick **AI analysis** before scanning. Everything runs offline on your computer; the first scan downloads about 90 MB of models to `%LOCALAPPDATA%\dupimg\models`.

- **Better keeper:** each photo is scored for focus, exposure, closed eyes (MediaPipe face landmarks) and looks (LAION aesthetic score on CLIP). In a group, the best shot is suggested as the keeper, and the review pane shows each photo's score and problems ("blurry", "eyes closed", "overexposed", "too dark").
- **Same-scene groups:** photos taken within two minutes of each other that CLIP sees as alike (burst shots, small changes of angle or pose) are grouped even when their hashes differ. These are different shots, so only the clearly worse ones are marked **Remove** by default. The **Same-scene similarity** slider (0.80–0.99, default 0.92) sets how alike they must be.

## Command-line preview

Prints the groups without opening the GUI or touching any file:

```bash
uv run python -m dupimg.core "C:\path\to\photos" --threshold 6
uv run python -m dupimg.core "C:\path\to\photos" --ai --scene-similarity 0.92
```

## Tests

```bash
uv run pytest
uv run --extra ai pytest --cov    # with coverage, which must be above 95% (needs the AI packages)
```

## Layout

- `src/dupimg/core/` scanning, hashing, cache, grouping, keeper ranking, Recycle Bin action, watermark export (no GUI imports)
- `src/dupimg/ui/` PySide6 window, group list, review pane, watermark dialog, background scan, export and thumbnail loading
