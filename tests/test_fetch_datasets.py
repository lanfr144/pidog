import contextlib
import importlib.util
import io
import os
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("fetch_datasets", ROOT / "scripts" / "fetch_datasets.py")
fd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fd)

TN = {"cardboard": 2, "glass": 2, "metal": 1, "paper": 3, "plastic": 2, "trash": 1}
RW = {"Cardboard": 2, "Food Organics": 1, "Glass": 2, "Metal": 1, "Miscellaneous Trash": 1, "Paper": 1, "Plastic": 2,
      "Textile Trash": 1, "Vegetation": 1}


def make_zip(path: Path, top: str, classes: dict, evil=False):
    with zipfile.ZipFile(path, "w") as z:
        for cls, n in classes.items():
            for i in range(1, n + 1):
                z.writestr(f"{top}/{cls}/{cls.replace(' ', '')}{i}.jpg", b"jpg")
        z.writestr("__MACOSX/x/._a.jpg", b"junk")
        z.writestr(f"{top}/readme.txt", b"text")
        if evil:
            z.writestr("../../escape/Glass/evil.jpg", b"jpg")


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.saved = {k: dict(v) for k, v in fd.SOURCES.items()}
        fd.SOURCES["trashnet"]["expected"] = dict(TN)
        fd.SOURCES["realwaste"]["expected"] = {fd.norm_class(k): v for k, v in RW.items()}
        make_zip(self.dir / "tn.zip", "dataset-resized", TN)
        make_zip(self.dir / "rw.zip", "realwaste-main/RealWaste", RW)
        self.args = ["--data-dir", str(self.dir / "data"), "--url", f"trashnet={(self.dir / 'tn.zip').as_uri()}",
                     "--url", f"realwaste={(self.dir / 'rw.zip').as_uri()}"]
        self.env = dict(os.environ)
        os.environ.pop("LABELS", None)
        os.environ.pop("BIN_COLORS", None)
        os.environ.pop("BINS", None)

    def tearDown(self):
        fd.SOURCES.clear()
        fd.SOURCES.update(self.saved)
        os.environ.clear()
        os.environ.update(self.env)
        self.tmp.cleanup()

    def run_main(self, extra=()):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = fd.main(self.args + list(extra))
        return code, buf.getvalue()

    def test_download_tree_manifest_and_licences(self):
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        ext = self.dir / "data" / "external"
        self.assertEqual(len(list((ext / "trashnet").rglob("tn-*.jpg"))), sum(TN.values()))
        self.assertEqual(len(list((ext / "realwaste").rglob("rw-*.jpg"))), sum(RW.values()))
        self.assertTrue((ext / "realwaste" / "food_organics" / "rw-foodorganics1.jpg").is_file())
        self.assertIn("CC BY 4.0", (ext / "realwaste" / "LICENCE.txt").read_text())
        self.assertIn("MIT", (ext / "trashnet" / "LICENCE.txt").read_text())
        self.assertFalse(list(ext.rglob("*.zip")))                       # zips deleted after extraction
        rows = (ext / "manifest.csv").read_text().splitlines()
        self.assertEqual(rows[0], "source,source_class,file,label,licence")
        self.assertEqual(len(rows) - 1, sum(TN.values()) + sum(RW.values()))
        # default classes (bins blue = paper + cardboard, yellow = plastic + metal, white = glass)
        self.assertIn("trashnet,paper,trashnet/paper/tn-paper1.jpg,paper,MIT", rows)
        self.assertIn("realwaste,cardboard,realwaste/cardboard/rw-cardboard1.jpg,cardboard,CC BY 4.0", rows)
        self.assertIn("trashnet,metal,trashnet/metal/tn-metal1.jpg,metal,MIT", rows)
        self.assertIn("realwaste,vegetation,realwaste/vegetation/rw-vegetation1.jpg,,CC BY 4.0", rows)   # no bin
        self.assertEqual(len(list((ext / "labelled" / "glass").iterdir())), TN["glass"] + RW["Glass"])
        self.assertEqual(len(list((ext / "labelled" / "paper").iterdir())) + len(list((ext / "labelled" / "cardboard").iterdir())), 3 + 2 + 2 + 1)

    def test_second_run_downloads_nothing_and_remap_changes_labels(self):
        self.assertEqual(self.run_main()[0], 0)
        (self.dir / "tn.zip").unlink()
        (self.dir / "rw.zip").unlink()                                    # a new download would now fail
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        self.assertIn("nothing to download", out)
        os.environ["LABELS"] = "realwaste9"
        code, out = self.run_main(["--remap"])
        self.assertEqual(code, 0, out)
        ext = self.dir / "data" / "external"
        self.assertEqual(len(list((ext / "labelled" / "food").iterdir())), 1)
        self.assertEqual(len(list((ext / "labelled" / "paper").iterdir())), 3 + 1)
        self.assertIn("(no bin)", out)
        self.assertIn("trashnet,trash,trashnet/trash/tn-trash1.jpg,,MIT", (ext / "manifest.csv").read_text())  # trash is not in realwaste9

    def test_no_cardboard_bin_cardboard_goes_with_paper(self):
        os.environ["BINS"] = "blue=paper,yellow=plastic+metal,white=glass"
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        rows = (self.dir / "data" / "external" / "manifest.csv").read_text()
        self.assertIn("trashnet/cardboard/tn-cardboard1.jpg,paper,", rows)
        self.assertIn("realwaste/cardboard/rw-cardboard1.jpg,paper,", rows)

    def test_remove_tree_tries_again(self):
        victim = self.dir / "victim"
        (victim / "a").mkdir(parents=True)
        real, calls = fd.shutil.rmtree, []

        def flaky(path, *a, **k):
            calls.append(1)
            if len(calls) < 3:
                raise OSError(39, "Directory not empty")
            return real(path, *a, **k)

        with mock.patch.object(fd.shutil, "rmtree", flaky), mock.patch.object(fd.time, "sleep"):
            fd.remove_tree(victim)
        self.assertFalse(victim.exists())
        self.assertEqual(len(calls), 3)

    def test_copy_makes_real_files_not_links(self):
        code, out = self.run_main([])
        self.assertEqual(code, 0, out)
        code, out = self.run_main(["--remap", "--copy"])
        self.assertEqual(code, 0, out)
        files = [p for p in (self.dir / "data" / "external" / "labelled").rglob("*.jpg")]
        self.assertTrue(files)
        self.assertFalse([p for p in files if p.is_symlink()])
        self.assertTrue(all(p.stat().st_size > 0 for p in files))

    def test_most_specific_label_wins_and_unused_label_is_reported(self):
        os.environ["LABELS"] = "paper_cardboard,paper,glass"
        os.environ["BIN_COLORS"] = "paper=pink"
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        rows = (self.dir / "data" / "external" / "manifest.csv").read_text()
        self.assertIn("trashnet/paper/tn-paper1.jpg,paper,", rows)         # paper beats paper_cardboard
        self.assertIn("trashnet/cardboard/tn-cardboard1.jpg,paper_cardboard,", rows)

    def test_incomplete_zip_is_reported(self):
        make_zip(self.dir / "tn.zip", "dataset-resized", {"glass": 1, "paper": 1})
        code, out = self.run_main(["--only", "trashnet"])
        self.assertEqual(code, 1)
        self.assertIn("photos missing", out)

    def test_not_a_zip_and_missing_data_dir(self):
        (self.dir / "tn.zip").write_text("version https://git-lfs.github.com/spec/v1")
        code, out = self.run_main(["--only", "trashnet"])
        self.assertEqual(code, 1)
        self.assertIn("not a zip", out)
        os.environ.pop("DATA_DIR", None)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(fd.main([]), 2)

    def test_zip_slip_is_harmless(self):
        make_zip(self.dir / "tn.zip", "dataset-resized", TN, evil=True)
        self.run_main(["--only", "trashnet"])
        self.assertFalse((self.dir / "escape").exists())
        self.assertFalse((self.dir.parent / "escape").exists())

    def test_data_dir_inside_git_folder_is_refused_unless_ignored(self):
        import subprocess
        repo = self.dir / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / ".gitignore").write_text("ignored_data/\n")
        old = fd.ROOT
        fd.ROOT = repo
        try:
            self.assertTrue(fd.outside_or_ignored(self.dir / "elsewhere"))
            self.assertTrue(fd.outside_or_ignored(repo / "ignored_data"))
            self.assertFalse(fd.outside_or_ignored(repo / "tracked_data"))
            code, out = self.run_main(["--data-dir", str(repo / "tracked_data")])
            self.assertEqual(code, 2)
            self.assertIn("inside the Git folder", out)
            self.assertFalse((repo / "tracked_data").exists())
        finally:
            fd.ROOT = old

    def test_no_dataset_photo_or_zip_is_tracked_by_git(self):
        sys_path = str(ROOT / "scripts")
        import sys
        sys.path.insert(0, sys_path)
        import check_secrets
        try:
            files = check_secrets.git_files()
        except Exception:
            self.skipTest("not a Git repository")
        bad = [f for f in files if re.search(r"(^|/)(tn|rw)-[^/]*\.(jpe?g|png)$", f) or f.endswith((".zip", ".part")) or "/external/" in f"/{f}"]
        self.assertEqual(bad, [])

    def test_cut_connection_is_retried_and_resumed(self):
        import http.client
        data = (self.dir / "rw.zip").read_bytes()
        calls = []

        class Resp:
            def __init__(self, body, status, cut):
                self.body, self.status, self.cut = body, status, cut
                self.headers = {"Content-Length": str(len(body))}
                self.pos = 0

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n):
                if self.cut and self.pos >= self.cut:
                    raise http.client.IncompleteRead(b"")          # what the UCI server did
                chunk = self.body[self.pos:self.pos + min(n, 25)]
                self.pos += len(chunk)
                return chunk

        def fake_urlopen(req, timeout=0):
            rng = req.headers.get("Range")
            start = int(rng.split("=")[1].rstrip("-")) if rng else 0
            calls.append(start)
            return Resp(data[start:], 206 if rng else 200, cut=100 if len(calls) < 3 else 0)

        orig = fd.urllib.request.urlopen
        fd.urllib.request.urlopen = fake_urlopen
        try:
            dest = self.dir / "got.zip"
            with contextlib.redirect_stdout(io.StringIO()):
                fd.download(["http://example.invalid/x.zip"], dest, attempts=5, pause=0)
        finally:
            fd.urllib.request.urlopen = orig
        self.assertEqual(dest.read_bytes(), data)
        self.assertEqual(calls[0], 0)
        self.assertEqual(calls[1], 100)                                  # second try resumes after the 100 bytes received
        self.assertEqual(calls[2], 200)

    def test_download_gives_up_with_a_clear_message(self):
        import http.client
        orig_open, orig_which = fd.urllib.request.urlopen, fd.shutil.which

        def always_cut(req, timeout=0):
            raise http.client.IncompleteRead(b"")

        fd.urllib.request.urlopen, fd.shutil.which = always_cut, lambda name: None
        try:
            with self.assertRaises(RuntimeError) as ctx, contextlib.redirect_stdout(io.StringIO()):
                fd.download(["http://example.invalid/x.zip"], self.dir / "x.zip", attempts=2, pause=0)
        finally:
            fd.urllib.request.urlopen, fd.shutil.which = orig_open, orig_which
        self.assertIn("IncompleteRead", str(ctx.exception))

    def test_dry_run_writes_nothing(self):
        code, out = self.run_main(["--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertFalse((self.dir / "data").exists())


if __name__ == "__main__":
    unittest.main()
