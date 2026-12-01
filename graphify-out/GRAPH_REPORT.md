# Graph Report - filter-duplicate-img  (2026-12-01)

## Corpus Check
- 47 files · ~21,963 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 1, .iml 1, .npy 1)

## Summary
- 852 nodes · 2130 edges · 50 communities (33 shown, 17 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 321 edges (avg confidence: 0.88)
- Token cost: 94,761 input · 0 output

## Graph Freshness
- Built from commit: `220cf51a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main_window.py
- AI Models and Analysis
- HashCache
- Analysis
- Review Session State
- test_core.py
- Grouping and Keeper Selection
- dialogs.py
- Group View and Cards
- Project Docs and Concepts
- Image Decoding and Hashing
- Main Window
- Scan Settings Sliders
- Folder Picking and Scan Start
- Scanning State Controls
- Regrouping and Selection
- Scan Progress Bar
- App Launch and Packaging
- Summary Bar
- MCP Configuration
- Project Metadata
- test_ui_window.py
- conftest.py
- test_cli.py
- pipeline.py
- make_picture
- test_ui_widgets.py
- .get
- ImageFile
- test_ai.py
- photo
- run_scan
- Thumbnails
- hash_file
- rank
- scan
- find_faces
- ThumbnailLoader
- GroupList
- fake
- parametrize
- remove_from_groups
- worker.py
- test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error
- fake_models
- parametrize
- QuantisedSession
- test_scan_can_be_cancelled_during_the_model_download

## God Nodes (most connected - your core abstractions)
1. `HashedImage` - 50 edges
2. `run_scan()` - 42 edges
3. `MainWindow` - 41 edges
4. `HashCache` - 37 edges
5. `build_groups()` - 37 edges
6. `ScanResult` - 33 edges
7. `make_picture()` - 28 edges
8. `DuplicateGroup` - 28 edges
9. `Analysis` - 25 edges
10. `ReviewSession` - 25 edges

## Surprising Connections (you probably didn't know these)
- `main()` --implements--> `Read-Only Command-Line Preview`  [INFERRED]
  src/dupimg/core/__main__.py → README.md
- `remove_from_groups()` --implements--> `Removal Safety Invariants`  [INFERRED]
  src/dupimg/core/actions.py → CLAUDE.md
- `HashCache` --implements--> `Hash Cache Validation`  [INFERRED]
  src/dupimg/core/cache.py → CLAUDE.md
- `Selection-Safe Regroup Order` --references--> `GroupList`  [EXTRACTED]
  CLAUDE.md → src/dupimg/ui/group_list.py
- `Single-Process AI Inference` --references--> `FaceFinder`  [EXTRACTED]
  CLAUDE.md → src/dupimg/core/ai/quality.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **AI Analysis and Scene Detection** — src_dupimg_core_ai_analyzer_analyze_images, claude_clip_vit_b32, claude_laion_aesthetic_score, claude_mediapipe_faces, src_dupimg_core_ai_analysis_analysis, src_dupimg_core_ai_scenes_scene_pairs, src_dupimg_core_pipeline_scanresult [EXTRACTED 1.00]
- **Scan-to-Removal Data Flow** — src_dupimg_core_scanner_scan, src_dupimg_core_scanner_imagefile, src_dupimg_core_pipeline_run_scan, src_dupimg_core_hashing_hashedimage, src_dupimg_core_grouping_build_groups, src_dupimg_core_grouping_duplicategroup, src_dupimg_core_actions_remove_from_groups [EXTRACTED 1.00]

## Communities (50 total, 17 thin omitted)

### Community 1 - "AI Models and Analysis"
Cohesion: 0.05
Nodes (27): analyze_images(), _analyze_one(), _batches(), _decode(), embedding_matrix(), Embedder, preprocess(), faces_installed() (+19 more)

### Community 2 - "HashCache"
Cohesion: 0.15
Nodes (9): HashCache, _split_cached(), ScanWorker, test_broken_cache_is_set_aside_and_replaced_by_a_working_one(), test_broken_cache_without_a_journal_is_set_aside(), test_cache_ignores_a_file_whose_size_or_time_changed(), test_cache_keeps_every_bit_of_a_64_bit_hash(), test_locked_cache_is_reported_and_left_in_place() (+1 more)

### Community 3 - "Analysis"
Cohesion: 0.14
Nodes (22): Analysis, assess(), blurry(), reasons(), _relative_sharpness(), scores(), test_scores_penalise_blur_closed_eyes_and_clipping(), analysis() (+14 more)

### Community 4 - "Review Session State"
Cohesion: 0.11
Nodes (16): ScanResult, ReviewSession, analysed(), fake(), group_of(), regroup(), session(), test_a_new_scan_clears_earlier_choices() (+8 more)

### Community 5 - "test_core.py"
Cohesion: 0.16
Nodes (20): build_groups(), fake(), names(), test_byte_identical_files_form_an_exact_group(), test_chained_matches_form_one_group_even_when_its_ends_differ_too_much(), test_default_cache_is_under_localappdata_or_else_the_home_folder(), test_groups_from_real_files(), test_groups_sorted_by_reclaimable_space() (+12 more)

### Community 6 - "Grouping and Keeper Selection"
Cohesion: 0.09
Nodes (18): _kind(), _link_by_hash(), _link_scenes(), _make_group(), _max_distance(), HashedImage, _analysed(), _rank_key() (+10 more)

### Community 7 - "dialogs.py"
Cohesion: 0.22
Nodes (7): TrashResult, confirm_removal(), show_failed_removals(), _show_file_list(), show_scan_error(), show_skipped(), plural()

### Community 8 - "Group View and Cards"
Cohesion: 0.08
Nodes (14): DuplicateGroup, main(), _parse_args(), _print_group(), _print_summary(), _quality_notes(), _scan(), _show_download() (+6 more)

### Community 9 - "Project Docs and Concepts"
Cohesion: 0.10
Nodes (17): AI Photo Analysis Pass, CLIP ViT-B/32 (ONNX), Hash Cache Validation, LAION Aesthetic Score, MediaPipe Face Analysis, Offscreen GUI Testing, Perceptual Hash (pHash), Scene Groups (+9 more)

### Community 10 - "Image Decoding and Hashing"
Cohesion: 0.14
Nodes (4): load_upright(), _raw_preview(), _taken_at(), load_thumbnail()

### Community 12 - "Scan Settings Sliders"
Cohesion: 0.17
Nodes (4): LabeledSlider, ScanSettings, test_ai_can_only_be_switched_on_when_its_packages_are_installed(), test_slider_label_follows_the_drag_but_the_value_waits_for_the_release()

### Community 16 - "Scan Progress Bar"
Cohesion: 0.25
Nodes (3): ScanProgress, test_progress_counts_files_and_is_busy_while_the_total_is_unknown(), test_progress_shows_downloads_larger_than_a_32_bit_number()

### Community 17 - "App Launch and Packaging"
Cohesion: 0.25
Nodes (3): PyInstaller Packaging (Not Yet Built), main(), test_starting_the_app_shows_the_main_window_and_returns_its_exit_code()

### Community 22 - "test_ui_window.py"
Cohesion: 0.12
Nodes (34): button(), cards(), choose_folder(), marked(), photo(), scan(), scan_fake(), set_threshold() (+26 more)

### Community 23 - "conftest.py"
Cohesion: 0.07
Nodes (14): forbid(), isolate_from_this_computer(), library(), no_desktop(), real_models(), files(), model(), Response (+6 more)

### Community 24 - "test_cli.py"
Cohesion: 0.08
Nodes (15): default_cache_path(), _open(), _set_aside(), reveal_in_file_manager(), fake_photo(), marked(), run(), test_ai_output_shows_download_progress_scores_and_flaws() (+7 more)

### Community 26 - "make_picture"
Cohesion: 0.11
Nodes (17): perceptual_hash(), make_picture(), test_embedding_does_not_depend_on_the_other_photos_in_the_batch(), test_sharp_subject_on_a_soft_background_counts_as_sharp(), test_sharpness_drops_when_the_picture_is_blurred(), test_sharpness_is_judged_on_the_faces_when_there_are_any(), as_array(), fake_raw() (+9 more)

### Community 27 - "test_ui_widgets.py"
Cohesion: 0.10
Nodes (6): test_file_problems_are_listed_with_their_reasons(), test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(), test_group_title_says_why_the_files_match(), test_model_download_states_its_size_and_folder(), test_removal_states_what_will_happen_and_defaults_to_cancel(), test_worker_reports_exactly_one_outcome()

### Community 28 - ".get"
Cohesion: 0.15
Nodes (14): colour(), load(), solid(), test_a_thumbnail_requested_twice_is_decoded_once(), decode(), test_decoding_can_finish_after_the_window_is_gone(), decode(), test_forgotten_files_are_decoded_again_at_every_size() (+6 more)

### Community 29 - "ImageFile"
Cohesion: 0.14
Nodes (5): _find_files(), _HashRecorder, _split_analysed(), ImageFile, test_cache_round_trips_analysis_and_ignores_other_model_versions()

### Community 30 - "test_ai.py"
Cohesion: 0.15
Nodes (9): hashed(), test_a_batch_of_only_unreadable_photos_needs_no_model(), test_analysis_progress_and_cancel(), cancel_once_analysing(), test_cancelled_analysis_is_saved_and_continues_where_it_stopped(), test_capture_time_uses_exif_and_falls_back_to_the_file_time(), test_photos_are_loaded_ahead_but_only_by_a_few_batches(), test_scan_with_analysis_attaches_results_and_caches_them() (+1 more)

### Community 31 - "photo"
Cohesion: 0.23
Nodes (13): button(), group_of(), photo(), test_ai_feedback_is_shown_only_when_every_photo_was_analysed(), test_card_shows_the_file_and_reports_the_choice(), test_cards_show_their_thumbnail_or_that_there_is_none(), test_double_click_opens_the_file(), test_group_shows_marks_and_only_the_best_file_as_suggested() (+5 more)

### Community 32 - "run_scan"
Cohesion: 0.15
Nodes (10): run_scan(), saved_hashes(), test_cancelled_scan_keeps_the_hashes_it_finished(), test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(), test_folder_with_many_files_reports_progress_while_scanning(), test_long_scan_saves_its_work_along_the_way(), test_scan_reports_progress_and_can_be_cancelled(), test_second_scan_uses_cache_and_rehashes_only_changed_files() (+2 more)

### Community 33 - "Thumbnails"
Cohesion: 0.20
Nodes (6): loader(), many_groups(), test_list_can_be_refilled_and_emptied_while_it_is_resized(), test_list_loads_icons_only_for_visible_rows(), Thumbnails, view()

### Community 34 - "hash_file"
Cohesion: 0.24
Nodes (4): hash_file(), _hash_in_pool(), _hash_inline(), test_hash_file_reports_errors_instead_of_raising()

### Community 35 - "rank"
Cohesion: 0.25
Nodes (9): rank(), names(), test_keeper_prefers_the_shot_with_open_eyes(), test_keeper_without_analysis_is_unchanged(), test_raw_stays_ahead_of_its_own_jpeg_when_their_shot_wins(), test_real_model_scores_do_not_depend_on_order_or_batch(), test_real_models_score_a_blurred_copy_lower(), test_same_scene_suggestions_keep_good_shots_and_drop_flawed_ones() (+1 more)

### Community 36 - "scan"
Cohesion: 0.18
Nodes (6): scan(), test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(), test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(), test_scan_finds_images_recursively_and_ignores_other_files(), test_scan_missing_folder_is_reported_not_raised(), test_scan_overlapping_folders_yields_each_file_once()

### Community 37 - "find_faces"
Cohesion: 0.20
Nodes (7): face(), find_faces(), Landmarker, test_face_cut_off_by_the_edge_is_clipped_to_the_photo(), test_face_finder_can_be_closed_twice_and_used_again(), test_the_most_closed_eyes_count_and_a_wink_is_half_closed(), test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes()

### Community 38 - "ThumbnailLoader"
Cohesion: 0.22
Nodes (3): _Signals, _Task, ThumbnailLoader

### Community 40 - "fake"
Cohesion: 0.31
Nodes (8): analysis(), fake(), test_each_photo_is_linked_to_its_closest_neighbours_only(), test_hash_only_groups_stay_similar_even_with_scene_pairs(), test_scene_pairs_are_the_same_however_the_work_is_split(), test_scene_pairs_need_similar_looks_and_nearby_capture_times(), test_scene_pairs_need_two_analysed_photos(), vector()

### Community 41 - "parametrize"
Cohesion: 0.29
Nodes (5): test_capture_time_comes_from_exif_and_ignores_invalid_dates(), test_group_is_exact_only_when_every_file_has_the_same_known_content(), test_remove_notices_a_replacement_of_exactly_the_same_size(), test_worker_count_fits_the_computer_and_the_windows_limit(), __init__()

### Community 47 - "parametrize"
Cohesion: 0.50
Nodes (3): test_images_too_small_to_measure_have_no_sharpness(), test_preprocess_accepts_any_colour_mode_and_shape(), test_scene_window_includes_its_last_second()

### Community 49 - "test_scan_can_be_cancelled_during_the_model_download"
Cohesion: 0.50
Nodes (3): test_missing_models_are_downloaded_before_the_analysis(), download(), test_scan_can_be_cancelled_during_the_model_download()

## Knowledge Gaps
- **2 isolated node(s):** `dupimg`, `send2trash`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 253 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **17 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `HashedImage` connect `Grouping and Keeper Selection` to `main_window.py`, `AI Models and Analysis`, `HashCache`, `Analysis`, `rank`, `test_core.py`, `Review Session State`, `Group View and Cards`, `Project Docs and Concepts`, `fake`, `test_ui_window.py`, `test_cli.py`, `pipeline.py`, `ImageFile`, `test_ai.py`, `photo`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Are the 14 inferred relationships involving `HashedImage` (e.g. with `scene_pairs()` and `build_groups()`) actually correct?**
  _`HashedImage` has 14 INFERRED edges - model-reasoned connections that need verification._
- **What connects `dupimg`, `send2trash` to the rest of the system?**
  _2 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `AI Models and Analysis` be split into smaller, more focused modules?**
  _Cohesion score 0.05438184663536776 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `Main Window` to `main_window.py`, `Review Session State`, `ThumbnailLoader`, `GroupList`, `dialogs.py`, `Project Docs and Concepts`, `Folder Picking and Scan Start`, `Scanning State Controls`, `Regrouping and Selection`, `Scan Progress Bar`, `App Launch and Packaging`, `test_ui_window.py`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `run_scan()` (e.g. with `HashCache` and `.commit()`) actually correct?**
  _`run_scan()` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `Analysis` be split into smaller, more focused modules?**
  _Cohesion score 0.14193548387096774 - nodes in this community are weakly interconnected._