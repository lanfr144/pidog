"""Decision rule (spec section 7 and scenarios 5.1, 5.2, 5.10): probabilities in, bin or "not sure" out. numpy only."""
from __future__ import annotations

from dataclasses import dataclass, field

from .metrics import UNSURE


@dataclass(frozen=True)
class Decision:
    predicted: str            # class with the highest probability
    p: float                  # its probability
    threshold: float          # limit of that class
    decision: str             # the class when sure, else "inconnu"
    bin: object = None        # Bin to point at (None = nothing is pointed at)
    probs: dict = field(default_factory=dict)

    @property
    def sure(self) -> bool:
        return self.bin is not None and self.decision != UNSURE


def decide(settings, probs: dict) -> Decision:
    """The class with the highest probability wins. It is a sure decision only if p >= its limit AND the class has a bin
    (or folds into one). Otherwise `inconnu`: with UNSURE_POLICY=residual the doubt goes to the residual bin, else nothing is pointed at."""
    best = max(probs, key=probs.get)
    p = probs[best]
    limit = settings.threshold_for(best)
    if best != UNSURE and p >= limit:
        b = settings.bin_for(best)
        if b is not None:
            return Decision(best, p, limit, best, b, dict(probs))
    residual = None
    if settings.unsure_policy == "residual":
        residual = settings.bin_for("residual") or settings.bin_for("misc_trash")
    return Decision(best, p, limit, UNSURE, residual, dict(probs))
