"""Simulation fidèle de l'API SunFounder Vilib (v0.4.0) pour développer et tester dans WSL."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import cv2
import numpy as np


class MockVilib:
    """Drop-in mock de `vilib.Vilib` (API basée sur méthodes/attributs de classe).

    Permet de développer et tester la vision (couleur, visage, QR code, panneaux,
    capture photo) dans WSL sans `picamera2` ni `libcamera`.
    """

    camera_size: tuple[int, int] = (640, 480)
    camera_width: int = 640
    camera_height: int = 480
    camera_vflip: bool = False
    camera_hflip: bool = False
    camera_run: bool = False

    imshow_flag: bool = False
    web_display_flag: bool = False
    draw_fps: bool = False

    img: np.ndarray | None = None
    flask_img: np.ndarray | None = None

    detect_obj_parameter: dict[str, Any] = {}
    color_detect_color: str | None = None
    face_detect_sw: bool = False
    hands_detect_sw: bool = False
    pose_detect_sw: bool = False
    image_classify_sw: bool = False
    objects_detect_sw: bool = False
    qrcode_detect_sw: bool = False
    traffic_detect_sw: bool = False

    history: list[tuple[str, dict[str, Any]]] = []
    verbose: bool = True

    @classmethod
    def reset(cls, verbose: bool = True) -> None:
        """Réinitialise complètement l'état de classe (utile entre deux tests pytest)."""
        cls.camera_size = (640, 480)
        cls.camera_width = 640
        cls.camera_height = 480
        cls.camera_vflip = False
        cls.camera_hflip = False
        cls.camera_run = False
        cls.imshow_flag = False
        cls.web_display_flag = False
        cls.draw_fps = False
        cls.img = None
        cls.flask_img = None
        cls.detect_obj_parameter = {}
        cls.color_detect_color = None
        cls.face_detect_sw = False
        cls.hands_detect_sw = False
        cls.pose_detect_sw = False
        cls.image_classify_sw = False
        cls.objects_detect_sw = False
        cls.qrcode_detect_sw = False
        cls.traffic_detect_sw = False
        cls.history = []
        cls.verbose = verbose

    @classmethod
    def _record(cls, kind: str, **detail: Any) -> None:
        cls.history.append((kind, detail))
        if cls.verbose:
            details_str = ", ".join(f"{k}={v!r}" for k, v in detail.items())
            print(f"[MockVilib] {kind}({details_str})")

    # --- Helpers de simulation ---

    @classmethod
    def set_simulated_frame(cls, frame_or_path: np.ndarray | str | Path) -> None:
        """Injecte une image numpy BGR ou charge une image depuis un fichier local."""
        if isinstance(frame_or_path, (str, Path)):
            loaded = cv2.imread(str(frame_or_path))
            if loaded is None:
                raise FileNotFoundError(f"Impossible de lire l'image : {frame_or_path}")
            frame = loaded
        else:
            frame = frame_or_path
        cls.img = frame
        cls.flask_img = frame
        cls.camera_height, cls.camera_width = frame.shape[:2]
        cls.camera_size = (cls.camera_width, cls.camera_height)

    @classmethod
    def set_simulated_color(cls, x: int = 0, y: int = 0, w: int = 0, h: int = 0, n: int = 0) -> None:
        cls.detect_obj_parameter.update(
            {"color_x": x, "color_y": y, "color_w": w, "color_h": h, "color_n": n}
        )

    @classmethod
    def set_simulated_face(cls, x: int = 0, y: int = 0, w: int = 0, h: int = 0, n: int = 0) -> None:
        cls.detect_obj_parameter.update(
            {"human_x": x, "human_y": y, "human_w": w, "human_h": h, "human_n": n}
        )

    @classmethod
    def set_simulated_qr(
        cls,
        data: str = "None",
        x: int = 0,
        y: int = 0,
        w: int = 0,
        h: int = 0,
    ) -> None:
        qr_list = [] if data in ("None", "", None) else [data]
        cls.detect_obj_parameter.update(
            {"qr_x": x, "qr_y": y, "qr_w": w, "qr_h": h, "qr_data": data, "qr_list": qr_list}
        )

    @classmethod
    def set_simulated_traffic_sign(
        cls,
        sign_type: str = "none",
        acc: float = 0.0,
        x: int = 0,
        y: int = 0,
        w: int = 0,
        h: int = 0,
    ) -> None:
        cls.detect_obj_parameter.update(
            {
                "traffic_sign_x": x,
                "traffic_sign_y": y,
                "traffic_sign_w": w,
                "traffic_sign_h": h,
                "traffic_sign_t": sign_type,
                "traffic_sign_acc": acc,
            }
        )

    # --- API compatible avec vilib.Vilib ---

    @classmethod
    def camera_start(
        cls,
        vflip: bool = False,
        hflip: bool = False,
        size: tuple[int, int] | None = None,
    ) -> None:
        if size is not None:
            cls.camera_size = size
            cls.camera_width, cls.camera_height = size
        cls.camera_vflip = vflip
        cls.camera_hflip = hflip
        cls.camera_run = True
        if cls.img is None:
            cls.img = np.zeros((cls.camera_height, cls.camera_width, 3), dtype=np.uint8)
            cls.flask_img = cls.img
        cls._record("camera_start", vflip=vflip, hflip=hflip, size=cls.camera_size)

    @classmethod
    def camera_close(cls) -> None:
        cls.camera_run = False
        cls.imshow_flag = False
        cls.web_display_flag = False
        cls._record("camera_close")

    @classmethod
    def display(cls, local: bool = True, web: bool = True) -> None:
        if not cls.camera_run:
            raise RuntimeError("Appelez camera_start() avant display().")
        cls.imshow_flag = bool(local)
        cls.web_display_flag = bool(web)
        cls._record("display", local=local, web=web)

    @classmethod
    def show_fps(cls, color: Any = None, fps_size: Any = None, fps_origin: Any = None) -> None:
        cls.draw_fps = True
        cls._record("show_fps", color=color, fps_size=fps_size, fps_origin=fps_origin)

    @classmethod
    def hide_fps(cls) -> None:
        cls.draw_fps = False
        cls._record("hide_fps")

    @classmethod
    def take_photo(cls, photo_name: str, path: str | Path | None = None) -> bool:
        target_dir = Path(path) if path is not None else Path.home() / "Pictures" / "vilib"
        target_dir.mkdir(parents=True, exist_ok=True)
        if cls.img is None:
            cls.img = np.zeros((cls.camera_height, cls.camera_width, 3), dtype=np.uint8)
        out_path = target_dir / f"{photo_name}.jpg"
        ok = bool(cv2.imwrite(str(out_path), cls.img))
        cls._record("take_photo", path=str(out_path), ok=ok)
        return ok

    @classmethod
    def color_detect(cls, color: str = "red") -> None:
        cls.color_detect_color = color
        cls.detect_obj_parameter.setdefault("color_x", 0)
        cls.detect_obj_parameter.setdefault("color_y", 0)
        cls.detect_obj_parameter.setdefault("color_w", 0)
        cls.detect_obj_parameter.setdefault("color_h", 0)
        cls.detect_obj_parameter.setdefault("color_n", 0)
        cls._record("color_detect", color=color)

    @classmethod
    def close_color_detection(cls) -> None:
        cls.color_detect_color = None
        cls._record("close_color_detection")

    @classmethod
    def face_detect_switch(cls, flag: bool = False) -> None:
        cls.face_detect_sw = bool(flag)
        if flag:
            cls.detect_obj_parameter.setdefault("human_x", 0)
            cls.detect_obj_parameter.setdefault("human_y", 0)
            cls.detect_obj_parameter.setdefault("human_w", 0)
            cls.detect_obj_parameter.setdefault("human_h", 0)
            cls.detect_obj_parameter.setdefault("human_n", 0)
        cls._record("face_detect_switch", flag=flag)

    @classmethod
    def qrcode_detect_switch(cls, flag: bool = False) -> None:
        cls.qrcode_detect_sw = bool(flag)
        if flag:
            cls.detect_obj_parameter.setdefault("qr_x", 0)
            cls.detect_obj_parameter.setdefault("qr_y", 0)
            cls.detect_obj_parameter.setdefault("qr_w", 0)
            cls.detect_obj_parameter.setdefault("qr_h", 0)
            cls.detect_obj_parameter.setdefault("qr_data", "None")
            cls.detect_obj_parameter.setdefault("qr_list", [])
        cls._record("qrcode_detect_switch", flag=flag)

    @classmethod
    def traffic_detect_switch(cls, flag: bool = False) -> None:
        cls.traffic_detect_sw = bool(flag)
        if flag:
            cls.detect_obj_parameter.setdefault("traffic_sign_x", 0)
            cls.detect_obj_parameter.setdefault("traffic_sign_y", 0)
            cls.detect_obj_parameter.setdefault("traffic_sign_w", 0)
            cls.detect_obj_parameter.setdefault("traffic_sign_h", 0)
            cls.detect_obj_parameter.setdefault("traffic_sign_t", "none")
            cls.detect_obj_parameter.setdefault("traffic_sign_acc", 0.0)
        cls._record("traffic_detect_switch", flag=flag)

    @classmethod
    def hands_detect_switch(cls, flag: bool = False) -> None:
        cls.hands_detect_sw = bool(flag)
        if flag:
            cls.detect_obj_parameter.setdefault("hands_joints", None)
        cls._record("hands_detect_switch", flag=flag)

    @classmethod
    def pose_detect_switch(cls, flag: bool = False) -> None:
        cls.pose_detect_sw = bool(flag)
        if flag:
            cls.detect_obj_parameter.setdefault("body_joints", None)
        cls._record("pose_detect_switch", flag=flag)

    @classmethod
    def object_detect_switch(cls, flag: bool = False) -> None:
        cls.objects_detect_sw = bool(flag)
        cls._record("object_detect_switch", flag=flag)

    @classmethod
    def image_classify_switch(cls, flag: bool = False) -> None:
        cls.image_classify_sw = bool(flag)
        cls._record("image_classify_switch", flag=flag)
