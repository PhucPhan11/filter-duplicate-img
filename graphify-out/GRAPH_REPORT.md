# Graph Report - filter-duplicate-img  (2026-12-02)

## Corpus Check
- 52 files · ~27,693 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 1019 nodes · 2698 edges · 48 communities (40 shown, 8 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 427 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3f149ffb`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- analyzer.py
- HashCache
- test_keeper.py
- Review Session State
- run_scan
- load_upright
- WatermarkSettings
- DuplicateGroup
- AI Photo Analysis Pass
- WatermarkTab
- MainWindow
- WatermarkDialog
- Analysis
- dialogs.py
- ImageCard
- analyze_images
- cache.py
- HashedImage
- MCP Configuration
- Project Metadata
- test_ui_window.py
- conftest.py
- test_cli.py
- pipeline.py
- make_picture
- test_ui_widgets.py
- .get
- scan
- hashed
- photo
- ThumbnailLoader
- Thumbnails
- _analyze
- make_picture
- ExportResult
- find_faces
- SummaryBar
- GroupList
- test_ai.py
- test_core.py
- test_worker_count_fits_the_computer_and_the_windows_limit
- core/__main__.py
- fake_models
- parametrize
- QuantisedSession
- test_scan_can_be_cancelled_during_the_model_download

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 55 edges
2. `MainWindow` - 51 edges
3. `run_scan()` - 42 edges
4. `HashCache` - 40 edges
5. `build_groups()` - 37 edges
6. `WatermarkTab` - 36 edges
7. `ScanResult` - 35 edges
8. `WatermarkSettings` - 34 edges
9. `make_picture()` - 34 edges
10. `ImageFile` - 33 edges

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
- **AI Analysis and Scene Detection** — src_dupimg_core_ai_analyzer_analyze_images, claude_clip_vit_b32, claude_laion_aesthetic_score, claude_mediapipe_faces, src_dupimg_core_ai_analysis_analysis, src_dupimg_core_ai_scenes_scene_pairs, src_dupimg_core_pipeline_scanresult [EXTRACTED 1.00]
- **Scan-to-Removal Data Flow** — src_dupimg_core_scanner_scan, src_dupimg_core_scanner_imagefile, src_dupimg_core_pipeline_run_scan, src_dupimg_core_hashing_hashedimage, src_dupimg_core_grouping_build_groups, src_dupimg_core_grouping_duplicategroup, src_dupimg_core_actions_remove_from_groups [EXTRACTED 1.00]

## Communities (48 total, 8 thin omitted)

### Community 1 - "analyzer.py"
Cohesion: 0.09
Nodes (15): _analyze_one(), _batches(), _decode(), embedding_matrix(), aesthetic(), _aesthetic_head(), _create_landmarker(), exposure() (+7 more)

### Community 2 - "HashCache"
Cohesion: 0.11
Nodes (10): HashCache, ScanCancelled, ScanWorker, saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_default_cache_is_under_localappdata_or_else_the_home_folder(), test_long_scan_saves_its_work_along_the_way() (+2 more)

### Community 3 - "test_keeper.py"
Cohesion: 0.22
Nodes (16): assess(), analysis(), names(), photo(), removals(), test_a_flaw_counts_against_a_shot_only_when_the_keeper_does_not_share_it(), test_another_shot_is_suggested_only_from_the_reject_gap(), test_assess_judges_each_photo_against_the_sharpest_one() (+8 more)

### Community 4 - "Review Session State"
Cohesion: 0.11
Nodes (11): ReviewSession, group_of(), regroup(), session(), test_a_new_scan_clears_earlier_choices(), test_choices_survive_a_threshold_change(), test_forgotten_files_leave_the_groups_and_lose_their_choices(), test_keep_all_unmarks_one_group_and_is_remembered() (+3 more)

### Community 5 - "run_scan"
Cohesion: 0.15
Nodes (17): build_groups(), run_scan(), test_byte_identical_files_form_an_exact_group(), test_folder_with_many_files_reports_progress_while_scanning(), test_groups_from_real_files(), test_keeper_of_real_group_is_a_full_resolution_png(), test_one_unsafe_group_does_not_block_the_others(), test_recycle_bin_errors_are_reported_and_other_files_still_go() (+9 more)

### Community 6 - "load_upright"
Cohesion: 0.07
Nodes (16): _link_by_hash(), _link_scenes(), load_upright(), perceptual_hash(), _raw_preview(), _taken_at(), shots(), BKTree (+8 more)

### Community 7 - "WatermarkSettings"
Cohesion: 0.05
Nodes (41): FullImage, load_full(), UnsupportedForExport, apply_watermark(), collect_images(), _export_one(), export_watermarked(), _font() (+33 more)

### Community 8 - "DuplicateGroup"
Cohesion: 0.17
Nodes (5): DuplicateGroup, _CardScrollArea, GroupView, _title(), _verdicts()

### Community 9 - "AI Photo Analysis Pass"
Cohesion: 0.09
Nodes (18): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), Hash Cache Validation, LAION Aesthetic Score, MediaPipe Face Analysis, Offscreen GUI Testing, Perceptual Hash (pHash), send2trash (+10 more)

### Community 10 - "WatermarkTab"
Cohesion: 0.07
Nodes (10): show_export_error(), ImageList, WatermarkTab, names(), test_dropped_files_and_folders_are_added(), test_export_needs_images_a_mark_and_a_folder(), test_images_and_folders_are_added_once_and_the_first_is_previewed(), test_images_can_be_removed_and_cleared() (+2 more)

### Community 11 - "MainWindow"
Cohesion: 0.06
Nodes (15): faces_installed(), download(), missing(), Model, models_dir(), path(), required(), confirm_model_download() (+7 more)

### Community 12 - "WatermarkDialog"
Cohesion: 0.08
Nodes (6): installed(), LabeledSlider, ScanSettings, WatermarkPanel, test_ai_can_only_be_switched_on_when_its_packages_are_installed(), test_slider_label_follows_the_drag_but_the_value_waits_for_the_release()

### Community 13 - "Analysis"
Cohesion: 0.21
Nodes (8): Analysis, blurry(), reasons(), _relative_sharpness(), scores(), analysed(), fake(), test_without_ai_analyses_and_scene_pairs_are_ignored()

### Community 14 - "dialogs.py"
Cohesion: 0.23
Nodes (7): confirm_removal(), show_failed_exports(), show_failed_removals(), _show_file_list(), show_skipped(), _wait_cursor(), plural()

### Community 15 - "ImageCard"
Cohesion: 0.20
Nodes (3): ImageCard, reveal_in_file_manager(), _Thumbnail

### Community 16 - "analyze_images"
Cohesion: 0.16
Nodes (3): analyze_images(), Embedder, preprocess()

### Community 17 - "cache.py"
Cohesion: 0.33
Nodes (3): default_cache_path(), _open(), _set_aside()

### Community 18 - "HashedImage"
Cohesion: 0.14
Nodes (11): Scene Groups, _kind(), _make_group(), _max_distance(), HashedImage, _analysed(), rank(), _rank_key() (+3 more)

### Community 22 - "test_ui_window.py"
Cohesion: 0.08
Nodes (39): PyInstaller Packaging (Not Yet Built), ScanResult, main(), button(), cards(), choose_folder(), marked(), photo() (+31 more)

### Community 23 - "conftest.py"
Cohesion: 0.07
Nodes (14): forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models(), files(), model(), Response (+6 more)

### Community 24 - "test_cli.py"
Cohesion: 0.20
Nodes (12): fake_photo(), marked(), run(), test_ai_option_explains_how_to_install_missing_packages(), test_ai_output_shows_download_progress_scores_and_flaws(), scan(), test_cache_is_closed_when_the_scan_fails(), test_no_cache_option_leaves_no_cache_behind() (+4 more)

### Community 25 - "pipeline.py"
Cohesion: 0.14
Nodes (4): Supported Image Formats, _problem(), _split_cached(), ImageFile

### Community 26 - "make_picture"
Cohesion: 0.24
Nodes (6): as_array(), fake_raw(), postprocess(), jpeg_bytes(), test_raw_matches_its_jpeg_whatever_kind_of_preview_it_has(), test_raw_reports_its_upright_sensor_size()

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.12
Nodes (16): panel(), test_file_problems_are_listed_with_their_reasons(), test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_group_title_says_why_the_files_match(), test_model_download_states_its_size_and_folder(), test_removal_states_what_will_happen_and_defaults_to_cancel(), test_thumbnail_is_upright_and_fits_the_size(), test_watermark_panel_needs_a_logo_or_text() (+8 more)

### Community 28 - ".get"
Cohesion: 0.17
Nodes (13): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+5 more)

### Community 29 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 30 - "hashed"
Cohesion: 0.17
Nodes (7): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 31 - "photo"
Cohesion: 0.21
Nodes (14): button(), group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_card_shows_the_file_and_reports_the_choice(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_group_shows_marks_and_only_the_best_file_as_suggested() (+6 more)

### Community 32 - "ThumbnailLoader"
Cohesion: 0.15
Nodes (5): load_thumbnail(), _Signals, _Task, ThumbnailLoader, to_qimage()

### Community 33 - "Thumbnails"
Cohesion: 0.20
Nodes (4): loader(), tab(), Thumbnails, view()

### Community 34 - "_analyze"
Cohesion: 0.12
Nodes (9): hash_file(), _analyze(), poll(), _find_files(), _hash_in_pool(), _hash_inline(), check_cancel(), _split_analysed() (+1 more)

### Community 35 - "make_picture"
Cohesion: 0.18
Nodes (8): make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_real_model_scores_do_not_depend_on_order_or_batch(), test_real_models_score_a_blurred_copy_lower(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), test_worker_scans_real_files()

### Community 36 - "ExportResult"
Cohesion: 0.27
Nodes (8): ExportResult, ready_to_export(), test_export_can_be_cancelled_and_locks_the_tab_meanwhile(), slow_export(), test_export_problems_are_reported(), test_export_writes_every_listed_image_and_remembers_the_settings(), test_failed_exports_are_listed_with_their_reasons(), wait_for_export()

### Community 37 - "find_faces"
Cohesion: 0.22
Nodes (6): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed()

### Community 39 - "GroupList"
Cohesion: 0.23
Nodes (5): Lazy Thumbnail Loading, GroupList, many_groups(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows()

### Community 40 - "test_ai.py"
Cohesion: 0.15
Nodes (18): analysis(), fake(), names(), test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged() (+10 more)

### Community 41 - "test_core.py"
Cohesion: 0.19
Nodes (17): fake(), names(), test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_every_bit_of_a_64_bit_hash(), test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much() (+9 more)

### Community 44 - "core/__main__.py"
Cohesion: 0.18
Nodes (8): main(), _parse_args(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download(), human_size()

### Community 47 - "parametrize"
Cohesion: 0.40
Nodes (4): test_images_too_small_to_measure_have_no_sharpness(), test_preprocess_accepts_any_colour_mode_and_shape(), test_scene_window_includes_its_last_second(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.33
Nodes (7): report(), test_cancelled_analysis_is_saved_and_continues_where_it_stopped(), progress(), test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download(), download()

## Knowledge Gaps
- **2 isolated node(s):** `dupimg`, `send2trash`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 287 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `HashedImage` to `analyzer.py`, `HashCache`, `test_keeper.py`, `Review Session State`, `run_scan`, `load_upright`, `DuplicateGroup`, `AI Photo Analysis Pass`, `Analysis`, `ImageCard`, `analyze_images`, `cache.py`, `test_ui_window.py`, `test_cli.py`, `pipeline.py`, `hashed`, `photo`, `_analyze`, `test_ai.py`, `test_core.py`?**
  _High betweenness centrality (0.106) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `HashedImage` (e.g. with `analyze_images()` and `_batches()`) actually correct?**
  _`HashedImage` has 36 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `send2trash` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `analyzer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09358974358974359 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `main_window.py`, `Thumbnails`, `ThumbnailLoader`, `HashCache`, `Review Session State`, `SummaryBar`, `GroupList`, `DuplicateGroup`, `AI Photo Analysis Pass`, `WatermarkTab`, `WatermarkDialog`, `dialogs.py`, `test_ui_window.py`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `MainWindow` (e.g. with `DuplicateGroup` and `ScanResult`) actually correct?**
  _`MainWindow` has 23 INFERRED edges - model-reasoned connections that need verification._
- **Should `HashCache` be split into smaller, more focused modules?**
  _Cohesion score 0.11 - nodes in this community are weakly interconnected._