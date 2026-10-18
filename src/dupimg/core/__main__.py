"""Debug printout of duplicate groups: python -m dupimg.core <folder>... [--threshold N] [--ai]"""

from __future__ import annotations

import argparse

from ..util import human_size, plural
from . import ai
from .ai.analysis import reasons, scores
from .cache import HashCache
from .grouping import DEFAULT_SCENE_SIMILARITY, DEFAULT_THRESHOLD, build_groups
from .pipeline import run_scan


def _show_download(phase: str, done: int, total: int) -> None:
    if phase == "downloading":
        print(f"\rDownloading AI models: {human_size(done)} / {human_size(total)}", end="", flush=True)
        if done == total:
            print()


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m dupimg.core", description=__doc__)
    parser.add_argument("folders", nargs="+")
    parser.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD)
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--ai", action="store_true", help="score photo quality and group photos of the same scene")
    parser.add_argument("--scene-similarity", type=float, default=DEFAULT_SCENE_SIMILARITY)
    args = parser.parse_args()
    if args.ai and not ai.installed():
        parser.error("--ai needs the ai extra: uv sync --extra ai")

    cache = None if args.no_cache else HashCache()
    try:
        result = run_scan(args.folders, cache, progress=_show_download, analyze=args.ai)
    finally:
        if cache:
            cache.close()

    groups = build_groups(result.images, args.threshold, result.scene_pairs, args.scene_similarity)
    for number, group in enumerate(groups, 1):
        print(f"\nGroup {number}: {group.kind}, distance <= {group.max_distance}, {human_size(group.reclaimable)} reclaimable")
        analysed = all(image.analysis for image in group.images)
        quality = scores([image.analysis for image in group.images]) if analysed else []
        sharpest = max(image.analysis.sharpness for image in group.images) if analysed else 0.0
        for index, image in enumerate(group.images):
            mark = "remove" if image.file.path in group.suggested else "keep  "
            note = ""
            if analysed:
                flaws = ", ".join(reasons(image.analysis, sharpest))
                note = f"  score {quality[index]:5.2f}" + (f" ({flaws})" if flaws else "")
            print(f"  {mark} {image.width}x{image.height} {human_size(image.file.size):>9}  {image.file.path}{note}")
    total = sum(group.reclaimable for group in groups)
    print(f"\n{len(result.images)} images, {plural(len(groups), 'group')}, {human_size(total)} reclaimable, {len(result.skipped)} skipped")
    for path, reason in result.skipped:
        print(f"  skipped {path}: {reason}")


if __name__ == "__main__":
    main()
