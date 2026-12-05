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

    def test_threshold_per_bin(self):
        s = config.load_settings({"CONF_THRESHOLD": "0.7", "CONF_THRESHOLD_VERT": "0.95"}, self.root, pi=False, has_webcam=False)
        self.assertEqual(s.threshold_for("vert"), 0.95)
        self.assertEqual(s.threshold_for("jaune"), 0.7)

    def test_bad_values(self):
        for env in ({"CONF_THRESHOLD": "1.5"}, {"CONF_THRESHOLD": "abc"}, {"CONF_THRESHOLD_NOIR": "-0.1"},
                    {"CAMERA": "tv"}, {"GESTURE": "arm"}, {"UNSURE_POLICY": "guess"}, {"PORT": "x"}):
            with self.assertRaises(config.ConfigError, msg=str(env)):
                config.load_settings(env, self.root, pi=False, has_webcam=True)

    def test_safety_limits_can_only_be_lowered(self):
        for env in ({"PIDOG_MAX_SPEED": "61"}, {"PIDOG_HEAD_YAW_LIMIT": "36"}, {"PIDOG_HEAD_PITCH_LIMIT": "21"},
                    {"PIDOG_MAX_SPEED": "0"}, {"PIDOG_HEAD_YAW_LIMIT": "abc"}, {"PIDOG_HEAD_YAW_LIMIT": "20"}):  # 20 < yaw 27 of a bin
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
        with self.assertRaises(config.ConfigError):
            config.load_settings({"VOICE_AUDIO_FORMAT": "wav"}, self.root, pi=False, has_webcam=True)

    def test_arm_needs_url(self):
        s = config.load_settings({"GESTURE": "arm", "ARM_URL": "http://arm.local:8080/"}, self.root, pi=False, has_webcam=True)
        self.assertEqual(s.arm_url, "http://arm.local:8080")

    def test_labels_file(self):
        labels = config.load_labels(ROOT)["labels"]
        self.assertEqual([x["id"] for x in labels], ["bleu", "vert", "jaune", "noir"])
        for x in labels:
            self.assertTrue(-35 <= x["yaw"] <= 35, x)


if __name__ == "__main__":
    unittest.main()
