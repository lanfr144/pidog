"""Tests unitaires pour MockVilib et le suivi de couleur hors-ligne dans WSL."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from pidog_app import MockPidog, MockVilib, get_vilib
from pidog_app.behaviors import track_color_step


@pytest.fixture
def vilib():
    cls = get_vilib(force_mock=True, verbose=False)
    cls.camera_start(size=(640, 480))
    yield cls
    cls.camera_close()


@pytest.fixture
def dog() -> MockPidog:
    instance = MockPidog(verbose=False)
    yield instance
    instance.close()


def test_get_vilib_returns_mock_in_wsl(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PIDOG_MOCK", raising=False)
    cls = get_vilib(verbose=False)
    assert cls is MockVilib


def test_camera_lifecycle_and_display(vilib) -> None:
    assert vilib.camera_run is True
    assert vilib.camera_size == (640, 480)
    assert isinstance(vilib.img, np.ndarray)
    assert vilib.img.shape == (480, 640, 3)

    vilib.display(local=False, web=True)
    assert vilib.imshow_flag is False
    assert vilib.web_display_flag is True


def test_display_before_camera_start_raises() -> None:
    MockVilib.reset(verbose=False)
    with pytest.raises(RuntimeError):
        MockVilib.display()


def test_take_photo_writes_real_jpeg(vilib, tmp_path: Path) -> None:
    ok = vilib.take_photo("capture_test", path=tmp_path)
    out_file = tmp_path / "capture_test.jpg"

    assert ok is True
    assert out_file.is_file()
    assert out_file.stat().st_size > 0


def test_qr_and_face_simulation(vilib) -> None:
    vilib.face_detect_switch(True)
    vilib.set_simulated_face(x=320, y=240, w=100, h=120, n=1)
    assert vilib.detect_obj_parameter["human_n"] == 1
    assert vilib.detect_obj_parameter["human_x"] == 320

    vilib.qrcode_detect_switch(True)
    vilib.set_simulated_qr("https://example.com/pidog", x=200, y=150, w=80, h=80)
    assert vilib.detect_obj_parameter["qr_data"] == "https://example.com/pidog"
    assert vilib.detect_obj_parameter["qr_list"] == ["https://example.com/pidog"]


@pytest.mark.parametrize(
    ("color_x", "color_n", "expected"),
    [
        (0, 0, "not_found"),
        (120, 1, "left"),
        (320, 1, "centered"),
        (520, 1, "right"),
    ],
)
def test_track_color_step(
    dog: MockPidog,
    vilib,
    color_x: int,
    color_n: int,
    expected: str,
) -> None:
    vilib.color_detect("red")
    vilib.set_simulated_color(x=color_x, y=240, w=50, h=50, n=color_n)

    result = track_color_step(dog, vilib, deadzone_px=40)

    assert result == expected
