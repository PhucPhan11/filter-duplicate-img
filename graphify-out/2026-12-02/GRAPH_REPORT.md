# Graph Report - filter-duplicate-img  (2026-12-02)

## Corpus Check
- 51 files · ~26,013 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 964 nodes · 2584 edges · 46 communities (38 shown, 8 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 411 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `871567a8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main_window.py
- analyzer.py
- HashCache
- Analysis
- Review Session State
- test_core.py
- Grouping and Keeper Selection
- WatermarkSettings
- DuplicateGroup
- README.md
- Image Decoding and Hashing
- MainWindow
- WatermarkDialog
- AI Photo Analysis Pass
- models.py
- ImageCard
- analyze_images
- cache.py
- _HashRecorder
- MCP Configuration
- Project Metadata
- test_ui_window.py
- conftest.py
- test_cli.py
- pipeline.py
- make_picture
- test_ui_widgets.py
- .get
- pipeline.py
- hashed
- photo
- ScanCancelled
- Thumbnails
- _analyze
- make_picture
- .find
- find_faces
- ThumbnailLoader
- test_ai.py
- parametrize
- fake_models
- parametrize
- QuantisedSession
- test_scan_can_be_cancelled_during_the_model_download

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 62 edges
2. `MainWindow` - 55 edges
3. `run_scan()` - 42 edges
4. `WatermarkSettings` - 42 edges
5. `HashCache` - 40 edges
6. `build_groups()` - 37 edges
7. `ScanResult` - 35 edges
8. `make_picture()` - 33 edges
9. `DuplicateGroup` - 30 edges
10. `Analysis` - 27 edges

## Surprising Connections (you probably didn't know these)
- `main()` --implements--> `Read-Only Command-Line Preview`  [INFERRED]
  src/dupimg/core/__main__.py → README.md
- `assess()` --implements--> `AI Better Keeper`  [INFERRED]
  src/dupimg/core/ai/analysis.py → README.md
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `scene_pairs()` --implements--> `Scene Groups`  [INFERRED]
  src/dupimg/core/ai/scenes.py → CLAUDE.md
- `HashCache` --implements--> `Hash Cache Validation`  [INFERRED]
  src/dupimg/core/cache.py → CLAUDE.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **AI Analysis and Scene Detection** — src_dupimg_core_ai_analyzer_analyze_images, claude_clip_vit_b32, claude_laion_aesthetic_score, claude_mediapipe_faces, src_dupimg_core_ai_analysis_analysis, src_dupimg_core_ai_scenes_scene_pairs, src_dupimg_core_pipeline_scanresult [EXTRACTED 1.00]
- **Scan-to-Removal Data Flow** — src_dupimg_core_scanner_scan, src_dupimg_core_scanner_imagefile, src_dupimg_core_pipeline_run_scan, src_dupimg_core_hashing_hashedimage, src_dupimg_core_grouping_build_groups, src_dupimg_core_grouping_duplicategroup, src_dupimg_core_actions_remove_from_groups [EXTRACTED 1.00]

## Communities (46 total, 8 thin omitted)

### Community 0 - "main_window.py"
Cohesion: 0.05
Nodes (24): main(), _parse_args(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download(), ExportResult (+16 more)

### Community 1 - "analyzer.py"
Cohesion: 0.22
Nodes (8): _analyze_one(), embedding_matrix(), aesthetic(), _aesthetic_head(), exposure(), grey(), _laplacian_variance(), sharpness()

### Community 2 - "HashCache"
Cohesion: 0.15
Nodes (7): HashCache, ScanWorker, test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_every_bit_of_a_64_bit_hash(), test_locked_cache_is_reported_and_left_in_place()

### Community 3 - "Analysis"
Cohesion: 0.10
Nodes (29): Scene Groups, Analysis, assess(), blurry(), reasons(), _relative_sharpness(), scores(), _analysed() (+21 more)

### Community 4 - "Review Session State"
Cohesion: 0.09
Nodes (18): send2trash, Duplicate Review Workflow, remove_from_groups(), TrashResult, ReviewSession, analysed(), fake(), group_of() (+10 more)

### Community 5 - "test_core.py"
Cohesion: 0.09
Nodes (34): build_groups(), run_scan(), fake(), names(), test_byte_identical_files_form_an_exact_group(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_folder_with_many_files_reports_progress_while_scanning() (+26 more)

### Community 6 - "Grouping and Keeper Selection"
Cohesion: 0.14
Nodes (6): _link_by_hash(), _link_scenes(), BKTree, UnionFind, test_bktree_handles_no_values_and_repeated_values(), test_bktree_query_matches_brute_force()

### Community 7 - "WatermarkSettings"
Cohesion: 0.07
Nodes (37): FullImage, load_full(), UnsupportedForExport, apply_watermark(), _export_one(), export_watermarked(), _font(), load_logo() (+29 more)

### Community 8 - "DuplicateGroup"
Cohesion: 0.16
Nodes (5): DuplicateGroup, _CardScrollArea, GroupView, _title(), _verdicts()

### Community 9 - "README.md"
Cohesion: 0.20
Nodes (7): Hash Cache Validation, Offscreen GUI Testing, Perceptual Hash (pHash), Read-Only Command-Line Preview, Exact and Near-Duplicate Detection, Incremental Hash Cache, Similarity Tolerance

### Community 10 - "Image Decoding and Hashing"
Cohesion: 0.18
Nodes (5): _batches(), _decode(), load_upright(), _raw_preview(), _taken_at()

### Community 11 - "MainWindow"
Cohesion: 0.06
Nodes (11): PyInstaller Packaging (Not Yet Built), main(), show_scan_error(), ExportWorker, FolderPicker, MainWindow, ScanProgress, test_folders_are_added_once_and_can_be_removed() (+3 more)

### Community 12 - "WatermarkDialog"
Cohesion: 0.08
Nodes (8): installed(), ask_watermark_export(), LabeledSlider, ScanSettings, WatermarkDialog, test_ai_can_only_be_switched_on_when_its_packages_are_installed(), test_slider_label_follows_the_drag_but_the_value_waits_for_the_release(), ask()

### Community 13 - "AI Photo Analysis Pass"
Cohesion: 0.22
Nodes (8): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), LAION Aesthetic Score, MediaPipe Face Analysis, AI Better Keeper, Offline AI Analysis, Same-Scene Groups, FaceFinder

### Community 14 - "models.py"
Cohesion: 0.31
Nodes (8): faces_installed(), download(), missing(), Model, models_dir(), path(), required(), confirm_model_download()

### Community 15 - "ImageCard"
Cohesion: 0.29
Nodes (3): ImageCard, _Thumbnail, test_card_shows_the_file_and_reports_the_choice()

### Community 16 - "analyze_images"
Cohesion: 0.19
Nodes (3): analyze_images(), Embedder, preprocess()

### Community 17 - "cache.py"
Cohesion: 0.29
Nodes (4): default_cache_path(), _open(), _set_aside(), test_default_cache_is_under_localappdata_or_else_the_home_folder()

### Community 22 - "test_ui_window.py"
Cohesion: 0.10
Nodes (44): ScanResult, test_worker_limits_progress_updates_but_always_sends_the_last(), scan(), answer_export(), button(), cards(), choose_folder(), marked() (+36 more)

### Community 23 - "conftest.py"
Cohesion: 0.07
Nodes (14): forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models(), files(), model(), Response (+6 more)

### Community 24 - "test_cli.py"
Cohesion: 0.18
Nodes (12): fake_photo(), marked(), run(), test_ai_option_explains_how_to_install_missing_packages(), test_ai_output_shows_download_progress_scores_and_flaws(), scan(), test_cache_is_closed_when_the_scan_fails(), test_no_cache_option_leaves_no_cache_behind() (+4 more)

### Community 25 - "pipeline.py"
Cohesion: 0.15
Nodes (4): _kind(), _make_group(), _max_distance(), HashedImage

### Community 26 - "make_picture"
Cohesion: 0.15
Nodes (12): perceptual_hash(), hamming(), as_array(), fake_raw(), postprocess(), jpeg_bytes(), test_exif_rotated_image_reports_upright_dimensions(), test_heic_photo_matches_the_same_picture_as_png() (+4 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.10
Nodes (21): button(), many_groups(), test_asking_for_an_export_returns_the_dialog_choices_or_none(), test_failed_exports_are_listed_with_their_reasons(), test_file_problems_are_listed_with_their_reasons(), test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_group_title_says_why_the_files_match(), test_list_can_be_refilled_and_emptied_while_it_is_resized() (+13 more)

### Community 28 - ".get"
Cohesion: 0.16
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "pipeline.py"
Cohesion: 0.13
Nodes (6): Supported Image Formats, _problem(), _find_files(), _split_analysed(), ImageFile, scan()

### Community 30 - "hashed"
Cohesion: 0.17
Nodes (7): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 31 - "photo"
Cohesion: 0.29
Nodes (9): group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_group_shows_marks_and_only_the_best_file_as_suggested(), test_mouse_wheel_scrolls_the_way_that_is_useful(), test_summary_shows_totals_and_blocks_removal_when_nothing_can_be_removed() (+1 more)

### Community 32 - "ScanCancelled"
Cohesion: 0.29
Nodes (5): ScanCancelled, saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_long_scan_saves_its_work_along_the_way()

### Community 34 - "_analyze"
Cohesion: 0.13
Nodes (8): scene_pairs(), hash_file(), _analyze(), poll(), _hash_in_pool(), _hash_inline(), check_cancel(), _split_cached()

### Community 35 - "make_picture"
Cohesion: 0.18
Nodes (8): make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_real_model_scores_do_not_depend_on_order_or_batch(), test_real_models_score_a_blurred_copy_lower(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), test_worker_scans_real_files()

### Community 36 - ".find"
Cohesion: 0.33
Nodes (3): _create_landmarker(), _face_box(), Faces

### Community 37 - "find_faces"
Cohesion: 0.22
Nodes (6): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed()

### Community 39 - "ThumbnailLoader"
Cohesion: 0.13
Nodes (6): Lazy Thumbnail Loading, GroupList, _Signals, ThumbnailLoader, loader(), test_list_describes_groups_and_shows_their_icons()

### Community 40 - "test_ai.py"
Cohesion: 0.17
Nodes (16): analysis(), fake(), names(), test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged() (+8 more)

### Community 41 - "parametrize"
Cohesion: 0.29
Nodes (5): test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_group_is_exact_only_when_every_file_has_the_same_known_content(), test_remove_notices_a_replacement_of_exactly_the_same_size(), test_worker_count_fits_the_computer_and_the_windows_limit(), __init__()

### Community 47 - "parametrize"
Cohesion: 0.24
Nodes (5): test_images_too_small_to_measure_have_no_sharpness(), test_photos_are_loaded_ahead_but_only_by_a_few_batches(), test_preprocess_accepts_any_colour_mode_and_shape(), test_scene_window_includes_its_last_second(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.33
Nodes (7): report(), test_cancelled_analysis_is_saved_and_continues_where_it_stopped(), progress(), test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download(), download()

## Knowledge Gaps
- **2 isolated node(s):** `dupimg`, `send2trash`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 271 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `pipeline.py` to `main_window.py`, `analyzer.py`, `HashCache`, `Analysis`, `Review Session State`, `test_core.py`, `Grouping and Keeper Selection`, `WatermarkSettings`, `DuplicateGroup`, `README.md`, `Image Decoding and Hashing`, `MainWindow`, `ImageCard`, `analyze_images`, `cache.py`, `_HashRecorder`, `test_ui_window.py`, `test_cli.py`, `pipeline.py`, `hashed`, `photo`, `_analyze`, `test_ai.py`?**
  _High betweenness centrality (0.115) - this node is a cross-community bridge._
- **Are the 40 inferred relationships involving `HashedImage` (e.g. with `analyze_images()` and `_batches()`) actually correct?**
  _`HashedImage` has 40 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `send2trash` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main_window.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05094905094905095 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `main_window.py`, `HashCache`, `Review Session State`, `ThumbnailLoader`, `DuplicateGroup`, `README.md`, `WatermarkDialog`, `test_ui_window.py`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Are the 25 inferred relationships involving `MainWindow` (e.g. with `DuplicateGroup` and `ScanResult`) actually correct?**
  _`MainWindow` has 25 INFERRED edges - model-reasoned connections that need verification._
- **Should `Analysis` be split into smaller, more focused modules?**
  _Cohesion score 0.09574468085106383 - nodes in this community are weakly interconnected._