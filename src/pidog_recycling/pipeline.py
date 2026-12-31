"""One round of the chain (spec section 5, plan section 1): frame -> locate -> centre -> photo -> head home -> classify -> decide
-> gesture -> log. The pieces are given in, so the same code runs on the PC (sim) and on the dog and is tested with fakes.

Centring (5.4, AC-17): at most 5 head moves of yaw (pixels / CENTRE_PX_PER_DEG). The measured direction (2026-12-17): a positive yaw moves
the scene to the right in the picture, so an object at the right of the centre needs a NEGATIVE step. Only the yaw is centred: the sign of the
pitch servo is not verified yet. In simulation the picture does not move; the offset is computed from the simulated head yaw instead.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field

from .decision import decide
from .gesture import HOME_PITCH
from .locator import locate

MAX_MOVES = 5


@dataclass
class Round:
    state: str                 # "start" | "aucun" | "decision" | "inconnu" | "no_image"
    decision: object = None    # decision.Decision
    entry: dict = None         # log entry
    moves: list = field(default_factory=list)   # yaw of each centring move
    note: str = ""


class Pipeline:
    def __init__(self, settings, camera, classifier, actuator, store, locate_fn=locate, px_per_deg=13.3, tolerance_px=40):
        self.settings, self.camera, self.classifier, self.actuator, self.store = settings, camera, classifier, actuator, store
        self.locate, self.px_per_deg, self.tolerance = locate_fn, float(px_per_deg), float(tolerance_px)
        self.lock = threading.Lock()
        self.last_image, self.last = None, Round("start")      # the page shows "-" until the first round (spec 9)

    def _offset(self, loc, head):
        """Pixels between the object and the centre. A real camera already looks where the head is (`loc` is from the current
        picture); in simulation the picture is the same, so the effect of the head is computed: positive yaw = scene moves right."""
        if self.actuator.camera_follows_head:
            return loc.dx
        return loc.dx + head * self.px_per_deg

    def _centre(self, image):
        """Returns (image, located, moves, ok). `head` is the absolute yaw of the head."""
        loc, head, moves = self.locate(image), 0.0, []
        for _ in range(MAX_MOVES):
            dx = self._offset(loc, head)
            if abs(dx) <= self.tolerance:
                return image, loc, moves, True
            target = head - dx / self.px_per_deg
            if abs(target) > self.settings.yaw_limit:
                return image, loc, moves, False          # out of reach: refused, not clipped silently
            head = round(target, 2)
            self.actuator.head_to(head)
            moves.append(round(head, 2))
            if self.actuator.camera_follows_head:        # a real camera: look again with the head turned
                image = self.camera.grab() or image
                loc = self.locate(image)
                if loc is None:
                    return image, None, moves, False
        return image, loc, moves, abs(self._offset(loc, head)) <= self.tolerance

    def run_once(self):
        with self.lock:
            return self._run()

    def _run(self):
        image = self.camera.grab()
        if image is None:
            self.last = Round("no_image", note="the camera gave no picture")
            return self.last
        self.last_image = image
        loc = self.locate(image)
        if loc is None:                                   # 5.3: nothing moves, no sound, nothing logged
            self.last = Round("aucun")
            return self.last
        image, loc, moves, ok = self._centre(image)
        self.last_image = image
        if not ok:                                        # 5.4: cannot centre -> says so, logged as inconnu
            self.actuator.reset()
            self.actuator.cannot_see()
            entry = self.store.add(image, None, {}, self.settings.conf_threshold, "inconnu")
            self.last = Round("inconnu", entry=entry, moves=moves, note="object not centred")
            return self.last
        photo = image                                     # the picture taken once the object is centred
        self.actuator.head_to(0.0, HOME_PITCH)            # head back to the start position before classifying
        d = decide(self.settings, self.classifier.probs(photo))
        self.actuator.act(d)
        entry = self.store.add(photo, d.predicted, d.probs, d.threshold, d.decision)
        self.last = Round("decision" if d.sure else "inconnu", decision=d, entry=entry, moves=moves)
        self.last_image = photo
        return self.last

    def restart(self):
        """Start again: the folder camera goes back to its first photo, the page forgets the last picture and result,
        the head goes home. Waits for a round in progress to end."""
        with self.lock:
            if hasattr(self.camera, "restart"):
                self.camera.restart()
            self.last_image, self.last = None, Round("start")
            self.actuator.reset()

    def reset(self):
        """AC-07: stop the gesture, head straight, tail centred. Never waits for the round lock."""
        self.actuator.reset()
