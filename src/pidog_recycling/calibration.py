"""Calibration of the probabilities and choice of the limits (spec section 7, rules 4 and 5). numpy only, no torch.

Temperature scaling: p = softmax(logits / T). T is the single number that minimises the negative log-likelihood on photos the
model did not train on (the validation set, better the own photos of the dog); T > 1 softens an over-confident model, T < 1 sharpens
an under-confident one. The ranking of the classes never changes, only the percentage shown and the decision limits.
"""
from __future__ import annotations

import numpy as np

from .metrics import softmax


def nll(logits, idx, temperature):
    p = softmax(np.asarray(logits, dtype=np.float64) / temperature)
    return float(-np.mean(np.log(np.clip(p[np.arange(len(idx)), idx], 1e-12, 1.0))))


def fit_temperature(logits, idx, low=0.3, high=5.0, step=0.01):
    """Temperature with the smallest NLL on a grid (robust, no optimiser needed). Fewer than 2 photos: 1.0."""
    logits = np.asarray(logits, dtype=np.float64)
    if len(idx) < 2:
        return 1.0
    grid = np.arange(low, high + step / 2, step)
    return float(round(grid[int(np.argmin([nll(logits, idx, t) for t in grid]))], 2))


def expected_calibration_error(probs, idx, bins=10):
    """Weighted gap between confidence and accuracy over equal-width confidence bins (0 = perfectly calibrated)."""
    probs = np.asarray(probs, dtype=np.float64)
    if len(idx) == 0:
        return 0.0
    conf, pred = probs.max(axis=1), probs.argmax(axis=1)
    hit = (pred == np.asarray(idx)).astype(float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    err = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi) if lo > 0 else (conf >= lo) & (conf <= hi)
        if m.any():
            err += m.mean() * abs(hit[m].mean() - conf[m].mean())
    return float(err)


def choose_limits(probs, idx, classes, unsure="inconnu", target=0.90, floor=0.40, ceiling=0.95, min_support=5, step=0.05, bin_of=None):
    """Smallest limit per class so that, among the photos answered with that class, a share >= `target` is right.
    `bin_of` (class -> bin id) counts a paper/cardboard mix-up as right, since both go to the same bin. A class with fewer than
    `min_support` answers at its best limit gets `ceiling` (not enough evidence to trust a lower one). Returns {class: (limit, support, precision)}."""
    probs = np.asarray(probs, dtype=np.float64)
    idx = np.asarray(idx)
    pred = probs.argmax(axis=1)
    conf = probs.max(axis=1)
    bin_of = bin_of or {}
    same = lambda a, b: a == b or (bin_of.get(classes[a]) is not None and bin_of.get(classes[a]) == bin_of.get(classes[b]))
    out = {}
    for ci, name in enumerate(classes):
        if name == unsure:
            continue
        chosen = (ceiling, 0, None)
        for limit in np.arange(floor, ceiling + step / 2, step):
            sel = (pred == ci) & (conf >= limit)
            n = int(sel.sum())
            if n < min_support:
                continue
            prec = float(np.mean([same(ci, int(t)) for t in idx[sel]]))
            if prec >= target:
                chosen = (round(float(limit), 2), n, prec)
                break
        out[name] = chosen
    return out
