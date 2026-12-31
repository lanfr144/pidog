"""The application chain with fakes: locator, classifier, decision, gestures, pipeline, log, web page, app wiring (AC-01 to AC-09, AC-17)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from pidog_recycling import config  # noqa: E402
from pidog_recycling.camera import FolderCamera, WebcamCamera  # noqa: E402
from pidog_recycling.classifier import Classifier, ModelError  # noqa: E402
from pidog_recycling.decision import decide  # noqa: E402
from pidog_recycling.gesture import ArmActuator, DogActuator, SimActuator  # noqa: E402
from pidog_recycling.locator import locate  # noqa: E402
from pidog_recycling.logstore import LogError, LogStore  # noqa: E402
from pidog_recycling.pipeline import Pipeline  # noqa: E402
from pidog_recycling.web import create_app  # noqa: E402

CLASSES = ["paper", "cardboard", "glass", "plastic", "metal", "inconnu"]


def settings(**env):
    base = {"CAMERA": "folder", "GESTURE": "sim"}
    base.update(env)
    root = Path(tempfile.mkdtemp())            # empty flag files = PIDOG_STATUS unavailable, the real labels.json
    (root / "labels.json").write_text((ROOT / "labels.json").read_text(encoding="utf-8"), encoding="utf-8")
    return config.load_settings(base, root=root, pi=False, has_webcam=False)


def picture(cx=320, cy=240, w=640, h=480, r=70, colour=(180, 40, 40)):
    img = Image.new("RGB", (w, h), (235, 235, 235))
    if cx is not None:
        ImageDraw.Draw(img).ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour)
    return img


class FakeClassifier:
    classes, unsure = CLASSES, "inconnu"

    def __init__(self, best="plastic", p=0.95):
        self.best, self.p = best, p

    def probs(self, image):
        rest = (1 - self.p) / (len(CLASSES) - 1)
        return {c: (self.p if c == self.best else rest) for c in CLASSES}


class FakeCamera:
    live = False

    def __init__(self, image):
        self.image, self.grabs = image, 0

    def grab(self):
        self.grabs += 1
        return self.image


class Locator(unittest.TestCase):
    def test_centred_object(self):
        loc = locate(picture())
        self.assertIsNotNone(loc)
        self.assertLess(abs(loc.dx), 8)
        self.assertLess(abs(loc.dy), 8)

    def test_offset_has_the_sign_of_the_side(self):
        self.assertGreater(locate(picture(cx=480)).dx, 100)       # right of the centre: positive
        self.assertLess(locate(picture(cx=160)).dx, -100)

    def test_empty_background_gives_none(self):
        self.assertIsNone(locate(picture(cx=None)))

    def test_object_covering_everything_is_refused(self):
        self.assertIsNone(locate(picture(r=900)))

    def test_largest_object_wins(self):
        img = picture(cx=480, r=70)
        ImageDraw.Draw(img).ellipse((100, 100, 120, 120), fill=(0, 0, 200))
        self.assertGreater(locate(img).dx, 100)


class Decision(unittest.TestCase):
    def test_sure_goes_to_its_bin(self):
        s = settings()
        d = decide(s, FakeClassifier("plastic", 0.95).probs(None))
        self.assertTrue(d.sure)
        self.assertEqual(d.bin.colour, "yellow")

    def test_below_limit_is_unsure_equal_is_sure(self):
        s = settings(CONF_THRESHOLD="0.80")
        self.assertFalse(decide(s, FakeClassifier("glass", 0.79).probs(None)).sure)
        self.assertTrue(decide(s, {"glass": 0.80, "inconnu": 0.20}).sure)

    def test_limit_per_class(self):                               # spec 5.10
        s = settings(CONF_THRESHOLD="0.80", LABELS="", CONF_THRESHOLDS="")
        self.assertEqual(decide(s, {"plastic": 0.85, "glass": 0.15}).decision, "plastic")

    def test_inconnu_is_never_pointed_at(self):
        d = decide(settings(), {"inconnu": 0.99, "glass": 0.01})
        self.assertEqual(d.decision, "inconnu")
        self.assertIsNone(d.bin)

    def test_cardboard_uses_the_paper_bin(self):
        self.assertEqual(decide(settings(), {"cardboard": 0.9, "glass": 0.1}).bin.colour, "blue")


class ClassifierTests(unittest.TestCase):
    def folder(self, classes=CLASSES):
        d = Path(tempfile.mkdtemp())
        (d / "classes.json").write_text(json.dumps({"classes": classes, "unsure": "inconnu", "input": "input"}))
        return d

    class Session:
        def __init__(self, logits):
            self.logits = logits

        def run(self, _, feed):
            assert feed["input"].shape == (1, 3, 224, 224) and feed["input"].dtype == np.float32
            return [np.array([self.logits], dtype=np.float32)]

    def test_probabilities_add_up_to_one(self):
        c = Classifier(self.folder(), session=self.Session([0, 0, 0, 5, 0, 0]))
        p = c.probs(picture())
        self.assertAlmostEqual(sum(p.values()), 1.0, places=6)
        self.assertEqual(max(p, key=p.get), "plastic")

    def test_missing_files_and_wrong_size(self):
        with self.assertRaises(ModelError):
            Classifier(Path(tempfile.mkdtemp()))
        with self.assertRaises(ModelError):
            Classifier(self.folder(), session=None)               # classes.json but no recycling.onnx
        with self.assertRaises(ModelError):
            Classifier(self.folder(), session=self.Session([1, 2, 3])).probs(picture())


class Cameras(unittest.TestCase):
    def test_folder_walks_subfolders_and_loops(self):
        d = Path(tempfile.mkdtemp())
        (d / "glass").mkdir()
        picture().save(d / "a.jpg")
        picture().save(d / "glass" / "b.png")
        (d / "notes.txt").write_text("x")
        cam = FolderCamera(d)
        self.assertEqual([cam.grab().size, cam.grab().size, cam.grab().size], [(640, 480)] * 3)
        once = FolderCamera(d, loop=False)
        once.grab(), once.grab()
        self.assertIsNone(once.grab())

    def test_empty_folder_stops(self):
        with self.assertRaises(FileNotFoundError):
            FolderCamera(tempfile.mkdtemp())

    def test_webcam_gives_rgb_from_bgr(self):
        class Cap:
            def isOpened(self): return True
            def read(self): return True, np.full((4, 4, 3), (0, 0, 255), dtype=np.uint8)   # BGR red
            def release(self): pass
        self.assertEqual(WebcamCamera(capture=Cap()).grab().getpixel((0, 0)), (255, 0, 0))


class Restart(unittest.TestCase):
    def test_folder_camera_goes_back_to_the_first_photo(self):
        d = Path(tempfile.mkdtemp())
        for name, colour in (("a.jpg", (255, 0, 0)), ("b.jpg", (0, 255, 0))):
            Image.new("RGB", (8, 8), colour).save(d / name)
        cam = FolderCamera(d)
        first = cam.grab().getpixel((0, 0))
        cam.grab()
        cam.restart()
        self.assertEqual(cam.grab().getpixel((0, 0)), first)

    def test_archive_moves_the_log_and_deletes_nothing(self):
        st = LogStore(tempfile.mkdtemp(), tempfile.mkdtemp(), ["paper"])
        e = st.add(picture(), "paper", {"paper": .9}, 0.8, "paper")
        st.correct(e["id"], "paper")
        self.assertEqual(st.archive(), 1)
        self.assertEqual(st.entries(), [])
        self.assertEqual(list(st.photos.iterdir()), [])
        moved = list((st.dir / "archive").iterdir())
        self.assertEqual(len(moved), 1)
        self.assertEqual(len(moved[0].joinpath("log.jsonl").read_text().splitlines()), 1)
        self.assertTrue((moved[0] / "photos" / f"{e['id']}.jpg").is_file())
        self.assertTrue((st.corrections / "paper" / f"{e['id']}.jpg").is_file())     # corrections stay
        self.assertEqual(st.archive(), 0)                                           # empty log: nothing to move
        self.assertEqual(len(list((st.dir / "archive").iterdir())), 1)

    def test_page_restart_clears_log_and_restarts_the_walk(self):
        d = Path(tempfile.mkdtemp())
        picture(cx=None).save(d / "a_empty.jpg")                  # a photo without object first
        picture().save(d / "b_object.jpg")
        s = settings()
        store = LogStore(tempfile.mkdtemp(), tempfile.mkdtemp(), ["paper", "cardboard", "glass", "plastic", "metal"])
        pipe = Pipeline(s, FolderCamera(d), FakeClassifier("glass", 0.95), SimActuator(s, out=lambda x: None), store)
        client = create_app(pipe, store, s).test_client()
        self.assertEqual(client.post("/api/run").get_json()["state"], "aucun")     # empty photo: nothing logged
        self.assertEqual(client.post("/api/run").get_json()["state"], "decision")
        self.assertEqual(len(client.get("/api/log").get_json()), 1)
        r = client.post("/api/restart").get_json()
        self.assertEqual((r["ok"], r["archived"]), (True, 1))
        self.assertEqual(client.get("/api/log").get_json(), [])
        self.assertEqual(client.get("/api/state").get_json()["last"]["state"], "start")
        self.assertEqual(client.post("/api/run").get_json()["state"], "aucun")     # back to the first photo
        self.assertIn("Clear the log and start again", client.get("/").get_data(as_text=True))


class Gestures(unittest.TestCase):
    def test_sure_turns_says_wags_and_returns(self):
        s, lines = settings(), []
        a = SimActuator(s, out=lines.append)
        a.act(decide(s, FakeClassifier("plastic", 0.95).probs(None)))
        text = "\n".join(lines)
        self.assertIn("[SIM] head yaw=19", text)
        self.assertIn("Bac jaune", text)
        self.assertIn("wag_tail", text)
        self.assertEqual(a.state["yaw"], 0.0)

    def test_unsure_tilts_head_and_says_so_without_tail(self):
        s, lines = settings(), []
        a = SimActuator(s, tilt_roll=16, out=lines.append)
        a.act(decide(s, FakeClassifier("glass", 0.30).probs(None)))
        text = "\n".join(lines)
        self.assertIn("roll=16", text)
        self.assertIn("pas sûr", text)
        self.assertNotIn("wag_tail", text)

    def test_pose_outside_the_limits_is_refused(self):
        a = SimActuator(settings(), out=lambda x: None)
        with self.assertRaises(ValueError):
            a.head_to(36)
        with self.assertRaises(ValueError):
            a.head_to(0, 21)

    def test_dog_actuator_uses_parts_and_voice_file(self):
        s = settings()
        calls, played = [], []

        class Parts:
            def head_to(self, yaw, pitch, speed, roll): calls.append(("head", yaw, pitch, speed, roll))
            def wag(self, steps, speed): calls.append(("wag", steps, speed))
            def centre(self, speed): calls.append(("centre", speed))
        a = DogActuator(s, Parts(), played.append, voice_dir="voice", fmt="wav", speed=99)
        a.act(decide(s, FakeClassifier("glass", 0.95).probs(None)))
        self.assertEqual(played, ["voice/white.wav"])
        self.assertTrue(all(c[3] <= 60 for c in calls if c[0] == "head"))     # speed never above 60
        self.assertEqual(calls[-1][0], "centre")
        self.assertEqual(a.state["yaw"], 0.0)

    def test_arm_posts_once_and_failure_counts_as_unsure(self):
        s, sent = settings(), []

        class Resp:
            def __init__(self, code): self.status_code = code

        arm = ArmActuator(s, "http://arm.invalid/", post=lambda url, json, timeout: (sent.append((url, json)), Resp(200))[1])
        self.assertTrue(arm.act(decide(s, FakeClassifier("glass", 0.95).probs(None)), "x1"))
        self.assertEqual(sent[0][0], "http://arm.invalid/sort")
        self.assertEqual(sent[0][1]["bin"], "white")

        def boom(url, json, timeout): raise OSError("down")
        arm = ArmActuator(s, "http://arm.invalid", post=boom)
        self.assertFalse(arm.act(decide(s, FakeClassifier("glass", 0.95).probs(None))))
        self.assertIn("pas sûr", arm.state["said"])


class Rounds(unittest.TestCase):
    def build(self, image, best="plastic", p=0.95, px=13.3, locate_fn=locate, **env):
        s = settings(**env)
        lines = []
        store = LogStore(tempfile.mkdtemp(), tempfile.mkdtemp(), [c for c in CLASSES if c != "inconnu"])
        actuator = SimActuator(s, out=lines.append)
        pipe = Pipeline(s, FakeCamera(image), FakeClassifier(best, p), actuator, store, locate_fn=locate_fn, px_per_deg=px)
        return pipe, store, lines

    def test_centred_object_sure(self):
        pipe, store, lines = self.build(picture())
        r = pipe.run_once()
        self.assertEqual((r.state, r.decision.decision, r.moves), ("decision", "plastic", []))
        e = store.entries()
        self.assertEqual(len(e), 1)
        self.assertEqual((e[0]["decision"], e[0]["predicted"], e[0]["human_label"]), ("plastic", "plastic", None))
        self.assertTrue((store.dir / e[0]["image"]).is_file())

    def test_off_centre_object_is_centred_by_the_head_in_simulation(self):    # AC-17
        pipe, store, lines = self.build(picture(cx=480))                       # about 160 px right of the centre
        r = pipe.run_once()
        self.assertEqual(r.state, "decision")
        self.assertTrue(r.moves and all(abs(m) <= 35 for m in r.moves) and len(r.moves) <= 5)
        self.assertLess(r.moves[0], 0)                  # object right of the centre: negative yaw (measured direction)
        self.assertAlmostEqual(r.moves[0], -160 / 13.3, delta=1.5)
        self.assertEqual(pipe.actuator.state["yaw"], 0.0)                     # head back at the start
        self.assertEqual(pipe.camera.image.size, (640, 480))                  # the picture is never shifted

    def test_object_out_of_reach_says_so_and_is_inconnu(self):
        pipe, store, lines = self.build(picture(cx=600), px=5)                # 280 px / 5 = 56 degrees > 35
        r = pipe.run_once()
        self.assertEqual(r.state, "inconnu")
        self.assertIsNone(pipe.store.entries()[0]["predicted"])
        self.assertEqual(pipe.store.entries()[0]["decision"], "inconnu")
        self.assertIn("pas bien", pipe.actuator.state["said"])
        self.assertTrue(all(abs(float(x.split("yaw=")[1].split(",")[0])) <= 35 for x in lines if "head yaw" in x))

    def test_five_moves_at_most_with_a_locator_that_never_converges(self):
        from pidog_recycling.locator import Located
        pipe, store, lines = self.build(picture(), locate_fn=lambda img: Located(370, 240, 50, 50, .1, 50, 0))
        pipe.actuator.camera_follows_head = True            # a real camera that never shows the object centred
        r = pipe.run_once()
        self.assertEqual(r.state, "inconnu")
        self.assertEqual(len(r.moves), 5)

    def test_no_object_nothing_moves_nothing_logged(self):                     # AC-05
        pipe, store, lines = self.build(picture(cx=None))
        r = pipe.run_once()
        self.assertEqual(r.state, "aucun")
        self.assertEqual(lines, [])
        self.assertFalse(store.file.exists())
        self.assertEqual(list(store.photos.iterdir()), [])

    def test_not_sure_is_logged_as_inconnu_with_the_best_label(self):
        pipe, store, lines = self.build(picture(), best="glass", p=0.40)
        r = pipe.run_once()
        self.assertEqual(r.state, "inconnu")
        e = store.entries()[0]
        self.assertEqual((e["decision"], e["predicted"]), ("inconnu", "glass"))
        self.assertTrue(any("roll=16" in x for x in lines))

    def test_no_picture(self):
        pipe, store, lines = self.build(None)
        pipe.camera.grab = lambda: None
        self.assertEqual(pipe.run_once().state, "no_image")

    def test_reset_brings_the_head_home(self):                                 # AC-07
        pipe, store, lines = self.build(picture())
        pipe.actuator.head_to(20)
        pipe.reset()
        self.assertEqual((pipe.actuator.state["yaw"], pipe.actuator.state["roll"], pipe.actuator.state["tail"]), (0.0, 0.0, 0))


class Store(unittest.TestCase):
    def make(self):
        return LogStore(tempfile.mkdtemp(), tempfile.mkdtemp(), ["paper", "glass"])

    def test_entry_format(self):
        st = self.make()
        e = st.add(picture(), "glass", {"glass": 0.91234567, "paper": 0.08}, 0.8, "glass")
        self.assertRegex(e["id"], r"^\d{8}-\d{6}-0001$")
        self.assertEqual(set(e), {"id", "time", "image", "dog", "mode", "predicted", "probs", "threshold", "decision", "human_label", "corrected_at"})
        st.add(picture(), None, {}, 0.8, "inconnu")
        self.assertEqual(len({x["id"] for x in st.entries()}), 2)                  # two entries never share an id

    def test_newest_first(self):
        st = self.make()
        for i in range(3):
            st.add(picture(), "glass", {}, 0.8, "glass")
        ids = [e["id"] for e in st.newest_first()]
        self.assertEqual(ids, sorted(ids, reverse=True))

    def test_correction_writes_label_and_copies_photo(self):                   # AC-09
        st = self.make()
        e = st.add(picture(), "glass", {"glass": .9}, 0.8, "glass")
        hit = st.correct(e["id"], "paper")
        self.assertEqual(hit["human_label"], "paper")
        self.assertIsNotNone(hit["corrected_at"])
        self.assertTrue((st.corrections / "paper" / f"{e['id']}.jpg").is_file())
        self.assertEqual(st.entries()[0]["human_label"], "paper")

    def test_correction_refuses_unknown_label_and_unsafe_names(self):
        st = self.make()
        e = st.add(picture(), "glass", {}, 0.8, "glass")
        for bad_label in ("banana", "../x", ""):
            with self.assertRaises(LogError):
                st.correct(e["id"], bad_label)
        for bad_id in ("../../etc/passwd", "x", "20260101-000000-9999"):
            with self.assertRaises(LogError):
                st.correct(bad_id, "paper")
        with self.assertRaises(LogError):
            st.photo_path("../secret")
        self.assertEqual(st.correct(e["id"], "rien")["human_label"], "rien")       # not a waste


class Web(unittest.TestCase):
    def setUp(self):
        s = settings()
        store = LogStore(tempfile.mkdtemp(), tempfile.mkdtemp(), ["paper", "cardboard", "glass", "plastic", "metal"])
        self.pipe = Pipeline(s, FakeCamera(picture()), FakeClassifier("glass", 0.95), SimActuator(s, out=lambda x: None), store)
        self.client = create_app(self.pipe, store, s).test_client()

    def test_page_and_state(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Back to start position", page)
        self.assertIn("Escape", page)
        st = self.client.get("/api/state").get_json()
        self.assertEqual(st["last"]["state"], "start")     # nothing looked at yet: the page shows "-" (spec 9)
        self.assertEqual([b["colour"] for b in st["bins"]], ["blue", "white", "yellow"])

    def test_run_shows_decision_and_percentage_then_log_and_photo(self):
        r = self.client.post("/api/run").get_json()
        self.assertEqual((r["state"], r["bin"], r["predicted"]), ("decision", "white", "glass"))
        self.assertAlmostEqual(r["p"], 0.95, places=2)
        log = self.client.get("/api/log").get_json()
        self.assertEqual(len(log), 1)
        photo = self.client.get(f"/photo/{log[0]['id']}.jpg")
        self.assertEqual((photo.status_code, photo.mimetype), (200, "image/jpeg"))
        self.assertEqual(self.client.get("/frame.jpg").status_code, 200)

    def test_correction_endpoint(self):
        self.client.post("/api/run")
        eid = self.client.get("/api/log").get_json()[0]["id"]
        ok = self.client.post("/api/correct", json={"id": eid, "label": "plastic"})
        self.assertEqual((ok.status_code, ok.get_json()["human_label"]), (200, "plastic"))
        self.assertEqual(self.client.post("/api/correct", json={"id": eid, "label": "banana"}).status_code, 400)
        self.assertEqual(self.client.post("/api/correct", json={"id": "../x", "label": "glass"}).status_code, 400)
        self.assertEqual(self.client.post("/api/correct", data="not json").status_code, 400)

    def test_unsafe_photo_name_is_404_and_reset_works(self):
        self.assertEqual(self.client.get("/photo/..%2Fsecret.jpg").status_code, 404)
        self.pipe.actuator.head_to(20)
        self.assertEqual(self.client.post("/api/reset").get_json()["head"]["yaw"], 0.0)

    def test_empty_background_page_state(self):
        self.pipe.camera.image = picture(cx=None)
        self.assertEqual(self.client.post("/api/run").get_json()["state"], "aucun")
        self.assertEqual(self.client.get("/api/log").get_json(), [])


class Wiring(unittest.TestCase):
    def test_build_with_fakes_and_settings_from_env(self):
        import app
        s, pipe, store = app.build({"CAMERA": "folder", "GESTURE": "sim", "LOG_DIR": tempfile.mkdtemp(), "CENTRE_PX_PER_DEG": "10"},
                                   camera=FakeCamera(picture()), classifier=FakeClassifier())
        self.assertEqual((pipe.px_per_deg, pipe.tolerance), (10.0, 40.0))
        self.assertEqual(store.labels, ["paper", "cardboard", "glass", "plastic", "metal"])
        self.assertEqual(pipe.run_once().state, "decision")

    def test_wrong_values_stop_with_configerror(self):
        import app
        for bad in ({"CENTRE_PX_PER_DEG": "0"}, {"CENTRE_TOLERANCE_PX": "abc"}, {"TILT_ROLL": "30"}):
            with self.assertRaises(config.ConfigError):
                app.build({"CAMERA": "folder", "GESTURE": "sim", **bad}, camera=FakeCamera(picture()), classifier=FakeClassifier())

    def test_dog_gesture_is_refused_on_the_pc(self):
        import app
        with self.assertRaises(config.ConfigError):
            app.build({"CAMERA": "folder", "GESTURE": "dog"}, camera=FakeCamera(picture()), classifier=FakeClassifier())

    def test_real_model_if_present_gives_probabilities(self):
        model = ROOT / "models" / "recycling.onnx"
        if not model.is_file():
            self.skipTest("no models/recycling.onnx")
        try:
            clf = Classifier(ROOT / "models")
        except ImportError:
            self.skipTest("onnxruntime missing")
        p = clf.probs(picture())
        self.assertAlmostEqual(sum(p.values()), 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
