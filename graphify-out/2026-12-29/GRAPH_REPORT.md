# Graph Report - filter-duplicate-img  (2026-12-29)

## Corpus Check
- 72 files · ~42,149 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 1402 nodes · 3537 edges · 70 communities (52 shown, 18 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 497 edges (avg confidence: 0.9)
- Token cost: 94,761 input · 0 output

## Graph Freshness
- Built from commit: `e219cf32`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- dedupe/tab.py
- analyzer.py
- HashCache
- test_watermark.py
- ScanResult
- ScanWorker
- HashedImage
- test_watermark.py
- cli.py
- AI Photo Analysis Pass
- make_picture
- DuplicatesTab
- WatermarkPanel
- _write
- dialogs.py
- test_keeper.py
- presets.py
- test_compare.py
- decode.py
- MCP Configuration
- Project Metadata
- test_ui_window.py
- test_compare.py
- photo
- settings.py
- make_picture
- test_ui_widgets.py
- .get
- Analysis
- test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error
- .get
- test_bursts.py
- Thumbnails
- _analyze
- pipeline.py
- WatermarkTab
- test_ai.py
- DuplicateGroup
- button
- test_core.py
- models.py
- render.py
- .embed
- test_cli.py
- fake_models
- ImageCard
- rank
- test_scan_can_be_cancelled_during_the_model_download
- GroupList
- remove_from_groups
- .set_images
- naming.py
- parametrize
- parametrize
- FolderPicker
- ScanWorker
- scan
- LabeledSlider
- Photo dedupe — remove duplicate photos, keep the best shot
- bursts.py
- find_faces
- QuantisedSession
- Lazy Thumbnail Loading

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 69 edges
2. `WatermarkSettings` - 64 edges
3. `make_picture()` - 47 edges
4. `run_scan()` - 45 edges
5. `DuplicatesTab` - 42 edges
6. `build_groups()` - 41 edges
7. `HashCache` - 39 edges
8. `ScanResult` - 39 edges
9. `ImageFile` - 38 edges
10. `WatermarkTab` - 36 edges

## Surprising Connections (you probably didn't know these)
- `Single-Process AI Inference` --references--> `FaceFinder`  [EXTRACTED]
  CLAUDE.md → src/dupimg/core/ai/quality.py
- `FaceFinder` --implements--> `MediaPipe Face Analysis`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `Decoupled UI Widgets` --rationale_for--> `MainWindow`  [EXTRACTED]
  CLAUDE.md → src/dupimg/ui/main_window.py
- `scene_pairs()` --implements--> `Scene Groups`  [INFERRED]
  src/dupimg/core/ai/scenes.py → CLAUDE.md
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md

## Import Cycles
- None detected.

## Communities (70 total, 18 thin omitted)

### Community 0 - "dedupe/tab.py"
Cohesion: 0.10
Nodes (3): _Signals, ThumbnailLoader, reveal_in_file_manager()

### Community 1 - "analyzer.py"
Cohesion: 0.09
Nodes (15): analyze_images(), _analyze_one(), _batches(), _decode(), Embedder, aesthetic(), _aesthetic_head(), _create_landmarker() (+7 more)

### Community 2 - "HashCache"
Cohesion: 0.32
Nodes (7): HashCache, test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_capture_time_and_thumbnail(), test_cache_keeps_every_bit_of_a_64_bit_hash(), test_locked_cache_is_reported_and_left_in_place()

### Community 3 - "test_watermark.py"
Cohesion: 0.10
Nodes (28): apply_watermark(), both(), exported(), green_box(), pool_batch(), red_box(), solid_logo(), test_blending_only_under_the_marks_matches_blending_the_whole_photo() (+20 more)

### Community 4 - "ScanResult"
Cohesion: 0.10
Nodes (28): ScanResult, ReviewSession, test_review_groups_bursts_unless_switched_off(), analysed(), blur_ratios(), blurry_session(), fake(), group_of() (+20 more)

### Community 5 - "ScanWorker"
Cohesion: 0.13
Nodes (13): run_scan(), ScanCancelled, test_scan_can_be_cancelled_while_matching_bursts(), saved_hashes(), test_cache_from_an_older_version_is_upgraded_and_its_files_hashed_again(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_folder_with_many_files_reports_progress_while_scanning() (+5 more)

### Community 6 - "HashedImage"
Cohesion: 0.09
Nodes (17): blurry_group(), _kind(), _link_by_hash(), _make_group(), _max_distance(), _SpanLinks, _analysed(), _rank_key() (+9 more)

### Community 7 - "test_watermark.py"
Cohesion: 0.18
Nodes (21): export_watermarked(), _start_worker(), settings_problem(), WatermarkSettings, scanned(), test_a_failed_save_leaves_no_partial_file(), test_a_template_without_a_number_still_never_overwrites(), test_an_invalid_template_stops_the_export_before_it_starts() (+13 more)

### Community 8 - "cli.py"
Cohesion: 0.21
Nodes (9): main(), _parse_args(), _print_blurry(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download() (+1 more)

### Community 9 - "AI Photo Analysis Pass"
Cohesion: 0.09
Nodes (18): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), Hash Cache Validation, LAION Aesthetic Score, MediaPipe Face Analysis, Offscreen GUI Testing, Perceptual Hash (pHash), Scene Groups (+10 more)

### Community 10 - "make_picture"
Cohesion: 0.14
Nodes (7): load_full(), UnsupportedForExport, make_camera_mpo(), test_load_full_develops_raw_files_as_jpeg(), test_load_full_is_upright_full_size_with_orientation_reset(), test_load_full_reads_the_main_image_of_a_multi_picture_jpeg(), test_load_full_refuses_animations()

### Community 11 - "DuplicatesTab"
Cohesion: 0.08
Nodes (4): ScanProgress, SummaryBar, DuplicatesTab, _wait_cursor()

### Community 12 - "WatermarkPanel"
Cohesion: 0.06
Nodes (6): template_problem(), show_preset_error(), AnchorPicker, LogoPicker, WatermarkPanel, test_template_problems()

### Community 13 - "_write"
Cohesion: 0.14
Nodes (9): collect_images(), _Pool, _render(), _render_in_worker(), _Rendered, _target(), _write(), test_collect_images_includes_every_image_under_a_folder() (+1 more)

### Community 14 - "dialogs.py"
Cohesion: 0.13
Nodes (11): ExportResult, confirm_model_download(), confirm_removal(), show_export_error(), show_failed_exports(), show_failed_removals(), _show_file_list(), show_scan_error() (+3 more)

### Community 15 - "test_keeper.py"
Cohesion: 0.18
Nodes (16): assess(), analysis(), names(), photo(), removals(), test_a_flaw_counts_against_a_shot_only_when_the_keeper_does_not_share_it(), test_another_shot_is_suggested_only_from_the_reject_gap(), test_assess_judges_each_photo_against_the_sharpest_one() (+8 more)

### Community 16 - "presets.py"
Cohesion: 0.10
Nodes (16): logo_file(), LogoPreset, _logos_in(), presets(), presets_dir(), remove_preset(), save_preset(), load_logo() (+8 more)

### Community 17 - "test_compare.py"
Cohesion: 0.15
Nodes (7): dialog(), test_close_up_goes_closer_each_time_and_fit_shows_everything(), test_grid_is_roughly_square(), test_zoom_stays_between_fitting_and_the_limit(), test_zooming_one_photo_zooms_every_photo_to_the_same_spot(), views(), wheel()

### Community 18 - "decode.py"
Cohesion: 0.06
Nodes (15): _fraction(), FullImage, load_upright(), _raw_preview(), _taken_at(), _describe(), files(), model() (+7 more)

### Community 22 - "test_ui_window.py"
Cohesion: 0.07
Nodes (43): PyInstaller Packaging (Not Yet Built), main(), MainWindow, blurry_scan(), button(), cards(), choose_folder(), marked() (+35 more)

### Community 23 - "test_compare.py"
Cohesion: 0.09
Nodes (4): _columns(), CompareDialog, ComparePane, ZoomView

### Community 24 - "photo"
Cohesion: 0.29
Nodes (11): group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_card_shows_the_file_and_reports_the_choice(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_group_shows_marks_and_only_the_best_file_as_suggested(), test_list_describes_groups_and_shows_their_icons() (+3 more)

### Community 25 - "settings.py"
Cohesion: 0.36
Nodes (4): load_settings(), save_settings(), settings_path(), _upgrade()

### Community 26 - "make_picture"
Cohesion: 0.09
Nodes (20): perceptual_hash(), make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), as_array(), fake_raw() (+12 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.06
Nodes (17): panel(), test_a_preset_name_is_used_and_remembered_in_the_settings(), test_ai_can_only_be_switched_on_when_its_packages_are_installed(), test_each_mark_has_its_own_position_opacity_and_margin(), test_failed_exports_are_listed_with_their_reasons(), test_file_problems_are_listed_with_their_reasons(), test_opening_the_logo_list_shows_icons_even_with_an_unreadable_preset(), test_progress_counts_files_and_is_busy_while_the_total_is_unknown() (+9 more)

### Community 28 - ".get"
Cohesion: 0.16
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "Analysis"
Cohesion: 0.18
Nodes (7): Analysis, blur_ratios(), blurry(), reasons(), _relative_sharpness(), scores(), _split_analysed()

### Community 31 - ".get"
Cohesion: 0.15
Nodes (3): load_thumbnail(), _Task, to_qimage()

### Community 32 - "test_bursts.py"
Cohesion: 0.21
Nodes (17): grey_thumbnail(), pair_names(), reframed(), shot(), test_a_shot_that_differs_from_the_last_one_still_joins_the_burst_through_earlier_shots(), test_bursts_form_their_own_kind_of_group_and_keep_every_shot_without_ai(), test_cli_shows_bursts_unless_asked_not_to(), test_different_scenes_do_not_match() (+9 more)

### Community 33 - "Thumbnails"
Cohesion: 0.22
Nodes (7): loader(), many_groups(), tab(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows(), Thumbnails, view()

### Community 34 - "_analyze"
Cohesion: 0.11
Nodes (13): _analyze(), poll(), _find_files(), _hash_in_pool(), _hash_inline(), _HashRecorder, burst_progress(), check_cancel() (+5 more)

### Community 35 - "pipeline.py"
Cohesion: 0.17
Nodes (4): ImageFile, group(), test_a_photo_that_cannot_be_decoded_says_so(), test_single_files_go_to_the_recycle_bin_unless_they_changed()

### Community 36 - "WatermarkTab"
Cohesion: 0.06
Nodes (3): ExportWorker, ImageList, WatermarkTab

### Community 37 - "test_ai.py"
Cohesion: 0.10
Nodes (23): analysis(), fake(), hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_cancelled_analysis_is_saved_and_continues_where_it_stopped() (+15 more)

### Community 38 - "DuplicateGroup"
Cohesion: 0.14
Nodes (4): _CardScrollArea, GroupView, _title(), verdicts()

### Community 40 - "button"
Cohesion: 0.12
Nodes (17): button(), logo_names(), names(), pick_logo(), preset_buttons(), test_a_chosen_logo_can_be_saved_as_a_preset_and_removed(), test_a_preset_that_cannot_be_saved_or_removed_is_reported(), test_dropped_files_and_folders_are_added() (+9 more)

### Community 41 - "test_core.py"
Cohesion: 0.12
Nodes (23): build_groups(), _link_soft(), fake(), names(), test_byte_identical_files_form_an_exact_group(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_default_cache_is_under_localappdata_or_else_the_home_folder(), test_group_is_exact_only_when_every_file_has_the_same_known_content() (+15 more)

### Community 42 - "models.py"
Cohesion: 0.33
Nodes (7): faces_installed(), download(), missing(), Model, models_dir(), path(), required()

### Community 43 - "render.py"
Cohesion: 0.13
Nodes (9): _clip(), _composite(), _faded(), _font(), _layout(), _Mark, _marks(), _place() (+1 more)

### Community 45 - "test_cli.py"
Cohesion: 0.06
Nodes (21): default_cache_path(), _open(), _set_aside(), forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models() (+13 more)

### Community 48 - "rank"
Cohesion: 0.25
Nodes (9): rank(), names(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged(), test_raw_stays_ahead_of_its_own_jpeg_when_their_shot_wins(), test_real_model_scores_do_not_depend_on_order_or_batch(), test_real_models_score_a_blurred_copy_lower(), test_same_scene_suggestions_keep_good_shots_and_drop_flawed_ones() (+1 more)

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.50
Nodes (3): test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download()

### Community 51 - "remove_from_groups"
Cohesion: 0.30
Nodes (5): remove_files(), remove_from_groups(), _trash(), TrashResult, file_problem()

### Community 52 - ".set_images"
Cohesion: 0.27
Nodes (8): ready_to_export(), test_an_invalid_name_blocks_the_export(), test_export_can_be_cancelled_and_locks_the_tab_meanwhile(), slow_export(), test_export_problems_are_reported(), test_export_writes_every_listed_image_and_remembers_the_settings(), test_the_tab_exports_with_the_chosen_names(), wait_for_export()

### Community 53 - "naming.py"
Cohesion: 0.21
Nodes (5): output_suffix(), render_name(), taken_or_modified(), test_characters_windows_forbids_are_replaced_and_an_empty_name_falls_back(), test_every_name_token_is_filled_in()

### Community 54 - "parametrize"
Cohesion: 0.29
Nodes (5): test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_capture_time_keeps_fractions_of_a_second(), test_remove_notices_a_replacement_of_exactly_the_same_size(), test_worker_count_fits_the_computer_and_the_windows_limit(), __init__()

### Community 55 - "parametrize"
Cohesion: 0.29
Nodes (5): test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_group_title_says_why_the_files_match(), test_model_download_states_its_size_and_folder(), test_removal_states_what_will_happen_and_defaults_to_cancel(), test_worker_reports_exactly_one_outcome()

### Community 58 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 59 - "LabeledSlider"
Cohesion: 0.09
Nodes (4): installed(), LabeledSlider, ScanSettings, _percent_slider()

### Community 60 - "Photo dedupe — remove duplicate photos, keep the best shot"
Cohesion: 0.20
Nodes (9): 1. Accessing the folder, 2. Environment — PIL + numpy only, 3. Analyse + group photos + build contact sheets (one script), 4. Review the contact sheets visually, 5. Moving files, 5b. Filtering blurry photos → `out focus/`, 6. Cleanup, 7. Report to the user (+1 more)

### Community 61 - "bursts.py"
Cohesion: 0.12
Nodes (7): embedding_matrix(), scene_pairs(), burst_pairs(), _Features, _normalised(), _pixels(), shift_similarity()

### Community 62 - "find_faces"
Cohesion: 0.20
Nodes (7): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

## Knowledge Gaps
- **4 isolated node(s):** `dupimg`, `send2trash`, `Lazy Thumbnail Loading`, `Read-Only Command-Line Preview`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 434 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `DuplicatesTab` connect `DuplicatesTab` to `dedupe/tab.py`, `ScanResult`, `cli.py`, `dialogs.py`, `test_ui_window.py`, `test_compare.py`, `WatermarkTab`, `DuplicateGroup`, `GroupList`, `FolderPicker`, `ScanWorker`, `LabeledSlider`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Are the 34 inferred relationships involving `HashedImage` (e.g. with `remove_files()` and `_trash()`) actually correct?**
  _`HashedImage` has 34 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `send2trash`, `Lazy Thumbnail Loading` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `dedupe/tab.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10359408033826638 - nodes in this community are weakly interconnected._
- **Why does `HashedImage` connect `HashedImage` to `dedupe/tab.py`, `analyzer.py`, `HashCache`, `ScanResult`, `cli.py`, `test_keeper.py`, `test_ui_window.py`, `photo`, `Analysis`, `test_bursts.py`, `_analyze`, `pipeline.py`, `test_ai.py`, `DuplicateGroup`, `test_core.py`, `test_cli.py`, `ImageCard`, `rank`, `remove_from_groups`, `bursts.py`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Are the 47 inferred relationships involving `WatermarkSettings` (e.g. with `apply_watermark()` and `_marks()`) actually correct?**
  _`WatermarkSettings` has 47 INFERRED edges - model-reasoned connections that need verification._
- **Should `analyzer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08780487804878048 - nodes in this community are weakly interconnected._