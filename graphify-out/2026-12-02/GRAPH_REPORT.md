# Graph Report - filter-duplicate-img  (2026-12-02)

## Corpus Check
- 52 files · ~29,973 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 1080 nodes · 2870 edges · 66 communities (42 shown, 24 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 442 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e72a0817`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main_window.py
- analyzer.py
- HashCache
- apply_watermark
- Review Session State
- ScanWorker
- HashedImage
- test_watermark.py
- DuplicateGroup
- README.md
- WatermarkTab
- MainWindow
- WatermarkPanel
- watermark.py
- dialogs.py
- image_card.py
- AI Photo Analysis Pass
- cache.py
- test_models.py
- MCP Configuration
- Project Metadata
- test_ui_window.py
- conftest.py
- test_cli.py
- make_picture
- test_ui_widgets.py
- .get
- scan
- test_ai.py
- load_full
- pathlib
- Thumbnails
- _analyze
- make_picture
- models.py
- find_faces
- GroupView
- GroupList
- test_ai.py
- test_core.py
- .show_group
- sys
- load_settings
- fake_models
- ImageCard
- QuantisedSession
- test_scan_can_be_cancelled_during_the_model_download
- ScanProgress
- actions.py
- FolderPicker
- ExportWorker
- Response
- template_problem
- analyze_images
- load_upright
- ScanSettings
- LabeledSlider
- scenes.py
- SummaryBar
- collect_images
- Landmarker
- test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 55 edges
2. `MainWindow` - 51 edges
3. `WatermarkSettings` - 48 edges
4. `run_scan()` - 42 edges
5. `HashCache` - 40 edges
6. `build_groups()` - 37 edges
7. `WatermarkTab` - 36 edges
8. `ScanResult` - 35 edges
9. `make_picture()` - 35 edges
10. `ImageFile` - 33 edges

## Surprising Connections (you probably didn't know these)
- `main()` --implements--> `Read-Only Command-Line Preview`  [INFERRED]
  src/dupimg/core/__main__.py → README.md
- `assess()` --implements--> `AI Better Keeper`  [INFERRED]
  src/dupimg/core/ai/analysis.py → README.md
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `scene_pairs()` --implements--> `Scene Groups`  [INFERRED]
  src/dupimg/core/ai/scenes.py → CLAUDE.md
- `Thread-Bound Scan Cache` --references--> `HashCache`  [EXTRACTED]
  CLAUDE.md → src/dupimg/core/cache.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **AI Analysis and Scene Detection** — src_dupimg_core_ai_analyzer_analyze_images, claude_clip_vit_b32, claude_laion_aesthetic_score, claude_mediapipe_faces, src_dupimg_core_ai_analysis_analysis, src_dupimg_core_ai_scenes_scene_pairs, src_dupimg_core_pipeline_scanresult [EXTRACTED 1.00]
- **Scan-to-Removal Data Flow** — src_dupimg_core_scanner_scan, src_dupimg_core_scanner_imagefile, src_dupimg_core_pipeline_run_scan, src_dupimg_core_hashing_hashedimage, src_dupimg_core_grouping_build_groups, src_dupimg_core_grouping_duplicategroup, src_dupimg_core_actions_remove_from_groups [EXTRACTED 1.00]

## Communities (66 total, 24 thin omitted)

### Community 1 - "analyzer.py"
Cohesion: 0.21
Nodes (8): _analyze_one(), aesthetic(), _aesthetic_head(), exposure(), _face_box(), grey(), _laplacian_variance(), sharpness()

### Community 2 - "HashCache"
Cohesion: 0.22
Nodes (11): HashCache, ImageFile, test_cache_round_trips_analysis_and_ignores_other_model_versions(), fake(), test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_every_bit_of_a_64_bit_hash() (+3 more)

### Community 3 - "apply_watermark"
Cohesion: 0.20
Nodes (14): apply_watermark(), _place(), both(), green_box(), red_box(), solid_logo(), test_logo_and_text_each_go_to_their_own_corner(), test_logo_and_text_each_have_their_own_opacity() (+6 more)

### Community 4 - "Review Session State"
Cohesion: 0.10
Nodes (18): Duplicate Review Workflow, ScanResult, ReviewSession, analysed(), fake(), group_of(), regroup(), session() (+10 more)

### Community 5 - "ScanWorker"
Cohesion: 0.13
Nodes (6): ScanCancelled, ScanWorker, saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_long_scan_saves_its_work_along_the_way()

### Community 6 - "HashedImage"
Cohesion: 0.06
Nodes (40): Analysis, assess(), blurry(), reasons(), _relative_sharpness(), scores(), _kind(), _link_by_hash() (+32 more)

### Community 7 - "test_watermark.py"
Cohesion: 0.18
Nodes (22): export_watermarked(), settings_problem(), WatermarkSettings, scanned(), test_a_failed_save_leaves_no_partial_file(), test_a_template_without_a_number_still_never_overwrites(), test_an_invalid_template_stops_the_export_before_it_starts(), test_an_unreadable_logo_stops_the_export_before_it_starts() (+14 more)

### Community 8 - "DuplicateGroup"
Cohesion: 0.19
Nodes (9): DuplicateGroup, main(), _parse_args(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download() (+1 more)

### Community 9 - "README.md"
Cohesion: 0.19
Nodes (8): Hash Cache Validation, Offscreen GUI Testing, Perceptual Hash (pHash), PyInstaller Packaging (Not Yet Built), Read-Only Command-Line Preview, Exact and Near-Duplicate Detection, Incremental Hash Cache, Similarity Tolerance

### Community 10 - "WatermarkTab"
Cohesion: 0.07
Nodes (18): ExportResult, ImageList, WatermarkTab, names(), ready_to_export(), test_an_invalid_name_blocks_the_export(), test_dropped_files_and_folders_are_added(), test_export_can_be_cancelled_and_locks_the_tab_meanwhile() (+10 more)

### Community 13 - "watermark.py"
Cohesion: 0.11
Nodes (14): _composite(), _export_one(), _faded(), _font(), load_logo(), _Mark, _marks(), output_suffix() (+6 more)

### Community 14 - "dialogs.py"
Cohesion: 0.21
Nodes (10): TrashResult, confirm_removal(), show_export_error(), show_failed_exports(), show_failed_removals(), _show_file_list(), show_scan_error(), show_skipped() (+2 more)

### Community 16 - "AI Photo Analysis Pass"
Cohesion: 0.17
Nodes (9): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), LAION Aesthetic Score, MediaPipe Face Analysis, Scene Groups, AI Better Keeper, Offline AI Analysis, Same-Scene Groups (+1 more)

### Community 17 - "cache.py"
Cohesion: 0.33
Nodes (3): default_cache_path(), _open(), _set_aside()

### Community 18 - "test_models.py"
Cohesion: 0.23
Nodes (7): files(), model(), test_ai_needs_numpy_and_onnxruntime_but_faces_are_optional(), test_cancelled_download_keeps_the_existing_model_and_leaves_no_partial_file(), test_download_installs_every_model_and_reports_total_progress(), test_failed_checksum_keeps_the_existing_model(), test_lost_connection_keeps_finished_models_and_leaves_no_partial_file()

### Community 22 - "test_ui_window.py"
Cohesion: 0.11
Nodes (35): button(), cards(), choose_folder(), marked(), photo(), scan(), scan_fake(), set_threshold() (+27 more)

### Community 23 - "conftest.py"
Cohesion: 0.13
Nodes (5): forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models()

### Community 24 - "test_cli.py"
Cohesion: 0.20
Nodes (12): fake_photo(), marked(), run(), test_ai_option_explains_how_to_install_missing_packages(), test_ai_output_shows_download_progress_scores_and_flaws(), scan(), test_cache_is_closed_when_the_scan_fails(), test_no_cache_option_leaves_no_cache_behind() (+4 more)

### Community 26 - "make_picture"
Cohesion: 0.13
Nodes (12): perceptual_hash(), as_array(), fake_raw(), postprocess(), jpeg_bytes(), test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_exif_rotated_image_reports_upright_dimensions(), test_raw_files_are_scanned_and_hashed_from_their_embedded_preview() (+4 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.11
Nodes (23): button(), panel(), test_a_preset_name_is_used_and_remembered_in_the_settings(), test_each_mark_has_its_own_position_opacity_and_margin(), test_failed_exports_are_listed_with_their_reasons(), test_file_problems_are_listed_with_their_reasons(), test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_folders_are_added_once_and_can_be_removed() (+15 more)

### Community 28 - ".get"
Cohesion: 0.13
Nodes (15): Lazy Thumbnail Loading, colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode() (+7 more)

### Community 29 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 30 - "test_ai.py"
Cohesion: 0.16
Nodes (8): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_photos_are_loaded_ahead_but_only_by_a_few_batches(), test_scan_with_analysis_attaches_results_and_caches_them(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 31 - "load_full"
Cohesion: 0.15
Nodes (6): FullImage, load_full(), UnsupportedForExport, test_load_full_develops_raw_files_as_jpeg(), test_load_full_is_upright_full_size_with_orientation_reset(), test_load_full_refuses_animations()

### Community 32 - "pathlib"
Cohesion: 0.13
Nodes (5): load_thumbnail(), _Signals, _Task, ThumbnailLoader, to_qimage()

### Community 33 - "Thumbnails"
Cohesion: 0.20
Nodes (4): loader(), tab(), Thumbnails, view()

### Community 34 - "_analyze"
Cohesion: 0.10
Nodes (12): hash_file(), _analyze(), poll(), _find_files(), _hash_in_pool(), _hash_inline(), _HashRecorder, check_cancel() (+4 more)

### Community 35 - "make_picture"
Cohesion: 0.18
Nodes (8): make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_real_model_scores_do_not_depend_on_order_or_batch(), test_real_models_score_a_blurred_copy_lower(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), test_worker_scans_real_files()

### Community 36 - "models.py"
Cohesion: 0.23
Nodes (9): faces_installed(), download(), missing(), Model, models_dir(), path(), required(), _create_landmarker() (+1 more)

### Community 37 - "find_faces"
Cohesion: 0.20
Nodes (9): Faces, face(), find_faces(), test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_images_too_small_to_measure_have_no_sharpness(), test_preprocess_accepts_any_colour_mode_and_shape(), test_scene_window_includes_its_last_second(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed() (+1 more)

### Community 39 - "GroupList"
Cohesion: 0.23
Nodes (4): GroupList, many_groups(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows()

### Community 40 - "test_ai.py"
Cohesion: 0.19
Nodes (15): rank(), analysis(), fake(), names(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged() (+7 more)

### Community 41 - "test_core.py"
Cohesion: 0.13
Nodes (28): build_groups(), run_scan(), names(), test_byte_identical_files_form_an_exact_group(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_default_cache_is_under_localappdata_or_else_the_home_folder(), test_folder_with_many_files_reports_progress_while_scanning(), test_group_is_exact_only_when_every_file_has_the_same_known_content() (+20 more)

### Community 42 - ".show_group"
Cohesion: 0.27
Nodes (11): group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_group_shows_marks_and_only_the_best_file_as_suggested(), test_list_describes_groups_and_shows_their_icons(), test_mouse_wheel_scrolls_the_way_that_is_useful() (+3 more)

### Community 45 - "load_settings"
Cohesion: 0.26
Nodes (9): load_settings(), save_settings(), settings_path(), _upgrade(), test_invalid_settings_values_are_replaced_one_by_one(), test_missing_or_corrupt_settings_fall_back_to_defaults(), test_naming_settings_are_remembered(), test_settings_from_before_separate_marks_still_load() (+1 more)

### Community 47 - "ImageCard"
Cohesion: 0.29
Nodes (3): ImageCard, _Thumbnail, test_card_shows_the_file_and_reports_the_choice()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.40
Nodes (6): test_cancelled_analysis_is_saved_and_continues_where_it_stopped(), progress(), test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download(), download()

### Community 50 - "ScanProgress"
Cohesion: 0.32
Nodes (3): ScanProgress, test_progress_counts_files_and_is_busy_while_the_total_is_unknown(), test_progress_shows_downloads_larger_than_a_32_bit_number()

### Community 51 - "actions.py"
Cohesion: 0.15
Nodes (4): send2trash, Supported Image Formats, _problem(), remove_from_groups()

### Community 56 - "analyze_images"
Cohesion: 0.19
Nodes (3): analyze_images(), Embedder, preprocess()

### Community 57 - "load_upright"
Cohesion: 0.20
Nodes (5): _batches(), _decode(), load_upright(), _raw_preview(), _taken_at()

### Community 59 - "ScanSettings"
Cohesion: 0.27
Nodes (3): installed(), ScanSettings, test_ai_can_only_be_switched_on_when_its_packages_are_installed()

## Knowledge Gaps
- **2 isolated node(s):** `dupimg`, `send2trash`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 303 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `HashedImage` to `main_window.py`, `analyzer.py`, `HashCache`, `Review Session State`, `DuplicateGroup`, `README.md`, `image_card.py`, `cache.py`, `test_ui_window.py`, `test_cli.py`, `hashing.py`, `test_ai.py`, `_analyze`, `GroupView`, `test_ai.py`, `test_core.py`, `.show_group`, `ImageCard`, `analyze_images`, `load_upright`, `scenes.py`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `HashedImage` (e.g. with `analyze_images()` and `_batches()`) actually correct?**
  _`HashedImage` has 36 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `send2trash` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Review Session State` be split into smaller, more focused modules?**
  _Cohesion score 0.10042283298097252 - nodes in this community are weakly interconnected._
- **Why does `WatermarkTab` connect `WatermarkTab` to `main_window.py`, `pathlib`, `Thumbnails`, `MainWindow`, `WatermarkPanel`, `FolderPicker`, `ExportWorker`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `MainWindow` (e.g. with `DuplicateGroup` and `ScanResult`) actually correct?**
  _`MainWindow` has 23 INFERRED edges - model-reasoned connections that need verification._
- **Should `ScanWorker` be split into smaller, more focused modules?**
  _Cohesion score 0.1323529411764706 - nodes in this community are weakly interconnected._