#!/usr/bin/env python3
"""Train the waste classifier on the PC (PyTorch), export it to ONNX (TG-62, TG-63).

    python3 scripts/train.py --dry-run                    # counts only, needs neither torch nor a long wait
    python3 scripts/train.py --epochs 1 --max-per-class 50   # smoke test, a few minutes
    python3 scripts/train.py                              # the real training (about 10 to 25 minutes on the CPU)

Classes = the active classes of .env (BINS or LABELS) + `inconnu` (not sure). Training photos:
  - public photos listed in $DATA_DIR/external/manifest.csv (empty label = a kind of waste without a bin -> `inconnu`);
  - own photos of the dog camera in data/train/<class>/ when they exist;
  - photos corrected in the web page, data/corrections/<class>/ (`--corrections-dir`, spec 5.7), treated as own photos.
PROVISIONAL VALIDATION: 20 % of the public photos are kept aside (list in models/validation.csv) to see that the training works
and to choose the best epoch. It is NOT the test: public photos are cleaner than the pictures of the dog camera. The test is
`python3 scripts/evaluate.py --folder test_photos` on the own photos of the dog, which the model never saw (spec section 12).

Extra training photos (e.g. the crops of the CRAB photos, scripts/prepare_crab.py): `--extra-dir DIR` (repeatable), folders `DIR/<class>/*.jpg`,
added to the TRAINING list only; the provisional validation stays the same, so two models can be compared:
    python3 scripts/train.py --out models/old                                            # public + own photos only
    python3 scripts/train.py --out models/all --extra-dir $DATA_DIR/crab_crops/train     # the same + the CRAB crops
With own photos (data/train/<class>/, from scripts/split_dataset.py): `--own-repeat 5 --aug strong` counts each own photo 5 times and makes the
public photos look like the dog camera; then `python3 scripts/calibrate.py ... --write` (temperature) and `scripts/evaluate.py --folder test_photos`.

Network: MobileNetV3-Small pretrained on ImageNet (small and fast on the Pi CPU), the last layer is replaced, all layers are
fine-tuned. Fixed seed. Result: models/recycling.onnx (input `input` 1x3x224x224, output `logits`) and models/classes.json
(classes, preprocessing, settings, library versions, photo counts).
Needs: requirements-train.txt (see README "Training"). Exit 0 = done, 2 = something to fix first.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pidog_recycling import config, dataset, imageprep  # noqa: E402

class Degrade:
    """Makes a clean photo look like a picture of the small dog camera: smaller, then enlarged again, sometimes blurred (torch not needed)."""

    def __init__(self, p=0.6):
        self.p = p

    def __call__(self, img):
        from PIL import Image, ImageFilter
        if random.random() > self.p:
            return img
        w, h = img.size
        k = random.uniform(0.3, 0.7)
        img = img.resize((max(16, int(w * k)), max(16, int(h * k))), Image.BILINEAR).resize((w, h), Image.BILINEAR)
        if random.random() < 0.5:
            img = img.filter(ImageFilter.GaussianBlur(random.uniform(0.3, 1.5)))
        return img


YAW_FOR_LABELS = 35.0  # only used to read the class names; angles are not needed here


def active_classes():
    labels = [x.id for x in config.build_labels(os.environ, YAW_FOR_LABELS, ROOT)]
    return labels + [dataset.UNSURE]


def build_lists(a, classes):
    data_dir = Path(a.data_dir).expanduser()
    public, missing = dataset.collect_public(data_dir, classes)
    train_pub, val = dataset.split_validation(public, a.val_ratio, a.seed)
    own = dataset.collect_own(Path(a.own_dir), classes)
    corrected = dataset.collect_own(Path(a.corrections_dir), classes) if a.corrections_dir else []   # photos corrected in the page (spec 5.7)
    seen = {p for p, _ in own}
    own += [x for x in corrected if x[0] not in seen]
    a.n_corrected = len(corrected)
    extra = []
    for d in a.extra_dir or []:
        got = dataset.collect_own(Path(d).expanduser(), classes)
        if not got:
            raise FileNotFoundError(f"no photo in {d}/<class>/ for the classes {', '.join(classes)}")
        extra += got
    a.n_extra = len(extra)
    train = [(str(data_dir / n), c) for n, c in train_pub] + own * max(1, a.own_repeat) + extra   # own photos counted `own_repeat` times
    val_abs = [(str(data_dir / n), c) for n, c in val]
    return (dataset.cap_per_class(train, a.max_per_class, a.seed), dataset.cap_per_class(val_abs, a.max_per_class, a.seed),
            val, missing, len(own), data_dir)


def print_counts(classes, train, val, missing, n_own):
    tc, vc = dataset.count(train), dataset.count(val)
    print(f"{'class':<12}{'train':>8}{'validation':>12}")
    for c in classes:
        print(f"{c:<12}{tc.get(c, 0):>8}{vc.get(c, 0):>12}")
    print(f"{'total':<12}{len(train):>8}{len(val):>12}   (own photos in train: {n_own}; missing in manifest: {missing})")


def train_and_export(a, classes, train, val):
    import numpy as np
    import torch
    import torchvision
    from PIL import Image
    from torch import nn
    from torch.utils.data import DataLoader, Dataset
    from torchvision import models
    from torchvision import transforms as T

    random.seed(a.seed)
    np.random.seed(a.seed)
    torch.manual_seed(a.seed)
    index = {c: i for i, c in enumerate(classes)}
    if a.aug == "strong":      # public photos are cleaner than the dog camera: degrade them, wider colours, small rotations
        tf_train = T.Compose([Degrade(), T.RandomResizedCrop(imageprep.SIZE, scale=(0.5, 1.0)), T.RandomHorizontalFlip(), T.RandomRotation(12),
                              T.ColorJitter(0.5, 0.5, 0.4, 0.08), T.RandomGrayscale(0.05), T.ToTensor(), T.Normalize(imageprep.MEAN, imageprep.STD)])
    else:
        tf_train = T.Compose([T.RandomResizedCrop(imageprep.SIZE, scale=(0.6, 1.0)), T.RandomHorizontalFlip(),
                              T.ColorJitter(0.3, 0.3, 0.3, 0.05), T.ToTensor(), T.Normalize(imageprep.MEAN, imageprep.STD)])

    class Photos(Dataset):
        def __init__(self, items, training):
            self.items, self.training = items, training

        def __len__(self):
            return len(self.items)

        def __getitem__(self, i):
            path, c = self.items[i]
            if self.training:
                x = tf_train(Image.open(path).convert("RGB"))
            else:
                x = torch.from_numpy(imageprep.preprocess(path))
            return x, index[c]

    loader = DataLoader(Photos(train, True), batch_size=a.batch, shuffle=True, num_workers=a.workers,
                        generator=torch.Generator().manual_seed(a.seed))
    val_loader = DataLoader(Photos(val, False), batch_size=a.batch, num_workers=a.workers)
    weights = None if a.no_pretrained else models.MobileNet_V3_Small_Weights.DEFAULT
    net = models.mobilenet_v3_small(weights=weights)
    net.classifier[3] = nn.Linear(net.classifier[3].in_features, len(classes))
    opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=max(1, a.epochs))
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.05)
    best, best_state, history = -1.0, None, []
    for epoch in range(1, a.epochs + 1):
        t0 = time.time()
        net.train()
        total, n = 0.0, 0
        for x, y in loader:
            opt.zero_grad()
            loss = loss_fn(net(x), y)
            loss.backward()
            opt.step()
            total += loss.item() * len(y)
            n += len(y)
        sched.step()
        net.eval()
        ok = seen = 0
        with torch.no_grad():
            for x, y in val_loader:
                ok += int((net(x).argmax(1) == y).sum())
                seen += len(y)
        acc = ok / seen if seen else 0.0
        history.append({"epoch": epoch, "train_loss": round(total / max(n, 1), 4), "validation_accuracy": round(acc, 4)})
        print(f"epoch {epoch}/{a.epochs}  loss {total / max(n, 1):.4f}  provisional validation accuracy {acc:.3f}  ({time.time() - t0:.0f} s)")
        if acc >= best:
            best, best_state = acc, {k: v.clone() for k, v in net.state_dict().items()}
    net.load_state_dict(best_state)
    net.eval()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    onnx_path = out / "recycling.onnx"
    dummy = torch.zeros(1, 3, imageprep.SIZE, imageprep.SIZE)
    kw = dict(input_names=["input"], output_names=["logits"], dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}}, opset_version=17)
    try:
        torch.onnx.export(net, dummy, str(onnx_path), dynamo=False, **kw)  # classic exporter, no extra package
    except TypeError:  # older torch has no dynamo argument
        torch.onnx.export(net, dummy, str(onnx_path), **kw)
    info = {
        "classes": classes, "unsure": dataset.UNSURE, "input": "input", "output": "logits (softmax in the application)",
        "img_size": imageprep.SIZE, "resize": imageprep.RESIZE, "mean": list(imageprep.MEAN), "std": list(imageprep.STD),
        "network": "mobilenet_v3_small, ImageNet weights" if weights else "mobilenet_v3_small, random weights",
        "settings": {"epochs": a.epochs, "batch": a.batch, "lr": a.lr, "seed": a.seed, "val_ratio": a.val_ratio,
                     "max_per_class": a.max_per_class, "own_repeat": a.own_repeat, "aug": a.aug, "label_smoothing": 0.05, "optimizer": "AdamW", "schedule": "cosine"},
        "photos": {"train": dataset.count(train), "validation": dataset.count(val)},
        "corrected_photos_in_train": getattr(a, "n_corrected", 0), "extra_photos_in_train": getattr(a, "n_extra", 0), "extra_dirs": [Path(d).name for d in (a.extra_dir or [])],
        "best_provisional_validation_accuracy": round(best, 4), "history": history,
        "versions": {"python": platform.python_version(), "torch": torch.__version__, "torchvision": torchvision.__version__,
                     "numpy": np.__version__},
        "trained_on": time.strftime("%Y-%m-%d"),
    }
    (out / "classes.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print(f"written: {onnx_path} ({onnx_path.stat().st_size / 1e6:.1f} MB) and {out / 'classes.json'}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default=os.environ.get("DATA_DIR", "~/pidog_data"))
    ap.add_argument("--own-dir", default=str(ROOT / "data" / "train"), help="own photos of the dog camera (split_dataset.py)")
    ap.add_argument("--out", default=str(ROOT / "models"))
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=5e-4)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--val-ratio", type=float, default=0.2)
    ap.add_argument("--extra-dir", action="append", help="more TRAINING photos in DIR/<class>/ (repeatable), e.g. the CRAB crops")
    ap.add_argument("--corrections-dir", default=str(ROOT / "data" / "corrections"), help="photos corrected in the web page, DIR/<class>/ (spec 5.7); empty string = ignore them")
    ap.add_argument("--own-repeat", type=int, default=1, help="count the own photos of the dog camera this many times in the training list (few photos, the real target)")
    ap.add_argument("--aug", choices=("normal", "strong"), default="normal", help="strong = degrade photos like the dog camera (smaller, blurred, wider colours)")
    ap.add_argument("--max-per-class", type=int, default=0, help="smoke test: at most this many photos per class (0 = all)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--no-pretrained", action="store_true", help="random weights (no download), for tests")
    ap.add_argument("--dry-run", action="store_true", help="count the photos, write nothing, do not import torch")
    a = ap.parse_args(argv)
    try:
        classes = active_classes()
        train, val, val_rel, missing, n_own, data_dir = build_lists(a, classes)
    except (config.ConfigError, FileNotFoundError) as exc:
        print(f"STOP: {exc}\nCheck DATA_DIR in .env and run: python3 scripts/fetch_datasets.py", file=sys.stderr)
        return 2
    print("classes:", ", ".join(classes))
    print_counts(classes, train, val, missing, n_own)
    if a.n_extra:
        print(f"extra photos in train ({', '.join(Path(d).name for d in a.extra_dir)}): {a.n_extra}")
    if not train or not val:
        print("STOP: no photos to train or validate on.", file=sys.stderr)
        return 2
    if a.dry_run:
        return 0
    try:
        import torch  # noqa: F401
    except ImportError:
        print("STOP: torch is not installed. See README 'Training' (requirements-train.txt).", file=sys.stderr)
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "validation.csv").open("w", newline="", encoding="utf-8") as fh:  # names relative to DATA_DIR, no private path
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["file", "label"])
        w.writerows(val_rel)
    train_and_export(a, classes, train, val)
    return 0


if __name__ == "__main__":
    sys.exit(main())
