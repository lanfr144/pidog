"""Picture -> network input. ONE function used by training (validation side), evaluation, the checks and the application,
so that the model always sees the pictures prepared the same way. Needs only Pillow and numpy (no torch, it runs on the Pi).

Resize the short side to 256, cut the centre 224 x 224, scale to 0..1, subtract the ImageNet mean and divide by its standard
deviation (the pretrained network was trained like that). Result: float32 array (3, 224, 224).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True  # a photo cut short by a copy is read as far as it goes, not an error

SIZE = 224
RESIZE = 256
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


def preprocess(source) -> np.ndarray:
    """`source` is a path or a PIL image. Returns float32 (3, SIZE, SIZE)."""
    img = source if isinstance(source, Image.Image) else Image.open(Path(source))
    img = img.convert("RGB")
    w, h = img.size
    scale = RESIZE / min(w, h)
    nw, nh = max(RESIZE, round(w * scale)), max(RESIZE, round(h * scale))
    img = img.resize((nw, nh), Image.BILINEAR)
    left, top = (nw - SIZE) // 2, (nh - SIZE) // 2
    img = img.crop((left, top, left + SIZE, top + SIZE))
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr = (arr - np.array(MEAN, dtype=np.float32)) / np.array(STD, dtype=np.float32)
    return np.ascontiguousarray(arr.transpose(2, 0, 1), dtype=np.float32)
