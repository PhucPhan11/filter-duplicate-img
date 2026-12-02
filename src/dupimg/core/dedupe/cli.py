"""Debug printout of duplicate groups: python -m dupimg.core <folder>... [--threshold N] [--ai] [--no-bursts]"""

from __future__ import annotations

import argparse
import sys

from ...util import human_size, plural
from .. import ai
from ..ai.analysis import assess
from .cache import HashCache
from .grouping import DEFAULT_SCENE_SIMILARITY, DEFAULT_THRESHOLD, DuplicateGroup, blurry_group, build_groups
from .pipeline import ScanResult, run_scan


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m dupimg.core", description=__doc__)
    parser.add_argument("folders", nargs="+")
    parser.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--ai", action="store_true", help="score photo quality and group photos of the same scene")
    parser.add_argument("--scene-similarity", type=float, default=DEFAULT_SCENE_SIMILARITY)
    parser.add_argument("--no-bursts", action="store_true", help="do not group shots taken seconds apart that show the same view")
    args = parser.parse_args()
    if args.ai and not ai.installed():
        parser.error("--ai needs the ai extra: uv sync --extra ai")
    return args


def _show_download(phase: str, done: int, total: int) -> None:
    if phase == "downloading":
        print(f"\rDownloading AI models: {human_size(done)} / {human_size(total)}", end="", flush=True)
        if done == total:
            print()


def _scan(args: argparse.Namespace) -> ScanResult:
    cache = None if args.no_cache else HashCache()
    try:
        return run_scan(args.folders, cache, progress=_show_download, analyze=args.ai)
    finally:
        if cache:
            cache.close()


def _quality_notes(group: DuplicateGroup) -> list[str]:
    """One AI note per image; all empty unless every image was analysed."""
    if not all(image.analysis for image in group.images):
        return [""] * len(group.images)
    return [
        f"  score {score:5.2f}" + (f" ({', '.join(flaws)})" if flaws else "")
        for score, flaws in assess([image.analysis for image in group.images])
    ]


def _print_group(number: int, group: DuplicateGroup) -> None:
    print(f"\nGroup {number}: {group.kind}, distance <= {group.max_distance}, {human_size(group.reclaimable)} reclaimable")
    for image, note in zip(group.images, _quality_notes(group)):
        mark = "remove" if image.file.path in group.suggested else "keep  "
        print(f"  {mark} {image.width}x{image.height} {human_size(image.file.size):>9}  {image.file.path}{note}")


def _print_blurry(group: DuplicateGroup | None) -> None:
    if group is None:
        return
    print(f"\nBlurry photos in no group ({len(group.images)}), none marked:")
    for image, ratio in zip(group.images, group.ratios):
        print(f"  check  {ratio:4.0%} as sharp as nearby photos  {image.file.path}")


def _print_summary(result: ScanResult, groups: list[DuplicateGroup]) -> None:
    total = sum(group.reclaimable for group in groups)
    print(f"\n{len(result.images)} images, {plural(len(groups), 'group')}, {human_size(total)} reclaimable, {len(result.skipped)} skipped")
    for path, reason in result.skipped:
        print(f"  skipped {path}: {reason}")


def main() -> None:
    # Redirected output on Windows often cannot hold every file name; escape what does not fit.
    sys.stdout.reconfigure(errors="backslashreplace")
    args = _parse_args()
    result = _scan(args)
    bursts = [] if args.no_bursts else result.burst_pairs
    groups = build_groups(result.images, args.threshold, result.scene_pairs, args.scene_similarity, bursts)
    for number, group in enumerate(groups, 1):
        _print_group(number, group)
    _print_blurry(blurry_group(result.images, groups))
    _print_summary(result, groups)


if __name__ == "__main__":
    main()
