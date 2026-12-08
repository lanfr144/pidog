import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("make_bins_pdf", ROOT / "scripts" / "make_bins_pdf.py")
try:
    mb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mb)
except ImportError:  # OpenCV or Pillow missing
    mb = None


@unittest.skipIf(mb is None, "OpenCV/Pillow missing")
class BinsPdf(unittest.TestCase):
    def test_layout(self):
        self.assertEqual(mb.layout(3, 8.1, 12, 42.0), (3, 1))
        self.assertEqual(mb.layout(4, 8.1, 12, 42.0), (2, 2))       # 4 bins at 12 cm do not fit on one A3: 2 + 2
        self.assertEqual(mb.layout(9, 8.1, 12, 42.0), (3, 3))

    def test_real_size_and_centring(self):
        from pidog_recycling import config
        bins = config.build_bins({}, 35.0, ROOT)
        self.assertEqual(len(bins), 3)
        pages = mb.make_pages(bins, "fr", 12.0)
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0].size, (mb.px(42.0), mb.px(29.7)))
        import numpy as np
        a = np.asarray(pages[0].convert("L"))[: mb.px(mb.A3_CM[1] - 3.5)]   # without the footer
        ys, xs = np.where(a < 235)
        # the group of bins is centred horizontally (within 1 cm) and the bin is 14.5 cm high
        left, right = xs.min(), a.shape[1] - 1 - xs.max()
        self.assertLess(abs(left - right), mb.px(1.0))
        # the footer is excluded, so the first dark rows are the lids: the bins start below the top margin
        self.assertGreater(ys.min(), mb.px(3))

    def test_pdf_is_a3_landscape(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.pdf"
            old = dict(os.environ)
            for name in ("LABELS", "BINS", "BIN_COLORS", "BIN_YAWS"):
                os.environ.pop(name, None)
            try:
                self.assertEqual(mb.main(["--out", str(out)]), 0)
            finally:
                os.environ.clear()
                os.environ.update(old)
            data = out.read_bytes()
            self.assertTrue(data.startswith(b"%PDF"))
            self.assertIn(b"/MediaBox [ 0 0 1190", data)


if __name__ == "__main__":
    unittest.main()
