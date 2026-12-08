#!/usr/bin/env python3
"""Make the A3 landscape sheet of substitute bins: all active bins side by side, at REAL size, at the real distance.

The bins come from the photo docs/bins/bin_blue_front_closed.jpg (the teacher's blue bin, 14.5 cm high with the lid
closed), recoloured for the other colours. Labels and colours are those of .env (LABELS, BIN_COLORS), so the sheet
always matches the application. The group of bins is centred on the page, horizontally and vertically.

    python3 scripts/make_bins_pdf.py                       # bins3 as in .env -> bins_A3.pdf
    python3 scripts/make_bins_pdf.py --out ~/bins.pdf --pitch 12
    python3 scripts/make_bins_pdf.py --lang en

PRINT AT 100 % ("actual size", no "fit to page"), paper A3 landscape. Check the 10 cm bar at the bottom with a ruler.
Cut the bins out, stand them up (glue on card), put them 35 cm in front of the dog, `pitch` cm apart centre to centre
(12 cm by default: the angles of the head are computed from this, see labels.json "bin_spacing_deg"; measure the real
set-up and use BIN_YAWS after the calibration). If the bins do not fit on one sheet, more sheets are made; put them side by side.
Needs numpy, OpenCV and Pillow (requirements-pc.txt). No other file is written.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
PHOTO = ROOT / "docs" / "bins" / "bin_blue_front_closed.jpg"
BIN_HEIGHT_CM = 14.5          # measured, lid closed
A3_CM = (42.0, 29.7)           # landscape
DPI = 300
MARGIN_CM = 1.5
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
         "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"]


def px(cm: float) -> int:
    return round(cm / 2.54 * DPI)


def font(size_cm: float):
    for f in FONTS:
        try:
            return ImageFont.truetype(f, px(size_cm))
        except OSError:
            continue
    return ImageFont.load_default()


def cut_out_bin(photo: Path = PHOTO):
    """Return (RGB array cropped to the bin, soft mask 0..1, shading) from the photo of the blue bin."""
    im = ImageOps.exif_transpose(Image.open(photo)).convert("RGB")
    a = np.asarray(im)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    h, s, v = (hsv[..., i].astype(int) for i in range(3))
    mask = ((h >= 100) & (h <= 130) & (s > 90) & (v > 40)).astype(np.uint8) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
    if n < 2:
        raise SystemExit(f"no blue bin found in {photo}")
    mask = ((lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])) * 255).astype(np.uint8)
    inv = 255 - mask
    flood = inv.copy()
    cv2.floodFill(flood, np.zeros((mask.shape[0] + 2, mask.shape[1] + 2), np.uint8), (0, 0), 0)
    mask = cv2.morphologyEx(mask | flood, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    ys, xs = np.where(mask > 0)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgb = a[y0:y1, x0:x1].astype(np.float32) / 255
    soft = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 1.6)[y0:y1, x0:x1]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    inside = mask[y0:y1, x0:x1] > 127
    shade = np.clip(lum / max(np.median(lum[inside]), 1e-3), 0.15, 2.4)
    return rgb, soft, shade


def recolour(rgb, soft, shade, colour: str, hex_value: str) -> Image.Image:
    """The photo for the blue bin; shading of the photo applied to the colour for the others. Background white."""
    base = np.array([int(hex_value[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    if colour == "blue":
        out = rgb
    else:
        g = shade[..., None]
        out = np.clip(base[None, None, :] * (g ** (1.6 if colour in ("black", "brown", "purple") else 1.15)), 0, 1)
        if colour in ("yellow", "white", "beige"):
            out = np.clip(out + 0.06 * np.clip(g - 1.2, 0, 1), 0, 1)
    res = out * soft[..., None] + 1.0 * (1 - soft[..., None])
    return Image.fromarray((res * 255).astype(np.uint8))


def layout(count: int, bin_w_cm: float, pitch_cm: float, page_w_cm: float):
    """Number of bins per sheet (as even as possible) and number of sheets."""
    usable = page_w_cm - 2 * MARGIN_CM
    per = max(1, int((usable - bin_w_cm) // pitch_cm) + 1)
    sheets = math.ceil(count / per)
    return math.ceil(count / sheets), sheets      # same number of bins on every sheet


def make_pages(labels, lang: str, pitch_cm: float) -> list[Image.Image]:
    rgb, soft, shade = cut_out_bin()
    h_px, w_px = rgb.shape[:2]
    scale = px(BIN_HEIGHT_CM) / h_px           # pixels of the sheet per pixel of the photo: real size
    bin_w_cm = w_px * scale / DPI * 2.54
    per, sheets = layout(len(labels), bin_w_cm, pitch_cm, A3_CM[0])
    big = font(1.3)
    mid = font(0.75)
    small = font(0.5)
    pages = []
    for sheet in range(sheets):
        chunk = labels[sheet * per:(sheet + 1) * per]
        page = Image.new("RGB", (px(A3_CM[0]), px(A3_CM[1])), "white")
        d = ImageDraw.Draw(page)
        group_w = (len(chunk) - 1) * pitch_cm + bin_w_cm            # centred on the page
        text_h = 4.2                                                # name, category, pitch line under the bins
        group_h = BIN_HEIGHT_CM + text_h
        left = (A3_CM[0] - group_w) / 2
        top = (A3_CM[1] - group_h) / 2
        for i, lab in enumerate(chunk):
            colour_name = lab.colour_fr if lang == "fr" else lab.colour_en
            category = lab.category if lang == "fr" else lab.category_en
            img = recolour(rgb, soft, shade, lab.colour, lab.hex).resize((px(bin_w_cm), px(BIN_HEIGHT_CM)), Image.LANCZOS)
            x = left + i * pitch_cm
            page.paste(img, (px(x), px(top)))
            cx = px(x + bin_w_cm / 2)
            for j, (text, f) in enumerate(((colour_name.upper(), big), (category, mid))):
                w = d.textlength(text, font=f)
                d.text((cx - w / 2, px(top + BIN_HEIGHT_CM + 0.6 + j * 1.7)), text, font=f, fill="black")
            if i:                                                    # dimension line between two centres
                y = px(top + BIN_HEIGHT_CM + 3.3)
                x_prev = px(left + (i - 1) * pitch_cm + bin_w_cm / 2)
                d.line([(x_prev, y), (cx, y)], fill=(90, 90, 90), width=3)
                for xx in (x_prev, cx):
                    d.line([(xx, y - px(0.2)), (xx, y + px(0.2))], fill=(90, 90, 90), width=3)
                t = f"{pitch_cm:g} cm"
                w = d.textlength(t, font=small)
                d.text(((x_prev + cx) / 2 - w / 2, y + px(0.25)), t, font=small, fill=(60, 60, 60))
        # scale bar and instructions at the bottom (outside the centred group)
        y = px(A3_CM[1] - MARGIN_CM)
        d.rectangle([px(MARGIN_CM), y - px(0.25), px(MARGIN_CM + 10), y], fill="black")
        d.text((px(MARGIN_CM + 10.4), y - px(0.5)), "10 cm", font=small, fill="black")
        info = (f"PiDog Recycling Helper - A3, imprimer a 100 % (taille reelle) - poubelle de {BIN_HEIGHT_CM:g} cm de haut, "
                f"a {pitch_cm:g} cm l'une de l'autre, a 35 cm devant le chien" if lang == "fr" else
                f"PiDog Recycling Helper - A3, print at 100 % (actual size) - bins {BIN_HEIGHT_CM:g} cm high, "
                f"{pitch_cm:g} cm apart, 35 cm in front of the dog")
        if sheets > 1:
            info += f" - sheet {sheet + 1}/{sheets}"
        d.text((px(MARGIN_CM), y - px(1.4)), info, font=small, fill=(60, 60, 60))
        pages.append(page)
    return pages


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "bins_A3.pdf"))
    ap.add_argument("--pitch", type=float, default=12.0, help="centre to centre distance of two bins in cm (default 12)")
    ap.add_argument("--lang", choices=("fr", "en"), default="fr")
    a = ap.parse_args(argv)
    from pidog_recycling import config
    try:
        labels = config.build_labels(os.environ, config.HARD_MAX_YAW, ROOT)
    except config.ConfigError as exc:
        print(f"settings: {exc}")
        return 1
    pages = make_pages(labels, a.lang, a.pitch)
    out = Path(a.out).expanduser()
    pages[0].save(out, "PDF", resolution=DPI, save_all=True, append_images=pages[1:], title="PiDog bins A3")
    print(f"{out}: {len(pages)} sheet(s) A3 landscape, {len(labels)} bin(s): " + ", ".join(f"{x.id} ({x.colour})" for x in labels))
    return 0


if __name__ == "__main__":
    sys.exit(main())
