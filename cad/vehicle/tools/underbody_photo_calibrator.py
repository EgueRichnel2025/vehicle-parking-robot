#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Calibrate an underside photograph and digitize underbody plan geometry.

Calibration uses the four wheel centers as coplanar plan-view control points:
front-left, front-right, rear-left, rear-right. The homography yields approximate
XY coordinates in the vehicle plan. It does NOT recover component heights (Z),
and perspective/parallax from parts at different heights remains a limitation.

Run:
    python3 cad/vehicle/tools/underbody_photo_calibrator.py
    python3 cad/vehicle/tools/underbody_photo_calibrator.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[3]
MEASUREMENTS_DIR = ROOT / "cad" / "vehicle" / "measurements"

# Reference geometry already selected for the 2025 Elantra SE 195/65 R15.
WHEELBASE_MM = 2720.0
FRONT_TRACK_MM = 1593.0
REAR_TRACK_MM = 1603.0
OVERALL_LENGTH_MM = 4676.0
OVERALL_WIDTH_MM = 1826.0

# Vehicle coordinate system: +X forward, +Y vehicle-left, Z upward.
WHEEL_CONTROL_POINTS = [
    {"key": "front_left", "label": "Centre roue AVANT GAUCHE", "xy_mm": [WHEELBASE_MM / 2, FRONT_TRACK_MM / 2]},
    {"key": "front_right", "label": "Centre roue AVANT DROITE", "xy_mm": [WHEELBASE_MM / 2, -FRONT_TRACK_MM / 2]},
    {"key": "rear_left", "label": "Centre roue ARRIÈRE GAUCHE", "xy_mm": [-WHEELBASE_MM / 2, REAR_TRACK_MM / 2]},
    {"key": "rear_right", "label": "Centre roue ARRIÈRE DROITE", "xy_mm": [-WHEELBASE_MM / 2, -REAR_TRACK_MM / 2]},
]

MARGIN_MM = 100.0
X_MAX_MM = OVERALL_LENGTH_MM / 2
Y_MAX_MM = OVERALL_WIDTH_MM / 2
MAP_WIDTH_PX = int(round(OVERALL_LENGTH_MM + 2 * MARGIN_MM))
MAP_HEIGHT_PX = int(round(OVERALL_WIDTH_MM + 2 * MARGIN_MM))

GEOMETRY_TYPES = ("surface (polygone)", "conduite (ligne)", "point")
COMPONENT_TYPES = (
    "sous-châssis", "direction", "suspension", "échappement",
    "écran thermique", "cache inférieur", "plancher", "autre",
)


def target_pixels_from_vehicle_xy(x_mm: float, y_mm: float) -> tuple[float, float]:
    """Convert vehicle XY coordinates to rectified image pixels (1 px = 1 mm)."""
    px = MARGIN_MM + (X_MAX_MM - x_mm)
    py = MARGIN_MM + (Y_MAX_MM - y_mm)
    return float(px), float(py)


def compute_homography(source_points: list[list[float]]) -> np.ndarray:
    """Homography from four clicked wheel centres to the vehicle XY plan."""
    if len(source_points) != 4:
        raise ValueError("Il faut exactement quatre centres de roues.")
    src = np.asarray(source_points, dtype=np.float32)
    dst = np.asarray(
        [target_pixels_from_vehicle_xy(*item["xy_mm"]) for item in WHEEL_CONTROL_POINTS],
        dtype=np.float32,
    )
    if src.shape != (4, 2) or not np.isfinite(src).all():
        raise ValueError("Les quatre points de calibration sont invalides.")
    # Use the convex hull because the required click order is FL, FR, RL, RR,
    # which is a correspondence order (not polygon perimeter order).
    hull = cv2.convexHull(src.reshape(-1, 1, 2))
    if abs(float(cv2.contourArea(hull))) < 100:
        raise ValueError("Les points sont trop proches ou presque alignés.")
    H = cv2.getPerspectiveTransform(src, dst)
    if not np.isfinite(H).all() or abs(float(np.linalg.det(H))) < 1e-12:
        raise ValueError("La transformation perspective est singulière.")
    return H


def pixels_to_vehicle_xy(points_px: list[list[float]]) -> list[list[float]]:
    """Convert rectified map pixels into the vehicle XY coordinate system."""
    result = []
    for px, py in points_px:
        x = X_MAX_MM - (float(px) - MARGIN_MM)
        y = Y_MAX_MM - (float(py) - MARGIN_MM)
        result.append([round(x, 2), round(y, 2)])
    return result


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value, flags=re.IGNORECASE)
    return value.strip("_") or "component"


def run_self_test() -> int:
    """Exercise the four-point calibration and XY inverse mapping."""
    # Arbitrary perspective camera transform used only for a deterministic test.
    H_true = np.array(
        [[0.21, 0.026, 380.0], [0.018, -0.19, 620.0], [0.00003, -0.00002, 1.0]],
        dtype=np.float64,
    )
    vehicle_xy = np.asarray([x["xy_mm"] for x in WHEEL_CONTROL_POINTS], dtype=np.float64)
    vehicle_h = np.column_stack([vehicle_xy, np.ones(4)])
    image_h = (H_true @ vehicle_h.T).T
    src = image_h[:, :2] / image_h[:, 2:3]
    H = compute_homography(src.astype(float).tolist())
    mapped = cv2.perspectiveTransform(src.astype(np.float32).reshape(-1, 1, 2), H).reshape(-1, 2)
    expected = np.asarray(
        [target_pixels_from_vehicle_xy(*p) for p in vehicle_xy], dtype=np.float32
    )
    err = float(np.max(np.linalg.norm(mapped - expected, axis=1)))
    assert err < 1e-2, f"Calibration control-point residual too high: {err}"
    round_trip = pixels_to_vehicle_xy(expected.tolist())
    for actual, expected_xy in zip(round_trip, vehicle_xy.tolist()):
        assert np.linalg.norm(np.asarray(actual) - expected_xy) < 0.02
    print("SELF-TEST OK")
    print(f"Control-point transform max residual: {err:.6f} px")
    print(f"Rectified map: {MAP_WIDTH_PX} x {MAP_HEIGHT_PX} px at 1 px/mm")
    print("Known dimensions: wheelbase 2720 mm; tracks 1593/1603 mm")
    return 0


@dataclass
class Feature:
    name: str
    kind: str
    geometry: str
    vertices_px: list[list[float]]
    vertices_xy_mm: list[list[float]]
    z_min_mm: float | None
    note: str


class UnderbodyPhotoCalibrator:
    def __init__(self) -> None:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
        from PIL import Image, ImageTk

        self.tk = tk
        self.ttk = ttk
        self.filedialog = filedialog
        self.messagebox = messagebox
        self.Image = Image
        self.ImageTk = ImageTk

        self.root = tk.Tk()
        self.root.title("Vehicle Parking Robot — calibration photo soubassement")
        self.root.geometry("1420x930")
        self.root.minsize(1100, 720)

        self.image_path: Path | None = None
        self.original_bgr: np.ndarray | None = None
        self.rectified_bgr: np.ndarray | None = None
        self.H: np.ndarray | None = None
        self.anchors: list[list[float]] = []
        self.features: list[Feature] = []
        self.current_points_px: list[list[float]] = []
        self.display_scale = 1.0
        self.display_offset = (0, 0)
        self.tk_image: Any = None
        self.is_calibrated = False

        self._build_ui()
        self._set_status(
            "Ouvre une photo de dessous quasi orthogonale où les quatre centres de roues sont visibles."
        )

    def _build_ui(self) -> None:
        tk, ttk = self.tk, self.ttk

        title = ttk.Frame(self.root, padding=(12, 10, 12, 4))
        title.pack(fill="x")
        ttk.Label(
            title,
            text="CALIBRATION DU SOUBASSEMENT — ELANTRA CN7",
            font=("Arial", 15, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            title,
            text=(
                "Repères : 4 centres de roues connus. La photo donne une carte XY approximative ; "
                "les hauteurs Z doivent être mesurées séparément."
            ),
            wraplength=1320,
        ).pack(anchor="w", pady=(4, 0))

        controls = ttk.Frame(self.root, padding=(12, 8))
        controls.pack(fill="x")

        self.open_btn = ttk.Button(controls, text="1 · Ouvrir photo", command=self.open_image)
        self.open_btn.pack(side="left", padx=(0, 6))
        self.undo_anchor_btn = ttk.Button(
            controls, text="Annuler dernier repère", command=self.undo_anchor, state="disabled"
        )
        self.undo_anchor_btn.pack(side="left", padx=6)
        self.calibrate_btn = ttk.Button(
            controls, text="2 · Calibrer les 4 roues", command=self.calibrate, state="disabled"
        )
        self.calibrate_btn.pack(side="left", padx=6)
        self.undo_feature_btn = ttk.Button(
            controls, text="Annuler dernier point", command=self.undo_feature_point, state="disabled"
        )
        self.undo_feature_btn.pack(side="left", padx=6)
        self.finish_feature_btn = ttk.Button(
            controls, text="Terminer l'élément", command=self.finish_feature, state="disabled"
        )
        self.finish_feature_btn.pack(side="left", padx=6)
        self.save_btn = ttk.Button(
            controls, text="3 · Enregistrer JSON / CSV", command=self.save_results, state="disabled"
        )
        self.save_btn.pack(side="left", padx=6)

        zoom_frame = ttk.Frame(controls)
        zoom_frame.pack(side="right")
        ttk.Label(zoom_frame, text="Zoom").pack(side="left", padx=(0, 5))
        self.zoom_var = tk.DoubleVar(value=1.0)
        self.zoom_scale = ttk.Scale(
            zoom_frame, from_=0.4, to=2.5, variable=self.zoom_var,
            command=lambda _v: self.render_canvas(),
        )
        self.zoom_scale.pack(side="left", fill="x", expand=True)

        self.step_var = tk.StringVar(value="Étape 1 : ouvre une photo.")
        step_frame = ttk.LabelFrame(self.root, text="Instruction", padding=8)
        step_frame.pack(fill="x", padx=12, pady=(0, 8))
        ttk.Label(step_frame, textvariable=self.step_var, wraplength=1320).pack(anchor="w")

        body = ttk.Frame(self.root, padding=(12, 0, 12, 8))
        body.pack(fill="both", expand=True)

        canvas_frame = ttk.Frame(body)
        canvas_frame.pack(side="left", fill="both", expand=True)
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            canvas_frame, background="#202a33", highlightthickness=1,
            highlightbackground="#9aa5ad", cursor="crosshair",
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        horizontal = ttk.Scrollbar(canvas_frame, orient="horizontal", command=self.canvas.xview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        sidebar = ttk.Frame(body, width=255)
        sidebar.pack(side="right", fill="y", padx=(10, 0))
        sidebar.pack_propagate(False)

        ttk.Label(sidebar, text="ÉLÉMENT À RELEVER", font=("Arial", 10, "bold")).pack(anchor="w")
        ttk.Label(sidebar, text="Nom / identifiant").pack(anchor="w", pady=(10, 2))
        self.name_var = tk.StringVar()
        ttk.Entry(sidebar, textvariable=self.name_var).pack(fill="x")

        ttk.Label(sidebar, text="Famille").pack(anchor="w", pady=(8, 2))
        self.kind_var = tk.StringVar(value=COMPONENT_TYPES[0])
        ttk.Combobox(sidebar, textvariable=self.kind_var, values=COMPONENT_TYPES, state="readonly").pack(fill="x")

        ttk.Label(sidebar, text="Géométrie").pack(anchor="w", pady=(8, 2))
        self.geometry_var = tk.StringVar(value=GEOMETRY_TYPES[0])
        ttk.Combobox(
            sidebar, textvariable=self.geometry_var, values=GEOMETRY_TYPES, state="readonly"
        ).pack(fill="x")

        ttk.Label(sidebar, text="Z min au-dessus du sol (mm)").pack(anchor="w", pady=(8, 2))
        self.z_var = tk.StringVar()
        ttk.Entry(sidebar, textvariable=self.z_var).pack(fill="x")
        ttk.Label(
            sidebar,
            text="Facultatif. Renseigne seulement une mesure indépendante (règle, jauge, scan), jamais une estimation visuelle.",
            wraplength=235,
        ).pack(anchor="w", pady=(3, 0))

        ttk.Separator(sidebar).pack(fill="x", pady=12)
        ttk.Label(sidebar, text="REPÈRES DE CALIBRATION", font=("Arial", 10, "bold")).pack(anchor="w")
        self.anchor_list_var = tk.StringVar(value="0 / 4 repères")
        ttk.Label(sidebar, textvariable=self.anchor_list_var).pack(anchor="w", pady=(4, 0))

        ttk.Separator(sidebar).pack(fill="x", pady=12)
        ttk.Label(sidebar, text="ÉLÉMENTS NUMÉRISÉS", font=("Arial", 10, "bold")).pack(anchor="w")
        self.feature_list = tk.Listbox(sidebar, height=13)
        self.feature_list.pack(fill="both", expand=True, pady=(4, 0))

        footer = ttk.Frame(self.root, padding=(12, 6, 12, 12))
        footer.pack(fill="x")
        self.status_var = tk.StringVar()
        ttk.Label(footer, textvariable=self.status_var, wraplength=1320).pack(anchor="w")

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)

    def open_image(self) -> None:
        path = self.filedialog.askopenfilename(
            title="Choisir une photo du dessous du véhicule",
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"),
                ("Tous les fichiers", "*.*"),
            ],
        )
        if not path:
            return
        try:
            raw = np.fromfile(path, dtype=np.uint8)
            img = cv2.imdecode(raw, cv2.IMREAD_COLOR)
            if img is None or img.size == 0:
                raise ValueError("Image non lisible ou format non pris en charge.")
            h, w = img.shape[:2]
            if w < 400 or h < 300:
                raise ValueError("Photo trop petite. Utilise une image d'au moins 400 × 300 px.")
            self.image_path = Path(path)
            self.original_bgr = img
            self.rectified_bgr = None
            self.H = None
            self.anchors.clear()
            self.features.clear()
            self.current_points_px.clear()
            self.is_calibrated = False
            self.feature_list.delete(0, "end")
            self._update_anchor_ui()
            self._update_step()
            self.calibrate_btn.configure(state="disabled")
            self.finish_feature_btn.configure(state="disabled")
            self.save_btn.configure(state="disabled")
            self.undo_feature_btn.configure(state="disabled")
            self.render_canvas()
            self._set_status(
                f"Photo chargée : {w} × {h} px. Clique les centres dans l'ordre indiqué dans le panneau de droite."
            )
        except Exception as exc:
            self.messagebox.showerror("Ouverture impossible", str(exc))

    def _update_anchor_ui(self) -> None:
        count = len(self.anchors)
        self.anchor_list_var.set(f"{count} / 4 repères")
        self.undo_anchor_btn.configure(state="normal" if count else "disabled")
        self.calibrate_btn.configure(state="normal" if count == 4 and not self.is_calibrated else "disabled")
        self._update_step()

    def _update_step(self) -> None:
        if self.original_bgr is None:
            self.step_var.set("Étape 1 : ouvre une photo du dessous de la voiture.")
        elif not self.is_calibrated:
            if len(self.anchors) < 4:
                label = WHEEL_CONTROL_POINTS[len(self.anchors)]["label"]
                self.step_var.set(
                    f"Calibration — clique le {label.lower()} ({len(self.anchors)+1}/4). "
                    "Il faut distinguer gauche/droite du véhicule, pas gauche/droite de l'écran."
                )
            else:
                self.step_var.set("Quatre repères sélectionnés. Clique « Calibrer les 4 roues ».")
        else:
            self.step_var.set(
                "Numérisation — clique les sommets d'une surface, les points d'une conduite, "
                "ou un point isolé. Termine chaque élément avec « Terminer l'élément »."
            )

    def undo_anchor(self) -> None:
        if self.anchors and not self.is_calibrated:
            self.anchors.pop()
            self._update_anchor_ui()
            self.render_canvas()

    def calibrate(self) -> None:
        if self.original_bgr is None or len(self.anchors) != 4:
            self.messagebox.showwarning("Calibration", "Il faut sélectionner les quatre centres de roues.")
            return
        try:
            self.H = compute_homography(self.anchors)
            self.rectified_bgr = cv2.warpPerspective(
                self.original_bgr,
                self.H,
                (MAP_WIDTH_PX, MAP_HEIGHT_PX),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_CONSTANT,
                borderValue=(35, 42, 49),
            )
            # All four control points must land on their known vehicle coordinates.
            src = np.asarray(self.anchors, dtype=np.float32).reshape(-1, 1, 2)
            mapped = cv2.perspectiveTransform(src, self.H).reshape(-1, 2)
            expected = np.asarray(
                [target_pixels_from_vehicle_xy(*p["xy_mm"]) for p in WHEEL_CONTROL_POINTS],
                dtype=np.float32,
            )
            residual = float(np.max(np.linalg.norm(mapped - expected, axis=1)))
            self.is_calibrated = True
            self.current_points_px.clear()
            self._update_anchor_ui()
            self.finish_feature_btn.configure(state="normal")
            self.undo_feature_btn.configure(state="disabled")
            self.save_btn.configure(state="disabled")
            self.render_canvas()
            self._set_status(
                f"Calibration calculée. Résidu sur les 4 points de contrôle : {residual:.4f} px "
                "(ajustement exact par 4 points, donc ce résidu ne mesure pas l'erreur réelle). "
                "La carte XY est prête."
            )
        except Exception as exc:
            self.messagebox.showerror("Échec de calibration", str(exc))

    def on_canvas_click(self, event: Any) -> None:
        if not self.is_calibrated:
            if self.original_bgr is None or len(self.anchors) >= 4:
                return
            x = self.canvas.canvasx(event.x) / self.display_scale
            y = self.canvas.canvasy(event.y) / self.display_scale
            h, w = self.original_bgr.shape[:2]
            if not (0 <= x < w and 0 <= y < h):
                return
            self.anchors.append([float(x), float(y)])
            self._update_anchor_ui()
            self.calibrate_btn.configure(state="normal" if len(self.anchors) == 4 else "disabled")
            self.render_canvas()
            return

        if self.rectified_bgr is None:
            return
        px = self.canvas.canvasx(event.x) / self.display_scale
        py = self.canvas.canvasy(event.y) / self.display_scale
        h, w = self.rectified_bgr.shape[:2]
        if not (0 <= px < w and 0 <= py < h):
            return
        self.current_points_px.append([float(px), float(py)])
        self.undo_feature_btn.configure(state="normal")
        self.save_btn.configure(state="normal" if self.features else "disabled")
        self.render_canvas()
        xy = pixels_to_vehicle_xy([[px, py]])[0]
        self._set_status(f"Point ajouté : X = {xy[0]:.1f} mm ; Y = {xy[1]:.1f} mm (origine au milieu de l'empattement).")

    def undo_feature_point(self) -> None:
        if self.current_points_px:
            self.current_points_px.pop()
            self.undo_feature_btn.configure(state="normal" if self.current_points_px else "disabled")
            self.render_canvas()

    def finish_feature(self) -> None:
        name = self.name_var.get().strip()
        if not name:
            self.messagebox.showwarning("Élément", "Donne un nom à l'élément avant de terminer.")
            return
        geometry = self.geometry_var.get()
        required = 3 if geometry == GEOMETRY_TYPES[0] else 2 if geometry == GEOMETRY_TYPES[1] else 1
        if len(self.current_points_px) < required:
            self.messagebox.showwarning(
                "Géométrie incomplète",
                f"Ce type de géométrie demande au moins {required} point(s).",
            )
            return
        z_text = self.z_var.get().strip()
        z_min: float | None = None
        note = "XY dérivé d'une homographie basée sur quatre centres de roues."
        if z_text:
            try:
                z_min = float(z_text.replace(",", "."))
                if not math.isfinite(z_min) or z_min < 0:
                    raise ValueError
                note += " Z fourni séparément par l'utilisateur comme mesure indépendante."
            except ValueError:
                self.messagebox.showerror("Mesure Z invalide", "Entre une hauteur numérique positive en mm, ou laisse vide.")
                return

        feature = Feature(
            name=name,
            kind=self.kind_var.get(),
            geometry=geometry,
            vertices_px=[[round(x, 2), round(y, 2)] for x, y in self.current_points_px],
            vertices_xy_mm=pixels_to_vehicle_xy(self.current_points_px),
            z_min_mm=z_min,
            note=note,
        )
        self.features.append(feature)
        self.feature_list.insert("end", f"{len(self.features):02d} · {name} ({geometry})")
        self.current_points_px.clear()
        self.name_var.set("")
        self.z_var.set("")
        self.undo_feature_btn.configure(state="disabled")
        self.save_btn.configure(state="normal")
        self.render_canvas()
        self._set_status(f"Élément « {name} » enregistré en mémoire. Tu peux relever le suivant.")

    def render_canvas(self) -> None:
        from PIL import ImageDraw

        source = self.rectified_bgr if self.is_calibrated else self.original_bgr
        if source is None:
            self.canvas.delete("all")
            self.canvas.create_text(
                25, 25, anchor="nw",
                text="Ouvre une photo du dessous du véhicule pour commencer.",
                fill="#ffffff", font=("Arial", 16, "bold"),
            )
            return

        overlay = source.copy()
        if not self.is_calibrated:
            for idx, point in enumerate(self.anchors):
                x, y = int(round(point[0])), int(round(point[1]))
                cv2.circle(overlay, (x, y), 14, (0, 220, 255), 3)
                cv2.putText(overlay, str(idx + 1), (x + 12, y - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 220, 255), 2)
        else:
            for feature in self.features:
                pts = np.asarray(feature.vertices_px, dtype=np.int32).reshape(-1, 1, 2)
                color = (0, 200, 255) if feature.geometry == GEOMETRY_TYPES[0] else (255, 190, 0)
                if feature.geometry == GEOMETRY_TYPES[0] and len(pts) >= 3:
                    cv2.polylines(overlay, [pts], True, color, 3, cv2.LINE_AA)
                elif len(pts) >= 2:
                    cv2.polylines(overlay, [pts], False, color, 3, cv2.LINE_AA)
                for p in feature.vertices_px:
                    cv2.circle(overlay, (int(round(p[0])), int(round(p[1]))), 7, color, -1)
            if len(self.current_points_px) > 1:
                pts = np.asarray(self.current_points_px, dtype=np.int32).reshape(-1, 1, 2)
                cv2.polylines(overlay, [pts], False, (0, 255, 0), 3, cv2.LINE_AA)
            for p in self.current_points_px:
                cv2.circle(overlay, (int(round(p[0])), int(round(p[1]))), 8, (0, 255, 0), -1)

        rgb = cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB)
        pil = self.Image.fromarray(rgb)
        base_scale = min(1100 / pil.width, 740 / pil.height, 1.0)
        zoom = float(self.zoom_var.get())
        self.display_scale = base_scale * zoom
        display_size = (
            max(1, int(round(pil.width * self.display_scale))),
            max(1, int(round(pil.height * self.display_scale))),
        )
        pil = pil.resize(display_size, self.Image.Resampling.LANCZOS)
        self.tk_image = self.ImageTk.PhotoImage(pil)
        self.canvas.delete("all")
        self.canvas.configure(width=min(display_size[0], 1150), height=min(display_size[1], 760))
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_image)
        self.canvas.configure(scrollregion=(0, 0, display_size[0], display_size[1]))

    def save_results(self) -> None:
        if not self.is_calibrated or self.H is None or self.image_path is None:
            self.messagebox.showwarning("Enregistrement", "Calibre d'abord une photo.")
            return
        if not self.features:
            self.messagebox.showwarning("Enregistrement", "Numérise au moins un élément.")
            return
        MEASUREMENTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"underbody_photo_measurements_{stamp}.json"
        output = self.filedialog.asksaveasfilename(
            title="Enregistrer les mesures du soubassement",
            initialdir=str(MEASUREMENTS_DIR),
            initialfile=default_name,
            defaultextension=".json",
            filetypes=[("JSON", "*.json")],
        )
        if not output:
            return
        output_path = Path(output)
        stem = output_path.with_suffix("")
        rectified_path = Path(str(stem) + "_rectified.png")
        csv_path = Path(str(stem) + ".csv")

        records = []
        for idx, feature in enumerate(self.features, start=1):
            records.append({
                "id": f"{idx:02d}_{slugify(feature.name)}",
                "name": feature.name,
                "kind": feature.kind,
                "geometry": feature.geometry,
                "vertices_xy_mm": feature.vertices_xy_mm,
                "vertices_image_px_rectified": feature.vertices_px,
                "z_min_above_ground_mm": feature.z_min_mm,
                "z_measurement_status": "measured_separately" if feature.z_min_mm is not None else "not_measured",
                "note": feature.note,
            })

        payload = {
            "schema_version": "1.0",
            "created_at_local": datetime.now().astimezone().isoformat(timespec="seconds"),
            "vehicle_reference": "2025 Hyundai Elantra SE US, provisional reference",
            "source_photo": str(self.image_path),
            "coordinate_system": {
                "origin": "midpoint between front and rear axle centres",
                "positive_x": "towards vehicle front",
                "positive_y": "towards vehicle left",
                "positive_z": "upwards from road plane",
                "units": "mm",
            },
            "calibration": {
                "method": "4-point perspective homography using wheel centres",
                "control_point_order": [p["key"] for p in WHEEL_CONTROL_POINTS],
                "source_image_points_px": self.anchors,
                "target_vehicle_points_mm": [p["xy_mm"] for p in WHEEL_CONTROL_POINTS],
                "homography_image_to_plan_pixels": self.H.tolist(),
                "rectified_map_scale": "1 pixel = 1 mm",
                "map_dimensions_px": [MAP_WIDTH_PX, MAP_HEIGHT_PX],
                "reference_dimensions_mm": {
                    "wheelbase": WHEELBASE_MM,
                    "front_track": FRONT_TRACK_MM,
                    "rear_track": REAR_TRACK_MM,
                    "overall_length": OVERALL_LENGTH_MM,
                    "overall_width": OVERALL_WIDTH_MM,
                },
                "reference_sources": {
                    "se_trim_overall_dimensions": "https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se",
                    "wheelbase_and_tire_specific_tracks": "https://cdn.dealereprocess.org/cdn/servicemanuals/hyundai/2025-elantra.pdf",
                },
                "limitations": [
                    "The homography is calibrated on the wheel-centre plane; components at other heights can show parallax in a perspective photo.",
                    "The four anchors fit the transform exactly; their residual is not an independent accuracy estimate.",
                    "Use a camera as perpendicular as possible to the underside; avoid wide-angle lens distortion.",
                    "XY measurements are approximate until checked against a second view or known body datum.",
                    "No Z coordinate is inferred from image appearance; any Z entry must be measured independently.",
                    "The tracks and wheelbase are reference values and must be checked against the exact vehicle configuration."
                ],
            },
            "features": records,
            "outputs": {
                "rectified_image": str(rectified_path),
                "csv": str(csv_path),
            },
        }

        try:
            output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            ok = cv2.imwrite(str(rectified_path), self.rectified_bgr)
            if not ok:
                raise OSError(f"Impossible d'écrire l'image rectifiée : {rectified_path}")
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["feature_id", "name", "kind", "geometry", "point_index", "x_mm", "y_mm", "z_min_above_ground_mm"])
                for record in records:
                    for point_idx, xy in enumerate(record["vertices_xy_mm"], start=1):
                        writer.writerow([
                            record["id"], record["name"], record["kind"], record["geometry"],
                            point_idx, xy[0], xy[1], record["z_min_above_ground_mm"],
                        ])
            self._set_status(f"Mesures enregistrées : {output_path.name}, {csv_path.name}, {rectified_path.name}")
            self.messagebox.showinfo(
                "Mesures enregistrées",
                f"Fichiers créés :\n{output_path}\n{csv_path}\n{rectified_path}",
            )
        except Exception as exc:
            self.messagebox.showerror("Erreur d'enregistrement", str(exc))

    def run(self) -> None:
        self.root.mainloop()


def main() -> int:
    parser = argparse.ArgumentParser(description="Calibrate and digitize a near-orthogonal underside photograph.")
    parser.add_argument("--self-test", action="store_true", help="Run deterministic calibration checks and exit.")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    app = UnderbodyPhotoCalibrator()
    app.run()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
