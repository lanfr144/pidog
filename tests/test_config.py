import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pidog_recycling import config  # noqa: E402


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "labels.json").write_text((ROOT / "labels.json").read_text(encoding="utf-8"), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_is_unavailable(self):
        self.assertEqual(config.read_status(self.root), "unavailable")

    def test_values_and_garbage(self):
        flag = self.root / "PIDOG_STATUS"
        flag.write_text("available\n")
        self.assertEqual(config.read_status(self.root), "available")
        flag.write_text("  AVAILABLE ")
        self.assertEqual(config.read_status(self.root), "available")
        flag.write_text("maybe")
        self.assertEqual(config.read_status(self.root), "unavailable")

    def test_defaults_from_flag(self):
        self.assertEqual(config.default_modes("unavailable", False, True), ("webcam", "sim"))
        self.assertEqual(config.default_modes("unavailable", False, False), ("folder", "sim"))
        self.assertEqual(config.default_modes("available", False, True), ("webcam", "sim"))  # PC never drives the dog
        self.assertEqual(config.default_modes("available", True), ("dog", "dog"))
        self.assertEqual(config.default_modes("unavailable", True), ("webcam", "sim"))

    def test_env_overrides_defaults(self):
        s = config.load_settings({"CAMERA": "folder"}, self.root, pi=False, has_webcam=True)
        self.assertEqual((s.camera, s.gesture), ("folder", "sim"))

    def test_dog_gesture_refused_when_unavailable_or_on_pc(self):
        with self.assertRaises(config.ConfigError):
            config.load_settings({"GESTURE": "dog"}, self.root, pi=True, has_webcam=False)  # flag missing
        (self.root / "PIDOG_STATUS").write_text("available")
        with self.assertRaises(config.ConfigError):
            config.load_settings({"GESTURE": "dog"}, self.root, pi=False, has_webcam=True)  # not on the Pi
        s = config.load_settings({"GESTURE": "dog", "CAMERA": "dog"}, self.root, pi=True)
        self.assertEqual((s.camera, s.gesture), ("dog", "dog"))
        (self.root / "PIDOG_STATUS").write_text("unavailable")
        with self.assertRaises(config.ConfigError):    # the camera is refused too while the dog is locked
            config.load_settings({"CAMERA": "dog"}, self.root, pi=True)

    def test_threshold_per_bin(self):
        s = config.load_settings({"CONF_THRESHOLD": "0.7", "CONF_THRESHOLDS": "glass=0.95"}, self.root, pi=False, has_webcam=False)
        self.assertEqual(s.threshold_for("glass"), 0.95)
        self.assertEqual(s.threshold_for("pmc"), 0.7)

    def test_bad_values(self):
        for env in ({"CONF_THRESHOLD": "1.5"}, {"CONF_THRESHOLD": "abc"}, {"CONF_THRESHOLDS": "glass=-0.1"}, {"CONF_THRESHOLDS": "residual=0.9"}, {"CONF_THRESHOLDS": "glass"},
                    {"CAMERA": "tv"}, {"GESTURE": "arm"}, {"UNSURE_POLICY": "guess"}, {"PORT": "x"},
                    {"PORT": "0"}, {"PORT": "70000"}, {"PORT": "-5"}):
            with self.assertRaises(config.ConfigError, msg=str(env)):
                config.load_settings(env, self.root, pi=False, has_webcam=True)

    def test_safety_limits_can_only_be_lowered(self):
        for env in ({"PIDOG_MAX_SPEED": "61"}, {"PIDOG_HEAD_YAW_LIMIT": "36"}, {"PIDOG_HEAD_PITCH_LIMIT": "21"},
                    {"PIDOG_MAX_SPEED": "0"}, {"PIDOG_MAX_SPEED": "40.5"}, {"PIDOG_HEAD_YAW_LIMIT": "abc"},
                    {"PIDOG_HEAD_YAW_LIMIT": "20", "BIN_YAWS": "yellow=27"}):  # an explicit angle beyond the limit
            with self.assertRaises(config.ConfigError, msg=str(env)):
                config.load_settings(env, self.root, pi=False, has_webcam=True)
        s = config.load_settings({"PIDOG_MAX_SPEED": "40", "PIDOG_HEAD_PITCH_LIMIT": "10"}, self.root, pi=False, has_webcam=True)
        self.assertEqual((s.max_speed, s.yaw_limit, s.pitch_limit), (40, 35.0, 10.0))
        d = config.load_settings({}, self.root, pi=False, has_webcam=True)
        self.assertEqual((d.max_speed, d.yaw_limit, d.pitch_limit), (60, 35.0, 20.0))

    def test_school_settings_and_secret(self):
        s = config.load_settings({"SCHOOL_API_KEY": "k-123", "AI_TTS_VOICE": "female-french"}, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.tts_voice, "female-french")
        self.assertNotIn("k-123", repr(s))  # the key is never stored in Settings
        self.assertEqual(config.school_api_key({"SCHOOL_API_KEY": "k-123"}), "k-123")
        for fmt in ("wav", "mp3", "MP3"):
            self.assertEqual(config.load_settings({"VOICE_AUDIO_FORMAT": fmt}, self.root, pi=False, has_webcam=True).voice_format, fmt.lower())
        self.assertEqual(config.load_settings({}, self.root, pi=False, has_webcam=True).voice_format, "wav")
        with self.assertRaises(config.ConfigError):
            config.load_settings({"VOICE_AUDIO_FORMAT": "ogg"}, self.root, pi=False, has_webcam=True)

    def test_arm_needs_url(self):
        s = config.load_settings({"GESTURE": "arm", "ARM_URL": "http://arm.local:8080/"}, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.arm_url, "http://arm.local:8080")

    def test_catalogue(self):
        cat = config.load_labels(ROOT)
        ids = [x["id"] for x in cat["labels"]]
        self.assertEqual(len(ids), len(set(ids)))
        for x in cat["labels"]:
            self.assertIn(x["colour"], cat["colours"], x)
        for name, preset in cat["presets"].items():
            self.assertTrue(set(preset) <= set(ids), name)
            self.assertTrue(cat["min_labels"] <= len(preset) <= cat["max_labels"], name)
        self.assertEqual(len(cat["presets"]["realwaste9"]), 9)

    def test_default_is_three_bins_with_colours(self):
        s = config.load_settings({}, self.root, pi=False, has_webcam=True)
        self.assertEqual([b.colour for b in s.bins], ["blue", "white", "yellow"])
        self.assertEqual([b.classes for b in s.bins], [("paper", "cardboard"), ("glass",), ("plastic", "metal")])
        self.assertEqual(s.label_ids(), ["paper", "cardboard", "glass", "plastic", "metal"])   # what the classifier learns
        self.assertEqual([b.yaw for b in s.bins], [-19.0, 0.0, 19.0])
        self.assertEqual([x.yaw for x in s.labels], [-19.0, -19.0, 0.0, 19.0, 19.0])           # a class turns the head to its bin
        self.assertEqual(s.bins[0].speech("fr"), "Bac bleu, Papier et Carton")
        self.assertEqual(s.bins[2].speech("en"), "Yellow bin, plastic and metal")
        self.assertEqual(s.bins[1].speech("fr"), "Bac blanc, Verre")

    def test_bins_setting_groups_classes(self):
        env = {"BINS": "red=paper+cardboard+glass,blue=pmc,white=metal", "BIN_YAWS": "blue=5"}
        s = config.load_settings(env, self.root, pi=False, has_webcam=True)
        self.assertEqual([b.colour for b in s.bins], ["red", "blue", "white"])
        self.assertEqual(s.bins[1].yaw, 5.0)
        self.assertEqual(s.bin_for("glass").colour, "red")
        self.assertEqual(s.bins[0].speech("en"), "Red bin, paper, cardboard and glass")
        for bad in ("blue=paper,blue=glass,white=metal",            # same colour twice
                    "blue=paper,yellow=paper,white=glass",          # a class in two bins
                    "blue=paper,yellow=nothing,white=glass",        # unknown class
                    "turquoise=paper,yellow=glass,white=metal",     # unknown colour
                    "blue=paper,yellow=glass",                      # only two bins
                    "blue=paper,yellow",                            # no '='
                    ):
            with self.assertRaises(config.ConfigError, msg=bad):
                config.load_settings({"BINS": bad}, self.root, pi=False, has_webcam=True)
        for both in ({"BINS": "blue=paper,yellow=glass,white=metal", "LABELS": "bins3"},
                     {"BINS": "blue=paper,yellow=glass,white=metal", "BIN_COLORS": "glass=red"},
                     {"BIN_YAWS": "paper=3"}):      # yaws are named by colour with BINS (the default)
            with self.assertRaises(config.ConfigError, msg=str(both)):
                config.load_settings(both, self.root, pi=False, has_webcam=True)

    def test_bins_line_survives_the_shell_reading_env(self):
        import subprocess
        line = next(x for x in (ROOT / ".env.example").read_text().splitlines() if x.startswith("BINS="))
        out = subprocess.run(["bash", "-c", f"set -a; {line}; set +a; printf %s \"$BINS\""], capture_output=True, text=True).stdout
        self.assertEqual(out, line[len("BINS="):])
        self.assertEqual(len(config.parse_bins(out, config.load_labels(ROOT))), 3)

    def test_class_without_bin_folds_or_is_not_sure(self):
        s = config.load_settings({"BINS": "blue=paper,yellow=plastic+metal,white=glass"}, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.bin_for("cardboard").colour, "blue")      # no cardboard bin: cardboard goes with paper
        self.assertEqual(s.bin_for("paper").colour, "blue")
        self.assertIsNone(s.bin_for("food"))                         # not a treated waste: "I am not sure"
        self.assertIsNone(s.bin_for("textile"))
        d = config.load_settings({}, self.root, pi=False, has_webcam=True)
        self.assertEqual(d.bin_for("cardboard").colour, "blue")      # default: cardboard has its own class, same bin as paper
        self.assertIsNone(d.bin_for("vegetation"))

    def test_bin_colours_are_configurable(self):
        s = config.load_settings({"LABELS": "bins3", "BIN_COLORS": "paper_cardboard=red, glass=white"}, self.root, pi=False, has_webcam=True)
        self.assertEqual([x.colour for x in s.labels], ["red", "white", "yellow"])
        self.assertEqual(s.labels[0].speech("fr"), "Bac rouge, Papier-carton")
        self.assertEqual([b.speech("fr") for b in s.bins][0], "Bac rouge, Papier-carton")    # old way: one bin per class
        for bad in ({"LABELS": "bins3", "BIN_COLORS": "glass=blue"},            # same colour as paper_cardboard
                    {"LABELS": "bins3", "BIN_COLORS": "glass=turquoise"},        # unknown colour
                    {"LABELS": "bins3", "BIN_COLORS": "metal=red"}):             # not an active label
            with self.assertRaises(config.ConfigError, msg=str(bad)):
                config.load_settings(bad, self.root, pi=False, has_webcam=True)

    def test_label_sets(self):
        for count, env in ((3, "bins3"), (4, "bins4"), (9, "realwaste9"), (10, "full10")):
            s = config.load_settings({"LABELS": env}, self.root, pi=False, has_webcam=True)
            self.assertEqual(len(s.labels), count)
            self.assertAlmostEqual(abs(s.labels[0].yaw), abs(s.labels[-1].yaw))      # symmetric, centred on the dog
            self.assertTrue(all(abs(x.yaw) <= 35 for x in s.labels))
            self.assertEqual(len({x.colour for x in s.labels}), count)               # default colours are all different
        eleven = "cardboard,food,glass,metal,misc_trash,paper,plastic,textile,vegetation,trash,pmc"
        self.assertEqual(len(config.load_settings({"LABELS": eleven}, self.root, pi=False, has_webcam=True).labels), 11)
        for bad in ("glass,pmc", "glass,glass,pmc", "glass,pmc,nothing", eleven + ",residual"):
            with self.assertRaises(config.ConfigError, msg=bad):
                config.load_settings({"LABELS": bad}, self.root, pi=False, has_webcam=True)

    def test_dog_accepts_at_most_six_labels(self):
        (self.root / "PIDOG_STATUS").write_text("available")
        ok = config.load_settings({"GESTURE": "dog", "CAMERA": "dog", "LABELS": "glass,pmc,paper,metal,plastic,food"}, self.root, pi=True)
        self.assertEqual(len(ok.labels), 6)
        with self.assertRaises(config.ConfigError):
            config.load_settings({"GESTURE": "dog", "CAMERA": "dog", "LABELS": "realwaste9"}, self.root, pi=True)

    def test_yaw_spacing_and_override(self):
        self.assertEqual(config.auto_yaws(3, 35), [-19.0, 0.0, 19.0])
        self.assertEqual(config.auto_yaws(1, 35), [0.0])
        self.assertEqual(config.auto_yaws(11, 35)[0], -35.0)
        self.assertEqual(config.auto_yaws(3, 10), [-10.0, 0.0, 10.0])
        s = config.load_settings({"BIN_YAWS": "white=3.5"}, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.bins[1].yaw, 3.5)
        old = config.load_settings({"LABELS": "bins3", "BIN_YAWS": "glass=3.5"}, self.root, pi=False, has_webcam=True)
        self.assertEqual(old.labels[1].yaw, 3.5)

    def test_unsure_policy_residual_needs_a_residual_bin(self):
        with self.assertRaises(config.ConfigError):
            config.load_settings({"UNSURE_POLICY": "residual"}, self.root, pi=False, has_webcam=True)
        s = config.load_settings({"UNSURE_POLICY": "residual", "LABELS": "bins4"}, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.unsure_policy, "residual")


class LlmTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "labels.json").write_text((ROOT / "labels.json").read_text(encoding="utf-8"), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_flag_files(self):
        self.assertEqual(config.read_llm_status(self.root), "unavailable")
        (self.root / "LLM_STATUS").write_text("Available\n")
        self.assertEqual(config.read_llm_status(self.root), "available")
        (self.root / "LLM_STATUS").write_text("???")
        self.assertEqual(config.read_llm_status(self.root), "unavailable")
        self.assertEqual(config.read_status(self.root), "unavailable")   # the two flags are independent

    def test_route(self):
        r = config.llm_route
        self.assertEqual(r("auto", "available", True, True), "school")
        self.assertEqual(r("auto", "unavailable", True, True), "external")
        self.assertEqual(r("auto", "unavailable", True, False), "none")
        self.assertEqual(r("auto", "available", False, True), "external")
        self.assertEqual(r("school", "unavailable", True, True), "school")   # forced: no silent fallback
        self.assertEqual(r("school", "available", False, True), "none")
        self.assertEqual(r("external", "available", True, False), "none")
        self.assertEqual(r("external", "available", True, True), "external")

    def test_settings_route_and_secret(self):
        env = {"SCHOOL_BASE_URL": "http://school.invalid/v1", "EXTERNAL_LLM_BASE_URL": "https://llm.example/v1/",
               "EXTERNAL_LLM_API_KEY": "ext-secret", "EXTERNAL_LLM_MODEL_FAST": "m-small"}
        s = config.load_settings(env, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.external_base_url, "https://llm.example/v1")
        self.assertEqual(s.llm_route(env), "external")                      # LLM_STATUS missing = unavailable
        (self.root / "LLM_STATUS").write_text("available")
        s = config.load_settings(env, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.llm_route(env), "external")                      # school server without key: not usable
        env["SCHOOL_API_KEY"] = "school-secret"
        self.assertEqual(s.llm_route(env), "school")
        self.assertEqual(config.load_settings({"SCHOOL_BASE_URL": "http://school.invalid/v1/"}, self.root, pi=False,
                                              has_webcam=True).school_base_url, "http://school.invalid/v1")
        self.assertNotIn("ext-secret", repr(s))
        self.assertEqual(config.external_api_key(env), "ext-secret")
        with self.assertRaises(config.ConfigError):
            config.load_settings({"LLM_PROVIDER": "openai"}, self.root, pi=False, has_webcam=True)

    def test_demo_day_allows_only_the_school_llm(self):
        load = lambda env: config.load_settings(env, self.root, pi=False, has_webcam=True)
        self.assertFalse(load({}).demo)
        self.assertFalse(load({"DEMO": "0", "LLM_PROVIDER": "auto", "EXTERNAL_LLM_API_KEY": "k"}).demo)   # tests: external is allowed
        self.assertTrue(load({"DEMO": "1", "LLM_PROVIDER": "school"}).demo)
        for env in ({"DEMO": "1"}, {"DEMO": "1", "LLM_PROVIDER": "auto"}, {"DEMO": "1", "LLM_PROVIDER": "external"},
                    {"DEMO": "1", "LLM_PROVIDER": "school", "EXTERNAL_LLM_API_KEY": "k"}, {"DEMO": "yes"}, {"DEMO": "2"}):
            with self.assertRaises(config.ConfigError, msg=str(env)):
                load(env)


if __name__ == "__main__":
    unittest.main()
