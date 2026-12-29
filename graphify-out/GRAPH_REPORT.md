# Graph Report - filter-duplicate-img  (2026-12-29)

## Corpus Check
- 76 files · ~44,004 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 2, .stackdump 1, .iml 1)

## Summary
- 1493 nodes · 3716 edges · 84 communities (63 shown, 21 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 509 edges (avg confidence: 0.9)
- Token cost: 94,761 input · 0 output

## Graph Freshness
- Built from commit: `d7cdc7ee`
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
- README.md
- panel
- DuplicatesTab
- WatermarkPanel
- _write
- conftest.py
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
- fake_raw
- test_ui_widgets.py
- .get
- Analysis
- hashed
- ReviewSession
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
- ai/__init__.py
- selftest.py
- fake_models
- ImageCard
- test_selftest.py
- test_scan_can_be_cancelled_during_the_model_download
- ThumbnailLoader
- remove_from_groups
- .set_images
- naming.py
- ._regroup
- parametrize
- ScanWorker
- export_worker.py
- scan
- LabeledSlider
- Photo dedupe — remove duplicate photos, keep the best shot
- bursts.py
- find_faces
- QuantisedSession
- AI Photo Analysis Pass
- _SpanLinks
- ScanResult
- steps
- Lazy Thumbnail Loading
- make_picture
- ci.yml
- scene_pairs
- perceptual_hash
- test
- analyze_images
- with
- exe
- on
- _normalised
- package

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 69 edges
2. `WatermarkSettings` - 66 edges
3. `make_picture()` - 49 edges
4. `run_scan()` - 47 edges
5. `build_groups()` - 43 edges
6. `DuplicatesTab` - 42 edges
7. `HashCache` - 41 edges
8. `ScanResult` - 39 edges
9. `ImageFile` - 38 edges
10. `WatermarkTab` - 36 edges

## Surprising Connections (you probably didn't know these)
- `Decoupled UI Widgets` --rationale_for--> `MainWindow`  [EXTRACTED]
  CLAUDE.md → src/dupimg/ui/main_window.py
- `aesthetic()` --implements--> `LAION Aesthetic Score`  [INFERRED]
  src/dupimg/core/ai/quality.py → CLAUDE.md
- `assess()` --implements--> `AI Better Keeper`  [INFERRED]
  src/dupimg/core/ai/analysis.py → README.md
- `PyInstaller Packaging (Not Yet Built)` --references--> `main()`  [EXTRACTED]
  CLAUDE.md → src/dupimg/__main__.py
- `test_the_exe_says_ai_is_not_included_instead_of_how_to_install_it()` --uses--> `ScanSettings`  [INFERRED]
  tests/test_ui_widgets.py → src/dupimg/ui/dedupe/scan_settings.py

## Import Cycles
- None detected.

## Communities (84 total, 21 thin omitted)

### Community 1 - "analyzer.py"
Cohesion: 0.14
Nodes (11): _analyze_one(), embedding_matrix(), aesthetic(), _aesthetic_head(), _create_landmarker(), exposure(), _face_box(), Faces (+3 more)

### Community 2 - "HashCache"
Cohesion: 0.20
Nodes (10): HashCache, _split_cached(), test_cancelled_analysis_is_saved_and_continues_where_it_stopped(), progress(), test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_capture_time_and_thumbnail() (+2 more)

### Community 3 - "test_watermark.py"
Cohesion: 0.16
Nodes (18): apply_watermark(), both(), green_box(), red_box(), solid_logo(), test_blending_only_under_the_marks_matches_blending_the_whole_photo(), test_logo_and_text_each_go_to_their_own_corner(), test_logo_and_text_each_have_their_own_opacity() (+10 more)

### Community 4 - "ScanResult"
Cohesion: 0.18
Nodes (20): analysed(), blur_ratios(), blurry_session(), fake(), group_of(), regroup(), shot(), test_a_new_scan_clears_earlier_choices() (+12 more)

### Community 5 - "ScanWorker"
Cohesion: 0.22
Nodes (6): ScanCancelled, test_scan_can_be_cancelled_while_matching_bursts(), saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_long_scan_saves_its_work_along_the_way()

### Community 6 - "HashedImage"
Cohesion: 0.12
Nodes (16): _kind(), _link_by_hash(), _link_soft(), _make_group(), _max_distance(), _analysed(), rank(), _rank_key() (+8 more)

### Community 7 - "test_watermark.py"
Cohesion: 0.12
Nodes (30): export_watermarked(), WatermarkSettings, exported(), make_camera_mpo(), pool_batch(), scanned(), test_a_failed_save_leaves_no_partial_file(), test_a_template_without_a_number_still_never_overwrites() (+22 more)

### Community 8 - "cli.py"
Cohesion: 0.13
Nodes (11): main(), _parse_args(), _print_blurry(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download() (+3 more)

### Community 9 - "README.md"
Cohesion: 0.17
Nodes (8): Hash Cache Validation, Offscreen GUI Testing, Perceptual Hash (pHash), Read-Only Command-Line Preview, Exact and Near-Duplicate Detection, Incremental Hash Cache, Similarity Tolerance, Supported Image Formats

### Community 10 - "panel"
Cohesion: 0.11
Nodes (18): logo_names(), panel(), pick_logo(), preset_buttons(), test_a_chosen_logo_can_be_saved_as_a_preset_and_removed(), test_a_preset_name_is_used_and_remembered_in_the_settings(), test_each_mark_has_its_own_position_opacity_and_margin(), test_opening_the_logo_list_shows_icons_even_with_an_unreadable_preset() (+10 more)

### Community 12 - "WatermarkPanel"
Cohesion: 0.06
Nodes (5): load_thumbnail(), to_qimage(), AnchorPicker, LogoPicker, WatermarkPanel

### Community 13 - "_write"
Cohesion: 0.13
Nodes (10): collect_images(), _Pool, _render(), _render_in_worker(), _Rendered, _start_worker(), _target(), _write() (+2 more)

### Community 14 - "conftest.py"
Cohesion: 0.14
Nodes (5): forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models()

### Community 15 - "test_keeper.py"
Cohesion: 0.23
Nodes (15): analysis(), names(), photo(), removals(), test_a_flaw_counts_against_a_shot_only_when_the_keeper_does_not_share_it(), test_another_shot_is_suggested_only_from_the_reject_gap(), test_assess_judges_each_photo_against_the_sharpest_one(), test_assess_lists_every_flaw_and_ignores_eyes_without_a_face() (+7 more)

### Community 16 - "presets.py"
Cohesion: 0.10
Nodes (16): logo_file(), LogoPreset, _logos_in(), presets(), presets_dir(), remove_preset(), save_preset(), load_logo() (+8 more)

### Community 17 - "test_compare.py"
Cohesion: 0.13
Nodes (8): dialog(), group(), test_close_up_goes_closer_each_time_and_fit_shows_everything(), test_grid_is_roughly_square(), test_zoom_stays_between_fitting_and_the_limit(), test_zooming_one_photo_zooms_every_photo_to_the_same_spot(), views(), wheel()

### Community 18 - "decode.py"
Cohesion: 0.05
Nodes (19): _fraction(), FullImage, load_full(), load_upright(), _raw_preview(), _taken_at(), UnsupportedForExport, files() (+11 more)

### Community 22 - "test_ui_window.py"
Cohesion: 0.08
Nodes (43): PyInstaller Packaging (Not Yet Built), main(), MainWindow, blurry_scan(), button(), cards(), choose_folder(), marked() (+35 more)

### Community 23 - "test_compare.py"
Cohesion: 0.09
Nodes (5): _columns(), CompareDialog, ComparePane, ZoomView, test_a_photo_that_cannot_be_decoded_says_so()

### Community 24 - "photo"
Cohesion: 0.27
Nodes (12): group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_card_shows_the_file_and_reports_the_choice(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_group_shows_marks_and_only_the_best_file_as_suggested(), test_list_describes_groups_and_shows_their_icons() (+4 more)

### Community 25 - "settings.py"
Cohesion: 0.27
Nodes (5): load_settings(), save_settings(), settings_path(), settings_problem(), _upgrade()

### Community 26 - "fake_raw"
Cohesion: 0.15
Nodes (10): as_array(), fake_raw(), postprocess(), jpeg_bytes(), test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_capture_time_keeps_fractions_of_a_second(), test_raw_matches_its_jpeg_whatever_kind_of_preview_it_has(), test_raw_reports_its_upright_sensor_size() (+2 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.06
Nodes (5): test_failed_exports_are_listed_with_their_reasons(), test_file_problems_are_listed_with_their_reasons(), test_progress_counts_files_and_is_busy_while_the_total_is_unknown(), test_progress_shows_downloads_larger_than_a_32_bit_number(), test_the_exe_says_ai_is_not_included_instead_of_how_to_install_it()

### Community 28 - ".get"
Cohesion: 0.16
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "Analysis"
Cohesion: 0.16
Nodes (8): Analysis, assess(), blur_ratios(), blurry(), reasons(), _relative_sharpness(), scores(), _split_analysed()

### Community 30 - "hashed"
Cohesion: 0.17
Nodes (7): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(), test_unreadable_photos_are_left_out_but_still_counted()

### Community 32 - "test_bursts.py"
Cohesion: 0.21
Nodes (17): grey_thumbnail(), pair_names(), reframed(), shot(), test_a_shot_that_differs_from_the_last_one_still_joins_the_burst_through_earlier_shots(), test_bursts_form_their_own_kind_of_group_and_keep_every_shot_without_ai(), test_cli_shows_bursts_unless_asked_not_to(), test_different_scenes_do_not_match() (+9 more)

### Community 33 - "Thumbnails"
Cohesion: 0.22
Nodes (7): loader(), many_groups(), tab(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows(), Thumbnails, view()

### Community 34 - "_analyze"
Cohesion: 0.12
Nodes (12): _analyze(), poll(), _find_files(), _hash_in_pool(), _hash_inline(), _HashRecorder, burst_progress(), check_cancel() (+4 more)

### Community 35 - "pipeline.py"
Cohesion: 0.16
Nodes (5): default_cache_path(), _open(), _set_aside(), ImageFile, test_default_cache_is_under_localappdata_or_else_the_home_folder()

### Community 36 - "WatermarkTab"
Cohesion: 0.06
Nodes (14): ExportResult, confirm_removal(), show_export_error(), show_failed_exports(), show_failed_removals(), _show_file_list(), show_preset_error(), show_scan_error() (+6 more)

### Community 37 - "test_ai.py"
Cohesion: 0.12
Nodes (20): analysis(), fake(), names(), test_cache_round_trips_analysis_and_ignores_other_model_versions(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged() (+12 more)

### Community 38 - "DuplicateGroup"
Cohesion: 0.18
Nodes (3): _CardScrollArea, GroupView, _title()

### Community 40 - "button"
Cohesion: 0.18
Nodes (11): button(), names(), test_a_preset_that_cannot_be_saved_or_removed_is_reported(), test_dropped_files_and_folders_are_added(), test_folders_are_added_once_and_can_be_removed(), test_images_and_folders_are_added_once_and_the_first_is_previewed(), test_images_can_be_removed_and_cleared(), test_show_in_folder_selects_the_file_on_windows_and_opens_its_folder_elsewhere() (+3 more)

### Community 41 - "test_core.py"
Cohesion: 0.10
Nodes (33): build_groups(), run_scan(), fake(), names(), test_byte_identical_files_form_an_exact_group(), test_cache_from_an_older_version_is_upgraded_and_its_files_hashed_again(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_folder_with_many_files_reports_progress_while_scanning() (+25 more)

### Community 42 - "models.py"
Cohesion: 0.31
Nodes (8): faces_installed(), download(), missing(), Model, models_dir(), path(), required(), confirm_model_download()

### Community 43 - "render.py"
Cohesion: 0.14
Nodes (9): _clip(), _composite(), _faded(), _font(), _layout(), _Mark, _marks(), _place() (+1 more)

### Community 45 - "selftest.py"
Cohesion: 0.08
Nodes (23): _check_data_files(), _check_export(), _check_photos(), _check_scan(), _check_window(), _expect(), _export(), _picture() (+15 more)

### Community 48 - "test_selftest.py"
Cohesion: 0.15
Nodes (8): results(), self_test(), run(), skip(), test_a_working_copy_passes_and_leaves_the_users_folder_alone(), test_missing_heic_support_is_reported(), test_missing_logos_are_reported_and_the_other_checks_still_run(), test_sample_photos_are_scanned_and_exported()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.50
Nodes (3): test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download()

### Community 50 - "ThumbnailLoader"
Cohesion: 0.14
Nodes (4): _Signals, _Task, ThumbnailLoader, GroupList

### Community 51 - "remove_from_groups"
Cohesion: 0.30
Nodes (5): remove_files(), remove_from_groups(), _trash(), TrashResult, file_problem()

### Community 52 - ".set_images"
Cohesion: 0.32
Nodes (6): ready_to_export(), test_an_invalid_name_blocks_the_export(), test_export_problems_are_reported(), test_export_writes_every_listed_image_and_remembers_the_settings(), test_the_tab_exports_with_the_chosen_names(), wait_for_export()

### Community 53 - "naming.py"
Cohesion: 0.16
Nodes (8): output_suffix(), render_name(), taken_or_modified(), template_problem(), test_characters_windows_forbids_are_replaced_and_an_empty_name_falls_back(), test_every_name_token_is_filled_in(), test_template_problems(), test_the_number_is_padded_to_fit_the_highest_number()

### Community 55 - "parametrize"
Cohesion: 0.29
Nodes (5): test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_group_title_says_why_the_files_match(), test_model_download_states_its_size_and_folder(), test_removal_states_what_will_happen_and_defaults_to_cancel(), test_worker_reports_exactly_one_outcome()

### Community 58 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 59 - "LabeledSlider"
Cohesion: 0.11
Nodes (5): installed(), LabeledSlider, ScanSettings, _percent_slider(), test_ai_can_only_be_switched_on_when_its_packages_are_installed()

### Community 60 - "Photo dedupe — remove duplicate photos, keep the best shot"
Cohesion: 0.20
Nodes (9): 1. Accessing the folder, 2. Environment — PIL + numpy only, 3. Analyse + group photos + build contact sheets (one script), 4. Review the contact sheets visually, 5. Moving files, 5b. Filtering blurry photos → `out focus/`, 6. Cleanup, 7. Report to the user (+1 more)

### Community 61 - "bursts.py"
Cohesion: 0.20
Nodes (3): burst_pairs(), _Features, shift_similarity()

### Community 62 - "find_faces"
Cohesion: 0.20
Nodes (7): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

### Community 65 - "AI Photo Analysis Pass"
Cohesion: 0.20
Nodes (8): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), LAION Aesthetic Score, MediaPipe Face Analysis, AI Better Keeper, Offline AI Analysis, Same-Scene Groups, FaceFinder

### Community 68 - "ScanResult"
Cohesion: 0.21
Nodes (6): ScanResult, test_review_groups_bursts_unless_switched_off(), session(), test_without_ai_analyses_and_scene_pairs_are_ignored(), test_worker_limits_progress_updates_but_always_sends_the_last(), scan()

### Community 69 - "steps"
Cohesion: 0.23
Nodes (12): QT_QPA_PLATFORM, steps, steps, env, id, if, name, run (+4 more)

### Community 73 - "make_picture"
Cohesion: 0.17
Nodes (9): make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_images_too_small_to_measure_have_no_sharpness(), test_preprocess_accepts_any_colour_mode_and_shape(), test_scene_window_includes_its_last_second(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any() (+1 more)

### Community 74 - "ci.yml"
Cohesion: 0.18
Nodes (10): concurrency, cancel-in-progress, group, defaults, run, jobs, name, permissions (+2 more)

### Community 75 - "scene_pairs"
Cohesion: 0.22
Nodes (4): Scene Groups, send2trash, Duplicate Review Workflow, scene_pairs()

### Community 76 - "perceptual_hash"
Cohesion: 0.22
Nodes (6): _describe(), perceptual_hash(), test_exif_rotated_image_reports_upright_dimensions(), test_heic_photo_matches_the_same_picture_as_png(), test_perceptual_hash_survives_resize_recompress_and_exif_rotation(), test_raw_files_are_scanned_and_hashed_from_their_embedded_preview()

### Community 77 - "test"
Cohesion: 0.25
Nodes (8): test, python, fail-fast, matrix, name, runs-on, strategy, timeout-minutes

### Community 78 - "analyze_images"
Cohesion: 0.33
Nodes (3): analyze_images(), _batches(), _decode()

### Community 79 - "with"
Cohesion: 0.33
Nodes (6): with, if-no-files-found, key, name, path, python-version

### Community 80 - "exe"
Cohesion: 0.40
Nodes (5): name, needs, runs-on, timeout-minutes, exe

### Community 81 - "on"
Cohesion: 0.40
Nodes (5): on, pull_request, push, workflow_dispatch, branches

### Community 83 - "package"
Cohesion: 0.50
Nodes (4): package, name, runs-on, timeout-minutes

## Knowledge Gaps
- **4 isolated node(s):** `dupimg`, `Lazy Thumbnail Loading`, `send2trash`, `Read-Only Command-Line Preview`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 477 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **21 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `HashedImage` to `dedupe/tab.py`, `analyzer.py`, `HashCache`, `ScanResult`, `cli.py`, `test_keeper.py`, `test_compare.py`, `test_ui_window.py`, `test_compare.py`, `photo`, `Analysis`, `hashed`, `ReviewSession`, `test_bursts.py`, `_analyze`, `pipeline.py`, `test_ai.py`, `DuplicateGroup`, `test_core.py`, `selftest.py`, `ImageCard`, `remove_from_groups`, `bursts.py`, `_SpanLinks`, `ScanResult`, `scene_pairs`, `analyze_images`?**
  _High betweenness centrality (0.077) - this node is a cross-community bridge._
- **Are the 34 inferred relationships involving `HashedImage` (e.g. with `remove_files()` and `_trash()`) actually correct?**
  _`HashedImage` has 34 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `Lazy Thumbnail Loading`, `send2trash` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `dedupe/tab.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12222222222222222 - nodes in this community are weakly interconnected._
- **Why does `WatermarkTab` connect `WatermarkTab` to `dedupe/tab.py`, `DuplicatesTab`, `WatermarkPanel`, `test_ui_window.py`, `Thumbnails`, `button`, `ThumbnailLoader`, `.set_images`, `export_worker.py`?**
  _High betweenness centrality (0.052) - this node is a cross-community bridge._
- **Are the 47 inferred relationships involving `WatermarkSettings` (e.g. with `apply_watermark()` and `_marks()`) actually correct?**
  _`WatermarkSettings` has 47 INFERRED edges - model-reasoned connections that need verification._
- **Should `analyzer.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13756613756613756 - nodes in this community are weakly interconnected._