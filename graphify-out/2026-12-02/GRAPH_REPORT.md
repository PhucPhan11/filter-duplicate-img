# Graph Report - filter-duplicate-img  (2026-12-02)

## Corpus Check
- 52 files · ~28,808 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 1045 nodes · 2782 edges · 58 communities (40 shown, 18 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 436 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0310b254`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- analyzer.py
- HashCache
- apply_watermark
- Review Session State
- run_scan
- HashedImage
- test_watermark.py
- DuplicateGroup
- ScanSettings
- WatermarkTab
- MainWindow
- WatermarkPanel
- collect_images
- dialogs.py
- image_card.py
- scan
- cache.py
- test_models.py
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
- load_full
- thumbnails.py
- Thumbnails
- _analyze
- test_real_models_score_a_blurred_copy_lower
- ExportResult
- find_faces
- ImageList
- ThumbnailLoader
- test_ai.py
- test_core.py
- test_worker_count_fits_the_computer_and_the_windows_limit
- sys
- watermark.py
- load_settings
- fake_models
- parametrize
- QuantisedSession
- test_scan_can_be_cancelled_during_the_model_download
- ScanProgress
- actions.py
- FolderPicker
- ExportWorker
- Response
- template_problem
- SlowScan
- test_ai_scan_starts_only_if_the_model_download_is_accepted

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 55 edges
2. `MainWindow` - 51 edges
3. `run_scan()` - 42 edges
4. `HashCache` - 40 edges
5. `WatermarkSettings` - 40 edges
6. `build_groups()` - 37 edges
7. `WatermarkTab` - 36 edges
8. `ScanResult` - 35 edges
9. `make_picture()` - 35 edges
10. `ImageFile` - 33 edges

## Surprising Connections (you probably didn't know these)
- `main()` --implements--> `Read-Only Command-Line Preview`  [INFERRED]
  src/dupimg/core/__main__.py → README.md
- `remove_from_groups()` --implements--> `Removal Safety Invariants`  [INFERRED]
  src/dupimg/core/actions.py → CLAUDE.md
- `assess()` --implements--> `AI Better Keeper`  [INFERRED]
  src/dupimg/core/ai/analysis.py → README.md
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `FaceFinder` --implements--> `MediaPipe Face Analysis`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **AI Analysis and Scene Detection** — src_dupimg_core_ai_analyzer_analyze_images, claude_clip_vit_b32, claude_laion_aesthetic_score, claude_mediapipe_faces, src_dupimg_core_ai_analysis_analysis, src_dupimg_core_ai_scenes_scene_pairs, src_dupimg_core_pipeline_scanresult [EXTRACTED 1.00]
- **Scan-to-Removal Data Flow** — src_dupimg_core_scanner_scan, src_dupimg_core_scanner_imagefile, src_dupimg_core_pipeline_run_scan, src_dupimg_core_hashing_hashedimage, src_dupimg_core_grouping_build_groups, src_dupimg_core_grouping_duplicategroup, src_dupimg_core_actions_remove_from_groups [EXTRACTED 1.00]

## Communities (58 total, 18 thin omitted)

### Community 1 - "analyzer.py"
Cohesion: 0.05
Nodes (26): analyze_images(), _analyze_one(), _batches(), _decode(), embedding_matrix(), Embedder, preprocess(), faces_installed() (+18 more)

### Community 2 - "HashCache"
Cohesion: 0.13
Nodes (9): HashCache, _split_analysed(), ScanWorker, test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_every_bit_of_a_64_bit_hash() (+1 more)

### Community 3 - "apply_watermark"
Cohesion: 0.15
Nodes (10): apply_watermark(), _font(), _place(), red_box(), solid_logo(), test_nothing_to_draw_leaves_the_photo_as_it_was(), test_opacity_blends_the_mark_with_the_photo(), test_text_is_drawn_and_sits_under_the_logo() (+2 more)

### Community 4 - "Review Session State"
Cohesion: 0.09
Nodes (17): ScanResult, ReviewSession, SummaryBar, analysed(), fake(), group_of(), regroup(), session() (+9 more)

### Community 5 - "run_scan"
Cohesion: 0.17
Nodes (11): run_scan(), ScanCancelled, saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_folder_with_many_files_reports_progress_while_scanning(), test_long_scan_saves_its_work_along_the_way(), test_scan_reports_progress_and_can_be_cancelled() (+3 more)

### Community 6 - "HashedImage"
Cohesion: 0.06
Nodes (40): Scene Groups, Analysis, assess(), blurry(), reasons(), _relative_sharpness(), scores(), _kind() (+32 more)

### Community 7 - "test_watermark.py"
Cohesion: 0.27
Nodes (16): export_watermarked(), WatermarkSettings, scanned(), test_a_failed_save_leaves_no_partial_file(), test_a_template_without_a_number_still_never_overwrites(), test_an_invalid_template_stops_the_export_before_it_starts(), test_an_unreadable_logo_stops_the_export_before_it_starts(), test_changed_and_broken_files_fail_without_stopping_the_rest() (+8 more)

### Community 8 - "DuplicateGroup"
Cohesion: 0.08
Nodes (15): DuplicateGroup, main(), _parse_args(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download() (+7 more)

### Community 9 - "ScanSettings"
Cohesion: 0.06
Nodes (21): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), Hash Cache Validation, LAION Aesthetic Score, MediaPipe Face Analysis, Offscreen GUI Testing, Perceptual Hash (pHash), send2trash (+13 more)

### Community 10 - "WatermarkTab"
Cohesion: 0.13
Nodes (5): WatermarkTab, names(), test_dropped_files_and_folders_are_added(), test_images_and_folders_are_added_once_and_the_first_is_previewed(), test_images_can_be_removed_and_cleared()

### Community 13 - "collect_images"
Cohesion: 0.15
Nodes (9): collect_images(), _export_one(), load_logo(), output_suffix(), render_name(), _target(), test_characters_windows_forbids_are_replaced_and_an_empty_name_falls_back(), test_collect_images_includes_every_image_under_a_folder() (+1 more)

### Community 14 - "dialogs.py"
Cohesion: 0.23
Nodes (9): TrashResult, confirm_removal(), show_export_error(), show_failed_exports(), show_failed_removals(), _show_file_list(), show_scan_error(), show_skipped() (+1 more)

### Community 16 - "scan"
Cohesion: 0.23
Nodes (11): button(), cards(), scan(), test_declining_removal_changes_nothing(), test_partly_failed_removal_reports_the_failure_and_updates_the_review(), test_removal_leaves_the_files_the_user_chose_to_keep(), test_rescan_shows_the_new_picture_of_a_changed_file(), shown_colour() (+3 more)

### Community 17 - "cache.py"
Cohesion: 0.27
Nodes (5): default_cache_path(), _open(), _set_aside(), test_no_cache_option_leaves_no_cache_behind(), test_default_cache_is_under_localappdata_or_else_the_home_folder()

### Community 18 - "test_models.py"
Cohesion: 0.26
Nodes (7): files(), model(), test_ai_needs_numpy_and_onnxruntime_but_faces_are_optional(), test_cancelled_download_keeps_the_existing_model_and_leaves_no_partial_file(), test_download_installs_every_model_and_reports_total_progress(), test_failed_checksum_keeps_the_existing_model(), test_lost_connection_keeps_finished_models_and_leaves_no_partial_file()

### Community 22 - "test_ui_window.py"
Cohesion: 0.20
Nodes (18): marked(), photo(), scan_fake(), set_threshold(), test_ai_option_and_scene_slider_change_the_groups(), test_ai_option_asks_for_a_new_scan_when_the_photos_were_not_analysed(), test_cancelled_scan_keeps_the_last_review_and_frees_the_controls(), test_choices_and_the_selected_group_survive_a_threshold_change() (+10 more)

### Community 23 - "conftest.py"
Cohesion: 0.13
Nodes (5): forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models()

### Community 24 - "test_cli.py"
Cohesion: 0.19
Nodes (11): fake_photo(), marked(), run(), test_ai_option_explains_how_to_install_missing_packages(), test_ai_output_shows_download_progress_scores_and_flaws(), scan(), test_cache_is_closed_when_the_scan_fails(), test_preview_lists_what_to_keep_and_remove_without_touching_files() (+3 more)

### Community 26 - "make_picture"
Cohesion: 0.09
Nodes (20): perceptual_hash(), make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), as_array(), fake_raw() (+12 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.09
Nodes (31): button(), group_of(), panel(), photo(), test_a_preset_name_is_used_and_remembered_in_the_settings(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_card_shows_the_file_and_reports_the_choice(), test_cards_show_their_thumbnail_or_that_there_is_none() (+23 more)

### Community 28 - ".get"
Cohesion: 0.15
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 30 - "hashed"
Cohesion: 0.17
Nodes (7): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 31 - "load_full"
Cohesion: 0.17
Nodes (6): FullImage, load_full(), UnsupportedForExport, test_load_full_develops_raw_files_as_jpeg(), test_load_full_is_upright_full_size_with_orientation_reset(), test_load_full_refuses_animations()

### Community 32 - "thumbnails.py"
Cohesion: 0.12
Nodes (6): load_upright(), _raw_preview(), _taken_at(), load_thumbnail(), _Task, to_qimage()

### Community 33 - "Thumbnails"
Cohesion: 0.22
Nodes (3): tab(), Thumbnails, view()

### Community 34 - "_analyze"
Cohesion: 0.10
Nodes (10): hash_file(), _analyze(), poll(), _find_files(), _hash_in_pool(), _hash_inline(), _HashRecorder, check_cancel() (+2 more)

### Community 36 - "ExportResult"
Cohesion: 0.19
Nodes (12): ExportResult, ready_to_export(), test_an_invalid_name_blocks_the_export(), test_export_can_be_cancelled_and_locks_the_tab_meanwhile(), slow_export(), test_export_needs_images_a_mark_and_a_folder(), test_export_problems_are_reported(), test_export_writes_every_listed_image_and_remembers_the_settings() (+4 more)

### Community 37 - "find_faces"
Cohesion: 0.22
Nodes (6): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed()

### Community 39 - "ThumbnailLoader"
Cohesion: 0.11
Nodes (9): Lazy Thumbnail Loading, GroupList, _Signals, ThumbnailLoader, loader(), many_groups(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_describes_groups_and_shows_their_icons() (+1 more)

### Community 40 - "test_ai.py"
Cohesion: 0.16
Nodes (16): analysis(), fake(), names(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged(), test_photos_are_loaded_ahead_but_only_by_a_few_batches() (+8 more)

### Community 41 - "test_core.py"
Cohesion: 0.15
Nodes (22): build_groups(), fake(), names(), test_byte_identical_files_form_an_exact_group(), test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_group_is_exact_only_when_every_file_has_the_same_known_content(), test_groups_from_real_files() (+14 more)

### Community 43 - "sys"
Cohesion: 0.22
Nodes (3): PyInstaller Packaging (Not Yet Built), main(), test_starting_the_app_shows_the_main_window_and_returns_its_exit_code()

### Community 45 - "load_settings"
Cohesion: 0.36
Nodes (7): load_settings(), save_settings(), settings_path(), test_invalid_settings_values_are_replaced_one_by_one(), test_missing_or_corrupt_settings_fall_back_to_defaults(), test_naming_settings_are_remembered(), test_settings_round_trip()

### Community 47 - "parametrize"
Cohesion: 0.40
Nodes (4): test_images_too_small_to_measure_have_no_sharpness(), test_preprocess_accepts_any_colour_mode_and_shape(), test_scene_window_includes_its_last_second(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.33
Nodes (7): report(), test_cancelled_analysis_is_saved_and_continues_where_it_stopped(), progress(), test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download(), download()

### Community 50 - "ScanProgress"
Cohesion: 0.28
Nodes (3): ScanProgress, test_progress_counts_files_and_is_busy_while_the_total_is_unknown(), test_progress_shows_downloads_larger_than_a_32_bit_number()

### Community 52 - "FolderPicker"
Cohesion: 0.29
Nodes (3): FolderPicker, test_folders_are_added_once_and_can_be_removed(), test_scan_without_a_folder_asks_for_one()

### Community 55 - "template_problem"
Cohesion: 0.33
Nodes (4): template_problem(), test_template_problems(), test_the_number_is_padded_to_fit_the_highest_number(), test_the_photo_keeps_its_mode_where_it_can()

### Community 56 - "SlowScan"
Cohesion: 0.40
Nodes (3): choose_folder(), SlowScan, test_closing_the_window_stops_a_running_scan()

## Knowledge Gaps
- **2 isolated node(s):** `dupimg`, `send2trash`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 293 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `HashedImage` to `analyzer.py`, `HashCache`, `_analyze`, `Review Session State`, `DuplicateGroup`, `ScanSettings`, `test_core.py`, `test_ai.py`, `image_card.py`, `test_ui_window.py`, `test_cli.py`, `pipeline.py`, `test_ui_widgets.py`, `hashed`?**
  _High betweenness centrality (0.107) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `HashedImage` (e.g. with `analyze_images()` and `_batches()`) actually correct?**
  _`HashedImage` has 36 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `send2trash` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `analyzer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0539906103286385 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `main_window.py`, `Thumbnails`, `analyzer.py`, `HashCache`, `Review Session State`, `ThumbnailLoader`, `DuplicateGroup`, `ScanSettings`, `WatermarkTab`, `sys`, `dialogs.py`, `scan`, `ScanProgress`, `FolderPicker`, `test_ui_window.py`, `SlowScan`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `MainWindow` (e.g. with `DuplicateGroup` and `ScanResult`) actually correct?**
  _`MainWindow` has 23 INFERRED edges - model-reasoned connections that need verification._
- **Should `HashCache` be split into smaller, more focused modules?**
  _Cohesion score 0.12615384615384614 - nodes in this community are weakly interconnected._