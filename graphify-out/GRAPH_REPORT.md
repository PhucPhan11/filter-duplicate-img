# Graph Report - filter-duplicate-img  (2026-12-01)

## Corpus Check
- Corpus is ~13,453 words - fits in a single context window. You may not need a graph.

## Summary
- 558 nodes · 1383 edges · 22 communities (11 shown, 11 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 197 edges (avg confidence: 0.91)
- Token cost: 94,761 input · 0 output

## Community Hubs (Navigation)
- UI Modules and CLI
- AI Models and Analysis
- Scan Pipeline and Cache
- Photo Scoring and Ranking
- Review Session State
- Core Scan and Grouping Tests
- Grouping and Keeper Selection
- Safe Removal and Dialogs
- Group View and Cards
- Project Docs and Concepts
- Image Decoding and Hashing
- Main Window
- Scan Settings Sliders
- Folder Picking and Scan Start
- Scanning State Controls
- Scan Progress Bar
- App Launch and Packaging
- Summary Bar
- MCP Configuration
- Project Metadata

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 48 edges
2. `MainWindow` - 38 edges
3. `run_scan()` - 31 edges
4. `HashCache` - 30 edges
5. `DuplicateGroup` - 30 edges
6. `build_groups()` - 26 edges
7. `ReviewSession` - 25 edges
8. `Analysis` - 23 edges
9. `rank()` - 20 edges
10. `ScanResult` - 18 edges

## Surprising Connections (you probably didn't know these)
- `main()` --implements--> `Read-Only Command-Line Preview`  [INFERRED]
  src/dupimg/core/__main__.py → README.md
- `assess()` --implements--> `AI Better Keeper`  [INFERRED]
  src/dupimg/core/ai/analysis.py → README.md
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `FaceFinder` --implements--> `MediaPipe Face Analysis`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `scene_pairs()` --implements--> `Scene Groups`  [INFERRED]
  src/dupimg/core/ai/scenes.py → CLAUDE.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Scan-to-Removal Data Flow** — src_dupimg_core_scanner_scan, src_dupimg_core_scanner_imagefile, src_dupimg_core_pipeline_run_scan, src_dupimg_core_hashing_hashedimage, src_dupimg_core_grouping_build_groups, src_dupimg_core_grouping_duplicategroup, src_dupimg_core_actions_remove_from_groups [EXTRACTED 1.00]
- **AI Analysis and Scene Detection** — src_dupimg_core_ai_analyzer_analyze_images, claude_clip_vit_b32, claude_laion_aesthetic_score, claude_mediapipe_faces, src_dupimg_core_ai_analysis_analysis, src_dupimg_core_ai_scenes_scene_pairs, src_dupimg_core_pipeline_scanresult [EXTRACTED 1.00]

## Communities (22 total, 11 thin omitted)

### Community 0 - "UI Modules and CLI"
Cohesion: 0.05
Nodes (19): Lazy Thumbnail Loading, DuplicateGroup, main(), _parse_args(), _print_group(), _print_summary(), _quality_notes(), _scan() (+11 more)

### Community 1 - "AI Models and Analysis"
Cohesion: 0.05
Nodes (25): analyze_images(), _analyze_one(), _batches(), _decode(), embedding_matrix(), Embedder, preprocess(), faces_installed() (+17 more)

### Community 2 - "Scan Pipeline and Cache"
Cohesion: 0.06
Nodes (17): Supported Image Formats, default_cache_path(), HashCache, hash_file(), HashedImage, _analyze(), _find_files(), _hash_in_pool() (+9 more)

### Community 3 - "Photo Scoring and Ranking"
Cohesion: 0.07
Nodes (27): Analysis, assess(), blurry(), reasons(), _relative_sharpness(), scores(), rank(), library() (+19 more)

### Community 4 - "Review Session State"
Cohesion: 0.11
Nodes (15): Duplicate Review Workflow, ScanResult, ReviewSession, analysed(), fake(), group_of(), regroup(), session() (+7 more)

### Community 5 - "Core Scan and Grouping Tests"
Cohesion: 0.09
Nodes (27): build_groups(), perceptual_hash(), run_scan(), scan(), fake(), names(), test_byte_identical_files_form_an_exact_group(), test_exif_rotated_image_reports_upright_dimensions() (+19 more)

### Community 6 - "Grouping and Keeper Selection"
Cohesion: 0.10
Nodes (13): _kind(), _link_by_hash(), _link_scenes(), _make_group(), _max_distance(), _analysed(), _rank_key(), shots() (+5 more)

### Community 7 - "Safe Removal and Dialogs"
Cohesion: 0.11
Nodes (10): send2trash, remove_from_groups(), TrashResult, confirm_model_download(), confirm_removal(), show_failed_removals(), _show_file_list(), show_scan_error() (+2 more)

### Community 8 - "Group View and Cards"
Cohesion: 0.13
Nodes (4): _CardScrollArea, GroupView, ImageCard, _Thumbnail

### Community 9 - "Project Docs and Concepts"
Cohesion: 0.14
Nodes (15): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), Hash Cache Validation, LAION Aesthetic Score, MediaPipe Face Analysis, Offscreen GUI Testing, Perceptual Hash (pHash), Scene Groups (+7 more)

### Community 10 - "Image Decoding and Hashing"
Cohesion: 0.12
Nodes (3): load_upright(), _raw_preview(), _taken_at()

## Knowledge Gaps
- **2 isolated node(s):** `dupimg`, `send2trash`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 179 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `Scan Pipeline and Cache` to `UI Modules and CLI`, `AI Models and Analysis`, `Photo Scoring and Ranking`, `Review Session State`, `Core Scan and Grouping Tests`, `Grouping and Keeper Selection`, `Group View and Cards`, `Project Docs and Concepts`, `Image Decoding and Hashing`?**
  _High betweenness centrality (0.152) - this node is a cross-community bridge._
- **Are the 30 inferred relationships involving `HashedImage` (e.g. with `analyze_images()` and `_batches()`) actually correct?**
  _`HashedImage` has 30 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `send2trash` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `UI Modules and CLI` be split into smaller, more focused modules?**
  _Cohesion score 0.05333333333333334 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `Main Window` to `UI Modules and CLI`, `Scan Pipeline and Cache`, `Review Session State`, `Safe Removal and Dialogs`, `Group View and Cards`, `Project Docs and Concepts`, `Scan Settings Sliders`, `Folder Picking and Scan Start`, `Scanning State Controls`, `Regrouping and Selection`, `Scan Progress Bar`, `App Launch and Packaging`, `Summary Bar`?**
  _High betweenness centrality (0.097) - this node is a cross-community bridge._
- **Are the 11 inferred relationships involving `MainWindow` (e.g. with `DuplicateGroup` and `ScanResult`) actually correct?**
  _`MainWindow` has 11 INFERRED edges - model-reasoned connections that need verification._
- **Should `AI Models and Analysis` be split into smaller, more focused modules?**
  _Cohesion score 0.05403348554033485 - nodes in this community are weakly interconnected._