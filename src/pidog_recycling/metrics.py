"""Decision rule and metrics of the classifier (spec sections 5.2 and 12). numpy only, no torch.

decide(): the class with the highest probability wins; it is a sure decision only if p >= the limit of that class,
otherwise the answer is "not sure" (`inconnu`). A photo whose best class is `inconnu` is also "not sure".
"""
from __future__ import annotations

import numpy as np

UNSURE = "inconnu"


def softmax(logits: np.ndarray) -> np.ndarray:
    z = logits - logits.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)


def decide(probs, classes, thresholds=None, default=0.80, unsure=UNSURE):
    """(decision, p) for one row of probabilities."""
    i = int(np.argmax(probs))
    p = float(probs[i])
    best = classes[i]
    if best == unsure:
        return unsure, p
    limit = (thresholds or {}).get(best, default)
    return (best if p >= limit else unsure), p


def confusion(true, pred, classes):
    """matrix[t][p] = number of photos of true class t answered p."""
    index = {c: i for i, c in enumerate(classes)}
    m = np.zeros((len(classes), len(classes)), dtype=int)
    for t, p in zip(true, pred):
        m[index[t], index[p]] += 1
    return m


def _ratio(a, b):
    return a / b if b else None


def per_class(matrix, classes):
    """One class against the others: precision, recall, specificity, F1 (None when undefined, e.g. no photo of that class)."""
    total = int(matrix.sum())
    out = {}
    for i, c in enumerate(classes):
        tp = int(matrix[i, i])
        fn = int(matrix[i].sum()) - tp
        fp = int(matrix[:, i].sum()) - tp
        tn = total - tp - fn - fp
        precision, recall = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
        f1 = _ratio(2 * precision * recall, precision + recall) if precision is not None and recall is not None else None
        out[c] = {"photos": tp + fn, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                  "precision": precision, "recall": recall, "specificity": _ratio(tn, tn + fp), "f1": f1}
    return out


def summary(true, pred, classes, unsure=UNSURE):
    """Everything the report needs."""
    m = confusion(true, pred, classes)
    total = int(m.sum())
    correct = int(np.trace(m))
    asked = [i for i, c in enumerate(classes) if c != unsure]
    bin_photos = int(m[asked].sum()) if asked else 0
    u = classes.index(unsure) if unsure in classes else None
    not_sure_all = int(m[:, u].sum()) if u is not None else 0
    not_sure_bin = int(m[asked, u].sum()) if u is not None and asked else 0
    return {
        "total": total,
        "accuracy": _ratio(correct, total),
        "confusion": m,
        "per_class": per_class(m, classes),
        "not_sure_share": _ratio(not_sure_all, total),
        "not_sure_share_of_bin_photos": _ratio(not_sure_bin, bin_photos),
    }
