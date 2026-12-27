"""Find the largest object on a plain background and say how far it is from the centre of the picture (spec 5.3, 5.4).

The background colour is the median of a frame around the picture; the object is what differs from it. OpenCV only.
Returns None when nothing stands out (empty background = "aucun": nothing moves, nothing is logged).
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class Located:
    cx: float
    cy: float
    width: float
    height: float
    area_ratio: float      # object area / picture area
    dx: float              # cx - picture centre (positive = object right of the centre)
    dy: float              # cy - picture centre (positive = object below the centre)


def locate(image, min_area=0.01, max_area=0.90, margin=0.06, diff=35):
    """`image` = PIL image or BGR/RGB array. `min_area` and `max_area` are shares of the picture."""
    arr = np.asarray(image.convert("RGB")) if hasattr(image, "convert") else np.asarray(image)
    h, w = arr.shape[:2]
    scale = 320.0 / max(w, h)
    small = cv2.resize(arr, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA) if scale < 1 else arr
    sh, sw = small.shape[:2]
    m = max(2, int(min(sh, sw) * margin))
    border = np.concatenate([small[:m].reshape(-1, 3), small[-m:].reshape(-1, 3),
                             small[:, :m].reshape(-1, 3), small[:, -m:].reshape(-1, 3)])
    background = np.median(border, axis=0)
    dist = np.abs(small.astype(np.int16) - background.astype(np.int16)).max(axis=2)
    mask = (dist > diff).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    found, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not found:
        return None
    c = max(found, key=cv2.contourArea)
    area = cv2.contourArea(c) / float(sw * sh)
    if area < min_area or area > max_area:
        return None
    x, y, bw, bh = cv2.boundingRect(c)
    cx, cy = (x + bw / 2) / scale if scale < 1 else x + bw / 2, (y + bh / 2) / scale if scale < 1 else y + bh / 2
    return Located(cx, cy, bw / scale if scale < 1 else bw, bh / scale if scale < 1 else bh, area, cx - w / 2, cy - h / 2)
