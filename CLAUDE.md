# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`dupimg`: a Windows desktop app (Python, PySide6) that finds exact and near-duplicate images, shows each group side by side, and sends the files the user rejects to the Recycle Bin.

## Commands

Dependencies are managed with `uv` (Python 3.11+ is the declared minimum, so avoid 3.12-only syntax such as reusing the same quote type inside an f-string).

```bash
uv sync                                        # install deps into .venv
uv sync --extra ai                             # plus the optional AI packages (onnxruntime, mediapipe)
uv run python -m dupimg                        # launch the GUI
uv run python -m dupimg.core <folder> [--threshold N] [--no-cache] [--ai] [--scene-similarity F]   # print groups, touches no files
uv run pytest                                  # all tests
uv run pytest tests/test_core.py::test_groups_from_real_files       # one test
uv run pytest -k keeper                        # tests matching a name
```

There is no linter or formatter configured.

## Architecture

Two layers under `src/dupimg/`, with a hard rule: **`core/` never imports Qt**, so the engine is testable without a display. `ui/` depends on `core/`, never the reverse.

### Data flow

`scanner.scan` → `ImageFile(path, size, mtime_ns)` → `pipeline.run_scan` → `HashedImage(file, sha256, phash, width, height, analysis)` → `grouping.build_groups(images, threshold, scene_pairs, scene_similarity)` → `DuplicateGroup(images, kind, max_distance, suggested)` → `actions.remove_from_groups(groups, remove_paths)`.

Scanning/hashing and grouping are deliberately separate steps. `run_scan` is slow (disk + decode) and runs once; `build_groups` is pure and cheap, so `review.ReviewSession` re-runs it on the in-memory `HashedImage` list each time a slider value changes (after a drag, on release).

### Things that are easy to get wrong

- **SHA-256 is conditional.** `run_scan` only computes a content hash for files that share a byte size with another file; otherwise `HashedImage.sha256` is `None`. A cache entry without a SHA is treated as a miss if the file now needs one.
- **Every file gets a pHash**, including byte-identical copies. A group's `kind` is `"exact"` only when all members share one non-`None` SHA.
- **Grouping is transitive** (union-find over a BK-tree of pHashes, both in `core/structures.py`, which `keeper.shots` also uses), so A~B~C can form one group even if A and C exceed the threshold. Threshold 0 still groups different files with an identical pHash.
- **`DuplicateGroup.images[0]` is the suggested keeper.** Order comes from `keeper.rank` (pixels → lossless extension → file size → oldest mtime → shortest path). `DuplicateGroup.suggested` (from `keeper.suggested_removals`) is the default removal set; `reclaimable` and the UI's default marks use it. For exact/similar groups it is everything but `images[0]`.
- **Hashing functions must stay top-level and picklable** (`hashing.hash_file`): they run in a `ProcessPoolExecutor` (spawn on Windows). `hash_file` never raises; failures come back in the tuple's error slot and end up in `ScanResult.skipped`, and are not cached.
- **Below `pipeline._INLINE_LIMIT` files, hashing runs in-process.** Tests monkeypatch this to 0 to exercise the pool, and monkeypatch `pipeline.hash_file` to count calls (which only works on the inline path). Keep both names, and the code that uses them, in `pipeline.py`.
- **Pixel decoding must match between hashing and thumbnails**: both apply `ImageOps.exif_transpose` and use `img.draft` for JPEG speed. `core/hashing.py` registers the HEIC opener as an import side effect; `ui/thumbnails.py` imports it for that reason.
- **Camera RAW goes through `hashing._raw_preview`** (rawpy): the embedded JPEG preview is hashed and shown, while width/height report the full sensor size. So a RAW and its same-shot JPEG group together, and `keeper.rank` puts the RAW first. Add new formats in `scanner.RAW_EXTENSIONS` / `IMAGE_EXTENSIONS`; all decoding (hashing and thumbnails) goes through `hashing.load_upright`.
- **Scripts that call `run_scan` on more than `_INLINE_LIMIT` files must be real files with an `if __name__ == "__main__"` guard**, not stdin/heredocs, or the spawned workers crash.
- **pHash is stored as hex text in SQLite** because it is an unsigned 64-bit value. The cache lives at `%LOCALAPPDATA%\dupimg\cache.db`, keyed by path with size + mtime_ns validation.

### AI analysis (`core/ai/`, optional `ai` extra)

`run_scan(..., analyze=True)` adds a pass after hashing: `ai.analyzer.analyze_images` decodes each image via `load_upright` (at `ANALYSIS_SIZE`), embeds it with CLIP ViT-B/32 (ONNX, `ai.embedding`), and measures focus, exposure, LAION aesthetic score and faces/closed eyes (`ai.quality`, MediaPipe). The result is an `ai.analysis.Analysis` on `HashedImage.analysis`; then `ai.scenes.scene_pairs` finds look-alike photos taken within `SCENE_WINDOW` seconds, stored in `ScanResult.scene_pairs`.

- **Only `analyzer`, `embedding`, `quality` and `scenes` may import onnxruntime/mediapipe**, and nothing imports them at module level outside `core/ai/`. `ai.analysis` is pure Python because the keeper, cache and UI always import it (its `assess` gives the scores and flaws shown by both the UI and the CLI); the app must run without the extra (`ai.installed()` gates the UI checkbox and the CLI flag).
- **Inference runs in the scanning process, not the `ProcessPoolExecutor`**, so the model is loaded once; decoding is overlapped with threads. `FaceFinder` is not thread-safe.
- **Models** are pinned by URL + SHA-256 in `ai.models` and downloaded to `%LOCALAPPDATA%\dupimg\models` on first use; the tiny aesthetic head ships as `core/ai/aesthetic_b32.npy` (weights then bias). Changing a model or how an `Analysis` is computed must bump `models.MODEL_VERSION`, which invalidates the `analysis` cache table.
- **Kind `"scene"`** means the group needed an embedding link (its members span more than one hash-only component). `keeper.rank` with analyses splits a group into shots (same SHA or pHash ≤ `SHOT_DISTANCE`), orders shots by `ai.analysis.scores` (relative to the group, so only compare within one), and keeps the old file order inside a shot so a RAW stays ahead of its JPEG. For scene groups `suggested_removals` keeps the best file of every shot unless it is `REJECT_GAP` worse than the keeper or has a flaw the keeper lacks.
- Tests in `tests/test_ai.py` fake the models (`models.missing`, `Embedder.embed`, `analyzer.faces_installed`); one test runs the real models only when they are already downloaded.

### Removal safety invariants (`core/actions.py`)

These are enforced in the core, not just the UI, and are covered by tests. Preserve them:

- The only removal path is `send2trash`; there is no permanent delete.
- A group is skipped entirely unless at least one file *not* marked for removal still exists on disk.
- A file whose size or mtime changed since the scan is left alone and reported in `TrashResult.failed`.

Tests monkeypatch `actions.send2trash`; do not let tests send real files to the Recycle Bin.

### Review state (`core/review.py`)

`ReviewSession` owns all review state and has no Qt, so `tests/test_review.py` covers it: `images` (hashes from the last scan), `_scene_pairs`, `groups` (derived), `marked` (paths currently marked for removal), and `_overrides` (the user's explicit keep/remove choices). `regroup()` rebuilds `groups` and recomputes `marked` from keeper defaults plus `_overrides`, which is how user choices survive a threshold change. `regroup()` and `set_removed()` guarantee no group ends up fully marked. With `use_ai` off, `regroup()` strips `analysis` and ignores scene pairs, so grouping and ranking are exactly the hash-only behaviour. `load()` and `forget()` leave `groups` and `marked` as they were until the next `regroup()`.

### UI (`ui/`)

`MainWindow` connects the widgets to the `ReviewSession` and runs scans. `_regroup()` notes the selected group before it calls `ReviewSession.regroup()`, and updates `GroupList` only afterwards, because changing the list can already show a group. The other widgets do not know about each other:

- `folder_picker.py`: the folder list and its buttons.
- `scan_settings.py`: threshold, AI checkbox and scene similarity. `LabeledSlider` updates its label during a drag but only reports the new value on release.
- `scan_progress.py` and `summary_bar.py`: the progress bar, and the bottom bar with the totals and the Recycle Bin button.
- `group_list.py`, `group_view.py` and `image_card.py`: the groups on the left, the selected group on the right, and one image in it.
- `dialogs.py`: every message box. Replace its functions to drive the window in a script.

Background work:

- `ui/worker.py` `ScanWorker` (QThread) runs `run_scan` and opens the `HashCache` inside the thread, since SQLite connections are thread-bound.
- `ui/thumbnails.py` `ThumbnailLoader.get(path, size)` returns a pixmap if cached, otherwise `None` and later emits `loaded(path, size)`; a null pixmap means the image could not be decoded. `GroupList` only requests icons for rows currently on screen.

### Testing the GUI

There are no GUI tests in `tests/`. To exercise the window without a display, set `QT_QPA_PLATFORM=offscreen` and point `LOCALAPPDATA` at a temp directory so the real hash cache is not touched. Text renders as boxes in offscreen screenshots (no fonts); layout and behaviour are still valid.

## Not yet built

PyInstaller `.exe` packaging (`__main__.main` already calls `multiprocessing.freeze_support()` for it).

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
