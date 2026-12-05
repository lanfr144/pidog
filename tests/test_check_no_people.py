import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_no_people", ROOT / "scripts" / "check_no_people.py")
cnp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cnp)

try:
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    cv2 = None


def _has_cascades():
    return cv2 is not None and (Path(getattr(cv2.data, "haarcascades", "")) / "haarcascade_frontalface_default.xml").is_file()


@unittest.skipUnless(_has_cascades(), "OpenCV 4.x with Haar files not installed here")
class NoPeopleTests(unittest.TestCase):
    def test_plain_object_passes_and_bad_file_is_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            img = np.full((480, 640, 3), 235, np.uint8)
            cv2.rectangle(img, (250, 150), (390, 400), (200, 120, 30), -1)  # a plain "bottle"
            cv2.imwrite(str(Path(tmp) / "vert_bottle_001.jpg"), img)
            self.assertEqual(cnp.main([tmp]), 0)
            (Path(tmp) / "broken.jpg").write_bytes(b"not an image")
            self.assertEqual(cnp.main([tmp]), 1)


if __name__ == "__main__":
    unittest.main()


class NoCascadeTests(unittest.TestCase):
    def test_clear_message_when_detectors_missing(self):
        original = cnp.load_detectors
        cnp.load_detectors = lambda: (_ for _ in ()).throw(RuntimeError("missing"))
        try:
            self.assertEqual(cnp.main(["."]), 3)
        finally:
            cnp.load_detectors = original
