"""The compare dialog: every photo of a group zoomed and moved together."""

from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QPushButton

from conftest import make_picture
from dupimg.core.dedupe.grouping import build_groups
from dupimg.core.imaging.hashing import HashedImage
from dupimg.core.imaging.scanner import ImageFile
from dupimg.ui.dedupe import compare_dialog
from dupimg.ui.dedupe.compare_dialog import CompareDialog

pytestmark = pytest.mark.usefixtures("no_desktop")


@pytest.fixture
def group(tmp_path):
    photos = []
    for index, size in enumerate([(640, 480), (1280, 960), (640, 480)]):
        path = tmp_path / f"{index}.png"
        make_picture(1, size).save(path)
        photos.append(HashedImage(ImageFile(path, 10 - index, 0), None, 0, *size))
    (made,) = build_groups(photos)
    return made


@pytest.fixture
def dialog(qtbot, group):
    made = CompareDialog(group, {group.images[2].file.path}, ["a", "b", "c"])
    qtbot.addWidget(made)
    made.show()
    qtbot.waitUntil(lambda: all(pane.view.has_pixmap() for pane in made.panes.values()), timeout=5000)
    return made


def views(dialog):
    return [pane.view for pane in dialog.panes.values()]


def wheel(view, notches: int) -> None:
    centre = QPointF(view.viewport().rect().center())
    event = QWheelEvent(
        centre, view.viewport().mapToGlobal(centre), QPoint(), QPoint(0, 120 * notches),
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False,
    )
    view.wheelEvent(event)


def test_every_photo_of_the_group_is_shown_with_its_mark_and_note(dialog, group):
    assert list(dialog.panes) == [str(image.file.path) for image in group.images]
    assert [pane.remove_box.isChecked() for pane in dialog.panes.values()] == [False, False, True]
    assert dialog.windowTitle() == "Compare 3 photos"


def test_zooming_one_photo_zooms_every_photo_to_the_same_spot(dialog):
    first, second, third = views(dialog)
    wheel(first, 3)
    assert first.zoom == pytest.approx(1.25**3)
    assert second.zoom == third.zoom == first.zoom
    first.horizontalScrollBar().setValue(first.horizontalScrollBar().maximum())
    # The photos differ in size, so they line up by fractions of the photo, not by pixels.
    assert second.centre().x() == pytest.approx(first.centre().x(), abs=0.02)
    assert first.centre().x() > 0.55


def test_zoom_stays_between_fitting_and_the_limit(dialog):
    first = views(dialog)[0]
    wheel(first, -2)
    assert first.zoom == 1.0
    wheel(first, 100)
    assert first.zoom == compare_dialog.MAX_ZOOM


def test_close_up_goes_closer_each_time_and_fit_shows_everything(dialog):
    buttons = {button.text(): button for button in dialog.findChildren(QPushButton)}
    buttons["Close-up"].click()
    assert {view.zoom for view in views(dialog)} == {compare_dialog.CLOSE_UP}
    buttons["Close-up"].click()
    assert {view.zoom for view in views(dialog)} == {compare_dialog.CLOSE_UP * 2}
    buttons["Fit"].click()
    assert {view.zoom for view in views(dialog)} == {1.0}


def test_remove_box_reports_the_choice_and_can_be_overruled(qtbot, dialog, group):
    path = group.images[0].file.path
    with qtbot.waitSignal(dialog.remove_toggled) as signal:
        dialog.panes[str(path)].remove_box.click()
    assert signal.args == [path, True]
    dialog.set_removed(path, False)
    assert not dialog.panes[str(path)].remove_box.isChecked()


def test_a_photo_that_cannot_be_decoded_says_so(qtbot, tmp_path):
    broken = tmp_path / "broken.jpg"
    broken.write_bytes(b"not a picture")
    images = [HashedImage(ImageFile(broken, 1, 0), None, 0, 1, 1), HashedImage(ImageFile(Path("gone.jpg"), 1, 0), None, 0, 1, 1)]
    (group,) = build_groups(images)
    made = CompareDialog(group, set())
    qtbot.addWidget(made)
    pane = made.panes[str(broken)]
    qtbot.waitUntil(lambda: bool(pane.view.scene().items()) and len(pane.view.scene().items()) > 1, timeout=5000)
    assert not pane.view.has_pixmap()
    made.reject()


@pytest.mark.parametrize(("count", "columns"), [(1, 1), (2, 2), (4, 2), (5, 3), (9, 3), (10, 4)])
def test_grid_is_roughly_square(count, columns):
    assert compare_dialog._columns(count) == columns
