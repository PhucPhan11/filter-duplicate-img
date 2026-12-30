# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`dupimg`: a Windows desktop app (Python, PySide6) that finds exact and near-duplicate images, shows each group side by side, and sends the files the user rejects to the Recycle Bin. A second tab stamps a logo and/or text on any images the user picks and exports the copies.

## Commands

Dependencies are managed with `uv` (Python 3.11+ is the declared minimum, so avoid 3.12-only syntax such as reusing the same quote type inside an f-string).

```bash
uv sync                                        # install deps into .venv
uv sync --extra ai                             # plus the optional AI packages (onnxruntime, mediapipe)
uv run python -m dupimg                        # launch the GUI
uv run python -m dupimg.core <folder> [--threshold N] [--no-cache] [--ai] [--scene-similarity F]   # print groups, touches no files
uv run pytest                                  # all tests
uv run --extra ai pytest --cov                 # all tests with line + branch coverage; fails at 95% or below (needs the AI packages)
uv run pytest tests/test_core.py::test_groups_from_real_files       # one test
uv run pytest -k keeper                        # tests matching a name
uv run python -m dupimg --self-test report.txt [photo folder]       # check that this copy works; exit code 0 or 1
uv run --group build pyinstaller packaging/dupimg.spec              # build dist/dupimg/dupimg.exe
```

There is no linter or formatter configured.

## Architecture

Two layers under `src/dupimg/`, with a hard rule: **`core/` never imports Qt**, so the engine is testable without a display. `ui/` depends on `core/`, never the reverse.

Each layer is split by feature. Package `__init__.py` files re-export nothing: import from the module that defines a name, so monkeypatching in tests reaches the real module.

| Package | Holds |
|---|---|
| `core/imaging/` | `scanner` (finding files, `ImageFile`, `file_problem`), `decode` (every image decode: `load_upright`, `load_full`, RAW, HEIC, EXIF capture time), `hashing` (`HashedImage`, `hash_file`) |
| `core/dedupe/` | `structures`, `grouping` (`build_groups`, `blurry_group`), `bursts` (`burst_pairs`), `keeper`, `pipeline` (`run_scan`), `cache`, `review` (`ReviewSession`), `actions` (Recycle Bin), `cli` (run by `core/__main__.py`) |
| `core/ai/` | optional AI analysis |
| `core/watermark/` | `settings`, `presets` (logos ready to pick), `naming`, `render`, `export` |
| `ui/common/` | `thumbnails`, `dialogs`, `widgets` (`LabeledSlider`) |
| `ui/dedupe/` | `tab` (`DuplicatesTab`) and its widgets, `compare_dialog`, `scan_worker` |
| `ui/watermark/` | `tab` (`WatermarkTab`), `panel`, `anchor_picker`, `export_worker` |
| `ui/main_window.py` | the two tabs, the shared status bar and `ThumbnailLoader` |
| `selftest.py` | the check CI runs on the built package and `.exe` (`--self-test`) |

`imaging` is shared: `dedupe`, `ai` and `watermark` use it, and it imports none of them (only `Analysis`, for typing).

### Data flow

`scanner.scan` → `ImageFile(path, size, mtime_ns)` → `pipeline.run_scan` → `HashedImage(file, sha256, phash, width, height, analysis, taken_at, thumb)` (+ `ScanResult.burst_pairs` / `scene_pairs`) → `grouping.build_groups(images, threshold, scene_pairs, scene_similarity, burst_pairs)` → `DuplicateGroup(images, kind, max_distance, suggested)` → `actions.remove_from_groups(groups, remove_paths)`. With AI, `grouping.blurry_group(images, groups)` adds one more `DuplicateGroup` of kind `"blurry"`, removed with `actions.remove_files`.

Scanning/hashing and grouping are deliberately separate steps. `run_scan` is slow (disk + decode) and runs once; `build_groups` is pure and cheap, so `review.ReviewSession` re-runs it on the in-memory `HashedImage` list each time a slider value changes (after a drag, on release).

### Things that are easy to get wrong

- **SHA-256 is conditional.** `run_scan` only computes a content hash for files that share a byte size with another file; otherwise `HashedImage.sha256` is `None`. A cache entry without a SHA is treated as a miss if the file now needs one.
- **Every file gets a pHash**, including byte-identical copies. A group's `kind` is `"exact"` only when all members share one non-`None` SHA.
- **Grouping is transitive** (union-find over a BK-tree of pHashes, both in `core/dedupe/structures.py`, which `keeper.shots` also uses), so A~B~C can form one group even if A and C exceed the threshold. Threshold 0 still groups different files with an identical pHash.
- **`DuplicateGroup.images[0]` is the suggested keeper.** Order comes from `keeper.rank` (pixels → lossless extension → file size → oldest mtime → shortest path). `DuplicateGroup.suggested` (from `keeper.suggested_removals`) is the default removal set; `reclaimable` and the UI's default marks use it. For exact/similar groups it is everything but `images[0]`.
- **Hashing functions must stay top-level and picklable** (`hashing.hash_file`): they run in a `ProcessPoolExecutor` (spawn on Windows). `hash_file` never raises; failures come back in the tuple's error slot and end up in `ScanResult.skipped`, and are not cached.
- **Below `pipeline._INLINE_LIMIT` files, hashing runs in-process.** Tests monkeypatch this to 0 to exercise the pool, and monkeypatch `pipeline.hash_file` to count calls (which only works on the inline path). Keep both names, and the code that uses them, in `core/dedupe/pipeline.py`.
- **On Windows a pool may have at most 61 processes**, or `ProcessPoolExecutor` raises; `_hash_in_pool` caps it.
- **Pixel decoding must match between hashing and thumbnails**: both apply `ImageOps.exif_transpose` and use `img.draft` for JPEG speed. `core/imaging/decode.py` registers the HEIC opener as an import side effect; `ui/common/thumbnails.py` imports it for that reason.
- **Camera RAW goes through `decode._raw_preview`** (rawpy): the embedded JPEG preview is hashed and shown, while width/height report the full sensor size. So a RAW and its same-shot JPEG group together, and `keeper.rank` puts the RAW first. Add new formats in `scanner.RAW_EXTENSIONS` / `IMAGE_EXTENSIONS`; all decoding (hashing and thumbnails) goes through `decode.load_upright`.
- **Scripts that call `run_scan` on more than `_INLINE_LIMIT` files must be real files with an `if __name__ == "__main__"` guard**, not stdin/heredocs, or the spawned workers crash.
- **Every hashed file also gets `taken_at` (EXIF, with SubSecTime fractions) and `thumb`** (a `hashing.THUMB_SIZE` greyscale thumbnail, 6 KB) from the same decode. `HashedImage.time` is `taken_at`, else `analysis.taken_at`, else mtime. The `files` cache table gained both columns later: `cache._open` adds them to older caches with `ALTER TABLE`, and `pipeline._split_cached` treats a cached row without `thumb` as a miss, so old caches re-hash once.
- **pHash is stored as hex text in SQLite** because it is an unsigned 64-bit value. The cache lives at `%LOCALAPPDATA%\dupimg\cache.db`, keyed by path with size + mtime_ns validation. A file that is not a database is renamed to `cache.db.broken-N` (never deleted) and replaced; an `OperationalError`, such as a locked database, is raised and leaves the file alone.

### Bursts and soft links (`core/dedupe/bursts.py`, `grouping.py`)

pHash misses a re-shot that moved or zoomed slightly. After hashing, `run_scan` calls `bursts.burst_pairs`: photos sorted by `time`, a run breaks after a gap over `BURST_GAP` (20 s), and each photo is compared with the last `LOOKBACK` (3) of its run by `shift_similarity` (normalised correlation of one thumbnail's centre against the other's, shifted ±12/±8 px at zoom 0.9/1.0/1.1). Pairs at or above `MIN_SIMILARITY` (0.85) go to `ScanResult.burst_pairs`. Numbers come from `photo-dedupe-skill/SKILL.md` (different scenes ≈ 0.3–0.5; same backdrop, different people ≈ 0.85, sorted out in review). `_Features` precomputes each photo's windows so a pair costs two small matrix–vector products.

- **Burst and AI scene links are "soft"**: `build_groups` adds them after hash links, strongest first, and `_SpanLinks.union_within` refuses a link that would make a group span more than `bursts.SPAN_LIMIT` (120 s), so a long event does not chain into one group. Hash links have no time limit.
- **Kind `"burst"`** means the group needed a burst link but no AI link; `"scene"` wins when an AI link was needed. Both use `suggested_removals(same_scene=True)`, so without AI a burst group suggests only true copies (same SHA or pHash ≤ `SHOT_DISTANCE`).
- `ReviewSession.regroup(..., use_bursts)` and the CLI's `--no-bursts` drop the burst pairs.

### AI analysis (`core/ai/`, optional `ai` extra)

`run_scan(..., analyze=True)` adds a pass after hashing: `ai.analyzer.analyze_images` decodes each image via `load_upright` (at `ANALYSIS_SIZE`), embeds it with CLIP ViT-B/32 (ONNX, `ai.embedding`), and measures focus, exposure, LAION aesthetic score and faces/closed eyes (`ai.quality`, MediaPipe). The result is an `ai.analysis.Analysis` on `HashedImage.analysis`; then `ai.scenes.scene_pairs` finds look-alike photos taken within `SCENE_WINDOW` seconds, stored in `ScanResult.scene_pairs`.

- **Only `analyzer`, `embedding`, `quality` and `scenes` may import onnxruntime/mediapipe**, and nothing imports them at module level outside `core/ai/`. `ai.analysis` is pure Python because the keeper, cache and UI always import it (its `assess` gives the scores and flaws shown by both the UI and the CLI); the app must run without the extra (`ai.installed()` gates the UI checkbox and the CLI flag).
- **Inference runs in the scanning process, not the `ProcessPoolExecutor`**, so the model is loaded once; decoding is overlapped with threads, at most `_BATCHES_AHEAD` batches ahead because decoded photos are large. `FaceFinder` is not thread-safe.
- **`Embedder` runs one image at a time.** The model is dynamically quantised, so in a batch each image changes the scores of the others.
- **Models** are pinned by URL + SHA-256 in `ai.models` and downloaded to `%LOCALAPPDATA%\dupimg\models` on first use; the tiny aesthetic head ships as `core/ai/aesthetic_b32.npy` (weights then bias). Changing a model or how an `Analysis` is computed must bump `models.MODEL_VERSION`, which invalidates the `analysis` cache table.
- **Kind `"scene"`** means the group needed an embedding link (its members span more than one hash-only component). `keeper.rank` with analyses splits a group into shots (same SHA or pHash ≤ `SHOT_DISTANCE`), orders shots by `ai.analysis.scores` (relative to the group, so only compare within one). Inside a shot, `keeper.shots` puts much blurrier copies last and otherwise keeps the old file order, so a RAW stays ahead of its JPEG. `rank` and `suggested_removals` must both use that order, or a shot's only sharp file can be suggested for removal. For scene groups `suggested_removals` keeps the best file of every shot unless it is `REJECT_GAP` worse than the keeper or has a flaw the keeper lacks; if any photo was not analysed, it keeps the best file of every shot.
- **Kind `"blurry"`** (`grouping.blurry_group`) is not a duplicate group: analysed photos in no group whose `ai.analysis.blur_ratios` (sharpness ÷ median sharpness of photos within `BLUR_WINDOW` seconds, or the whole folder with fewer than `BLUR_NEIGHBOURS` there) is below `BLUR_CANDIDATE`, softest first, with the ratios in `DuplicateGroup.ratios`. Nothing in it is suggested. `ReviewSession.blurry` holds it, `ReviewSession.listed` is what the UI lists (`groups`, then `blurry`), and `session.groups` stays duplicates only.
- Tests in `tests/test_ai.py` fake the models (`models.missing`, `Embedder.embed`, `analyzer.faces_installed`); one test runs the real models only when they are already downloaded.

### Removal safety invariants (`core/dedupe/actions.py`)

These are enforced in the core, not just the UI, and are covered by tests. Preserve them:

- The only removal path is `send2trash`; there is no permanent delete.
- A group is skipped entirely unless at least one file *not* marked for removal still has the size and mtime it had when scanned. Existing is not enough: a replaced file may not be a copy.
- A file whose size or mtime changed since the scan is left alone and reported in `TrashResult.failed`. Both checks use `scanner.file_problem`.
- The one exception to keeping a file per group is the blurry list: its photos have no copies, so `actions.remove_files` trashes each one the user marked (still with the `file_problem` check), and `ReviewSession.set_removed` lets every file of a `"blurry"` group be marked. Nothing in it is ever marked by default.

Tests monkeypatch `actions.send2trash`; do not let tests send real files to the Recycle Bin.

### Watermark export (`core/watermark/`)

`export.collect_images(paths)` (files, plus every image under folders, via `scanner.scan`) → `list[ImageFile]` → `export.export_watermarked(files, out_dir, WatermarkSettings)` → `ExportResult(written, failed, cancelled)`. `settings` holds `WatermarkSettings`, `settings_problem` and the JSON file; `naming` the file-name templates; `render` the drawing (`apply_watermark`). The Watermark tab calls `collect_images` when Export is pressed, so the size/mtime snapshot is taken then. It is independent of scanning; `ReviewSession.kept()` (every scanned image not in `marked`) only feeds the "Watermark kept photos…" shortcut.

- **Export decodes with `decode.load_full`, never `load_upright`**: `load_upright` shrinks JPEGs with `draft` and drops EXIF/ICC. `load_full` returns the full-size upright image with EXIF (Orientation removed, as the pixels are now upright), the ICC profile and the format to save as. RAW is developed with `rawpy.postprocess` and saved as JPEG; animations raise `UnsupportedForExport`. Many camera JPEGs open in Pillow as `MPO` with 2+ frames (the photo plus a preview): they are not animations, so the first frame is saved as JPEG.
- **More than `export._INLINE_LIMIT` photos are rendered in a `ProcessPoolExecutor`** (`_Pool`, capped like the hashing pool). Workers only decode, mark and encode into bytes (`_render`); each builds one `render.Watermarker` in `_start_worker`. The exporting process still checks `file_problem`, names and writes every copy (`_write`) one at a time in list order, so naming, `{n}`, progress and cancel behave exactly as inline. Tests set `_INLINE_LIMIT = 0` (and `_WORKERS`) to exercise the pool; tests that monkeypatch Pillow must stay on the inline path.
- **`render.Watermarker` sizes the marks once per shorter side** (resizing a large logo with LANCZOS was most of the export time), and for `_REGION_MODES` blends only the boxes under the marks instead of converting the whole photo to RGBA. `apply_watermark` is a one-off `Watermarker`. A test checks the region blend matches the whole-photo blend pixel for pixel.
- **Originals are never written, and no existing file is overwritten**: the target name gets ` (2)`, ` (3)`… and is opened with mode `"x"`; a partial file is deleted if saving fails. A file whose size or mtime changed since the scan is skipped (`scanner.file_problem`), and one failure never stops the batch. An unreadable logo or output folder raises before any file is written.
- Copies are named by `render_name(settings.name_template, …)` (tokens in `NAME_TOKENS`; `template_problem` validates, and `export_watermarked` raises `ValueError` on an invalid template before writing anything). `{n}` is `sequence_start` + the file's position in the list, so numbers follow list order even when a file fails; its padding comes from the highest number. `{date}`/`{time}` use `FullImage.taken_at` (EXIF), else mtime. The name still goes through `_target`, so the never-overwrite rule holds for every template. The panel's example uses the same functions.
- The logo and the text are separate marks, each switched on by `use_logo` / `use_text` and with its own `*_opacity`, `*_anchor` and `*_margin`. `apply_watermark` draws each on its own small layer, faded by its opacity, and stacks marks that share an anchor (logo above text, using the first one's margin). Sizes and margins are fractions of the photo's shorter side, so the panel's small preview matches the full-size export. `settings_problem` is the one place that says whether the ticked marks are usable; the panel and `export_watermarked` both use it.
- **Logo presets (`presets.py`) are only a logo, never its size or position.** Built-in ones are the images in `core/watermark/logos/` (adding a file there adds a preset; the repo is public) and are stored in `logo_path` as `builtin:<file name>`, so the choice survives moving the app. The user's own are copies in `%LOCALAPPDATA%\dupimg\logos`, stored as plain paths. Always read a `logo_path` through `render.load_logo` or `presets.logo_file`, never with `Path` or `Image.open`. `save_preset` never overwrites a preset or saves the same content twice, and `remove_preset` uses `send2trash`, as the copy may be the only one left.
- Settings and the last output folder are saved as JSON at `%LOCALAPPDATA%\dupimg\watermark.json`; invalid values fall back to defaults one field at a time. `_upgrade` reads files from before the marks were separate (shared `opacity`/`anchor`/`margin`, no `use_*`): keep it when renaming fields.

### Review state (`core/dedupe/review.py`)

`ReviewSession` owns all review state and has no Qt, so `tests/test_review.py` covers it: `images` (hashes from the last scan), `_scene_pairs`, `_burst_pairs`, `groups` and `blurry` (derived), `marked` (paths currently marked for removal), and `_overrides` (the user's explicit keep/remove choices). `regroup()` rebuilds `groups` and recomputes `marked` from keeper defaults plus `_overrides`, which is how user choices survive a threshold change. `regroup()` and `set_removed()` guarantee no group ends up fully marked. With `use_ai` off, `regroup()` strips `analysis` and ignores scene pairs, so grouping and ranking are exactly the hash-only behaviour. `load()` and `forget()` leave `groups` and `marked` as they were until the next `regroup()`.

### UI (`ui/`)

`MainWindow` (`ui/main_window.py`) only holds the tabs: it owns the `ThumbnailLoader` both tabs share, shows their `status(message, timeout)` signals in the status bar, forwards `DuplicatesTab.watermark_requested` (the kept paths) to `WatermarkTab.set_images`, and calls each tab's `shutdown()` on close.

`DuplicatesTab` (`ui/dedupe/tab.py`) connects its widgets to the `ReviewSession` and runs scans. `_regroup()` notes the selected group before it calls `ReviewSession.regroup()`, and updates `GroupList` only afterwards, because changing the list can already show a group. Its widgets in `ui/dedupe/` do not know about each other:

- `folder_picker.py`: the folder list and its buttons.
- `scan_settings.py`: threshold, AI checkbox and scene similarity, using `ui/common/widgets.py`'s `LabeledSlider`, which updates its label during a drag but only reports the new value on release.
- `scan_progress.py` and `summary_bar.py`: the progress bar, and the bottom bar with the totals, the "Watermark kept photos…" shortcut and the Recycle Bin button.
- `group_list.py`, `group_view.py` and `image_card.py`: the groups on the left (`session.listed`), the selected group on the right, and one image in it.
- `compare_dialog.py`: **Compare closely…** opens a modal `CompareDialog` of the group; zooming or panning one `ZoomView` moves the others to the same spot in fractions of the photo. It uses its own `ThumbnailLoader` at `COMPARE_SIZE`, so the large previews are dropped when it closes. Its Remove boxes emit the same `remove_toggled` as the cards, and `tab._on_remove_toggled` sets both back from `session.marked`, so the keep-one rule applies.

`WatermarkTab` (`ui/watermark/tab.py`) owns its image list (lazy thumbnails, drag & drop), output folder and Export/Cancel; `panel.py` is the settings form and live preview, with `anchor_picker.py`'s 3 × 3 position grid for each mark. Its `LogoPicker` lists the presets, plus the chosen file when it is not one; each item's data is the `logo_path`.

`ui/common/dialogs.py` holds every message box. Replace its functions to drive the window in a script.

Background work:

- `ui/dedupe/scan_worker.py` `ScanWorker` (QThread) runs `run_scan` and opens the `HashCache` inside the thread, since SQLite connections are thread-bound.
- `ui/watermark/export_worker.py` `ExportWorker` (QThread) runs `export_watermarked` for the Watermark tab; while it runs, the tab is locked and its Export button cancels it. Scanning on the other tab is not blocked.
- `ui/common/thumbnails.py` `ThumbnailLoader.get(path, size)` returns a pixmap if cached, otherwise `None` and later emits `loaded(path, size)`; a null pixmap means the image could not be decoded. `clear()` runs after every scan because files may have changed; results that were still being decoded are recognised by their generation and ignored. `GroupList` only requests icons for rows currently on screen.

### Tests

- `tests/conftest.py` protects this computer in every test: temporary `LOCALAPPDATA`, and a failure on any real Recycle Bin or network use. UI tests also use `no_desktop`, which fails on an unexpected dialog (including the file and colour dialogs), Explorer or opened file. Replace only what a test needs. The `real_models` fixture reads the models already downloaded.
- `test_ui_widgets.py` and `test_ui_window.py` use real Qt widgets offscreen. `pytest-qt` fails a test when Qt code raises an error. Wait with `qtbot.waitUntil` / `waitSignal`, not sleeps.
- `test_keeper.py`, `test_models.py`, `test_cli.py` and the UI tests do not need the AI packages; `test_ai.py` is skipped without them.
- Coverage is a check, not the goal: test results users depend on, and write a failing test before fixing a bug. Do not add coverage exclusions or weaken a correct test.

To exercise the window in a script without a display, set `QT_QPA_PLATFORM=offscreen` and point `LOCALAPPDATA` at a temp directory so the real hash cache is not touched. Text renders as boxes in offscreen screenshots (no fonts); layout and behaviour are still valid.

## CI and packaging

`.github/workflows/ci.yml` runs on Windows for pull requests and pushes to `main`: all tests with coverage on Python 3.11 and 3.14 (with the AI models, cached by the hash of `models.py`), the Python package, and, once the tests pass, the `.exe`.

- **Tests cannot see a broken build**, so the package and the `.exe` each run `dupimg --self-test` (`selftest.py`): it scans and exports through worker processes, reads the data files and HEIC, and opens the window. `decode.py` ignores a missing HEIC library, so without this a bad build would lose HEIC silently. When a feature needs a new library or data file, make the self-test use it.
- **`packaging/dupimg.spec` builds a folder, not a single file, without the AI packages** (`AI_PACKAGES`). Data files inside the package are collected automatically. `packaging/launch.py` is its entry script, as `__main__.py` uses relative imports. `main` must call `multiprocessing.freeze_support()` first, or every worker process opens a window.
- The `.exe` has no console: `sys.stdout` is `None`, and PowerShell does not wait for it to finish (bash does).
- PyInstaller is in the `build` dependency group, which `uv sync` does not install. Run `uv lock` with a current `uv`: an older one rewrites `uv.lock` in an older format.

## graphify

`graphify-out/` holds a knowledge graph of this repo: code structure, plus concepts from `CLAUDE.md` and `README.md`. Use it to find your way around, then confirm in the source. If `graphify-out/graph.json` or the `graphify` command is missing, search and read files as usual.

- **Use the graph first** for questions that span modules: how parts connect, what a change could affect, or which code a documented rule applies to. Tell subagents exploring such questions to do the same.
- **Skip it** when you already know the file or exact name, or need exact text. This repo is small, so reading or searching directly is often quicker. This applies even when a graphify hook reminder appears.
- **Commands:**
  - `graphify explain "<name>"`: show one node and its links, e.g. `graphify explain "remove_from_groups"`. Start here when you know a name.
  - `graphify path "<A>" "<B>"`: show how two nodes connect, e.g. `graphify path "ReviewSession" "build_groups"`. The shortest path may only follow imports, so it doesn't prove that one calls the other.
  - `graphify query "<names>"`: find related code. It matches words, not meaning, so use names from this project (`remove_from_groups removal safety`), not a general question ("how does the app avoid deleting every copy" finds unrelated code). Check that the `Start:` nodes fit your question. If not, try other names or search the files. The default budget is about 2,000 tokens. If the output says `TRUNCATED`, some nodes were left out: try `--depth 1` before raising `--budget`. Complete answers can go over the budget (this example takes about 4,500 tokens at `--depth 1`), so prefer `explain` for a single name.
  - `graphify-out/GRAPH_REPORT.md`: overview of the main nodes and communities. Read it only for broad architecture questions. Don't read `graph.json` or `graph.html` whole.
- **Check before relying on it.** `EXTRACTED` links come directly from the code or docs. `INFERRED` links are guesses, so check them in the source. A missing link doesn't prove there's no connection: the graph keeps only one link per pair of nodes. If the graph and the source disagree, trust the source. For the rules in this file, especially removal safety, read the rule and its code directly.
- **Keep it current.** After changing code, run `graphify update .` (no LLM needed). It keeps the doc concepts but can regroup communities and replace their names with code names, so don't rely on community names. It doesn't re-read the meaning of the docs: after substantial changes to `CLAUDE.md` or `README.md`, suggest `/graphify . --update`, which uses tokens. Don't run that, or `graphify label`, unless the user asks.
