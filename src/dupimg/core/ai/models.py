"""Model files: where they live, and downloading them once with a checksum."""

from __future__ import annotations

import hashlib
import os
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

# Bump when a model or the scoring that feeds the cache changes, so cached analyses are redone.
MODEL_VERSION = "clip-b32-q8-single/laion-linear/face-landmarker-1/subsec-time"


@dataclass(frozen=True, slots=True)
class Model:
    filename: str
    url: str
    sha256: str
    size: int


CLIP = Model(
    "clip_vit_b32_vision_quantized.onnx",
    "https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/main/onnx/vision_model_quantized.onnx",
    "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299",
    89_117_001,
)
FACES = Model(
    "face_landmarker.task",
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task",
    "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff",
    3_758_596,
)
# The LAION aesthetic head is tiny and ships inside the package.
AESTHETIC_WEIGHTS = Path(__file__).with_name("aesthetic_b32.npy")


def models_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".cache"
    return Path(base) / "dupimg" / "models"


def path(model: Model) -> Path:
    return models_dir() / model.filename


def required() -> list[Model]:
    from . import faces_installed

    return [CLIP, FACES] if faces_installed() else [CLIP]


def missing() -> list[Model]:
    return [model for model in required() if not path(model).is_file()]


def download(
    models: list[Model],
    progress: Callable[[int, int], None] | None = None,
    cancel: Callable[[], bool] | None = None,
) -> None:
    """Fetch `models`, verifying each checksum before it replaces anything on disk."""
    total = sum(model.size for model in models)
    done = 0
    models_dir().mkdir(parents=True, exist_ok=True)
    for model in models:
        target = path(model)
        partial = target.with_suffix(target.suffix + ".part")
        digest = hashlib.sha256()
        try:
            with urllib.request.urlopen(model.url, timeout=60) as response, partial.open("wb") as out:
                while chunk := response.read(1 << 20):
                    if cancel and cancel():
                        raise InterruptedError("download cancelled")
                    out.write(chunk)
                    digest.update(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done, total)
            if digest.hexdigest() != model.sha256:
                raise OSError(f"{model.filename}: checksum mismatch, the download is corrupt or the file changed upstream")
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)
