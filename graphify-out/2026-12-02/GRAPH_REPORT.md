# Graph Report - filter-duplicate-img  (2026-12-02)

## Corpus Check
- 71 files · ~38,877 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .stackdump 5, (none) 2, .iml 1)

## Summary
- 1279 nodes · 3338 edges · 71 communities (48 shown, 23 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 495 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `390e99b0`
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
- WatermarkTab
- DuplicatesTab
- WatermarkPanel
- panel.py
- dialogs.py
- image_card.py
- AI Photo Analysis Pass
- ReviewSession
- test_models.py
- MCP Configuration
- Project Metadata
- test_ui_window.py
- test_compare.py
- test_cli.py
- export.py
- make_picture
- test_ui_widgets.py
- .get
- scan
- hashed
- decode.py
- test_bursts.py
- Thumbnails
- pipeline.py
- models.py
- test_ai.py
- DuplicateGroup
- test_ai.py
- test_core.py
- .show_group
- render.py
- ai/__init__.py
- ThumbnailLoader
- fake_models
- ImageCard
- QuantisedSession
- test_scan_can_be_cancelled_during_the_model_download
- FolderPicker
- remove_from_groups
- .set_images
- test_keeper.py
- ImageList
- bursts.py
- analyzer.py
- Path
- Analysis
- LabeledSlider
- Photo dedupe — remove duplicate photos, keep the best shot
- scenes.py
- SummaryBar
- collect_images
- test_worker_count_fits_the_computer_and_the_windows_limit
- ScanProgress
- Lazy Thumbnail Loading

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 70 edges
2. `WatermarkSettings` - 50 edges
3. `run_scan()` - 45 edges
4. `make_picture()` - 45 edges
5. `DuplicatesTab` - 43 edges
6. `build_groups()` - 41 edges
7. `HashCache` - 40 edges
8. `ScanResult` - 40 edges
9. `ImageFile` - 38 edges
10. `WatermarkTab` - 36 edges

## Surprising Connections (you probably didn't know these)
- `assess()` --implements--> `AI Better Keeper`  [INFERRED]
  src/dupimg/core/ai/analysis.py → README.md
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `Single-Process AI Inference` --references--> `FaceFinder`  [EXTRACTED]
  CLAUDE.md → src/dupimg/core/ai/quality.py
- `FaceFinder` --implements--> `MediaPipe Face Analysis`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `scene_pairs()` --implements--> `Scene Groups`  [INFERRED]
  src/dupimg/core/ai/scenes.py → CLAUDE.md

## Import Cycles
- None detected.

## Communities (71 total, 23 thin omitted)

### Community 1 - "analyzer.py"
Cohesion: 0.18
Nodes (8): aesthetic(), _aesthetic_head(), _create_landmarker(), _face_box(), Faces, grey(), _laplacian_variance(), sharpness()

### Community 2 - "HashCache"
Cohesion: 0.17
Nodes (10): HashCache, _HashRecorder, ImageFile, test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_capture_time_and_thumbnail() (+2 more)

### Community 3 - "apply_watermark"
Cohesion: 0.21
Nodes (13): both(), green_box(), red_box(), solid_logo(), test_logo_and_text_each_go_to_their_own_corner(), test_logo_and_text_each_have_their_own_opacity(), test_marks_that_share_an_anchor_stack_logo_above_text(), test_opacity_blends_the_mark_with_the_photo() (+5 more)

### Community 4 - "ScanResult"
Cohesion: 0.13
Nodes (22): analysed(), blur_ratios(), blurry_session(), fake(), group_of(), regroup(), session(), shot() (+14 more)

### Community 5 - "ScanWorker"
Cohesion: 0.13
Nodes (7): ScanCancelled, ScanWorker, test_scan_can_be_cancelled_while_matching_bursts(), saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_long_scan_saves_its_work_along_the_way()

### Community 6 - "HashedImage"
Cohesion: 0.08
Nodes (17): _kind(), _link_by_hash(), _link_soft(), _make_group(), _max_distance(), _SpanLinks, _analysed(), _rank_key() (+9 more)

### Community 7 - "test_watermark.py"
Cohesion: 0.16
Nodes (23): export_watermarked(), WatermarkSettings, scanned(), test_a_failed_save_leaves_no_partial_file(), test_a_template_without_a_number_still_never_overwrites(), test_an_invalid_template_stops_the_export_before_it_starts(), test_an_unreadable_logo_stops_the_export_before_it_starts(), test_changed_and_broken_files_fail_without_stopping_the_rest() (+15 more)

### Community 8 - "cli.py"
Cohesion: 0.19
Nodes (11): main(), _parse_args(), _print_blurry(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download() (+3 more)

### Community 9 - "README.md"
Cohesion: 0.13
Nodes (10): Hash Cache Validation, Offscreen GUI Testing, Perceptual Hash (pHash), send2trash, Read-Only Command-Line Preview, Exact and Near-Duplicate Detection, Incremental Hash Cache, Duplicate Review Workflow (+2 more)

### Community 10 - "WatermarkTab"
Cohesion: 0.16
Nodes (3): WatermarkTab, tab(), test_dropped_files_and_folders_are_added()

### Community 12 - "WatermarkPanel"
Cohesion: 0.07
Nodes (5): load_thumbnail(), _Task, to_qimage(), AnchorPicker, WatermarkPanel

### Community 13 - "panel.py"
Cohesion: 0.11
Nodes (11): _export_one(), _target(), output_suffix(), render_name(), taken_or_modified(), template_problem(), settings_problem(), test_characters_windows_forbids_are_replaced_and_an_empty_name_falls_back() (+3 more)

### Community 14 - "dialogs.py"
Cohesion: 0.24
Nodes (8): confirm_removal(), show_export_error(), show_failed_exports(), show_failed_removals(), _show_file_list(), show_scan_error(), show_skipped(), plural()

### Community 16 - "AI Photo Analysis Pass"
Cohesion: 0.24
Nodes (8): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), LAION Aesthetic Score, MediaPipe Face Analysis, Scene Groups, AI Better Keeper, Offline AI Analysis, Same-Scene Groups

### Community 18 - "test_models.py"
Cohesion: 0.14
Nodes (9): files(), model(), Response, server(), test_ai_needs_numpy_and_onnxruntime_but_faces_are_optional(), test_cancelled_download_keeps_the_existing_model_and_leaves_no_partial_file(), test_download_installs_every_model_and_reports_total_progress(), test_failed_checksum_keeps_the_existing_model() (+1 more)

### Community 22 - "test_ui_window.py"
Cohesion: 0.08
Nodes (44): PyInstaller Packaging (Not Yet Built), main(), MainWindow, blurry_scan(), button(), cards(), choose_folder(), marked() (+36 more)

### Community 23 - "test_compare.py"
Cohesion: 0.06
Nodes (14): _columns(), CompareDialog, ComparePane, ZoomView, dialog(), group(), test_a_photo_that_cannot_be_decoded_says_so(), test_close_up_goes_closer_each_time_and_fit_shows_everything() (+6 more)

### Community 24 - "test_cli.py"
Cohesion: 0.06
Nodes (25): default_cache_path(), _open(), _set_aside(), ScanResult, forbid(), isolate_from_this_computer(), library(), no_desktop() (+17 more)

### Community 25 - "export.py"
Cohesion: 0.14
Nodes (5): load_settings(), save_settings(), settings_path(), _upgrade(), ExportWorker

### Community 26 - "make_picture"
Cohesion: 0.08
Nodes (23): perceptual_hash(), make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), as_array(), fake_raw() (+15 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.12
Nodes (18): panel(), test_a_preset_name_is_used_and_remembered_in_the_settings(), test_each_mark_has_its_own_position_opacity_and_margin(), test_failed_exports_are_listed_with_their_reasons(), test_file_problems_are_listed_with_their_reasons(), test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_group_title_says_why_the_files_match(), test_model_download_states_its_size_and_folder() (+10 more)

### Community 28 - ".get"
Cohesion: 0.15
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 30 - "hashed"
Cohesion: 0.17
Nodes (7): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 31 - "decode.py"
Cohesion: 0.09
Nodes (10): _fraction(), FullImage, load_full(), load_upright(), _raw_preview(), _taken_at(), UnsupportedForExport, test_load_full_develops_raw_files_as_jpeg() (+2 more)

### Community 32 - "test_bursts.py"
Cohesion: 0.16
Nodes (19): _describe(), grey_thumbnail(), pair_names(), reframed(), shot(), test_a_shot_that_differs_from_the_last_one_still_joins_the_burst_through_earlier_shots(), test_bursts_form_their_own_kind_of_group_and_keep_every_shot_without_ai(), test_cli_shows_bursts_unless_asked_not_to() (+11 more)

### Community 33 - "Thumbnails"
Cohesion: 0.20
Nodes (6): loader(), many_groups(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows(), Thumbnails, view()

### Community 34 - "pipeline.py"
Cohesion: 0.09
Nodes (20): _analyze(), poll(), _find_files(), _hash_in_pool(), _hash_inline(), run_scan(), burst_progress(), check_cancel() (+12 more)

### Community 36 - "models.py"
Cohesion: 0.31
Nodes (8): faces_installed(), download(), missing(), Model, models_dir(), path(), required(), confirm_model_download()

### Community 37 - "test_ai.py"
Cohesion: 0.11
Nodes (14): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_images_too_small_to_measure_have_no_sharpness(), test_photos_are_loaded_ahead_but_only_by_a_few_batches() (+6 more)

### Community 38 - "DuplicateGroup"
Cohesion: 0.17
Nodes (4): _CardScrollArea, GroupView, _title(), test_group_shows_marks_and_only_the_best_file_as_suggested()

### Community 40 - "test_ai.py"
Cohesion: 0.19
Nodes (14): rank(), fake(), names(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged(), test_raw_stays_ahead_of_its_own_jpeg_when_their_shot_wins(), test_real_model_scores_do_not_depend_on_order_or_batch() (+6 more)

### Community 41 - "test_core.py"
Cohesion: 0.14
Nodes (22): build_groups(), fake(), names(), test_byte_identical_files_form_an_exact_group(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_group_is_exact_only_when_every_file_has_the_same_known_content(), test_groups_from_real_files(), test_groups_sorted_by_reclaimable_space() (+14 more)

### Community 42 - ".show_group"
Cohesion: 0.22
Nodes (12): button(), group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_list_describes_groups_and_shows_their_icons(), test_mouse_wheel_scrolls_the_way_that_is_useful() (+4 more)

### Community 43 - "render.py"
Cohesion: 0.15
Nodes (9): apply_watermark(), _composite(), _faded(), _font(), load_logo(), _Mark, _marks(), _place() (+1 more)

### Community 45 - "ThumbnailLoader"
Cohesion: 0.20
Nodes (3): _Signals, ThumbnailLoader, GroupList

### Community 47 - "ImageCard"
Cohesion: 0.29
Nodes (3): ImageCard, _Thumbnail, test_card_shows_the_file_and_reports_the_choice()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.40
Nodes (6): test_cancelled_analysis_is_saved_and_continues_where_it_stopped(), progress(), test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download(), download()

### Community 51 - "remove_from_groups"
Cohesion: 0.31
Nodes (5): remove_files(), remove_from_groups(), _trash(), TrashResult, file_problem()

### Community 52 - ".set_images"
Cohesion: 0.15
Nodes (12): ExportResult, ready_to_export(), test_an_invalid_name_blocks_the_export(), test_export_can_be_cancelled_and_locks_the_tab_meanwhile(), slow_export(), test_export_needs_images_a_mark_and_a_folder(), test_export_problems_are_reported(), test_export_writes_every_listed_image_and_remembers_the_settings() (+4 more)

### Community 53 - "test_keeper.py"
Cohesion: 0.22
Nodes (16): assess(), analysis(), names(), photo(), removals(), test_a_flaw_counts_against_a_shot_only_when_the_keeper_does_not_share_it(), test_another_shot_is_suggested_only_from_the_reject_gap(), test_assess_judges_each_photo_against_the_sharpest_one() (+8 more)

### Community 55 - "bursts.py"
Cohesion: 0.15
Nodes (5): burst_pairs(), _Features, _normalised(), _pixels(), shift_similarity()

### Community 56 - "analyzer.py"
Cohesion: 0.16
Nodes (6): analyze_images(), _analyze_one(), _batches(), _decode(), exposure(), FaceFinder

### Community 57 - "Path"
Cohesion: 0.29
Nodes (3): names(), test_images_and_folders_are_added_once_and_the_first_is_previewed(), test_images_can_be_removed_and_cleared()

### Community 58 - "Analysis"
Cohesion: 0.24
Nodes (8): Analysis, blur_ratios(), blurry(), reasons(), _relative_sharpness(), scores(), analysis(), test_scores_penalise_blur_closed_eyes_and_clipping()

### Community 59 - "LabeledSlider"
Cohesion: 0.10
Nodes (6): installed(), LabeledSlider, ScanSettings, _percent_slider(), test_ai_can_only_be_switched_on_when_its_packages_are_installed(), test_slider_label_follows_the_drag_but_the_value_waits_for_the_release()

### Community 60 - "Photo dedupe — remove duplicate photos, keep the best shot"
Cohesion: 0.20
Nodes (9): 1. Accessing the folder, 2. Environment — PIL + numpy only, 3. Analyse + group photos + build contact sheets (one script), 4. Review the contact sheets visually, 5. Moving files, 5b. Filtering blurry photos → `out focus/`, 6. Cleanup, 7. Report to the user (+1 more)

### Community 67 - "ScanProgress"
Cohesion: 0.38
Nodes (3): ScanProgress, test_progress_counts_files_and_is_busy_while_the_total_is_unknown(), test_progress_shows_downloads_larger_than_a_32_bit_number()

## Knowledge Gaps
- **4 isolated node(s):** `dupimg`, `Lazy Thumbnail Loading`, `send2trash`, `Read-Only Command-Line Preview`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 381 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `HashedImage` to `HashCache`, `ScanResult`, `cli.py`, `image_card.py`, `ReviewSession`, `test_ui_window.py`, `test_compare.py`, `test_cli.py`, `hashed`, `test_bursts.py`, `pipeline.py`, `pipeline.py`, `DuplicateGroup`, `test_ai.py`, `test_core.py`, `.show_group`, `ImageCard`, `remove_from_groups`, `test_keeper.py`, `bursts.py`, `analyzer.py`, `Analysis`, `scenes.py`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **Are the 48 inferred relationships involving `HashedImage` (e.g. with `analyze_images()` and `_batches()`) actually correct?**
  _`HashedImage` has 48 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `Lazy Thumbnail Loading`, `send2trash` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `dedupe/tab.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11742424242424243 - nodes in this community are weakly interconnected._
- **Why does `CompareDialog` connect `test_compare.py` to `dedupe/tab.py`, `ScanWorker`, `cli.py`, `DuplicatesTab`, `ThumbnailLoader`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Are the 38 inferred relationships involving `WatermarkSettings` (e.g. with `_export_one()` and `export_watermarked()`) actually correct?**
  _`WatermarkSettings` has 38 INFERRED edges - model-reasoned connections that need verification._
- **Should `ScanResult` be split into smaller, more focused modules?**
  _Cohesion score 0.13277310924369748 - nodes in this community are weakly interconnected._