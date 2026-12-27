"""Where the pictures come from (spec section 3): CAMERA=folder | webcam | dog. `grab()` gives a PIL RGB image, or None when there is none.

- FolderCamera: the photos of a folder (sub-folders included), one after the other; `loop` starts again at the end.
- WebcamCamera: OpenCV `VideoCapture` (PC webcam, /dev/video0 in WSL or Docker).
- DogCamera: picamera2 on the Pi (the camera must be free: Buddy and other programs stopped).
`live` tells whether a new `grab()` shows the world now (webcam, dog) or just the next photo (folder).
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


class FolderCamera:
    live = False

    def __init__(self, folder, loop=True):
        self.files = sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() in IMAGE_SUFFIXES)
        if not self.files:
            raise FileNotFoundError(f"no photo in {folder}")
        self.loop, self.i, self.current = loop, 0, None

    def grab(self):
        if self.i >= len(self.files):
            if not self.loop:
                return None
            self.i = 0
        self.current = self.files[self.i]
        self.i += 1
        with Image.open(self.current) as im:
            return im.convert("RGB")

    def restart(self):
        """Walk the photos again from the first one."""
        self.i, self.current = 0, None

    def close(self):
        pass


class WebcamCamera:
    live = True

    def __init__(self, index=0, capture=None):
        if capture is None:
            import cv2
            capture = cv2.VideoCapture(index)
        if not capture.isOpened():
            raise RuntimeError(f"webcam {index} cannot be opened (WSL: usbipd attach, see docs/environment-pc.md)")
        self.capture = capture

    def grab(self):
        ok, frame = self.capture.read()
        if not ok or frame is None:
            return None
        return Image.fromarray(frame[:, :, ::-1])      # OpenCV gives BGR

    def close(self):
        self.capture.release()


class DogCamera:
    live = True

    def __init__(self, picam=None, size=(640, 480)):
        if picam is None:
            from picamera2 import Picamera2           # only on the Pi
            picam = Picamera2()
            picam.configure(picam.create_still_configuration(main={"size": size, "format": "RGB888"}))
            picam.start()
        self.picam = picam

    def grab(self):
        frame = self.picam.capture_array()
        return Image.fromarray(frame[:, :, ::-1]) if frame is not None else None   # RGB888 of libcamera is BGR in memory

    def close(self):
        try:
            self.picam.stop()
            self.picam.close()
        except Exception:
            pass


def make_camera(kind, folder="test_photos"):
    if kind == "folder":
        return FolderCamera(folder)
    if kind == "webcam":
        return WebcamCamera()
    if kind == "dog":
        return DogCamera()
    raise ValueError(f"CAMERA={kind!r}")
