"""Finding and downloading the AI model files. Needs no AI packages and no network."""

import hashlib
import io
import urllib.request
from pathlib import Path

import pytest

from dupimg.core import ai
from dupimg.core.ai import models


def model(name: str, content: bytes) -> models.Model:
    return models.Model(name, f"https://models.test/{name}", hashlib.sha256(content).hexdigest(), len(content))


class Response(io.BytesIO):
    """Sends a few bytes per read, like a slow connection, and can drop part-way."""

    def __init__(self, content: bytes, drop_after: int | None = None) -> None:
        super().__init__(content)
        self._drop_after = drop_after

    def read(self, _size=-1) -> bytes:
        if self._drop_after is not None and self.tell() >= self._drop_after:
            raise ConnectionResetError("connection lost")
        return super().read(4)


@pytest.fixture
def server(monkeypatch) -> dict[str, Response]:
    """Responses by file name."""
    responses: dict[str, Response] = {}
    monkeypatch.setattr(urllib.request, "urlopen", lambda url, timeout: responses[url.rsplit("/", 1)[1]])
    return responses


def files() -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in models.models_dir().iterdir()}


def test_download_installs_every_model_and_reports_total_progress(server):
    server.update({"a.onnx": Response(b"123456"), "b.task": Response(b"abcd")})
    events = []
    models.download([model("a.onnx", b"123456"), model("b.task", b"abcd")], lambda *event: events.append(event))
    assert files() == {"a.onnx": b"123456", "b.task": b"abcd"}
    assert events == [(4, 10), (6, 10), (10, 10)]


def test_failed_checksum_keeps_the_existing_model(server):
    models.models_dir().mkdir(parents=True)
    (models.models_dir() / "a.onnx").write_bytes(b"old model")
    server["a.onnx"] = Response(b"tampered")
    with pytest.raises(OSError, match="a.onnx: checksum mismatch"):
        models.download([model("a.onnx", b"expected")])
    assert files() == {"a.onnx": b"old model"}


def test_lost_connection_keeps_finished_models_and_leaves_no_partial_file(server):
    server.update({"a.onnx": Response(b"123456"), "b.task": Response(b"abcdefgh", drop_after=4)})
    with pytest.raises(ConnectionResetError):
        models.download([model("a.onnx", b"123456"), model("b.task", b"abcdefgh")])
    assert files() == {"a.onnx": b"123456"}


def test_cancelled_download_keeps_the_existing_model_and_leaves_no_partial_file(server):
    models.models_dir().mkdir(parents=True)
    (models.models_dir() / "a.onnx").write_bytes(b"old model")
    server["a.onnx"] = Response(b"new model")
    received = []
    with pytest.raises(InterruptedError):
        models.download([model("a.onnx", b"new model")], lambda *event: received.append(event), lambda: bool(received))
    assert received == [(4, 9)]
    assert files() == {"a.onnx": b"old model"}


def test_only_models_that_are_needed_and_not_on_disk_are_missing(monkeypatch):
    monkeypatch.setattr(ai, "faces_installed", lambda: True)
    assert models.missing() == [models.CLIP, models.FACES]
    models.models_dir().mkdir(parents=True)
    models.path(models.CLIP).write_bytes(b"model")
    assert models.missing() == [models.FACES]
    monkeypatch.setattr(ai, "faces_installed", lambda: False)  # face checks are optional
    assert models.missing() == []


def test_models_go_to_the_home_folder_without_localappdata(monkeypatch, tmp_path):
    monkeypatch.delenv("LOCALAPPDATA")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert models.models_dir() == tmp_path / ".cache" / "dupimg" / "models"


@pytest.mark.parametrize(
    ("absent", "ai_ready", "faces_ready"),
    [(None, True, True), ("numpy", False, True), ("onnxruntime", False, True), ("mediapipe", True, False)],
)
def test_ai_needs_numpy_and_onnxruntime_but_faces_are_optional(monkeypatch, absent, ai_ready, faces_ready):
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None if name == absent else object())
    assert (ai.installed(), ai.faces_installed()) == (ai_ready, faces_ready)
