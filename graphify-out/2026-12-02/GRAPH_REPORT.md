# Graph Report - filter-duplicate-img  (2026-12-02)

## Corpus Check
- 71 files · ~39,056 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 1290 nodes · 3338 edges · 77 communities (54 shown, 23 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 478 edges (avg confidence: 0.9)
- Token cost: 94,761 input · 0 output

## Graph Freshness
- Built from commit: `dcd88851`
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
- test_compare.py
- DuplicatesTab
- WatermarkPanel
- _export_one
- dialogs.py
- _HashRecorder
- AI Photo Analysis Pass
- ReviewSession
- test_models.py
- MCP Configuration
- Project Metadata
- test_ui_window.py
- test_compare.py
- conftest.py
- settings.py
- make_picture
- test_ui_widgets.py
- .get
- perceptual_hash
- hashed
- decode.py
- test_bursts.py
- Thumbnails
- _analyze
- pipeline.py
- models.py
- test_ai.py
- DuplicateGroup
- test_ai.py
- test_core.py
- load_thumbnail
- render.py
- .embed
- default_cache_path
- fake_models
- ImageCard
- QuantisedSession
- test_scan_can_be_cancelled_during_the_model_download
- FolderPicker
- remove_from_groups
- WatermarkTab
- naming.py
- FaceFinder
- bursts.py
- analyzer.py
- ScanWorker
- Analysis
- LabeledSlider
- Photo dedupe — remove duplicate photos, keep the best shot
- scenes.py
- find_faces
- test_watermark.py
- parametrize
- ScanProgress
- Response
- _normalised
- Lazy Thumbnail Loading
- Landmarker
- parametrize
- test_cancelled_analysis_is_saved_and_continues_where_it_stopped
- test_photos_are_loaded_ahead_but_only_by_a_few_batches

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 69 edges
2. `WatermarkSettings` - 51 edges
3. `make_picture()` - 46 edges
4. `run_scan()` - 45 edges
5. `DuplicatesTab` - 42 edges
6. `build_groups()` - 41 edges
7. `ScanResult` - 40 edges
8. `HashCache` - 39 edges
9. `ImageFile` - 37 edges
10. `WatermarkTab` - 36 edges

## Surprising Connections (you probably didn't know these)
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `Single-Process AI Inference` --references--> `FaceFinder`  [EXTRACTED]
  CLAUDE.md → src/dupimg/core/ai/quality.py
- `FaceFinder` --implements--> `MediaPipe Face Analysis`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `scene_pairs()` --implements--> `Scene Groups`  [INFERRED]
  src/dupimg/core/ai/scenes.py → CLAUDE.md
- `Decoupled UI Widgets` --rationale_for--> `MainWindow`  [EXTRACTED]
  CLAUDE.md → src/dupimg/ui/main_window.py

## Import Cycles
- None detected.

## Communities (77 total, 23 thin omitted)

### Community 0 - "dedupe/tab.py"
Cohesion: 0.11
Nodes (6): confirm_removal(), _Signals, ThumbnailLoader, human_size(), plural(), test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes()

### Community 1 - "analyzer.py"
Cohesion: 0.25
Nodes (7): _analyze_one(), aesthetic(), _aesthetic_head(), exposure(), grey(), _laplacian_variance(), sharpness()

### Community 2 - "HashCache"
Cohesion: 0.17
Nodes (14): HashCache, test_scan_with_analysis_attaches_results_and_caches_them(), fake(), test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_capture_time_and_thumbnail(), test_cache_keeps_every_bit_of_a_64_bit_hash() (+6 more)

### Community 3 - "apply_watermark"
Cohesion: 0.19
Nodes (16): apply_watermark(), both(), green_box(), red_box(), solid_logo(), test_logo_and_text_each_go_to_their_own_corner(), test_logo_and_text_each_have_their_own_opacity(), test_marks_that_share_an_anchor_stack_logo_above_text() (+8 more)

### Community 4 - "ScanResult"
Cohesion: 0.13
Nodes (22): analysed(), blur_ratios(), blurry_session(), fake(), group_of(), regroup(), session(), shot() (+14 more)

### Community 5 - "ScanWorker"
Cohesion: 0.22
Nodes (6): ScanCancelled, test_scan_can_be_cancelled_while_matching_bursts(), saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_long_scan_saves_its_work_along_the_way()

### Community 6 - "HashedImage"
Cohesion: 0.06
Nodes (34): assess(), _kind(), _link_by_hash(), _link_soft(), _make_group(), _max_distance(), _SpanLinks, _analysed() (+26 more)

### Community 7 - "test_watermark.py"
Cohesion: 0.20
Nodes (18): export_watermarked(), settings_problem(), WatermarkSettings, scanned(), test_a_failed_save_leaves_no_partial_file(), test_a_template_without_a_number_still_never_overwrites(), test_an_invalid_template_stops_the_export_before_it_starts(), test_an_unreadable_logo_stops_the_export_before_it_starts() (+10 more)

### Community 8 - "cli.py"
Cohesion: 0.18
Nodes (8): main(), _parse_args(), _print_blurry(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download()

### Community 9 - "README.md"
Cohesion: 0.13
Nodes (10): Hash Cache Validation, Offscreen GUI Testing, Perceptual Hash (pHash), send2trash, Read-Only Command-Line Preview, Exact and Near-Duplicate Detection, Incremental Hash Cache, Duplicate Review Workflow (+2 more)

### Community 10 - "test_compare.py"
Cohesion: 0.13
Nodes (8): dialog(), group(), test_close_up_goes_closer_each_time_and_fit_shows_everything(), test_grid_is_roughly_square(), test_zoom_stays_between_fitting_and_the_limit(), test_zooming_one_photo_zooms_every_photo_to_the_same_spot(), views(), wheel()

### Community 13 - "_export_one"
Cohesion: 0.22
Nodes (6): _export_one(), _target(), render_name(), test_characters_windows_forbids_are_replaced_and_an_empty_name_falls_back(), test_every_name_token_is_filled_in(), test_the_number_is_padded_to_fit_the_highest_number()

### Community 14 - "dialogs.py"
Cohesion: 0.26
Nodes (5): confirm_model_download(), show_failed_removals(), _show_file_list(), show_scan_error(), show_skipped()

### Community 15 - "_HashRecorder"
Cohesion: 0.19
Nodes (5): _hash_in_pool(), _hash_inline(), _HashRecorder, _split_cached(), hash_file()

### Community 16 - "AI Photo Analysis Pass"
Cohesion: 0.24
Nodes (8): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), LAION Aesthetic Score, MediaPipe Face Analysis, Scene Groups, AI Better Keeper, Offline AI Analysis, Same-Scene Groups

### Community 17 - "ReviewSession"
Cohesion: 0.14
Nodes (3): ReviewSession, SummaryBar, test_skipped_button_is_hidden_again_when_no_file_was_skipped()

### Community 18 - "test_models.py"
Cohesion: 0.23
Nodes (7): files(), model(), test_ai_needs_numpy_and_onnxruntime_but_faces_are_optional(), test_cancelled_download_keeps_the_existing_model_and_leaves_no_partial_file(), test_download_installs_every_model_and_reports_total_progress(), test_failed_checksum_keeps_the_existing_model(), test_lost_connection_keeps_finished_models_and_leaves_no_partial_file()

### Community 22 - "test_ui_window.py"
Cohesion: 0.06
Nodes (60): PyInstaller Packaging (Not Yet Built), ScanResult, main(), MainWindow, fake_photo(), marked(), run(), test_ai_option_explains_how_to_install_missing_packages() (+52 more)

### Community 23 - "test_compare.py"
Cohesion: 0.09
Nodes (5): _columns(), CompareDialog, ComparePane, ZoomView, test_a_photo_that_cannot_be_decoded_says_so()

### Community 24 - "conftest.py"
Cohesion: 0.14
Nodes (5): forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models()

### Community 25 - "settings.py"
Cohesion: 0.36
Nodes (4): load_settings(), save_settings(), settings_path(), _upgrade()

### Community 26 - "make_picture"
Cohesion: 0.11
Nodes (16): make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), as_array(), fake_raw(), postprocess() (+8 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.09
Nodes (29): button(), group_of(), panel(), photo(), test_a_preset_name_is_used_and_remembered_in_the_settings(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file() (+21 more)

### Community 28 - ".get"
Cohesion: 0.13
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "perceptual_hash"
Cohesion: 0.22
Nodes (6): _describe(), perceptual_hash(), test_exif_rotated_image_reports_upright_dimensions(), test_heic_photo_matches_the_same_picture_as_png(), test_perceptual_hash_survives_resize_recompress_and_exif_rotation(), test_raw_files_are_scanned_and_hashed_from_their_embedded_preview()

### Community 30 - "hashed"
Cohesion: 0.17
Nodes (7): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 31 - "decode.py"
Cohesion: 0.09
Nodes (10): _fraction(), FullImage, load_full(), load_upright(), _raw_preview(), _taken_at(), UnsupportedForExport, test_load_full_develops_raw_files_as_jpeg() (+2 more)

### Community 32 - "test_bursts.py"
Cohesion: 0.21
Nodes (18): grey_thumbnail(), pair_names(), reframed(), shot(), test_a_shot_that_differs_from_the_last_one_still_joins_the_burst_through_earlier_shots(), test_bursts_form_their_own_kind_of_group_and_keep_every_shot_without_ai(), test_cli_shows_bursts_unless_asked_not_to(), test_different_scenes_do_not_match() (+10 more)

### Community 33 - "Thumbnails"
Cohesion: 0.13
Nodes (8): GroupList, loader(), many_groups(), tab(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows(), Thumbnails, view()

### Community 34 - "_analyze"
Cohesion: 0.17
Nodes (7): _analyze(), poll(), _find_files(), burst_progress(), check_cancel(), report(), _split_analysed()

### Community 35 - "pipeline.py"
Cohesion: 0.14
Nodes (4): file_problem(), ImageFile, scan(), collect_images()

### Community 36 - "models.py"
Cohesion: 0.36
Nodes (6): download(), missing(), Model, models_dir(), path(), required()

### Community 37 - "test_ai.py"
Cohesion: 0.19
Nodes (7): analysis(), test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_scene_pairs_are_the_same_however_the_work_is_split(), test_scene_pairs_need_similar_looks_and_nearby_capture_times(), test_scores_penalise_blur_closed_eyes_and_clipping(), vector()

### Community 38 - "DuplicateGroup"
Cohesion: 0.16
Nodes (6): DuplicateGroup, _CardScrollArea, GroupView, _title(), verdicts(), test_group_shows_marks_and_only_the_best_file_as_suggested()

### Community 40 - "test_ai.py"
Cohesion: 0.23
Nodes (11): fake(), names(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged(), test_raw_stays_ahead_of_its_own_jpeg_when_their_shot_wins(), test_real_model_scores_do_not_depend_on_order_or_batch(), test_real_models_score_a_blurred_copy_lower() (+3 more)

### Community 41 - "test_core.py"
Cohesion: 0.11
Nodes (28): build_groups(), run_scan(), names(), test_byte_identical_files_form_an_exact_group(), test_cache_from_an_older_version_is_upgraded_and_its_files_hashed_again(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_folder_with_many_files_reports_progress_while_scanning() (+20 more)

### Community 42 - "load_thumbnail"
Cohesion: 0.22
Nodes (3): load_thumbnail(), _Task, to_qimage()

### Community 43 - "render.py"
Cohesion: 0.17
Nodes (7): _composite(), _faded(), _font(), load_logo(), _Mark, _marks(), _place()

### Community 45 - "default_cache_path"
Cohesion: 0.31
Nodes (4): default_cache_path(), _open(), _set_aside(), test_default_cache_is_under_localappdata_or_else_the_home_folder()

### Community 47 - "ImageCard"
Cohesion: 0.20
Nodes (4): ImageCard, reveal_in_file_manager(), _Thumbnail, test_card_shows_the_file_and_reports_the_choice()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.50
Nodes (3): test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download()

### Community 51 - "remove_from_groups"
Cohesion: 0.31
Nodes (4): remove_files(), remove_from_groups(), _trash(), TrashResult

### Community 52 - "WatermarkTab"
Cohesion: 0.05
Nodes (21): ExportResult, show_export_error(), show_failed_exports(), ExportWorker, ImageList, WatermarkTab, names(), ready_to_export() (+13 more)

### Community 54 - "FaceFinder"
Cohesion: 0.22
Nodes (3): _create_landmarker(), _face_box(), FaceFinder

### Community 55 - "bursts.py"
Cohesion: 0.14
Nodes (3): burst_pairs(), _Features, shift_similarity()

### Community 56 - "analyzer.py"
Cohesion: 0.15
Nodes (5): analyze_images(), _batches(), _decode(), Embedder, faces_installed()

### Community 58 - "Analysis"
Cohesion: 0.20
Nodes (7): Analysis, blur_ratios(), blurry(), reasons(), _relative_sharpness(), scores(), blurry_group()

### Community 59 - "LabeledSlider"
Cohesion: 0.10
Nodes (6): installed(), LabeledSlider, ScanSettings, _percent_slider(), test_ai_can_only_be_switched_on_when_its_packages_are_installed(), test_slider_label_follows_the_drag_but_the_value_waits_for_the_release()

### Community 60 - "Photo dedupe — remove duplicate photos, keep the best shot"
Cohesion: 0.20
Nodes (9): 1. Accessing the folder, 2. Environment — PIL + numpy only, 3. Analyse + group photos + build contact sheets (one script), 4. Review the contact sheets visually, 5. Moving files, 5b. Filtering blurry photos → `out focus/`, 6. Cleanup, 7. Report to the user (+1 more)

### Community 62 - "find_faces"
Cohesion: 0.33
Nodes (6): Faces, face(), find_faces(), test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

### Community 63 - "test_watermark.py"
Cohesion: 0.11
Nodes (11): template_problem(), make_camera_mpo(), test_collect_images_includes_every_image_under_a_folder(), test_collect_images_searches_folders_keeps_order_and_skips_the_rest(), test_invalid_settings_values_are_replaced_one_by_one(), test_load_full_reads_the_main_image_of_a_multi_picture_jpeg(), test_missing_or_corrupt_settings_fall_back_to_defaults(), test_naming_settings_are_remembered() (+3 more)

### Community 65 - "parametrize"
Cohesion: 0.25
Nodes (6): test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_capture_time_keeps_fractions_of_a_second(), test_group_is_exact_only_when_every_file_has_the_same_known_content(), test_remove_notices_a_replacement_of_exactly_the_same_size(), test_worker_count_fits_the_computer_and_the_windows_limit(), __init__()

### Community 67 - "ScanProgress"
Cohesion: 0.38
Nodes (3): ScanProgress, test_progress_counts_files_and_is_busy_while_the_total_is_unknown(), test_progress_shows_downloads_larger_than_a_32_bit_number()

### Community 74 - "parametrize"
Cohesion: 0.50
Nodes (3): test_images_too_small_to_measure_have_no_sharpness(), test_preprocess_accepts_any_colour_mode_and_shape(), test_scene_window_includes_its_last_second()

## Knowledge Gaps
- **4 isolated node(s):** `dupimg`, `Lazy Thumbnail Loading`, `send2trash`, `Read-Only Command-Line Preview`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 387 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `HashedImage` to `HashCache`, `ScanResult`, `test_compare.py`, `_HashRecorder`, `ReviewSession`, `test_ui_window.py`, `test_compare.py`, `test_ui_widgets.py`, `hashed`, `test_bursts.py`, `_analyze`, `pipeline.py`, `DuplicateGroup`, `test_ai.py`, `test_core.py`, `ImageCard`, `remove_from_groups`, `bursts.py`, `analyzer.py`, `Analysis`, `scenes.py`?**
  _High betweenness centrality (0.066) - this node is a cross-community bridge._
- **Are the 34 inferred relationships involving `HashedImage` (e.g. with `remove_files()` and `_trash()`) actually correct?**
  _`HashedImage` has 34 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `Lazy Thumbnail Loading`, `send2trash` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `dedupe/tab.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10685249709639953 - nodes in this community are weakly interconnected._
- **Why does `ThumbnailLoader` connect `dedupe/tab.py` to `Thumbnails`, `DuplicateGroup`, `load_thumbnail`, `DuplicatesTab`, `WatermarkTab`, `test_ui_window.py`, `test_compare.py`, `test_ui_widgets.py`, `.get`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Are the 39 inferred relationships involving `WatermarkSettings` (e.g. with `_export_one()` and `export_watermarked()`) actually correct?**
  _`WatermarkSettings` has 39 INFERRED edges - model-reasoned connections that need verification._
- **Should `ScanResult` be split into smaller, more focused modules?**
  _Cohesion score 0.13277310924369748 - nodes in this community are weakly interconnected._