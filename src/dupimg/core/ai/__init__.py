"""Optional local AI: same-scene grouping and photo quality scores.

Needs the `ai` extra (numpy, onnxruntime, mediapipe). Nothing in this package
imports those at module level except `analyzer`, `embedding`, `quality` and
`scenes`, so the rest of the app keeps working without them.
"""

from __future__ import annotations

import importlib.util


def installed() -> bool:
    """True when the packages needed for embeddings and quality scores are importable."""
    return all(importlib.util.find_spec(name) is not None for name in ("numpy", "onnxruntime"))


def faces_installed() -> bool:
    return importlib.util.find_spec("mediapipe") is not None
