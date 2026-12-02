# Graph Report - filter-duplicate-img  (2026-12-02)

## Corpus Check
- 71 files · ~40,269 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 1324 nodes · 3394 edges · 76 communities (50 shown, 26 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 466 edges (avg confidence: 0.9)
- Token cost: 94,761 input · 0 output

## Graph Freshness
- Built from commit: `d6f0a606`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- dedupe/tab.py
- analyzer.py
- HashCache
- apply_watermark
- ScanResult
- ScanWorker
- HashedImage
- test_watermark.py
- cli.py
- README.md
- make_picture
- DuplicatesTab
- WatermarkPanel
- _write
- dialogs.py
- test_keeper.py
- AI Photo Analysis Pass
- ReviewSession
- models.py
- MCP Configuration
- Project Metadata
- test_ui_window.py
- test_compare.py
- photo
- settings.py
- fake_raw
- test_ui_widgets.py
- .get
- hamming
- hashed
- decode.py
- test_bursts.py
- Thumbnails
- _analyze
- pipeline.py
- WatermarkTab
- test_ai.py
- DuplicateGroup
- .add_paths
- test_core.py
- ThumbnailLoader
- render.py
- embedding.py
- test_cli.py
- fake_models
- ImageCard
- _SpanLinks
- test_scan_can_be_cancelled_during_the_model_download
- AnchorPicker
- remove_from_groups
- .set_images
- naming.py
- ImageList
- bursts.py
- analyze_images
- ScanResult
- scan
- LabeledSlider
- Photo dedupe — remove duplicate photos, keep the best shot
- numpy
- find_faces
- template_problem
- .closeEvent
- SummaryBar
- ScanProgress
- ExportWorker
- Removal Safety Invariants
- Lazy Thumbnail Loading
- collect_images

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 69 edges
2. `make_picture()` - 47 edges
3. `run_scan()` - 45 edges
4. `DuplicatesTab` - 42 edges
5. `build_groups()` - 41 edges
6. `ScanResult` - 40 edges
7. `HashCache` - 39 edges
8. `ImageFile` - 38 edges
9. `WatermarkTab` - 36 edges
10. `DuplicateGroup` - 35 edges

## Surprising Connections (you probably didn't know these)
- `Decoupled UI Widgets` --rationale_for--> `MainWindow`  [EXTRACTED]
  CLAUDE.md → src/dupimg/ui/main_window.py
- `scene_pairs()` --implements--> `Scene Groups`  [INFERRED]
  src/dupimg/core/ai/scenes.py → CLAUDE.md
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `assess()` --implements--> `AI Better Keeper`  [INFERRED]
  src/dupimg/core/ai/analysis.py → README.md
- `test_failed_exports_are_listed_with_their_reasons()` --uses--> `ExportResult`  [INFERRED]
  tests/test_ui_widgets.py → src/dupimg/core/watermark/export.py

## Import Cycles
- None detected.

## Communities (76 total, 26 thin omitted)

### Community 1 - "analyzer.py"
Cohesion: 0.16
Nodes (10): _analyze_one(), aesthetic(), _aesthetic_head(), _create_landmarker(), exposure(), _face_box(), Faces, grey() (+2 more)

### Community 2 - "HashCache"
Cohesion: 0.15
Nodes (13): HashCache, _HashRecorder, ImageFile, fake(), test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_capture_time_and_thumbnail() (+5 more)

### Community 3 - "apply_watermark"
Cohesion: 0.19
Nodes (15): apply_watermark(), both(), green_box(), red_box(), solid_logo(), test_logo_and_text_each_go_to_their_own_corner(), test_logo_and_text_each_have_their_own_opacity(), test_marks_that_share_an_anchor_stack_logo_above_text() (+7 more)

### Community 4 - "ScanResult"
Cohesion: 0.15
Nodes (22): analysed(), blur_ratios(), blurry_session(), fake(), group_of(), regroup(), session(), shot() (+14 more)

### Community 5 - "ScanWorker"
Cohesion: 0.22
Nodes (6): ScanCancelled, test_scan_can_be_cancelled_while_matching_bursts(), saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_long_scan_saves_its_work_along_the_way()

### Community 6 - "HashedImage"
Cohesion: 0.16
Nodes (13): scores(), _kind(), _make_group(), _max_distance(), _analysed(), rank(), _rank_key(), _sharp_files_first() (+5 more)

### Community 7 - "test_watermark.py"
Cohesion: 0.11
Nodes (22): export_watermarked(), exported(), pool_batch(), scanned(), test_a_failed_save_leaves_no_partial_file(), test_a_template_without_a_number_still_never_overwrites(), test_an_invalid_template_stops_the_export_before_it_starts(), test_an_unreadable_logo_stops_the_export_before_it_starts() (+14 more)

### Community 8 - "cli.py"
Cohesion: 0.18
Nodes (10): main(), _parse_args(), _print_blurry(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download() (+2 more)

### Community 9 - "README.md"
Cohesion: 0.17
Nodes (8): Hash Cache Validation, Offscreen GUI Testing, Perceptual Hash (pHash), Read-Only Command-Line Preview, Exact and Near-Duplicate Detection, Incremental Hash Cache, Similarity Tolerance, Supported Image Formats

### Community 10 - "make_picture"
Cohesion: 0.08
Nodes (15): FullImage, load_full(), UnsupportedForExport, make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any() (+7 more)

### Community 13 - "_write"
Cohesion: 0.16
Nodes (7): _Pool, _render(), _render_in_worker(), _Rendered, _start_worker(), _target(), _write()

### Community 14 - "dialogs.py"
Cohesion: 0.17
Nodes (9): ExportResult, confirm_removal(), show_failed_exports(), show_failed_removals(), _show_file_list(), show_scan_error(), show_skipped(), human_size() (+1 more)

### Community 15 - "test_keeper.py"
Cohesion: 0.22
Nodes (16): assess(), analysis(), names(), photo(), removals(), test_a_flaw_counts_against_a_shot_only_when_the_keeper_does_not_share_it(), test_another_shot_is_suggested_only_from_the_reject_gap(), test_assess_judges_each_photo_against_the_sharpest_one() (+8 more)

### Community 16 - "AI Photo Analysis Pass"
Cohesion: 0.17
Nodes (9): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), LAION Aesthetic Score, MediaPipe Face Analysis, Scene Groups, AI Better Keeper, Offline AI Analysis, Same-Scene Groups (+1 more)

### Community 18 - "models.py"
Cohesion: 0.08
Nodes (19): faces_installed(), download(), missing(), Model, models_dir(), path(), required(), confirm_model_download() (+11 more)

### Community 22 - "test_ui_window.py"
Cohesion: 0.09
Nodes (43): PyInstaller Packaging (Not Yet Built), main(), MainWindow, blurry_scan(), button(), cards(), choose_folder(), marked() (+35 more)

### Community 23 - "test_compare.py"
Cohesion: 0.05
Nodes (13): _columns(), CompareDialog, ComparePane, ZoomView, dialog(), group(), test_a_photo_that_cannot_be_decoded_says_so(), test_close_up_goes_closer_each_time_and_fit_shows_everything() (+5 more)

### Community 24 - "photo"
Cohesion: 0.21
Nodes (14): button(), group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_card_shows_the_file_and_reports_the_choice(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_group_shows_marks_and_only_the_best_file_as_suggested() (+6 more)

### Community 25 - "settings.py"
Cohesion: 0.24
Nodes (4): load_settings(), save_settings(), settings_path(), _upgrade()

### Community 26 - "fake_raw"
Cohesion: 0.15
Nodes (10): as_array(), fake_raw(), postprocess(), jpeg_bytes(), test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_capture_time_keeps_fractions_of_a_second(), test_raw_matches_its_jpeg_whatever_kind_of_preview_it_has(), test_raw_reports_its_upright_sensor_size() (+2 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.15
Nodes (18): WatermarkSettings, panel(), test_a_preset_name_is_used_and_remembered_in_the_settings(), test_each_mark_has_its_own_position_opacity_and_margin(), test_failed_exports_are_listed_with_their_reasons(), test_file_problems_are_listed_with_their_reasons(), test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_group_title_says_why_the_files_match() (+10 more)

### Community 28 - ".get"
Cohesion: 0.15
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "hamming"
Cohesion: 0.13
Nodes (11): _link_by_hash(), BKTree, hamming(), _describe(), perceptual_hash(), test_bktree_handles_no_values_and_repeated_values(), test_bktree_query_matches_brute_force(), test_exif_rotated_image_reports_upright_dimensions() (+3 more)

### Community 30 - "hashed"
Cohesion: 0.12
Nodes (8): hashed(), QuantisedSession, test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 31 - "decode.py"
Cohesion: 0.12
Nodes (6): _fraction(), load_upright(), _raw_preview(), _taken_at(), load_thumbnail(), to_qimage()

### Community 32 - "test_bursts.py"
Cohesion: 0.09
Nodes (22): grey_thumbnail(), forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models(), pair_names(), reframed() (+14 more)

### Community 33 - "Thumbnails"
Cohesion: 0.14
Nodes (7): GroupList, loader(), many_groups(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows(), Thumbnails, view()

### Community 34 - "_analyze"
Cohesion: 0.10
Nodes (15): _analyze(), poll(), _find_files(), _hash_in_pool(), _hash_inline(), burst_progress(), check_cancel(), report() (+7 more)

### Community 35 - "pipeline.py"
Cohesion: 0.11
Nodes (5): Analysis, blur_ratios(), blurry(), reasons(), _relative_sharpness()

### Community 37 - "test_ai.py"
Cohesion: 0.10
Nodes (22): analysis(), fake(), names(), test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_images_too_small_to_measure_have_no_sharpness(), test_keeper_prefers_the_shot_with_open_eyes() (+14 more)

### Community 38 - "DuplicateGroup"
Cohesion: 0.18
Nodes (3): _CardScrollArea, GroupView, _title()

### Community 40 - ".add_paths"
Cohesion: 0.18
Nodes (4): names(), test_dropped_files_and_folders_are_added(), test_images_and_folders_are_added_once_and_the_first_is_previewed(), test_images_can_be_removed_and_cleared()

### Community 41 - "test_core.py"
Cohesion: 0.11
Nodes (29): build_groups(), _link_soft(), run_scan(), names(), test_byte_identical_files_form_an_exact_group(), test_cache_from_an_older_version_is_upgraded_and_its_files_hashed_again(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_folder_with_many_files_reports_progress_while_scanning() (+21 more)

### Community 42 - "ThumbnailLoader"
Cohesion: 0.22
Nodes (3): _Signals, _Task, ThumbnailLoader

### Community 43 - "render.py"
Cohesion: 0.13
Nodes (10): _clip(), _composite(), _faded(), _font(), _layout(), load_logo(), _Mark, _marks() (+2 more)

### Community 45 - "test_cli.py"
Cohesion: 0.10
Nodes (18): default_cache_path(), _open(), _set_aside(), reveal_in_file_manager(), fake_photo(), marked(), run(), test_ai_option_explains_how_to_install_missing_packages() (+10 more)

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.50
Nodes (3): test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download()

### Community 51 - "remove_from_groups"
Cohesion: 0.27
Nodes (5): remove_files(), remove_from_groups(), _trash(), TrashResult, file_problem()

### Community 52 - ".set_images"
Cohesion: 0.16
Nodes (11): ready_to_export(), test_an_invalid_name_blocks_the_export(), test_export_can_be_cancelled_and_locks_the_tab_meanwhile(), slow_export(), test_export_needs_images_a_mark_and_a_folder(), test_export_problems_are_reported(), test_export_writes_every_listed_image_and_remembers_the_settings(), test_selecting_an_image_previews_it() (+3 more)

### Community 53 - "naming.py"
Cohesion: 0.18
Nodes (6): output_suffix(), render_name(), taken_or_modified(), settings_problem(), test_characters_windows_forbids_are_replaced_and_an_empty_name_falls_back(), test_every_name_token_is_filled_in()

### Community 55 - "bursts.py"
Cohesion: 0.22
Nodes (3): burst_pairs(), _Features, shift_similarity()

### Community 56 - "analyze_images"
Cohesion: 0.33
Nodes (3): analyze_images(), _batches(), _decode()

### Community 57 - "ScanResult"
Cohesion: 0.18
Nodes (6): ScanResult, ScanWorker, test_worker_limits_progress_updates_but_always_sends_the_last(), scan(), test_worker_reports_exactly_one_outcome(), record()

### Community 58 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 59 - "LabeledSlider"
Cohesion: 0.10
Nodes (6): installed(), LabeledSlider, ScanSettings, _percent_slider(), test_ai_can_only_be_switched_on_when_its_packages_are_installed(), test_slider_label_follows_the_drag_but_the_value_waits_for_the_release()

### Community 60 - "Photo dedupe — remove duplicate photos, keep the best shot"
Cohesion: 0.20
Nodes (9): 1. Accessing the folder, 2. Environment — PIL + numpy only, 3. Analyse + group photos + build contact sheets (one script), 4. Review the contact sheets visually, 5. Moving files, 5b. Filtering blurry photos → `out focus/`, 6. Cleanup, 7. Report to the user (+1 more)

### Community 61 - "numpy"
Cohesion: 0.24
Nodes (4): embedding_matrix(), scene_pairs(), _normalised(), _pixels()

### Community 62 - "find_faces"
Cohesion: 0.20
Nodes (7): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

### Community 63 - "template_problem"
Cohesion: 0.25
Nodes (6): template_problem(), test_blending_only_under_the_marks_matches_blending_the_whole_photo(), test_settings_problems(), test_template_problems(), test_the_number_is_padded_to_fit_the_highest_number(), test_the_photo_keeps_its_mode_where_it_can()

### Community 67 - "ScanProgress"
Cohesion: 0.32
Nodes (3): ScanProgress, test_progress_counts_files_and_is_busy_while_the_total_is_unknown(), test_progress_shows_downloads_larger_than_a_32_bit_number()

## Knowledge Gaps
- **4 isolated node(s):** `dupimg`, `Lazy Thumbnail Loading`, `send2trash`, `Read-Only Command-Line Preview`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 405 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `HashedImage` to `dedupe/tab.py`, `HashCache`, `ScanResult`, `cli.py`, `test_keeper.py`, `ReviewSession`, `test_ui_window.py`, `test_compare.py`, `photo`, `hamming`, `hashed`, `test_bursts.py`, `_analyze`, `pipeline.py`, `test_ai.py`, `DuplicateGroup`, `test_core.py`, `test_cli.py`, `ImageCard`, `_SpanLinks`, `remove_from_groups`, `bursts.py`, `analyze_images`, `ScanResult`, `numpy`?**
  _High betweenness centrality (0.091) - this node is a cross-community bridge._
- **Are the 34 inferred relationships involving `HashedImage` (e.g. with `remove_files()` and `_trash()`) actually correct?**
  _`HashedImage` has 34 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `Lazy Thumbnail Loading`, `send2trash` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `dedupe/tab.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12258064516129032 - nodes in this community are weakly interconnected._
- **Why does `make_picture()` connect `make_picture` to `test_bursts.py`, `_analyze`, `test_ai.py`, `test_watermark.py`, `test_core.py`, `test_cli.py`, `.set_images`, `test_ui_window.py`, `test_compare.py`, `fake_raw`, `test_ui_widgets.py`, `hamming`, `hashed`, `template_problem`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `run_scan()` (e.g. with `HashCache` and `.commit()`) actually correct?**
  _`run_scan()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `ScanResult` be split into smaller, more focused modules?**
  _Cohesion score 0.14919354838709678 - nodes in this community are weakly interconnected._