"""The legs never move (one leg servo is burnt, 2026-12-10): head/tail tools must not touch them."""
import ast
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOG_SCRIPTS = ["scripts/dog_parts.py", "scripts/dog_head.py", "scripts/dog_hello.py", "scripts/dog_gesture.py", "scripts/dog_sweep.py", "scripts/dog_say.py", "src/pidog_recycling/gesture.py", "src/pidog_recycling/pipeline.py", "app.py"]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(mod)
    return mod


class FakeRobot:
    log = []

    def __init__(self, pin_list, db=None, name=None, init_angles=None, **kw):
        self.pins, self.name, self.moves = pin_list, name, []
        FakeRobot.log.append(self)

    def servo_move(self, targets, speed=50, bpm=None):
        self.moves.append((list(targets), speed))


class NoLegs(unittest.TestCase):
    def test_dog_scripts_never_call_the_legs(self):
        # the code is parsed: explanations in docstrings and comments are free text and are not looked at
        banned_calls = {"Pidog", "do_action", "legs_move", "set_pose", "stop_and_lie", "legs_simple_move"}
        for rel in DOG_SCRIPTS:
            tree = ast.parse((ROOT / rel).read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    f = node.func
                    name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
                    self.assertNotIn(name, banned_calls, f"{rel} line {node.lineno}")
                if isinstance(node, ast.ImportFrom) and node.module in ("pidog", "pidog.pidog"):
                    self.assertTrue(all(a.name in ("config_file", "Pidog") for a in node.names), f"{rel} line {node.lineno}")
                    for a in node.names:
                        if a.name == "Pidog":   # only allowed as a class holding constants (HEAD_DPS), never called
                            self.assertEqual(rel, "scripts/dog_parts.py")
                if isinstance(node, ast.Attribute) and node.attr == "legs":
                    self.fail(f"{rel} line {node.lineno}: .legs")

    def test_only_head_and_tail_pins_get_a_robot(self):
        dp = load("dog_parts")
        FakeRobot.log = []
        dog = dp.HeadTail(robot_factory=FakeRobot, config_file="/nonexistent")
        dog.head_to(90, -90, speed=200)
        dog.wag(steps=2, speed=200)
        dog.centre()
        pins = [p for r in FakeRobot.log for p in r.pins]
        self.assertEqual(sorted(pins), sorted(dp.HEAD_PINS + dp.TAIL_PIN))
        self.assertFalse(set(pins) & set(dp.LEG_PINS))
        self.assertEqual(len(FakeRobot.log), 2)

    def test_limits_and_speed_are_enforced(self):
        dp = load("dog_parts")
        FakeRobot.log = []
        dog = dp.HeadTail(robot_factory=FakeRobot, config_file="/nonexistent")
        dog.head_to(90, -90, speed=200)
        targets, speed = FakeRobot.log[0].moves[-1]
        self.assertEqual(targets, [35, 0, -20 + dp.HEAD_PITCH_OFFSET])
        self.assertLessEqual(speed, dp.SPEED_MAX)
        dog.wag(steps=2, speed=200)
        for t, s in FakeRobot.log[1].moves:
            self.assertLessEqual(s, dp.SPEED_MAX)

    def test_centre_returns_head_and_tail(self):
        dp = load("dog_parts")
        FakeRobot.log = []
        dog = dp.HeadTail(robot_factory=FakeRobot, config_file="/nonexistent")
        dog.centre()
        self.assertEqual(FakeRobot.log[0].moves[-1][0], [0, 0, dp.HEAD_PITCH_OFFSET])
        self.assertEqual(FakeRobot.log[1].moves[-1][0], [0])


if __name__ == "__main__":
    unittest.main()
