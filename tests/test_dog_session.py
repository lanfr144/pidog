"""Tools for the dog session before the 18 days without the dog: gesture, sweep, voice files, timing. All with fakes: nothing moves."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


dp = load("dog_parts")
dg = load("dog_gesture")
ds = load("dog_sweep")
mv = load("make_voice")
say = load("dog_say")


class FakeRobot:
    log = []

    def __init__(self, pin_list, db=None, name=None, init_angles=None, **kw):
        self.pins, self.name, self.moves = pin_list, name, []
        FakeRobot.log.append(self)

    def servo_move(self, targets, speed=50, bpm=None):
        self.moves.append((list(targets), speed))


def fake_dog():
    FakeRobot.log = []
    return dp.HeadTail(robot_factory=FakeRobot, config_file="/nonexistent")


class Gesture(unittest.TestCase):
    def run_main(self, argv, busy=None):
        out = io.StringIO()
        played = []
        with mock.patch.object(dg.dp, "HeadTail", fake_dog), mock.patch.object(dg.dp, "other_programs_running", return_value=busy or []), \
                mock.patch.object(dg.dp, "play", side_effect=lambda p: played.append(p) or True), \
                mock.patch.object(dg.time, "sleep"), contextlib.redirect_stdout(out):
            code = dg.main(argv)
        return code, out.getvalue(), played

    def test_dry_run_moves_nothing(self):
        FakeRobot.log = []
        code, text, played = self.run_main(["--yaw", "-19", "--voice", "voice/blue.mp3"])
        self.assertEqual(code, 0)
        self.assertIn("[DRY] head to yaw -19, pitch -15, roll 0", text)
        self.assertEqual((FakeRobot.log, played), ([], []))

    def test_go_turns_speaks_wags_and_returns_to_the_centre(self):
        code, text, played = self.run_main(["--yaw", "-19", "--voice", "voice/blue.mp3", "--go"])
        self.assertEqual(code, 0)
        head, tail = FakeRobot.log
        self.assertEqual(head.moves[0][0], [-19, 0, -15 + dp.HEAD_PITCH_OFFSET])
        self.assertEqual(head.moves[-1][0], [0, 0, dp.HEAD_PITCH_OFFSET])
        self.assertEqual(played, ["voice/blue.mp3"])
        self.assertTrue(any(t[0] == [dp.TAIL_SWING] for t in tail.moves))
        self.assertEqual(tail.moves[-1][0], [0])
        self.assertLessEqual(max(s for _, s in head.moves + tail.moves), dp.SPEED_MAX)

    def test_roll_for_not_sure_without_tail_and_limits(self):
        code, text, _ = self.run_main(["--roll", "90", "--yaw", "99", "--no-wag", "--go"])
        self.assertEqual(code, 0)
        self.assertIn("NOTE: roll 90 is outside -20..20: using 20", text)
        head, tail = FakeRobot.log
        self.assertEqual(head.moves[0][0], [35, 20, -15 + dp.HEAD_PITCH_OFFSET])
        self.assertFalse(any(t[0] == [dp.TAIL_SWING] for t in tail.moves))

    def test_refuses_when_another_program_runs(self):
        FakeRobot.log = []
        code, text, _ = self.run_main(["--go"], busy=["123 python main.py"])
        self.assertEqual(code, 2)
        self.assertEqual(FakeRobot.log, [])


class Sweep(unittest.TestCase):
    def test_names_and_limits(self):
        self.assertEqual(ds.yaw_name(-30), "yaw_m30.jpg")
        self.assertEqual(ds.yaw_name(0), "yaw_p00.jpg")
        self.assertEqual(ds.yaw_name(10), "yaw_p10.jpg")

    def test_dry_run_creates_nothing(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(ds.main(["--out", d]), 0)
            self.assertEqual(os.listdir(d), [])
        self.assertIn("[DRY] yaws [-30, -20, -10, 0, 10, 20, 30]", out.getvalue())

    def test_go_takes_one_picture_per_yaw_and_centres(self):
        shots = []
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out, \
                mock.patch.object(ds.dp, "other_programs_running", return_value=[]):
            code = ds.main(["--go", "--out", d, "--yaws", "-50", "0", "20"], dog_factory=fake_dog,
                           photo=lambda p: shots.append(os.path.basename(p)) or True, sleep=lambda s: None)
        self.assertEqual(code, 0)
        self.assertEqual(shots, ["yaw_m35.jpg", "yaw_p00.jpg", "yaw_p20.jpg"])
        self.assertIn("NOTE: yaw -50 is outside", out.getvalue())
        head = FakeRobot.log[0]
        self.assertEqual([m[0][0] for m in head.moves], [-35, 0, 20, 0])  # three yaws, then the centre
        self.assertEqual(head.moves[-1][0], [0, 0, dp.HEAD_PITCH_OFFSET])

    def test_a_missing_picture_gives_exit_1(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(ds.dp, "other_programs_running", return_value=[]):
            self.assertEqual(ds.main(["--go", "--out", d, "--yaws", "0"], dog_factory=fake_dog, photo=lambda p: False, sleep=lambda s: None), 1)


class Parts(unittest.TestCase):
    def test_play_picks_the_player_by_extension(self):
        with tempfile.TemporaryDirectory() as d:
            mp3, wav = Path(d) / "a.mp3", Path(d) / "a.WAV"
            mp3.write_bytes(b"x")
            wav.write_bytes(b"x")
            with mock.patch.object(dp.subprocess, "run") as run:
                self.assertTrue(dp.play(mp3))
                self.assertTrue(dp.play(wav))
            self.assertEqual([c.args[0][0] for c in run.call_args_list], ["mpg123", "aplay"])
            self.assertFalse(dp.play(Path(d) / "missing.mp3"))

    def test_play_without_the_player_is_false(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.mp3"
            f.write_bytes(b"x")
            with mock.patch.object(dp.subprocess, "run", side_effect=FileNotFoundError):
                self.assertFalse(dp.play(f))

    def test_take_photo_without_a_camera_tool_is_false(self):
        with mock.patch.object(dp.subprocess, "run", side_effect=FileNotFoundError):
            self.assertFalse(dp.take_photo("/tmp/none.jpg"))


class MakeVoice(unittest.TestCase):
    ENV = {"BINS": "blue=paper+cardboard,white=glass,yellow=plastic+metal", "LABELS": "", "VOICE_AUDIO_FORMAT": "mp3"}

    def test_sentences(self):
        s = mv.sentences(self.ENV, "fr")
        self.assertEqual(list(s), ["blue", "white", "yellow", "unsure", "none"])
        self.assertTrue(s["blue"].startswith("Bac bleu"))
        self.assertEqual(s["unsure"], "Je ne suis pas sûr")

    def test_dry_run_calls_nothing(self):
        called = []
        with mock.patch.dict(os.environ, self.ENV), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(mv.main(["--dry-run"], request=lambda *a: called.append(a)), 0)
        self.assertEqual(called, [])
        self.assertIn("blue.mp3: Bac bleu", out.getvalue())

    def test_files_are_written_and_checked(self):
        env = dict(self.ENV, SCHOOL_BASE_URL="http://x", SCHOOL_API_KEY="k")
        mp3 = b"ID3" + b"\0" * 20
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mv.main(["--out", d], request=lambda *a: (200, mp3, "")), 0)
            self.assertEqual(sorted(os.listdir(d)), ["blue.mp3", "none.mp3", "unsure.mp3", "white.mp3", "yellow.mp3"])

    def test_a_server_that_ignores_the_format_fails(self):
        env = dict(self.ENV, SCHOOL_BASE_URL="http://x", SCHOOL_API_KEY="k")
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(mv.main(["--out", d], request=lambda *a: (200, b"RIFFxxxxWAVE", "")), 1)
            self.assertEqual(os.listdir(d), [])
        self.assertIn("not a real mp3", out.getvalue())

    def test_missing_key_gives_2(self):
        env = dict(self.ENV, SCHOOL_BASE_URL="", SCHOOL_API_KEY="")
        with mock.patch.dict(os.environ, env), mock.patch.object(mv, "__name__", "x"), contextlib.redirect_stdout(io.StringIO()):
            with mock.patch("infra_guard.read_env", return_value={}):
                self.assertEqual(mv.main([]), 2)


class Timing(unittest.TestCase):
    def test_repeat_prints_a_median(self):
        co = load("check_onnx")

        class Sess:
            class I:
                name, shape = "input", ["batch", 3, 224, 224]

            def __init__(self, *a, **k):
                pass

            def get_inputs(self):
                return [self.I()]

            def run(self, _, feed):
                return [np.zeros((1, 6), dtype=np.float32)]

        with tempfile.TemporaryDirectory() as d:
            model, cj = Path(d) / "m.onnx", Path(d) / "c.json"
            model.write_bytes(b"x")
            cj.write_text(json.dumps({"classes": ["a", "b", "c", "d", "e", "inconnu"]}))
            import onnxruntime
            with mock.patch.object(onnxruntime, "InferenceSession", Sess), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(co.main(["--model", str(model), "--classes", str(cj), "--repeat", "5"]), 0)
        self.assertIn("5 runs: median", out.getvalue())


def streamed_wav(frames=1000):
    """A WAV as the school TTS sends it: RIFF size and data size unfinished."""
    head = b"RIFF" + b"\xff\xff\xff\xff" + b"WAVEfmt " + (16).to_bytes(4, "little") + (1).to_bytes(2, "little") + (1).to_bytes(2, "little")
    head += (24000).to_bytes(4, "little") + (48000).to_bytes(4, "little") + (2).to_bytes(2, "little") + (16).to_bytes(2, "little")
    return head + b"data" + b"\xff\xff\xff\xff" + b"\x01\x00" * frames


class WavHeader(unittest.TestCase):
    def test_streamed_header_gets_real_sizes_and_python_can_read_it(self):
        import wave
        fixed = mv.check_tts.fix_wav_header(streamed_wav(1000))
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.wav"
            f.write_bytes(fixed)
            with wave.open(str(f)) as w:
                self.assertEqual((w.getnframes(), w.getframerate()), (1000, 24000))
        self.assertEqual(int.from_bytes(fixed[4:8], "little"), len(fixed) - 8)

    def test_good_file_and_other_data_are_unchanged(self):
        fixed = mv.check_tts.fix_wav_header(streamed_wav(10))
        self.assertEqual(mv.check_tts.fix_wav_header(fixed), fixed)
        self.assertEqual(mv.check_tts.fix_wav_header(b"ID3abc"), b"ID3abc")

    def test_normalize_makes_it_louder_once(self):
        import array
        import wave
        quiet = array.array("h", [0, 3000, -4000, 2000] * 100)
        wav = mv.check_tts.fix_wav_header(streamed_wav(0)[:44] + quiet.tobytes())
        loud = mv.check_tts.normalize_wav(wav)
        got = array.array("h")
        got.frombytes(loud[44:])
        self.assertEqual(max(abs(x) for x in got), round(0.95 * 32767))
        self.assertEqual(len(loud), len(wav))
        self.assertEqual(mv.check_tts.normalize_wav(loud), loud)           # idempotent
        self.assertEqual(mv.check_tts.normalize_wav(b"ID3xx"), b"ID3xx")
        self.assertEqual(mv.check_tts.normalize_wav(streamed_wav(0)), streamed_wav(0))  # silence untouched

    def test_repair_rewrites_the_files_without_network(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "blue.wav").write_bytes(streamed_wav(50))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(mv.main(["--repair", "--out", d]), 0)
                self.assertEqual(mv.main(["--repair", "--out", d]), 0)
            self.assertIn("repaired: blue.wav", out.getvalue())
            self.assertIn("already fine: blue.wav", out.getvalue())
            self.assertEqual(mv.main(["--repair", "--out", str(Path(d) / "empty")]), 2)


class Say(unittest.TestCase):
    def test_dry_run_plays_nothing(self):
        played = []
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(say.main(["--folder", d], play=played.append), 2)  # no file in the folder
        self.assertEqual(played, [])
        self.assertIn("dry run", out.getvalue())

    def test_volume_is_set_before_the_first_file_and_cut_to_0_100(self):
        with tempfile.TemporaryDirectory() as d:
            for n in say.DEFAULT:
                (Path(d) / f"{n}.wav").write_bytes(b"x")
            order = []
            with contextlib.redirect_stdout(io.StringIO()) as out:
                say.main(["--go", "--folder", d, "--pause", "0", "--volume", "250"], play=lambda f: order.append("play") or True,
                         sleep=lambda s: None, set_volume=lambda v: order.append(v) or True)
            self.assertEqual(order[:2], [250, "play"])
            self.assertIn("volume 100%: set", out.getvalue())

    def test_set_volume_calls_amixer_with_a_clamped_percent(self):
        calls = []
        with mock.patch.object(dp.subprocess, "run", side_effect=lambda cmd, **k: calls.append(cmd) or mock.Mock(returncode=0)):
            self.assertTrue(dp.set_volume(140))
            self.assertTrue(dp.set_volume(-5, control="PCM"))
        self.assertEqual(calls[0], ["amixer", "-q", "sset", "Master", "100%"])
        self.assertEqual(calls[1], ["amixer", "-q", "sset", "PCM", "0%"])
        with mock.patch.object(dp.subprocess, "run", side_effect=FileNotFoundError):
            self.assertFalse(dp.set_volume(50))

    def test_go_plays_each_file_and_reports(self):
        with tempfile.TemporaryDirectory() as d:
            for n in say.DEFAULT:
                (Path(d) / f"{n}.wav").write_bytes(b"x")
            seen = []
            with contextlib.redirect_stdout(io.StringIO()):
                code = say.main(["--go", "--folder", d, "--pause", "0"], play=lambda f: seen.append(Path(f).name) or True, sleep=lambda s: None)
            self.assertEqual((code, seen), (0, [f"{n}.wav" for n in say.DEFAULT]))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = say.main(["--go", "--folder", d, "--pause", "0"], play=lambda f: False, sleep=lambda s: None)
            self.assertEqual(code, 1)
            self.assertIn("NOT played", out.getvalue())


class Scripts(unittest.TestCase):
    def test_bash_scripts_parse_and_copy_the_new_files(self):
        import subprocess
        for f in ("todo_wsl.sh", "todo_pidog.sh"):
            self.assertEqual(subprocess.run(["bash", "-n", str(ROOT / f)]).returncode, 0, f)
        text = (ROOT / "todo_wsl.sh").read_text()
        for name in ("dog_gesture.py", "dog_sweep.py", "dog_say.py", "check_onnx.py", "recycling.onnx", "imageprep", "voice/"):
            self.assertIn(name, text)
        copy_lines = [l.split("#")[0] for l in text.splitlines() if "pi_scp" in l]
        self.assertFalse([l for l in copy_lines if ".env" in l])
        self.assertIn("bench", (ROOT / "todo_pidog.sh").read_text())
        self.assertIn("rm -f '$R/scripts/dog_head.py' '$R/scripts/dog_hello.py'", text)  # old copies with Pidog() must go


if __name__ == "__main__":
    unittest.main()
