"""What the AI pass learned about one photo, and how photos compare.

Pure Python on purpose: the keeper, the cache and the UI use this module
whether or not the `ai` extra is installed.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from statistics import median


@dataclass(frozen=True, slots=True)
class Analysis:
    embedding: bytes  # 512 little-endian float16 values, L2-normalised
    sharpness: float  # Laplacian variance of the faces, or of the sharpest tiles
    highlights: float  # share of blown-out pixels
    shadows: float  # share of crushed-black pixels
    aesthetic: float  # LAION aesthetic score, roughly 1-10
    faces: int
    eyes_closed: float  # worst face: 0 = open, 1 = shut
    taken_at: float  # EXIF capture time as a timestamp, else the file's mtime


# Below these, a photo is called out in the review pane.
BLURRY_RATIO = 0.5  # sharpness relative to the sharpest photo in the group
EYES_CLOSED = 0.5
CLIPPED = 0.15
# A same-scene photo is only suggested for removal when it is this many points behind the keeper.
REJECT_GAP = 1.5
# A photo in no group is listed as blurry below this share of the sharpness of photos taken around it.
BLUR_CANDIDATE = 0.35
# "Around it": within this many seconds. With fewer than BLUR_NEIGHBOURS photos there, the whole folder.
BLUR_WINDOW = 120.0
BLUR_NEIGHBOURS = 5


def _relative_sharpness(analysis: Analysis, sharpest: float) -> float:
    return analysis.sharpness / sharpest if sharpest > 0 else 1.0


def scores(analyses: Sequence[Analysis]) -> list[float]:
    """Quality of each photo relative to the others it is compared with. Higher is better.

    Starts from the aesthetic score, then takes off points for being softer than
    the sharpest photo, for closed eyes and for clipped highlights or shadows.
    """
    sharpest = max((analysis.sharpness for analysis in analyses), default=0.0)
    result = []
    for analysis in analyses:
        score = analysis.aesthetic
        score += 1.5 * max(-3.0, math.log2(max(_relative_sharpness(analysis, sharpest), 1e-6)))
        if analysis.faces:
            score -= 4.0 * analysis.eyes_closed
        score -= 10.0 * max(0.0, analysis.highlights - 0.02)
        score -= 10.0 * max(0.0, analysis.shadows - 0.05)
        result.append(score)
    return result


def blurry(analysis: Analysis, sharpest: float) -> bool:
    return _relative_sharpness(analysis, sharpest) < BLURRY_RATIO


def reasons(analysis: Analysis, sharpest: float) -> list[str]:
    """Short, human-readable problems with one photo."""
    found = []
    if blurry(analysis, sharpest):
        found.append("blurry")
    if analysis.faces and analysis.eyes_closed >= EYES_CLOSED:
        found.append("eyes closed")
    if analysis.highlights >= CLIPPED:
        found.append("overexposed")
    if analysis.shadows >= CLIPPED:
        found.append("too dark")
    return found


def assess(analyses: Sequence[Analysis]) -> list[tuple[float, list[str]]]:
    """The (score, reasons) of each photo, judged against the others."""
    sharpest = max((analysis.sharpness for analysis in analyses), default=0.0)
    return [(score, reasons(analysis, sharpest)) for analysis, score in zip(analyses, scores(analyses))]


def blur_ratios(analyses: Sequence[Analysis], window: float = BLUR_WINDOW) -> list[float]:
    """Each photo's sharpness as a share of the median sharpness of photos taken within `window` seconds.

    Comparing with nearby photos means a dark room is judged against the dark room,
    not against a bright hall photographed an hour later.
    """
    if not analyses:
        return []
    everyone = median(analysis.sharpness for analysis in analyses)
    order = sorted(range(len(analyses)), key=lambda index: analyses[index].taken_at)
    times = [analyses[index].taken_at for index in order]
    ratios = [1.0] * len(analyses)
    first = last = 0  # the photos at positions first..last-1 are within the window
    for position, index in enumerate(order):
        while times[first] < times[position] - window:
            first += 1
        while last < len(order) and times[last] <= times[position] + window:
            last += 1
        nearby = [analyses[order[other]].sharpness for other in range(first, last)]
        reference = median(nearby) if len(nearby) >= BLUR_NEIGHBOURS else everyone
        if reference > 0:
            ratios[index] = analyses[index].sharpness / reference
    return ratios
