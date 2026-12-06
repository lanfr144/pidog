import importlib.util
import os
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
    return cv2 is not None and cnp.haar_dir(cv2) is not None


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


class HaarFolderTests(unittest.TestCase):
    def test_works_without_cv2_data_attribute(self):
        # Ubuntu's python3-opencv has no cv2.data: the folder must still be found (or None), never an AttributeError
        class Fake:  # no 'data' attribute
            pass
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "haarcascade_frontalface_default.xml").write_text("<x/>")
            old = os.environ.get("OPENCV_HAAR_DIR")
            os.environ["OPENCV_HAAR_DIR"] = tmp
            try:
                self.assertEqual(cnp.haar_dir(Fake()), Path(tmp))
            finally:
                os.environ.pop("OPENCV_HAAR_DIR", None) if old is None else os.environ.__setitem__("OPENCV_HAAR_DIR", old)
        os.environ.pop("OPENCV_HAAR_DIR", None)
        self.assertTrue(cnp.haar_dir(Fake()) is None or cnp.haar_dir(Fake()).is_dir())


class NoCascadeTests(unittest.TestCase):
    def test_clear_message_when_detectors_missing(self):
        original = cnp.load_detectors
        cnp.load_detectors = lambda: (_ for _ in ()).throw(RuntimeError("missing"))
        try:
            self.assertEqual(cnp.main(["."]), 3)
        finally:
            cnp.load_detectors = original
