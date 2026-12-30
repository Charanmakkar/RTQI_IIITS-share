#!/usr/bin/env python3
"""
Photorealistic 3D CAD mesh generator, WebGL2 PBR interactive viewer builder,
and headless Edge studio screenshot renderer for RTQI RPi5 HAT+ (Rev2, 2-Layer).

Reads exact footprints directly from RPI-HAT/RTQI_RPi5_HAT.kicad_pcb and exact
white F.SilkS zone dividers from RPI-HAT/Zoned_Layout/RTQI_RPi5_HAT_Zoned.kicad_pcb.

Outputs:
  - RPI-HAT/3D/Assembly/RTQI_RPi5_HAT_Rev2_2Layer.glb   (Multi-part PBR glTF 2.0)
  - RPI-HAT/3D/Assembly/RTQI_RPi5_HAT_Rev2_2Layer.obj   (Wavefront OBJ)
  - RPI-HAT/3D/Assembly/RTQI_RPi5_HAT_Rev2_2Layer.mtl   (Wavefront MTL)
  - RPI-HAT/3D/Assembly/RTQI_RPi5_HAT_Bare.stl          (Binary STL w/ real holes)
  - RPI-HAT/3D/RTQI_RPi5_HAT_3D_Viewer.html             (Zero-dep WebGL2 PBR viewer)
  - RPI-HAT/Zoned_Layout/RTQI_RPi5_HAT_Zoned_3D_Viewer.html
  - RPI-HAT/Previews/RTQI_RPi5_HAT_3D_Isometric.png     (1920x1280 studio PBR)
  - RPI-HAT/Previews/RTQI_RPi5_HAT_3D_Top.png           (1920x1280 studio PBR)
  - RPI-HAT/Previews/RTQI_RPi5_HAT_3D_Bottom.png        (1920x1280 studio PBR)
  - RPI-HAT/Previews/RTQI_RPi5_HAT_3D_Side_Clearance.png(1920x1080 studio PBR)
  - RPI-HAT/Zoned_Layout/RTQI_RPi5_HAT_Zoned_3D_Isometric.png
  - RPI-HAT/Zoned_Layout/RTQI_RPi5_HAT_Zoned_3D_Top.png
"""
from __future__ import annotations

import base64
import json
import math
import os
import re
import struct
import time
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parent.parent.parent
RPI5 = REPO / "RPI-HAT"
ASM_DIR = RPI5 / "3D" / "Assembly"
PREV_DIR = RPI5 / "Previews"
ZONED_DIR = RPI5 / "Zoned_Layout"
ASM_DIR.mkdir(parents=True, exist_ok=True)
PREV_DIR.mkdir(parents=True, exist_ok=True)
ZONED_DIR.mkdir(parents=True, exist_ok=True)

BOARD_OX, BOARD_OY = 100.0, 100.0
BOARD_W, BOARD_H, BOARD_T, BOARD_R = 65.0, 56.0, 1.60, 3.0
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]  # board-local top-down (kicad_y-100)
HOLE_R = 1.375
SLOT = (45.0, 49.0, 17.0, 3.0)  # x, y_kicad_local, w, h

# Material library: (r, g, b, metallic, roughness, alpha)
MATERIALS: dict[str, tuple[float, float, float, float, float, float]] = {
    "pcb_mask":       (0.06, 0.25, 0.14, 0.04, 0.42, 1.0),
    "pcb_edge":       (0.68, 0.62, 0.36, 0.02, 0.72, 1.0),
    "pcb_dark_in":    (0.05, 0.06, 0.08, 0.05, 0.92, 1.0),
    "gold":           (0.95, 0.77, 0.28, 0.96, 0.20, 1.0),
    "silver":         (0.84, 0.86, 0.89, 0.94, 0.22, 1.0),
    "brushed_metal":  (0.76, 0.78, 0.82, 0.90, 0.30, 1.0),
    "alum_can":       (0.85, 0.87, 0.90, 0.92, 0.24, 1.0),
    "ic_epoxy":       (0.11, 0.11, 0.13, 0.05, 0.48, 1.0),
    "plastic_black":  (0.12, 0.13, 0.15, 0.03, 0.58, 1.0),
    "plastic_amber":  (0.78, 0.38, 0.10, 0.04, 0.48, 1.0),
    "plastic_blue":   (0.10, 0.35, 0.78, 0.04, 0.46, 1.0),
    "xt30_yellow":    (0.96, 0.77, 0.07, 0.03, 0.38, 1.0),
    "inductor_core":  (0.28, 0.30, 0.33, 0.22, 0.62, 1.0),
    "ceramic_cap":    (0.72, 0.49, 0.26, 0.06, 0.34, 1.0),
    "ceramic_white":  (0.92, 0.91, 0.88, 0.04, 0.40, 1.0),
    "res_body":       (0.14, 0.15, 0.18, 0.05, 0.44, 1.0),
    "gnss_subpcb":    (0.08, 0.36, 0.19, 0.06, 0.42, 1.0),
    "copper":         (0.88, 0.52, 0.26, 0.92, 0.26, 1.0),
    "led_green":      (0.14, 0.88, 0.34, 0.08, 0.16, 1.0),
    "led_orange":     (0.98, 0.52, 0.08, 0.08, 0.16, 1.0),
    "usbc_tongue":    (0.18, 0.22, 0.30, 0.08, 0.48, 1.0),
    "dnp_ghost":      (0.55, 0.57, 0.60, 0.05, 0.82, 0.35),
    "silk_white":     (0.96, 0.97, 0.98, 0.00, 0.55, 1.0),
    "copper_5v":      (0.84, 0.30, 0.20, 0.82, 0.32, 1.0),
    "standoff_brass": (0.86, 0.69, 0.24, 0.94, 0.26, 1.0),
    "cooler_alu":     (0.58, 0.61, 0.65, 0.82, 0.36, 1.0),
    "rpi_pcb":        (0.08, 0.38, 0.20, 0.04, 0.42, 1.0),
}


def parse_footprints() -> list[dict[str, Any]]:
    pcb = (RPI5 / "RTQI_RPi5_HAT.kicad_pcb").read_text(encoding="utf-8")
    fps: list[dict[str, Any]] = []
    seen = set()
    pos = 0
    while True:
        idx = pcb.find("\n\t(footprint ", pos)
        if idx == -1:
            break
        nxt = pcb.find("\n\t(footprint ", idx + 10)
        chunk = pcb[idx: nxt if nxt != -1 else len(pcb)]
        ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', chunk)
        at_m = re.search(r'\n\t\t\(at\s+([\d.-]+)\s+([\d.-]+)(?:\s+([\d.-]+))?\)', chunk)
        ly_m = re.search(r'\n\t\t\(layer\s+"([^"]+)"\)', chunk)
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', chunk)
        dnp = "(attr smd dnp)" in chunk or "(dnp yes)" in chunk
        if ref_m and at_m:
            ref = ref_m.group(1)
            lx = float(at_m.group(1)) - BOARD_OX
            ly_k = float(at_m.group(2)) - BOARD_OY  # top-down KiCad local
            ly = BOARD_H - ly_k  # right-handed Y-up
            rot = float(at_m.group(3)) if at_m.group(3) else 0.0
            layer = ly_m.group(1) if ly_m else "F.Cu"
            val = val_m.group(1) if val_m else ""
            if 0.0 <= lx <= BOARD_W and 0.0 <= ly_k <= BOARD_H and ref not in seen:
                seen.add(ref)
                fps.append({
                    "ref": ref, "x": round(lx, 3), "y": round(ly, 3),
                    "yk": round(ly_k, 3), "rot": round(rot, 2),
                    "layer": layer, "dnp": dnp, "val": val,
                })
        pos = idx + 10
    return fps


def parse_zoned_silkscreen() -> dict[str, Any]:
    zpath = ZONED_DIR / "RTQI_RPi5_HAT_Zoned.kicad_pcb"
    if not zpath.exists():
        return {"lines": [], "labels": []}
    text = zpath.read_text(encoding="utf-8")
    marker = text.find(";; === Zoned Silkscreen Section Dividers")
    if marker == -1:
        return {"lines": [], "labels": []}
    tail = text[marker:]
    lines = []
    for m in re.finditer(
        r'\(gr_line \(start ([\d.-]+) ([\d.-]+)\) \(end ([\d.-]+) ([\d.-]+)\) \(stroke \(width ([\d.-]+)\)',
        tail,
    ):
        x1, y1, x2, y2, w = map(float, m.groups())
        lines.append([round(x1 - BOARD_OX, 2), round(y1 - BOARD_OY, 2),
                      round(x2 - BOARD_OX, 2), round(y2 - BOARD_OY, 2), round(w, 2)])
    labels = []
    for m in re.finditer(
        r'\(gr_text "([^"]+)" \(at ([\d.-]+) ([\d.-]+) [\d.-]+\)',
        tail,
    ):
        txt, x, y = m.group(1), float(m.group(2)), float(m.group(3))
        labels.append([txt, round(x - BOARD_OX, 2), round(y - BOARD_OY, 2)])
    return {"lines": lines, "labels": labels}


# ---------------------------------------------------------------------------
# Lightweight Parametric Mesh Builder (for GLB/OBJ/STL exports)
# ---------------------------------------------------------------------------
class MeshBuilder:
    def __init__(self) -> None:
        self.buckets: dict[str, list[tuple[np.ndarray, np.ndarray]]] = {}

    def add(self, mat: str, v: np.ndarray, f: np.ndarray) -> None:
        self.buckets.setdefault(mat, []).append((v.astype(np.float32), f.astype(np.uint32)))

    def box(self, mat: str, cx: float, cy: float, z0: float, dx: float, dy: float, dz: float, rot_deg: float = 0.0) -> None:
        hx, hy = dx / 2.0, dy / 2.0
        v = np.array([
            [-hx, -hy, 0], [hx, -hy, 0], [hx, hy, 0], [-hx, hy, 0],
            [-hx, -hy, dz], [hx, -hy, dz], [hx, hy, dz], [-hx, hy, dz],
        ], dtype=np.float32)
        if abs(rot_deg) > 1e-4:
            a = math.radians(rot_deg)
            c, s = math.cos(a), math.sin(a)
            x_new = v[:, 0] * c - v[:, 1] * s
            y_new = v[:, 0] * s + v[:, 1] * c
            v[:, 0], v[:, 1] = x_new, y_new
        v[:, 0] += cx
        v[:, 1] += cy
        v[:, 2] += z0
        f = np.array([
            [0, 2, 1], [0, 3, 2],
            [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4],
            [2, 3, 7], [2, 7, 6],
            [1, 2, 6], [1, 6, 5],
            [3, 0, 4], [3, 4, 7],
        ], dtype=np.uint32)
        self.add(mat, v, f)

    def cylinder(self, mat: str, cx: float, cy: float, z0: float, r: float, h: float, segs: int = 24, axis: str = "z") -> None:
        ang = np.linspace(0, 2 * math.pi, segs, endpoint=False)
        ring = np.stack([r * np.cos(ang), r * np.sin(ang)], axis=1)
        verts = []
        for x, y in ring:
            verts.append([x, y, 0.0])
        for x, y in ring:
            verts.append([x, y, h])
        verts.append([0.0, 0.0, 0.0])
        verts.append([0.0, 0.0, h])
        v = np.array(verts, dtype=np.float32)
        if axis == "x":
            v = v[:, [2, 1, 0]]
            v[:, 0] -= h / 2.0
        elif axis == "y":
            v = v[:, [0, 2, 1]]
            v[:, 1] -= h / 2.0
        v[:, 0] += cx
        v[:, 1] += cy
        v[:, 2] += z0
        faces = []
        cb, ct = 2 * segs, 2 * segs + 1
        for i in range(segs):
            j = (i + 1) % segs
            faces.append([i, j, segs + j])
            faces.append([i, segs + j, segs + i])
            faces.append([cb, j, i])
            faces.append([ct, segs + i, segs + j])
        self.add(mat, v, np.array(faces, dtype=np.uint32))

    def tube(self, mat: str, cx: float, cy: float, z0: float, r_out: float, r_in: float, h: float, segs: int = 24) -> None:
        ang = np.linspace(0, 2 * math.pi, segs, endpoint=False)
        co, si = np.cos(ang), np.sin(ang)
        verts = []
        for x, y in zip(r_out * co, r_out * si): verts.append([cx + x, cy + y, z0])
        for x, y in zip(r_out * co, r_out * si): verts.append([cx + x, cy + y, z0 + h])
        for x, y in zip(r_in * co, r_in * si):   verts.append([cx + x, cy + y, z0])
        for x, y in zip(r_in * co, r_in * si):   verts.append([cx + x, cy + y, z0 + h])
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            ob0, ob1 = i, j
            ot0, ot1 = segs + i, segs + j
            ib0, ib1 = 2 * segs + i, 2 * segs + j
            it0, it1 = 3 * segs + i, 3 * segs + j
            faces.extend([
                [ob0, ob1, ot1], [ob0, ot1, ot0],
                [ib1, ib0, it0], [ib1, it0, it1],
                [ot0, ot1, it1], [ot0, it1, it0],
                [ib0, ib1, ob1], [ib0, ob1, ob0],
            ])
        self.add(mat, np.array(verts, dtype=np.float32), np.array(faces, dtype=np.uint32))

    def rounded_plate(self, mat: str, w: float, h: float, t: float, r: float, segs: int = 10) -> tuple[np.ndarray, np.ndarray]:
        pts = []
        for cx, cy, a0, a1 in [
            (w - r, r, -90, 0),
            (w - r, h - r, 0, 90),
            (r, h - r, 90, 180),
            (r, r, 180, 270),
        ]:
            for i in range(segs + 1):
                a = math.radians(a0 + (a1 - a0) * i / segs)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        n = len(pts)
        verts = [[w / 2, h / 2, 0.0], [w / 2, h / 2, t]]
        verts += [[x, y, 0.0] for x, y in pts]
        verts += [[x, y, t] for x, y in pts]
        faces = []
        for i in range(n):
            j = (i + 1) % n
            b0, b1 = 2 + i, 2 + j
            t0, t1 = 2 + n + i, 2 + n + j
            faces.append([0, b1, b0])
            faces.append([1, t0, t1])
            faces.append([b0, b1, t1])
            faces.append([b0, t1, t0])
        v, f = np.array(verts, dtype=np.float32), np.array(faces, dtype=np.uint32)
        self.add(mat, v, f)
        return v, f

    def merge(self) -> dict[str, tuple[np.ndarray, np.ndarray]]:
        merged: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for mat, parts in self.buckets.items():
            vs, fs = [], []
            off = 0
            for v, f in parts:
                vs.append(v)
                fs.append(f + off)
                off += len(v)
            merged[mat] = (np.vstack(vs), np.vstack(fs))
        return merged


def build_realistic_cad_scene(fps: list[dict[str, Any]]) -> tuple[MeshBuilder, np.ndarray, np.ndarray]:
    mb = MeshBuilder()
    bv, bf = mb.rounded_plate("pcb_mask", BOARD_W, BOARD_H, BOARD_T, BOARD_R, segs=10)

    # Mounting hole ENIG annular rings + inner plated barrels
    for hx, hy_k in HOLES:
        hy = BOARD_H - hy_k
        mb.tube("gold", hx, hy, BOARD_T - 0.02, 2.75, HOLE_R, 0.06, segs=24)
        mb.tube("gold", hx, hy, -0.04, 2.75, HOLE_R, 0.06, segs=24)
        mb.tube("gold", hx, hy, 0.0, HOLE_R + 0.06, HOLE_R, BOARD_T, segs=24)

    # Critical copper traces (RF CPWG & 5V bus)
    mb.box("copper", 3.8, BOARD_H - 28.25, BOARD_T, 0.71, 3.5, 0.05)
    mb.box("copper", 7.15, BOARD_H - 26.5, BOARD_T, 6.7, 0.71, 0.05)
    mb.box("copper", 10.5, BOARD_H - 25.25, BOARD_T, 0.71, 2.5, 0.05)
    mb.box("copper_5v", 37.0, BOARD_H - 42.75, -0.05, 1.85, 7.5, 0.05)
    mb.box("copper_5v", 52.18, BOARD_H - 6.0, -0.05, 6.36, 1.85, 0.05)

    for c in fps:
        ref, x, y, dnp = c["ref"], c["x"], c["y"], c["dnp"]
        z = BOARD_T
        if ref == "U1":
            # NEO-F10N sub-PCB + castellated gold pads + beveled RF shield can
            mb.box("gnss_subpcb", x, y, z, 12.2, 16.0, 0.75)
            for k in range(-3, 4):
                mb.box("gold", x - 6.05, y + k * 1.9, z, 0.55, 0.8, 0.55)
                mb.box("gold", x + 6.05, y + k * 1.9, z, 0.55, 0.8, 0.55)
            mb.box("brushed_metal", x, y, z + 0.75, 10.8, 13.8, 1.65)
            mb.box("silver", x, y, z + 2.38, 10.2, 13.2, 0.08)
        elif ref == "C14":
            # Panasonic SMD electrolytic: black square base + cylindrical alum can
            mb.box("plastic_black", x, y, z, 6.6, 6.6, 0.75)
            mb.box("silver", x - 2.6, y, z, 1.9, 1.2, 0.25)
            mb.box("silver", x + 2.6, y, z, 1.9, 1.2, 0.25)
            mb.cylinder("alum_can", x, y, z + 0.75, 3.12, 6.95, segs=32)
            mb.box("ic_epoxy", x - 2.4, y, z + 7.68, 1.5, 3.2, 0.06)
        elif ref == "BT1":
            # CR2032 stainless coin cell + curved Keystone retainer bracket
            mb.cylinder("alum_can", x, y, z + 0.35, 5.75, 2.55, segs=32)
            mb.box("silver", x - 6.1, y, z, 1.8, 2.6, 0.45)
            mb.box("silver", x + 6.1, y, z, 1.8, 2.6, 0.45)
            mb.box("silver", x, y, z + 2.90, 12.2, 2.8, 0.25)
            mb.box("silver", x - 5.9, y, z + 0.45, 0.4, 2.8, 2.45)
            mb.box("silver", x + 5.9, y, z + 0.45, 0.4, 2.8, 2.45)
        elif ref == "J4":
            # USB-C hollow stainless shell + tongue + mounting legs
            mb.box("brushed_metal", x, y, z + 2.86, 8.94, 7.30, 0.35)
            mb.box("brushed_metal", x, y, z, 8.94, 7.30, 0.35)
            mb.box("brushed_metal", x, y + 3.45, z, 8.94, 0.40, 3.20)
            mb.box("brushed_metal", x, y - 3.45, z, 8.94, 0.40, 3.20)
            mb.box("pcb_dark_in", x - 0.5, y, z + 0.35, 7.8, 6.5, 2.51)
            mb.box("usbc_tongue", x + 0.6, y, z + 1.38, 5.6, 4.9, 0.38)
            for k in range(-3, 4):
                mb.box("silver", x - 4.45, y + k * 0.72, z, 0.85, 0.38, 0.45)
        elif ref == "J3":
            # XT30PW-M yellow shrouded body + dual gold brass bullets
            mb.box("xt30_yellow", x, y, z, 10.2, 10.5, 1.0)
            mb.box("xt30_yellow", x, y + 4.5, z + 1.0, 10.2, 1.5, 4.2)
            mb.box("xt30_yellow", x, y - 4.5, z + 1.0, 10.2, 1.5, 4.2)
            mb.box("xt30_yellow", x + 4.35, y, z + 1.0, 1.5, 10.5, 4.2)
            mb.box("pcb_dark_in", x - 0.6, y, z + 1.0, 7.8, 7.5, 0.35)
            mb.cylinder("gold", x - 1.2, y + 2.3, z + 1.2, 1.05, 3.4, segs=20, axis="x")
            mb.cylinder("gold", x - 1.2, y - 2.3, z + 1.2, 1.05, 3.4, segs=20, axis="x")
        elif ref == "J6":
            # Bottom 2x20 female stacking header + 40 top solder pins
            mb.box("plastic_black", x, y, -8.5, 50.8, 5.08, 8.5)
            for col in range(20):
                px = x - 24.13 + col * 2.54
                for row in (-1.27, 1.27):
                    py = y + row
                    mb.box("gold", px, py, -8.52, 0.88, 0.88, 0.14)
                    mb.box("gold", px, py, BOARD_T, 0.64, 0.64, 1.8)
                    mb.cylinder("silver", px, py, BOARD_T, 0.68, 0.42, segs=12)
        elif ref == "J5":
            mb.box("plastic_black", x, y, z, 5.08, 5.08, 2.54)
            for dx in (-1.27, 1.27):
                for dy in (-1.27, 1.27):
                    mb.box("gold", x + dx, y + dy, z + 2.54, 0.64, 0.64, 5.8)
        elif ref == "J7":
            mb.box("plastic_amber", x, y, z, 5.08, 2.54, 2.54)
            for dx in (-1.27, 1.27):
                mb.box("gold", x + dx, y, z + 2.54, 0.64, 0.64, 5.6)
        elif ref == "J2":
            mb.box("plastic_black", x, y, z, 2.54, 5.08, 2.54)
            for dy in (-1.27, 1.27):
                mb.box("gold", x, y + dy, z + 2.54, 0.64, 0.64, 5.6)
        elif ref == "J1":
            mb.box("ceramic_white", x, y, z, 2.6, 2.6, 0.45)
            mb.tube("gold", x, y, z + 0.45, 1.0, 0.68, 0.82, segs=24)
            mb.cylinder("gold", x, y, z + 0.45, 0.25, 0.80, segs=16)
        elif ref == "L2":
            mb.box("inductor_core", x, y, z, 7.1, 6.4, 4.7)
            mb.box("silver", x - 3.45, y, z, 0.55, 3.0, 2.0)
            mb.box("silver", x + 3.45, y, z, 0.55, 3.0, 2.0)
        elif ref in ("U4", "U8", "U12"):
            w, d, h = (10.3, 7.5, 2.3) if ref == "U4" else (4.9, 3.9, 1.45)
            pins = 8 if ref == "U4" else (5 if ref == "U8" else 4)
            mat = "plastic_amber" if ref == "U12" else "ic_epoxy"
            mb.box(mat, x, y, z + 0.12, w, d, h)
            pitch = 1.27 if ref != "U8" else 1.0
            for k in range(pins):
                px = x - (pins - 1) * pitch / 2 + k * pitch
                mb.box("silver", px, y - d / 2 - 0.35, z, 0.42, 0.9, 0.22)
                mb.box("silver", px, y + d / 2 + 0.35, z, 0.42, 0.9, 0.22)
        elif ref in ("U5", "U7", "U9", "U10", "U11"):
            mb.box("ic_epoxy", x, y, z + 0.1, 2.9, 1.6, 1.05)
            for k in (-0.95, 0.0, 0.95):
                mb.box("silver", x + k, y - 1.05, z, 0.38, 0.65, 0.20)
                if not (ref == "U7" and k == 0.0):
                    mb.box("silver", x + k, y + 1.05, z, 0.38, 0.65, 0.20)
        elif ref == "U6":
            mb.box("ic_epoxy", x, y, z + 0.04, 5.0, 6.0, 0.98)
            for k in range(-3, 4):
                mb.box("silver", x - 2.52, y + k * 0.72, z, 0.30, 0.32, 0.18)
                mb.box("silver", x + 2.52, y + k * 0.72, z, 0.30, 0.32, 0.18)
        elif ref in ("U2", "U3"):
            w, d, h = (2.5, 3.0, 0.83) if ref == "U2" else (2.0, 2.0, 0.70)
            mb.box("ic_epoxy", x, y, z + 0.04, w, d, h)
        elif ref in ("Q1", "Q2"):
            mb.box("ic_epoxy", x, y, z + 0.05, 5.0, 5.0, 0.95)
            mb.box("silver", x, y + 2.55, z, 3.8, 0.55, 0.25)
            for k in (-1.9, -0.64, 0.64, 1.9):
                mb.box("silver", x + k, y - 2.55, z, 0.45, 0.55, 0.22)
        elif ref in ("D4", "D10"):
            mb.box("ic_epoxy", x, y, z + 0.12, 6.8, 5.8, 2.2)
            mb.box("silver", x - 3.6, y, z, 1.0, 3.0, 0.9)
            mb.box("silver", x + 3.6, y, z, 1.0, 3.0, 0.9)
            mb.box("silver", x - 2.1, y, z + 2.31, 0.7, 5.6, 0.05)
        elif ref in ("F1", "F2"):
            mb.box("ceramic_white", x, y, z, 4.3, 2.65, 2.6)
            mb.box("silver", x - 2.55, y, z, 1.15, 2.72, 2.66)
            mb.box("silver", x + 2.55, y, z, 1.15, 2.72, 2.66)
        elif ref in ("D7", "D8", "D9"):
            lmat = "led_orange" if ref == "D9" else "led_green"
            mb.box("silver", x - 0.62, y, z, 0.36, 0.80, 0.24)
            mb.box("silver", x + 0.62, y, z, 0.36, 0.80, 0.24)
            mb.box(lmat, x, y, z + 0.12, 0.95, 0.78, 0.48)
        elif ref.startswith("TP"):
            mb.cylinder("gold", x, y, z, 0.62, 0.06, segs=18)
        elif ref in ("C15", "C16", "C21", "C22", "C23"):
            mb.box("ceramic_cap", x, y, z, 2.3, 2.45, 2.45)
            mb.box("silver", x - 1.38, y, z, 0.56, 2.50, 2.50)
            mb.box("silver", x + 1.38, y, z, 0.56, 2.50, 2.50)
        elif ref.startswith("C"):
            mb.box("ceramic_cap", x, y, z, 1.12, 0.80, 0.80)
            mb.box("silver", x - 0.68, y, z, 0.32, 0.84, 0.84)
            mb.box("silver", x + 0.68, y, z, 0.32, 0.84, 0.84)
        elif ref.startswith("R"):
            if dnp:
                mb.box("dnp_ghost", x, y, z, 1.5, 0.78, 0.18)
            else:
                mb.box("res_body", x, y, z, 1.12, 0.78, 0.48)
                mb.box("silver", x - 0.68, y, z, 0.30, 0.80, 0.50)
                mb.box("silver", x + 0.68, y, z, 0.30, 0.80, 0.50)
        elif ref == "FB1":
            mb.box("inductor_core", x, y, z, 1.12, 0.80, 0.80)
            mb.box("silver", x - 0.68, y, z, 0.30, 0.82, 0.82)
            mb.box("silver", x + 0.68, y, z, 0.30, 0.82, 0.82)
        elif ref == "L1":
            mb.box("ceramic_cap", x, y, z, 0.72, 0.50, 0.50)
            mb.box("silver", x - 0.42, y, z, 0.22, 0.52, 0.52)
            mb.box("silver", x + 0.42, y, z, 0.22, 0.52, 0.52)
        elif ref.startswith("D"):
            mb.box("ic_epoxy", x, y, z + 0.04, 1.8, 1.2, 0.86)
            mb.box("silver", x - 1.05, y, z, 0.40, 0.65, 0.22)
            mb.box("silver", x + 1.05, y, z, 0.40, 0.65, 0.22)
    return mb, bv, bf


def write_stl_bare(bv: np.ndarray, bf: np.ndarray, path: Path) -> None:
    with path.open("wb") as f:
        f.write(b"RTQI RPi5 HAT+ Rev2 2-Layer Bare PCB 65x56x1.6mm".ljust(80, b" "))
        f.write(struct.pack("<I", len(bf)))
        for tri in bf:
            p0, p1, p2 = bv[tri[0]], bv[tri[1]], bv[tri[2]]
            n = np.cross(p1 - p0, p2 - p0)
            nl = float(np.linalg.norm(n))
            if nl > 1e-9:
                n = n / nl
            f.write(struct.pack("<12fH", *n, *p0, *p1, *p2, 0))


def write_obj_mtl(merged: dict[str, tuple[np.ndarray, np.ndarray]], obj_path: Path, mtl_path: Path) -> None:
    with mtl_path.open("w", encoding="utf-8") as fm:
        fm.write("# RTQI RPi5 HAT+ Rev2 Realistic PBR Materials\n")
        for m, (r, g, b, met, rough, alpha) in MATERIALS.items():
            fm.write(f"newmtl {m}\nKd {r:.4f} {g:.4f} {b:.4f}\nKs {0.2 + 0.7 * met:.4f} {0.2 + 0.7 * met:.4f} {0.2 + 0.7 * met:.4f}\n")
            fm.write(f"Ns {max(8.0, (1.0 - rough) * 320.0):.1f}\nd {alpha:.3f}\nillum 2\n\n")
    with obj_path.open("w", encoding="utf-8") as fo:
        fo.write(f"mtllib {mtl_path.name}\n")
        voff = 1
        for m, (v, f) in merged.items():
            if m == "dnp_ghost":
                continue
            fo.write(f"o {m}\nusemtl {m}\n")
            for p in v:
                fo.write(f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
            for tri in f:
                fo.write(f"f {tri[0] + voff} {tri[1] + voff} {tri[2] + voff}\n")
            voff += len(v)


def write_glb(merged: dict[str, tuple[np.ndarray, np.ndarray]], path: Path) -> None:
    bin_chunks: list[bytes] = []
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []
    materials_gltf: list[dict[str, Any]] = []
    primitives: list[dict[str, Any]] = []
    offset = 0

    def push(arr: np.ndarray, target: int, comp_type: int, acc_type: str, with_minmax: bool = False) -> int:
        nonlocal offset
        raw = arr.tobytes()
        pad = (4 - len(raw) % 4) % 4
        bin_chunks.append(raw + b"\x00" * pad)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(raw), "target": target})
        offset += len(raw) + pad
        acc: dict[str, Any] = {
            "bufferView": bv_idx, "componentType": comp_type,
            "count": int(arr.shape[0]), "type": acc_type,
        }
        if with_minmax:
            acc["min"] = [float(x) for x in arr.min(axis=0)]
            acc["max"] = [float(x) for x in arr.max(axis=0)]
        acc_idx = len(accessors)
        accessors.append(acc)
        return acc_idx

    for m, (v, f) in merged.items():
        if m == "dnp_ghost":
            continue
        r, g, b, met, rough, alpha = MATERIALS[m]
        mat_idx = len(materials_gltf)
        materials_gltf.append({
            "name": m,
            "pbrMetallicRoughness": {
                "baseColorFactor": [r, g, b, alpha],
                "metallicFactor": met,
                "roughnessFactor": rough,
            },
            "doubleSided": True,
        })
        # Compute flat vertex normals per triangle
        tris_v = v[f]  # (T,3,3)
        fn = np.cross(tris_v[:, 1] - tris_v[:, 0], tris_v[:, 2] - tris_v[:, 0])
        nl = np.linalg.norm(fn, axis=1, keepdims=True)
        nl[nl < 1e-9] = 1.0
        fn = (fn / nl).astype(np.float32)
        exp_v = tris_v.reshape(-1, 3).astype(np.float32)
        exp_n = np.repeat(fn, 3, axis=0).astype(np.float32)
        exp_i = np.arange(exp_v.shape[0], dtype=np.uint32)
        pos_acc = push(exp_v, 34962, 5126, "VEC3", True)
        nrm_acc = push(exp_n, 34962, 5126, "VEC3", False)
        ind_acc = push(exp_i, 34963, 5125, "SCALAR", False)
        primitives.append({
            "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc},
            "indices": ind_acc, "material": mat_idx,
        })

    blob = b"".join(bin_chunks)
    gltf = {
        "asset": {"version": "2.0", "generator": "RTQI_RPi5_HAT_PBR_Generator"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "RTQI_RPi5_HAT_Rev2_2Layer"}],
        "meshes": [{"name": "HAT_Assembly", "primitives": primitives}],
        "materials": materials_gltf,
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    jpad = (4 - len(json_bytes) % 4) % 4
    json_bytes += b" " * jpad
    total_len = 12 + 8 + len(json_bytes) + 8 + len(blob)
    with path.open("wb") as fp:
        fp.write(struct.pack("<III", 0x46546C67, 2, total_len))
        fp.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        fp.write(json_bytes)
        fp.write(struct.pack("<II", len(blob), 0x004E4942))
        fp.write(blob)


# ---------------------------------------------------------------------------
# Zero-Dependency WebGL2 Studio PBR Interactive 3D Viewer HTML Template
# ---------------------------------------------------------------------------
HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>__TITLE__</title>
<style>
  * { box-sizing: border-box; }
  html, body { margin:0; width:100%; height:100%; overflow:hidden; font-family:'Segoe UI',system-ui,sans-serif; background:#f8fafc; }
  canvas { display:block; width:100%; height:100%; cursor:grab; }
  canvas:active { cursor:grabbing; }
  #hud {
    position:fixed; top:14px; left:14px; z-index:10;
    background:rgba(255,255,255,0.92); backdrop-filter:blur(10px);
    border:1px solid rgba(15,23,42,0.12); border-radius:12px;
    padding:12px 15px; box-shadow:0 10px 30px rgba(15,23,42,0.10);
    max-width:440px; color:#0f172a;
  }
  body.dark #hud { background:rgba(15,23,42,0.88); border-color:rgba(148,163,184,0.22); color:#f1f5f9; }
  #hud h1 { margin:0 0 3px; font-size:14.5px; font-weight:700; letter-spacing:-0.01em; }
  #hud p { margin:0 0 9px; font-size:11.5px; opacity:0.75; }
  .btn-row { display:flex; flex-wrap:wrap; gap:5px; margin-top:4px; }
  button {
    cursor:pointer; border:1px solid rgba(15,23,42,0.18); background:#fff; color:#0f172a;
    border-radius:7px; padding:4px 9px; font-size:11.5px; font-weight:600; transition:all .14s ease;
  }
  body.dark button { background:#1e293b; color:#e2e8f0; border-color:#475569; }
  button:hover, button.active { background:#0d9488; border-color:#0d9488; color:#fff; }
  #info {
    position:fixed; bottom:12px; left:14px; z-index:10;
    font-size:11px; padding:5px 10px; border-radius:8px;
    background:rgba(255,255,255,0.85); color:#334155; border:1px solid rgba(15,23,42,0.10);
  }
  body.dark #info { background:rgba(15,23,42,0.82); color:#cbd5e1; border-color:rgba(148,163,184,0.2); }
  #stack-labels { position:fixed; inset:0; pointer-events:none; display:none; z-index:9; }
  .slabel {
    position:absolute; transform:translate(-50%,-50%);
    font-size:12px; font-weight:700; color:#0f172a; background:rgba(255,255,255,0.92);
    border:1px solid rgba(15,23,42,0.22); border-radius:6px; padding:3px 7px;
    box-shadow:0 3px 10px rgba(15,23,42,0.12); white-space:nowrap;
  }
  body.hide-hud #hud, body.hide-hud #info { display:none !important; }
</style>
</head>
<body>
<div id="hud">
  <h1>RTQI RPi5 HAT+ (Rev2, 2-Layer) — Studio 3D</h1>
  <p>65.0 × 56.0 × 1.60 mm · 109 Components · Real WebGL2 PBR · Drag to Orbit · Scroll to Zoom</p>
  <div class="btn-row">
    <button onclick="setPreset('iso')">Isometric</button>
    <button onclick="setPreset('top')">Top (F.Cu)</button>
    <button onclick="setPreset('bottom')">Bottom (B.Cu)</button>
    <button onclick="setPreset('side')">Side Stack</button>
    <button onclick="setPreset('power')">Power</button>
    <button onclick="setPreset('gnss')">GNSS/RF</button>
  </div>
  <div class="btn-row" style="margin-top:6px;">
    <button id="btn-zoned" onclick="toggleZoned()">Zone Dividers</button>
    <button id="btn-theme" onclick="toggleTheme()">Dark Studio</button>
    <button id="btn-stack" onclick="toggleStack()">RPi5 Stack</button>
  </div>
</div>
<div id="info">Offline WebGL2 PBR Engine · Cook-Torrance GGX + Studio Softbox IBL + Soft Shadows</div>
<div id="stack-labels"></div>
<canvas id="gl"></canvas>

<script>
const FPS = __FPS_JSON__;
const ZONED_DATA = __ZONED_JSON__;
const DEFAULT_ZONED = __DEFAULT_ZONED__;
const BOARD_W = 65.0, BOARD_H = 56.0, BOARD_T = 1.60, BOARD_R = 3.0;
const HOLES = [[3.5,3.5],[61.5,3.5],[3.5,52.5],[61.5,52.5]];
const HOLE_R = 1.375;
const SLOT = [45.0, 49.0, 17.0, 3.0];

// Parse URL params for headless studio captures
const params = new URLSearchParams(location.search);
let showZoned = params.has('zoned') ? params.get('zoned') === '1' : DEFAULT_ZONED;
let darkBg = params.get('bg') === 'dark';
let showStack = params.get('stack') === '1';
if (params.get('hud') === '0') document.body.classList.add('hide-hud');
if (darkBg) document.body.classList.add('dark');

const canvas = document.getElementById('gl');
const gl = canvas.getContext('webgl2', { antialias: true, preserveDrawingBuffer: true, alpha: false });
if (!gl) { document.body.innerHTML = '<h2 style="padding:2rem">WebGL2 is required to view this 3D model.</h2>'; throw new Error('No WebGL2'); }

// --- Shaders (Cook-Torrance GGX PBR + Procedural Softbox Studio IBL + ACES Filmic) ---
const VS = `#version 300 es
precision highp float;
layout(location=0) in vec3 aPos;
layout(location=1) in vec3 aNrm;
layout(location=2) in vec2 aUv;
uniform mat4 uMVP, uModel, uLightVP;
uniform mat3 uNrmMat;
out vec3 vWPos, vWNrm;
out vec2 vUv;
out vec4 vLPos;
void main() {
  vec4 wp = uModel * vec4(aPos, 1.0);
  vWPos = wp.xyz;
  vWNrm = normalize(uNrmMat * aNrm);
  vUv = aUv;
  vLPos = uLightVP * wp;
  gl_Position = uMVP * wp;
}`;

const FS = `#version 300 es
precision highp float;
in vec3 vWPos, vWNrm;
in vec2 vUv;
in vec4 vLPos;
uniform vec3 uCamPos, uBaseCol;
uniform float uMetal, uRough, uAlpha, uUseTex, uShadowOnly, uEmit, uCutPcb, uBotLight;
uniform sampler2D uTex, uShadowMap;
uniform vec3 uBgCol;
out vec4 fragCol;

const float PI = 3.14159265359;

float D_GGX(float NdH, float r) {
  float a = r * r; float a2 = a * a;
  float d = (NdH * NdH * (a2 - 1.0) + 1.0);
  return a2 / max(PI * d * d, 1e-5);
}
float G_Schlick(float NdV, float r) {
  float k = (r + 1.0); k = (k * k) * 0.125;
  return NdV / (NdV * (1.0 - k) + k);
}
vec3 F_Schlick(float ct, vec3 F0) {
  return F0 + (1.0 - F0) * pow(clamp(1.0 - ct, 0.0, 1.0), 5.0);
}
// Studio HDR Softbox environment reflection (high-contrast macro photography setup)
vec3 studioEnv(vec3 R, float rough) {
  float up = clamp(R.y * 0.5 + 0.5, 0.0, 1.0);
  vec3 sky = mix(vec3(0.08, 0.10, 0.12), vec3(0.46, 0.49, 0.54), up);
  float s1 = smoothstep(0.76 - rough*0.42, 0.97, dot(R, normalize(vec3( 0.55, 0.78,  0.30))));
  float s2 = smoothstep(0.74 - rough*0.42, 0.97, dot(R, normalize(vec3(-0.72, 0.58, -0.38))));
  float s3 = smoothstep(0.82 - rough*0.42, 0.98, dot(R, normalize(vec3( 0.05, 0.95, -0.28))));
  float s4 = smoothstep(0.72 - rough*0.38, 0.95, dot(R, normalize(vec3(-0.20, 0.30,  0.92))));
  return sky * 0.45 + vec3(2.2, 2.15, 2.05) * s1 + vec3(0.90, 0.98, 1.18) * s2
       + vec3(1.55, 1.55, 1.55) * s3 + vec3(0.48, 0.52, 0.58) * s4;
}
float sampleShadow(vec4 lp) {
  vec3 p = lp.xyz / lp.w * 0.5 + 0.5;
  if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0 || p.z > 1.0) return 1.0;
  float sh = 0.0; vec2 texel = 1.0 / vec2(2048.0);
  float bias = 0.0022;
  for (int x=-2; x<=2; x++) {
    for (int y=-2; y<=2; y++) {
      float d = texture(uShadowMap, p.xy + vec2(x, y) * texel * 1.4).r;
      sh += (p.z - bias <= d) ? 1.0 : 0.28;
    }
  }
  return sh / 25.0;
}
vec3 aces(vec3 x) {
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}
void main() {
  if (uShadowOnly > 0.5) {
    float s = sampleShadow(vLPos);
    float fade = smoothstep(105.0, 32.0, length(vWPos.xz));
    float a = (1.0 - s) * 0.28 * fade;
    fragCol = vec4(0.08, 0.10, 0.14, a);
    return;
  }
  // Exact hole/slot cutout in world coords for PCB top/bottom faces
  if (uCutPcb > 0.5) {
    float lx = vWPos.x + 32.5;
    float lyk = vWPos.z + 28.0; // KiCad Y increases toward +Z
    for (int i=0; i<4; i++) {
      vec2 hc = i==0 ? vec2(3.5,3.5) : i==1 ? vec2(61.5,3.5) : i==2 ? vec2(3.5,52.5) : vec2(61.5,52.5);
      if (length(vec2(lx, lyk) - hc) < 1.375) discard;
    }
    if (lx > 45.0 && lx < 62.0 && lyk > 49.0 && lyk < 52.0) discard;
  }

  vec3 N = normalize(vWNrm);
  if (!gl_FrontFacing) N = -N;
  vec3 V = normalize(uCamPos - vWPos);
  vec3 base = uBaseCol;
  if (uUseTex > 0.5) {
    vec4 tc = texture(uTex, vUv);
    base = mix(base, tc.rgb, tc.a);
  }
  vec3 albedo = pow(max(base, vec3(0.001)), vec3(2.2));
  vec3 F0 = mix(vec3(0.04), albedo, uMetal);
  float rough = clamp(uRough, 0.06, 0.98);

  float yFlip = (uBotLight > 0.5) ? -1.0 : 1.0;
  vec3 lightsDir[3]; vec3 lightsCol[3];
  lightsDir[0] = normalize(vec3(0.52, 0.84 * yFlip, 0.38));   lightsCol[0] = vec3(2.05, 2.00, 1.90);
  lightsDir[1] = normalize(vec3(-0.75, 0.50 * yFlip, -0.35)); lightsCol[1] = vec3(0.62, 0.70, 0.85);
  lightsDir[2] = normalize(vec3(0.08, 0.35 * yFlip, -0.92));  lightsCol[2] = vec3(0.45, 0.48, 0.54);

  float sh = (uBotLight > 0.5) ? 1.0 : sampleShadow(vLPos);
  vec3 Lo = vec3(0.0);
  for (int i=0; i<3; i++) {
    vec3 L = lightsDir[i];
    vec3 H = normalize(V + L);
    float NdL = max(dot(N, L), 0.0);
    float NdV = max(dot(N, V), 0.001);
    float NdH = max(dot(N, H), 0.0);
    float D = D_GGX(NdH, rough);
    float G = G_Schlick(NdV, rough) * G_Schlick(NdL, rough);
    vec3 F = F_Schlick(max(dot(H, V), 0.0), F0);
    vec3 spec = (D * G * F) / max(4.0 * NdV * NdL, 1e-4);
    vec3 kD = (vec3(1.0) - F) * (1.0 - uMetal);
    float sMul = (i == 0) ? sh : 1.0;
    Lo += (kD * albedo / PI + spec) * lightsCol[i] * NdL * sMul;
  }

  // IBL ambient & reflection
  vec3 R = reflect(-V, N);
  float NdV = max(dot(N, V), 0.001);
  vec3 F_ibl = F_Schlick(NdV, F0);
  vec3 env = studioEnv(uBotLight > 0.5 ? vec3(R.x, -R.y, R.z) : R, rough);
  vec3 diffEnv = studioEnv(uBotLight > 0.5 ? vec3(N.x, -N.y, N.z) : N, 0.95) * (1.0 - uMetal) * albedo * 0.28;
  vec3 specEnv = env * F_ibl * mix(0.92, 0.18, rough);
  // Subtle height-based contact AO near PCB surface
  float ao = 1.0;
  if (vWPos.y > 0.02 && vWPos.y < 0.7) ao = mix(0.62, 1.0, (vWPos.y - 0.02) / 0.68);
  vec3 color = (Lo + diffEnv + specEnv) * ao + albedo * uEmit;
  color = aces(color * 0.92);
  color = pow(color, vec3(1.0 / 2.2));
  fragCol = vec4(color, uAlpha);
}`;

const S_VS = `#version 300 es
precision highp float;
layout(location=0) in vec3 aPos;
uniform mat4 uLightVP, uModel;
void main() { gl_Position = uLightVP * uModel * vec4(aPos, 1.0); }`;
const S_FS = `#version 300 es
precision highp float;
void main() {}`;

function compile(vs, fs) {
  const p = gl.createProgram();
  const s1 = gl.createShader(gl.VERTEX_SHADER); gl.shaderSource(s1, vs); gl.compileShader(s1);
  if (!gl.getShaderParameter(s1, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s1));
  const s2 = gl.createShader(gl.FRAGMENT_SHADER); gl.shaderSource(s2, fs); gl.compileShader(s2);
  if (!gl.getShaderParameter(s2, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s2));
  gl.attachShader(p, s1); gl.attachShader(p, s2); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  return p;
}
const prog = compile(VS, FS);
const sProg = compile(S_VS, S_FS);

// --- Math helpers ---
const M4 = {
  id: () => new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]),
  mul: (a, b) => {
    const o = new Float32Array(16);
    for (let i=0;i<4;i++) for (let j=0;j<4;j++)
      o[j*4+i] = a[i]*b[j*4] + a[4+i]*b[j*4+1] + a[8+i]*b[j*4+2] + a[12+i]*b[j*4+3];
    return o;
  },
  persp: (fov, asp, n, f) => {
    const t = 1/Math.tan(fov/2), nf = 1/(n-f);
    return new Float32Array([t/asp,0,0,0, 0,t,0,0, 0,0,(f+n)*nf,-1, 0,0,2*f*n*nf,0]);
  },
  ortho: (l, r, b, t, n, f) => new Float32Array([
    2/(r-l),0,0,0, 0,2/(t-b),0,0, 0,0,-2/(f-n),0, -(r+l)/(r-l),-(t+b)/(t-b),-(f+n)/(f-n),1
  ]),
  lookAt: (eye, tgt, up) => {
    const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
    const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
    const crs=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
    const nrm=a=>{const l=Math.hypot(...a)||1; return a.map(v=>v/l);};
    const z=nrm(sub(eye,tgt)), x=nrm(crs(up,z)), y=crs(z,x);
    return new Float32Array([x[0],y[0],z[0],0, x[1],y[1],z[1],0, x[2],y[2],z[2],0, -dot(x,eye),-dot(y,eye),-dot(z,eye),1]);
  },
  trs: (tx,ty,tz, ry, sx,sy,sz) => {
    const c=Math.cos(ry), s=Math.sin(ry);
    return new Float32Array([c*sx,0,-s*sx,0, 0,sy,0,0, s*sz,0,c*sz,0, tx,ty,tz,1]);
  }
};

// --- Geometry builders (WebGL Y-up: x = kicad_x - 132.5, z = kicad_y - 128.0, y = height above PCB top) ---
function makeMesh(pos, nrm, uv, idx) {
  const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
  const b = (loc, data, sz) => {
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, sz, gl.FLOAT, false, 0, 0);
  };
  b(0, pos, 3); b(1, nrm, 3); b(2, uv, 2);
  const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(idx), gl.STATIC_DRAW);
  gl.bindVertexArray(null);
  return { vao, count: idx.length };
}

function buildBoxMesh(bevel=0) {
  // Unit box [-0.5..0.5] x [0..1] x [-0.5..0.5]
  const p=[], n=[], u=[], i=[];
  const faces = [
    [[0,1,0], [-0.5,1,-0.5],[0.5,1,-0.5],[0.5,1,0.5],[-0.5,1,0.5]],   // top (+Y)
    [[0,-1,0],[-0.5,0,0.5],[0.5,0,0.5],[0.5,0,-0.5],[-0.5,0,-0.5]],   // bottom
    [[0,0,1], [-0.5,0,0.5],[0.5,0,0.5],[0.5,1,0.5],[-0.5,1,0.5]],     // +Z
    [[0,0,-1],[0.5,0,-0.5],[-0.5,0,-0.5],[-0.5,1,-0.5],[0.5,1,-0.5]], // -Z
    [[1,0,0], [0.5,0,0.5],[0.5,0,-0.5],[0.5,1,-0.5],[0.5,1,0.5]],     // +X
    [[-1,0,0],[-0.5,0,-0.5],[-0.5,0,0.5],[-0.5,1,0.5],[-0.5,1,-0.5]], // -X
  ];
  let off = 0;
  for (const [nm,a,b,c,d] of faces) {
    for (const v of [a,b,c,d]) { p.push(...v); n.push(...nm); }
    u.push(0,0, 1,0, 1,1, 0,1);
    i.push(off,off+2,off+1, off,off+3,off+2);
    off += 4;
  }
  return makeMesh(p, n, u, i);
}

function buildCylMesh(segs=32) {
  // Unit cylinder radius 0.5, y in [0..1]
  const p=[], n=[], u=[], idx=[];
  let off=0;
  for (let s=0; s<segs; s++) {
    const a0=s/segs*Math.PI*2, a1=(s+1)/segs*Math.PI*2;
    const c0=Math.cos(a0), s0=Math.sin(a0), c1=Math.cos(a1), s1=Math.sin(a1);
    p.push(c0*0.5,0,s0*0.5, c1*0.5,0,s1*0.5, c1*0.5,1,s1*0.5, c0*0.5,1,s0*0.5);
    n.push(c0,0,s0, c1,0,s1, c1,0,s1, c0,0,s0);
    u.push(s/segs,0, (s+1)/segs,0, (s+1)/segs,1, s/segs,1);
    idx.push(off,off+1,off+2, off,off+2,off+3); off+=4;
  }
  // Top cap (+Y) with polar UV
  const tc = off; p.push(0,1,0); n.push(0,1,0); u.push(0.5,0.5); off++;
  for (let s=0; s<=segs; s++) {
    const a=s/segs*Math.PI*2, c=Math.cos(a), si=Math.sin(a);
    p.push(c*0.5,1,si*0.5); n.push(0,1,0); u.push(0.5+c*0.5,0.5+si*0.5); off++;
  }
  for (let s=0; s<segs; s++) idx.push(tc, tc+1+s+1, tc+1+s);
  // Bottom cap
  const bc = off; p.push(0,0,0); n.push(0,-1,0); u.push(0.5,0.5); off++;
  for (let s=0; s<=segs; s++) {
    const a=s/segs*Math.PI*2, c=Math.cos(a), si=Math.sin(a);
    p.push(c*0.5,0,si*0.5); n.push(0,-1,0); u.push(0.5+c*0.5,0.5+si*0.5); off++;
  }
  for (let s=0; s<segs; s++) idx.push(bc, bc+1+s, bc+1+s+1);
  return makeMesh(p, n, u, idx);
}

function buildTubeMesh(rOut, rIn, segs=28) {
  const p=[], n=[], u=[], idx=[];
  let off=0;
  for (let s=0;s<segs;s++){
    const a0=s/segs*Math.PI*2, a1=(s+1)/segs*Math.PI*2;
    const c0=Math.cos(a0),s0=Math.sin(a0),c1=Math.cos(a1),s1=Math.sin(a1);
    // outer wall
    p.push(c0*rOut,0,s0*rOut, c1*rOut,0,s1*rOut, c1*rOut,1,s1*rOut, c0*rOut,1,s0*rOut);
    n.push(c0,0,s0,c1,0,s1,c1,0,s1,c0,0,s0); u.push(0,0,1,0,1,1,0,1);
    idx.push(off,off+1,off+2,off,off+2,off+3); off+=4;
    // inner wall
    p.push(c1*rIn,0,s1*rIn, c0*rIn,0,s0*rIn, c0*rIn,1,s0*rIn, c1*rIn,1,s1*rIn);
    n.push(-c1,0,-s1,-c0,0,-s0,-c0,0,-s0,-c1,0,-s1); u.push(0,0,1,0,1,1,0,1);
    idx.push(off,off+1,off+2,off,off+2,off+3); off+=4;
    // top ring
    p.push(c0*rOut,1,s0*rOut, c1*rOut,1,s1*rOut, c1*rIn,1,s1*rIn, c0*rIn,1,s0*rIn);
    n.push(0,1,0,0,1,0,0,1,0,0,1,0); u.push(0,0,1,0,1,1,0,1);
    idx.push(off,off+1,off+2,off,off+2,off+3); off+=4;
    // bot ring
    p.push(c0*rIn,0,s0*rIn, c1*rIn,0,s1*rIn, c1*rOut,0,s1*rOut, c0*rOut,0,s0*rOut);
    n.push(0,-1,0,0,-1,0,0,-1,0,0,-1,0); u.push(0,0,1,0,1,1,0,1);
    idx.push(off,off+1,off+2,off,off+2,off+3); off+=4;
  }
  return makeMesh(p, n, u, idx);
}

function buildRoundedBoardMeshes(w, h, t, r, segs=12) {
  const pts = [];
  for (const [cx,cy,a0,a1] of [
    [w/2-r, -h/2+r, -90, 0],
    [w/2-r,  h/2-r,   0, 90],
    [-w/2+r, h/2-r,  90, 180],
    [-w/2+r,-h/2+r, 180, 270],
  ]) {
    for (let i=0;i<=segs;i++){
      const a=(a0+(a1-a0)*i/segs)*Math.PI/180;
      pts.push([cx+r*Math.cos(a), cy+r*Math.sin(a)]);
    }
  }
  // Top face (y=0), bottom face (y=-t), edge walls
  const tp=[0,0,0], tn=[0,1,0], tu=[0.5,0.5], ti=[];
  const bp=[0,-t,0], bn=[0,-1,0], bu=[0.5,0.5], bi=[];
  const ep=[], en=[], eu=[], ei=[];
  for (let i=0;i<pts.length;i++){
    const [x,z]=pts[i];
    tp.push(x,0,z); tn.push(0,1,0); tu.push((x+w/2)/w, (z+h/2)/h);
    bp.push(x,-t,z); bn.push(0,-1,0); bu.push((x+w/2)/w, 1.0-(z+h/2)/h);
  }
  for (let i=0;i<pts.length;i++){
    const j=(i+1)%pts.length;
    ti.push(0, 1+j, 1+i);
    bi.push(0, 1+i, 1+j);
    const [x0,z0]=pts[i], [x1,z1]=pts[j];
    const dx=x1-x0, dz=z1-z0, l=Math.hypot(dx,dz)||1;
    const nx=dz/l, nz=-dx/l;
    const o=ep.length/3;
    ep.push(x0,-t,z0, x1,-t,z1, x1,0,z1, x0,0,z0);
    en.push(nx,0,nz, nx,0,nz, nx,0,nz, nx,0,nz);
    eu.push(0,0,1,0,1,1,0,1);
    ei.push(o,o+1,o+2, o,o+2,o+3);
  }
  return { top: makeMesh(tp,tn,tu,ti), bot: makeMesh(bp,bn,bu,bi), edge: makeMesh(ep,en,eu,ei) };
}

function buildQuadMesh() {
  return makeMesh(
    [-0.5,0,-0.5, 0.5,0,-0.5, 0.5,0,0.5, -0.5,0,0.5],
    [0,1,0, 0,1,0, 0,1,0, 0,1,0],
    [0,0, 1,0, 1,1, 0,1],
    [0,2,1, 0,3,2]
  );
}

const BOX = buildBoxMesh();
const CYL = buildCylMesh(36);
const HOLE_TUBE = buildTubeMesh(HOLE_R+0.12, HOLE_R, 28);
const ANNULAR = buildTubeMesh(2.70, HOLE_R, 28);
const UFL_RING = buildTubeMesh(1.0, 0.65, 24);
const BOARD_M = buildRoundedBoardMeshes(BOARD_W, BOARD_H, BOARD_T, BOARD_R, 12);
const QUAD = buildQuadMesh();

// --- Procedural Canvas Textures ---
function makeTex(cnv) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cnv);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  return t;
}

function buildPcbTopTex(zoned) {
  const W = 2048, H = Math.round(2048 * BOARD_H / BOARD_W);
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d');
  const sx = x => x / BOARD_W * W, sy = y => y / BOARD_H * H;

  // Deep realistic KiCad emerald-forest solder mask base
  g.fillStyle = '#093118'; g.fillRect(0, 0, W, H);

  // Subtle woven FR-4 fiberglass micro-texture
  g.strokeStyle = 'rgba(255,255,255,0.020)'; g.lineWidth = 1;
  for (let i=0; i<W; i+=8) { g.beginPath(); g.moveTo(i,0); g.lineTo(i,H); g.stroke(); }
  for (let j=0; j<H; j+=8) { g.beginPath(); g.moveTo(0,j); g.lineTo(W,j); g.stroke(); }

  // Subtle ground copper pour sheen under mask
  g.fillStyle = 'rgba(22,95,48,0.30)';
  g.fillRect(sx(2.5), sy(7.8), sx(60.0), sy(45.0));

  // Optional subtle zone tint bands (Zoned mode)
  if (zoned) {
    const tints = [
      [1.0,7.2,23.2,20.4,'rgba(6,182,212,0.16)'],
      [1.0,27.6,20.6,4.9,'rgba(6,182,212,0.16)'],
      [24.2,7.2,20.6,19.1,'rgba(168,85,247,0.16)'],
      [44.8,7.2,19.2,21.0,'rgba(239,68,68,0.18)'],
      [21.6,26.3,13.2,12.9,'rgba(16,185,129,0.16)'],
      [34.8,26.3,10.6,15.3,'rgba(245,158,11,0.18)'],
      [1.0,32.5,19.4,18.1,'rgba(251,146,60,0.16)'],
      [20.4,39.2,14.0,11.4,'rgba(234,179,8,0.16)'],
      [34.4,41.6,7.4,9.0,'rgba(244,63,94,0.18)'],
      [45.4,28.2,18.6,19.6,'rgba(249,115,22,0.17)'],
    ];
    for (const [x,y,w,h,col] of tints) { g.fillStyle = col; g.fillRect(sx(x), sy(y), sx(w), sy(h)); }
  }

  // Routed 50-ohm CPWG RF trace + stitching vias
  g.strokeStyle = '#38d39f'; g.lineWidth = sx(0.71); g.lineCap = 'round';
  g.beginPath(); g.moveTo(sx(3.8),sy(30.0)); g.lineTo(sx(3.8),sy(26.5)); g.lineTo(sx(10.5),sy(26.5)); g.lineTo(sx(10.5),sy(24.0)); g.stroke();
  g.fillStyle = '#e5bd5a';
  for (const [vx,vy] of [[2.7,28.0],[4.9,28.0],[5.5,25.4],[5.5,27.6],[8.2,25.4],[8.2,27.6]]) {
    g.beginPath(); g.arc(sx(vx),sy(vy),sx(0.28),0,Math.PI*2); g.fill();
  }

  // ENIG Copper vias scattered realistically near power & GND
  g.fillStyle = '#c8a54a';
  for (const [vx,vy] of [[49.2,10.5],[51.5,10.5],[54.0,10.5],[52.0,17.2],[48.8,19.0],[55.0,19.0],[28.5,13.5],[36.2,13.5],[28.5,28.5],[38.5,28.5]]) {
    g.beginPath(); g.arc(sx(vx),sy(vy),sx(0.32),0,Math.PI*2); g.fill();
    g.fillStyle = '#0a2013'; g.beginPath(); g.arc(sx(vx),sy(vy),sx(0.16),0,Math.PI*2); g.fill();
    g.fillStyle = '#c8a54a';
  }

  // Gold solder pads + crisp white silkscreen reference designators
  g.textAlign = 'center'; g.textBaseline = 'middle';
  for (const fp of FPS) {
    if (fp.layer === 'B.Cu') continue;
    const x = sx(fp.x), y = sy(fp.yk);
    if (fp.ref.startsWith('TP')) {
      g.fillStyle = '#e5bf52'; g.beginPath(); g.arc(x,y,sx(0.88),0,Math.PI*2); g.fill();
      g.fillStyle = '#ffffff'; g.font = `700 ${Math.round(sx(0.88))}px Segoe UI, sans-serif`;
      g.fillText(fp.ref, x, y + sy(1.65));
      continue;
    }
    if (fp.dnp) {
      g.strokeStyle = 'rgba(255,255,255,0.75)'; g.lineWidth = 2; g.setLineDash([5,4]);
      g.strokeRect(x-sx(1.0), y-sy(0.65), sx(2.0), sy(1.3)); g.setLineDash([]);
    }
    // Pad lands under SMDs
    if (fp.ref.startsWith('C') && fp.ref !== 'C14') {
      g.fillStyle = '#d7b458';
      const o = ['C15','C16','C21','C22','C23'].includes(fp.ref) ? 1.45 : 0.72;
      const ph = ['C15','C16','C21','C22','C23'].includes(fp.ref) ? 2.4 : 0.9;
      g.fillRect(x-sx(o+0.35), y-sy(ph/2), sx(0.7), sy(ph));
      g.fillRect(x+sx(o-0.35), y-sy(ph/2), sx(0.7), sy(ph));
    } else if (fp.ref.startsWith('R')) {
      g.fillStyle = '#d7b458';
      g.fillRect(x-sx(1.02), y-sy(0.45), sx(0.65), sy(0.9));
      g.fillRect(x+sx(0.37), y-sy(0.45), sx(0.65), sy(0.9));
    }
    // Silkscreen text labels (skip crowded tiny passives to keep crisp)
    const showLbl = fp.ref.startsWith('U') || fp.ref.startsWith('J') || fp.ref.startsWith('L')
                 || fp.ref.startsWith('F') || fp.ref.startsWith('Q') || fp.ref === 'BT1'
                 || ['C14','D4','D7','D8','D9','D10','R9','R10','R14','R26','R28'].includes(fp.ref);
    if (showLbl) {
      g.fillStyle = 'rgba(255,255,255,0.92)';
      g.font = `700 ${Math.round(sx(fp.ref.length > 3 ? 0.95 : 1.05))}px Consolas, monospace`;
      const dy = fp.ref === 'U1' ? -sy(9.0) : fp.ref === 'BT1' ? -sy(6.8) : fp.ref === 'J3' ? -sy(6.1)
               : fp.ref === 'J4' ? -sy(4.6) : fp.ref === 'L2' ? -sy(4.2) : fp.ref === 'C14' ? -sy(4.2)
               : fp.ref === 'U4' ? -sy(4.6) : -sy(2.35);
      if (fp.ref === 'R9' || fp.ref === 'R10') g.fillText(fp.ref + ' DNP', x, y + sy(1.4));
      else g.fillText(fp.ref, x, y + dy);
    }
  }

  // Board branding (hide in Zoned mode so HOST HDR label has zero overlap)
  if (!zoned) {
    g.save();
    g.fillStyle = 'rgba(255,255,255,0.92)';
    g.font = `700 ${Math.round(sx(1.25))}px Segoe UI, sans-serif`;
    g.fillText('RTQI RPi5 HAT+ Rev2', sx(32.5), sy(6.3));
    g.restore();
  }

  // Optional FPC slot silkscreen outline
  g.strokeStyle = '#ff6b6b'; g.lineWidth = sx(0.20);
  g.strokeRect(sx(SLOT[0]), sy(SLOT[1]), sx(SLOT[2]), sy(SLOT[3]));

  // White Zoned Silkscreen Divider Lines & Section Labels
  if (zoned && ZONED_DATA.lines.length) {
    g.strokeStyle = '#ffffff'; g.lineWidth = sx(0.34); g.lineCap = 'round';
    for (const [x1,y1,x2,y2] of ZONED_DATA.lines) {
      g.beginPath(); g.moveTo(sx(x1), sy(y1)); g.lineTo(sx(x2), sy(y2)); g.stroke();
    }
    const labelOverrides = {
      'TP1-TP9 (DNP)': [24.0, 55.2],
      'POWER: 5V/3V3': [54.6, 19.6],
      'XT30 IN': [7.5, 33.4],
      'HOST HDR (J6)': [32.5, 6.2],
    };
    for (const [txt, ox, oy] of ZONED_DATA.labels) {
      const [x, y] = labelOverrides[txt] || [ox, oy];
      g.font = `800 ${Math.round(sx(1.02))}px Segoe UI, sans-serif`;
      const tw = g.measureText(txt).width + sx(1.0);
      const th = sy(1.75);
      g.fillStyle = 'rgba(6,28,16,0.95)';
      g.fillRect(sx(x)-tw/2, sy(y)-th/2, tw, th);
      g.strokeStyle = '#ffffff'; g.lineWidth = sx(0.14);
      g.strokeRect(sx(x)-tw/2, sy(y)-th/2, tw, th);
      g.fillStyle = '#ffffff';
      g.fillText(txt, sx(x), sy(y)+sy(0.06));
    }
  }
  return makeTex(c);
}

function buildPcbBotTex() {
  const W = 2048, H = Math.round(2048 * BOARD_H / BOARD_W);
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d');
  const sx = x => x / BOARD_W * W, sy = y => (BOARD_H - y) / BOARD_H * H;
  // Deep emerald bottom GND plane
  g.fillStyle = '#072a16'; g.fillRect(0, 0, W, H);
  // Subtle GND plane weave
  g.strokeStyle = 'rgba(255,255,255,0.025)'; g.lineWidth = 1;
  for (let i=0; i<W; i+=8) { g.beginPath(); g.moveTo(i,0); g.lineTo(i,H); g.stroke(); }
  for (let j=0; j<H; j+=8) { g.beginPath(); g.moveTo(0,j); g.lineTo(W,j); g.stroke(); }
  // Thick 5V_RPI_HDR routed bus (1.85 mm)
  g.strokeStyle = '#e0634e'; g.lineWidth = sx(1.85); g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath();
  g.moveTo(sx(37.0), sy(46.5)); g.lineTo(sx(37.0), sy(39.0));
  g.lineTo(sx(48.0), sy(6.0)); g.lineTo(sx(55.4), sy(6.0));
  g.stroke();
  // Bottom silkscreen
  g.fillStyle = 'rgba(255,255,255,0.88)'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = `700 ${Math.round(sx(1.9))}px Segoe UI, sans-serif`;
  g.fillText('RTQI RPi5 HAT+ · 2-LAYER (B.Cu GND PLANE)', sx(32.5), sy(28.0));
  g.font = `600 ${Math.round(sx(1.15))}px Consolas, monospace`;
  g.fillText('5V_RPI_HDR 1.85mm BUS  |  KEEP J5 OPEN FOR DUAL-SUPPLY', sx(32.5), sy(24.5));
  g.fillText('J6  2×20 RPi5 STACKING HEADER  (PIN 1 SQUARE)', sx(32.5), sy(9.0));
  g.fillStyle = '#e5bf52';
  for (let col=0; col<20; col++) {
    const px = 32.5 - 24.13 + col * 2.54;
    for (const dy of [-1.27, 1.27]) {
      g.beginPath(); g.arc(sx(px), sy(3.5 + dy), sx(0.85), 0, Math.PI*2); g.fill();
    }
  }
  return makeTex(c);
}

function makeLabelTex(bg, fg, lines, isCircle=false, stripe=false) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = bg; g.fillRect(0,0,512,512);
  if (stripe) {
    // Electrolytic negative polarity crescent + radial brushed lines
    g.strokeStyle = 'rgba(255,255,255,0.16)'; g.lineWidth = 2;
    for (let i=0; i<64; i++) {
      const a = i/64*Math.PI*2;
      g.beginPath(); g.moveTo(256,256); g.lineTo(256+Math.cos(a)*260, 256+Math.sin(a)*260); g.stroke();
    }
    g.fillStyle = '#18181b';
    g.beginPath(); g.arc(256,256,256, Math.PI*0.68, Math.PI*1.32); g.closePath(); g.fill();
    // K-vent score lines
    g.strokeStyle = 'rgba(80,84,92,0.55)'; g.lineWidth = 5;
    g.beginPath(); g.moveTo(200,190); g.lineTo(312,322); g.moveTo(312,190); g.lineTo(200,322); g.stroke();
  }
  if (isCircle) {
    g.strokeStyle = 'rgba(255,255,255,0.22)'; g.lineWidth = 6;
    g.beginPath(); g.arc(256,256,225,0,Math.PI*2); g.stroke();
    g.strokeStyle = 'rgba(0,0,0,0.08)'; g.lineWidth = 2;
    for (let r=30; r<240; r+=8) { g.beginPath(); g.arc(256,256,r,0,Math.PI*2); g.stroke(); }
  }
  g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
  const startY = 256 - (lines.length - 1) * 44;
  lines.forEach(([txt, sz, bold], idx) => {
    g.font = `${bold ? 700 : 500} ${sz}px Consolas, Segoe UI, monospace`;
    g.fillText(txt, stripe ? 305 : 256, startY + idx * 84);
  });
  return makeTex(c);
}

const TEX_TOP_PLAIN = buildPcbTopTex(false);
const TEX_TOP_ZONED = buildPcbTopTex(true);
const TEX_BOT = buildPcbBotTex();
const TEX_U1 = makeLabelTex('#c8cdd4', '#2c333d', [['u-blox', 78, true], ['NEO-F10N', 66, true], ['01B · L1/L5', 46, false]]);
const TEX_U6 = makeLabelTex('#1b1d22', '#cfd4dc', [['•  TI', 52, true], ['LM76005', 74, true], ['5A BUCK', 50, false]]);
const TEX_U4 = makeLabelTex('#1b1d22', '#cfd4dc', [['DS3231SN#', 66, true], ['RTC TCXO', 50, false], ['0x68', 46, false]]);
const TEX_U2 = makeLabelTex('#1b1d22', '#cfd4dc', [['ISM330', 80, true], ['DHCX', 72, true]]);
const TEX_U3 = makeLabelTex('#1b1d22', '#cfd4dc', [['IIS2', 88, true], ['MDC', 80, true]]);
const TEX_U8 = makeLabelTex('#1b1d22', '#cfd4dc', [['CH224K', 78, true], ['15V PD', 54, false]]);
const TEX_U12 = makeLabelTex('#1b1d22', '#e2e8f0', [['CAT24C32', 66, true], ['HAT+ 0x50', 48, false]]);
const TEX_L2 = makeLabelTex('#3e4249', '#d1d5db', [['6R8', 112, true], ['SRP7050', 54, false]]);
const TEX_C14 = makeLabelTex('#d8dde4', '#18181b', [['47', 88, true], ['63V', 66, true], ['FK', 58, false]], false, true);
const TEX_BT1 = makeLabelTex('#d2d7de', '#334155', [['+', 96, true], ['CR2032', 74, true], ['3V LITHIUM', 44, false]], true, false);
const TEX_FUSE = makeLabelTex('#f1efe9', '#2563eb', [['LF', 86, true], ['5A', 92, true]]);
const TEX_TVS = makeLabelTex('#1c1e22', '#d1d5db', [['5.0SMDJ', 68, true], ['28CA', 78, true]]);

// --- Build Instanced Render List ---
const drawItems = [];
function addPart(mesh, tx,ty,tz, ry, sx,sy,sz, col, met, rough, opts={}) {
  drawItems.push({ mesh, model: M4.trs(tx,ty,tz, ry, sx,sy,sz), col, met, rough,
    alpha: opts.alpha ?? 1.0, tex: opts.tex ?? null, emit: opts.emit ?? 0.0,
    cutPcb: opts.cutPcb ? 1.0 : 0.0, isStack: !!opts.isStack, shadow: opts.shadow !== false });
}

// Coordinate helper: KiCad (lx, lyk) -> WebGL (x, z)
const wx = lx => lx - BOARD_W / 2;
const wz = lyk => lyk - BOARD_H / 2;

// 1. Bare PCB slabs (exact rounded rectangle + real cutout holes in shader)
addPart(BOARD_M.top, 0,0,0, 0, 1,1,1, [1,1,1], 0.05, 0.42, { tex: TEX_TOP_PLAIN, cutPcb: true });
addPart(BOARD_M.bot, 0,0,0, 0, 1,1,1, [1,1,1], 0.05, 0.42, { tex: TEX_BOT, cutPcb: true });
addPart(BOARD_M.edge, 0,0,0, 0, 1,1,1, [0.64,0.58,0.34], 0.02, 0.72);

// 2. Mounting hole ENIG gold annular rings + inner plated barrels
for (const [hx, hyk] of HOLES) {
  addPart(HOLE_TUBE, wx(hx), -BOARD_T, wz(hyk), 0, 1, BOARD_T, 1, [0.92,0.75,0.28], 0.94, 0.22);
  addPart(ANNULAR, wx(hx), 0.0, wz(hyk), 0, 1, 0.04, 1, [0.94,0.77,0.28], 0.96, 0.18);
  addPart(ANNULAR, wx(hx), -BOARD_T-0.04, wz(hyk), 0, 1, 0.04, 1, [0.94,0.77,0.28], 0.96, 0.18);
}

// 3. Detailed Multi-Part Components (exact positions from RTQI_RPi5_HAT.kicad_pcb)
for (const fp of FPS) {
  const x = wx(fp.x), z = wz(fp.yk), ref = fp.ref;
  if (ref === 'U1') {
    addPart(BOX, x,0,z, 0, 12.2,0.72,16.0, [0.09,0.38,0.20], 0.06, 0.42);
    for (let k=-3;k<=3;k++) {
      addPart(BOX, x-6.0,0,z+k*1.9, 0, 0.65,0.52,0.85, [0.92,0.76,0.28], 0.96, 0.20);
      addPart(BOX, x+6.0,0,z+k*1.9, 0, 0.65,0.52,0.85, [0.92,0.76,0.28], 0.96, 0.20);
    }
    addPart(BOX, x,0.72,z, 0, 10.8,1.65,13.8, [0.78,0.80,0.84], 0.92, 0.26);
    addPart(QUAD, x,2.39,z, 0, 10.4,1,13.4, [1,1,1], 0.85, 0.28, { tex: TEX_U1, shadow:false });
  } else if (ref === 'C14') {
    addPart(BOX, x,0,z, 0, 6.6,0.78,6.6, [0.11,0.12,0.14], 0.05, 0.56);
    addPart(BOX, x-2.7,0,z, 0, 1.9,0.28,1.2, [0.85,0.87,0.90], 0.94, 0.22);
    addPart(BOX, x+2.7,0,z, 0, 1.9,0.28,1.2, [0.85,0.87,0.90], 0.94, 0.22);
    addPart(CYL, x,0.78,z, 0, 6.26,6.92,6.26, [0.84,0.86,0.90], 0.92, 0.22);
    addPart(CYL, x,7.67,z, 0, 6.18,0.06,6.18, [1,1,1], 0.72, 0.28, { tex: TEX_C14, shadow:false });
  } else if (ref === 'BT1') {
    // Realistic brushed stainless CR2032 cell + curved Keystone retainer bracket
    addPart(CYL, x,0.38,z, 0, 11.4,2.52,11.4, [0.84,0.86,0.90], 0.92, 0.24);
    addPart(CYL, x,2.87,z, 0, 11.2,0.06,11.2, [1,1,1], 0.85, 0.26, { tex: TEX_BT1, shadow:false });
    addPart(BOX, x-6.0,0,z, 0, 1.9,0.45,2.6, [0.86,0.88,0.91], 0.94, 0.22);
    addPart(BOX, x+6.0,0,z, 0, 1.9,0.45,2.6, [0.86,0.88,0.91], 0.94, 0.22);
    addPart(BOX, x-5.85,0.45,z, 0, 0.38,2.50,2.6, [0.86,0.88,0.91], 0.94, 0.22);
    addPart(BOX, x+5.85,0.45,z, 0, 0.38,2.50,2.6, [0.86,0.88,0.91], 0.94, 0.22);
    addPart(BOX, x,2.95,z, 0, 12.1,0.22,2.1, [0.88,0.90,0.93], 0.94, 0.22);
  } else if (ref === 'J4') {
    // Hollow stainless USB-C shell facing +X board edge
    addPart(BOX, x,2.86,z, 0, 8.94,0.35,7.30, [0.78,0.80,0.84], 0.92, 0.24);
    addPart(BOX, x,0.0,z, 0, 8.94,0.35,7.30, [0.78,0.80,0.84], 0.92, 0.24);
    addPart(BOX, x,0.0,z-3.45, 0, 8.94,3.20,0.40, [0.78,0.80,0.84], 0.92, 0.24);
    addPart(BOX, x,0.0,z+3.45, 0, 8.94,3.20,0.40, [0.78,0.80,0.84], 0.92, 0.24);
    addPart(BOX, x-0.6,0.35,z, 0, 7.6,2.51,6.5, [0.06,0.07,0.09], 0.05, 0.90);
    addPart(BOX, x+0.8,1.40,z, 0, 5.2,0.34,4.9, [0.16,0.26,0.42], 0.12, 0.45);
    for (let k=-3;k<=3;k++) addPart(BOX, x-4.45,0,z+k*0.72, 0, 0.9,0.42,0.36, [0.86,0.88,0.90], 0.94, 0.22);
  } else if (ref === 'J3') {
    // Iconic bright yellow XT30PW-M shrouded connector + 2 brass bullet pins
    addPart(BOX, x,0,z, 0, 10.2,1.0,10.5, [0.96,0.77,0.06], 0.04, 0.36);
    addPart(BOX, x,1.0,z-4.4, 0, 10.2,4.2,1.65, [0.96,0.77,0.06], 0.04, 0.36);
    addPart(BOX, x,1.0,z+4.4, 0, 10.2,4.2,1.65, [0.96,0.77,0.06], 0.04, 0.36);
    addPart(BOX, x+4.25,1.0,z, 0, 1.65,4.2,10.5, [0.96,0.77,0.06], 0.04, 0.36);
    addPart(BOX, x-0.8,1.0,z, 0, 7.6,0.28,7.4, [0.10,0.09,0.06], 0.02, 0.85);
    addPart(BOX, x-1.0,2.2,z-2.2, 0, 4.4,1.8,1.8, [0.94,0.75,0.24], 0.96, 0.18);
    addPart(BOX, x-1.0,2.2,z+2.2, 0, 4.4,1.8,1.8, [0.94,0.75,0.24], 0.96, 0.18);
  } else if (ref === 'J6') {
    addPart(BOX, x,-BOARD_T-8.5,z, 0, 50.8,8.5,5.08, [0.11,0.12,0.14], 0.04, 0.56);
    for (let col=0;col<20;col++) {
      const px = x - 24.13 + col * 2.54;
      for (const dz of [-1.27, 1.27]) {
        addPart(BOX, px,-BOARD_T-8.56,z+dz, 0, 0.95,0.10,0.95, [0.94,0.76,0.26], 0.95, 0.22, { shadow:false });
        addPart(BOX, px,0,z+dz, 0, 0.64,1.85,0.64, [0.94,0.76,0.26], 0.95, 0.20);
        addPart(CYL, px,0,z+dz, 0, 1.4,0.38,1.4, [0.85,0.87,0.90], 0.94, 0.22, { shadow:false });
      }
    }
  } else if (ref === 'J5') {
    addPart(BOX, x,0,z, 0, 5.08,2.54,5.08, [0.12,0.13,0.15], 0.04, 0.55);
    for (const dx of [-1.27,1.27]) for (const dz of [-1.27,1.27])
      addPart(BOX, x+dx,2.54,z+dz, 0, 0.64,5.4,0.64, [0.95,0.78,0.26], 0.96, 0.18);
  } else if (ref === 'J7') {
    addPart(BOX, x,0,z, 0, 5.08,2.54,2.54, [0.80,0.40,0.10], 0.04, 0.48);
    for (const dx of [-1.27,1.27]) addPart(BOX, x+dx,2.54,z, 0, 0.64,5.0,0.64, [0.95,0.78,0.26], 0.96, 0.18);
  } else if (ref === 'J2') {
    addPart(BOX, x,0,z, 0, 2.54,2.54,5.08, [0.12,0.13,0.15], 0.04, 0.55);
    for (const dz of [-1.27,1.27]) addPart(BOX, x,2.54,z+dz, 0, 0.64,5.0,0.64, [0.95,0.78,0.26], 0.96, 0.18);
  } else if (ref === 'J1') {
    addPart(BOX, x,0,z, 0, 2.6,0.42,2.6, [0.92,0.91,0.88], 0.04, 0.42);
    addPart(UFL_RING, x,0.42,z, 0, 1.0,0.84,1.0, [0.94,0.76,0.26], 0.96, 0.18);
    addPart(CYL, x,0.42,z, 0, 0.46,0.80,0.46, [0.96,0.78,0.28], 0.96, 0.18);
  } else if (ref === 'L2') {
    addPart(BOX, x,0,z, 0, 7.1,4.7,6.4, [0.29,0.31,0.34], 0.25, 0.60);
    addPart(BOX, x-3.42,0,z, 0, 0.52,1.9,3.0, [0.84,0.86,0.89], 0.92, 0.24);
    addPart(BOX, x+3.42,0,z, 0, 0.52,1.9,3.0, [0.84,0.86,0.89], 0.92, 0.24);
    addPart(QUAD, x,4.72,z, 0, 6.4,1,5.6, [1,1,1], 0.2, 0.62, { tex: TEX_L2, shadow:false });
  } else if (['U4','U8','U12'].includes(ref)) {
    const w = ref==='U4'?10.3:4.9, d = ref==='U4'?7.5:3.9, h = ref==='U4'?2.25:1.45;
    const pins = ref==='U4'?8:(ref==='U8'?5:4);
    const pitch = ref==='U8'?1.0:1.27;
    const tex = ref==='U4'?TEX_U4:(ref==='U8'?TEX_U8:TEX_U12);
    addPart(BOX, x,0.12,z, 0, w,h,d, [0.11,0.11,0.13], 0.06, 0.48);
    addPart(QUAD, x,h+0.14,z, 0, w-0.3,1,d-0.3, [1,1,1], 0.05, 0.50, { tex, shadow:false });
    for (let k=0;k<pins;k++) {
      const px = x - (pins-1)*pitch/2 + k*pitch;
      addPart(BOX, px,0,z-d/2-0.38, 0, 0.42,0.22,0.92, [0.86,0.88,0.91], 0.95, 0.20, { shadow:false });
      addPart(BOX, px,0,z+d/2+0.38, 0, 0.42,0.22,0.92, [0.86,0.88,0.91], 0.95, 0.20, { shadow:false });
    }
  } else if (ref === 'U6') {
    addPart(BOX, x,0.04,z, 0, 5.0,1.0,6.0, [0.10,0.11,0.13], 0.06, 0.46);
    addPart(QUAD, x,1.06,z, 0, 4.7,1,5.6, [1,1,1], 0.05, 0.48, { tex: TEX_U6, shadow:false });
    for (let k=-3;k<=3;k++) {
      addPart(BOX, x-2.52,0,z+k*0.72, 0, 0.30,0.18,0.34, [0.86,0.88,0.90], 0.94, 0.22, { shadow:false });
      addPart(BOX, x+2.52,0,z+k*0.72, 0, 0.30,0.18,0.34, [0.86,0.88,0.90], 0.94, 0.22, { shadow:false });
    }
  } else if (ref === 'U2' || ref === 'U3') {
    const w = ref==='U2'?2.5:2.0, d = ref==='U2'?3.0:2.0, h = ref==='U2'?0.83:0.70;
    addPart(BOX, x,0.04,z, 0, w,h,d, [0.11,0.12,0.14], 0.06, 0.46);
    addPart(QUAD, x,h+0.06,z, 0, w-0.15,1,d-0.15, [1,1,1], 0.05, 0.50, { tex: ref==='U2'?TEX_U2:TEX_U3, shadow:false });
  } else if (['U5','U7','U9','U10','U11'].includes(ref)) {
    addPart(BOX, x,0.10,z, 0, 2.9,1.05,1.6, [0.11,0.12,0.14], 0.06, 0.48);
    for (const k of [-0.95,0,0.95]) {
      addPart(BOX, x+k,0,z-1.05, 0, 0.38,0.20,0.65, [0.86,0.88,0.90], 0.95, 0.20, { shadow:false });
      if (!(ref==='U7' && k===0)) addPart(BOX, x+k,0,z+1.05, 0, 0.38,0.20,0.65, [0.86,0.88,0.90], 0.95, 0.20, { shadow:false });
    }
  } else if (ref === 'Q1' || ref === 'Q2') {
    addPart(BOX, x,0.05,z, 0, 5.0,0.95,5.0, [0.11,0.11,0.13], 0.06, 0.46);
    addPart(BOX, x,0,z-2.55, 0, 3.8,0.25,0.55, [0.86,0.88,0.90], 0.94, 0.22, { shadow:false });
    for (const k of [-1.9,-0.64,0.64,1.9]) addPart(BOX, x+k,0,z+2.55, 0, 0.45,0.22,0.55, [0.86,0.88,0.90], 0.94, 0.22, { shadow:false });
  } else if (ref === 'D4' || ref === 'D10') {
    addPart(BOX, x,0.12,z, 0, 6.8,2.15,5.8, [0.11,0.12,0.14], 0.06, 0.48);
    addPart(QUAD, x,2.29,z, 0, 6.4,1,5.2, [1,1,1], 0.05, 0.50, { tex: TEX_TVS, shadow:false });
    addPart(BOX, x-3.6,0,z, 0, 1.0,0.85,3.0, [0.86,0.88,0.90], 0.94, 0.22);
    addPart(BOX, x+3.6,0,z, 0, 1.0,0.85,3.0, [0.86,0.88,0.90], 0.94, 0.22);
  } else if (ref === 'F1' || ref === 'F2') {
    addPart(BOX, x,0,z, 0, 4.3,2.55,2.65, [0.94,0.93,0.90], 0.04, 0.36);
    addPart(QUAD, x,2.57,z, 0, 3.8,1,2.4, [1,1,1], 0.05, 0.42, { tex: TEX_FUSE, shadow:false });
    addPart(BOX, x-2.55,0,z, 0, 1.15,2.62,2.72, [0.86,0.88,0.91], 0.95, 0.20);
    addPart(BOX, x+2.55,0,z, 0, 1.15,2.62,2.72, [0.86,0.88,0.91], 0.95, 0.20);
  } else if (['D7','D8','D9'].includes(ref)) {
    const col = ref==='D9' ? [1.0,0.52,0.06] : [0.12,0.92,0.34];
    addPart(BOX, x-0.62,0,z, 0, 0.36,0.24,0.80, [0.86,0.88,0.91], 0.94, 0.22, { shadow:false });
    addPart(BOX, x+0.62,0,z, 0, 0.36,0.24,0.80, [0.86,0.88,0.91], 0.94, 0.22, { shadow:false });
    addPart(BOX, x,0.12,z, 0, 0.96,0.48,0.78, col, 0.05, 0.14, { emit: 0.42, shadow:false });
  } else if (ref.startsWith('TP')) {
    addPart(CYL, x,0,z, 0, 1.35,0.05,1.35, [0.95,0.78,0.28], 0.96, 0.18, { shadow:false });
  } else if (['C15','C16','C21','C22','C23'].includes(ref)) {
    addPart(BOX, x,0,z, 0, 2.3,2.45,2.45, [0.74,0.50,0.25], 0.08, 0.32);
    addPart(BOX, x-1.38,0,z, 0, 0.56,2.50,2.50, [0.86,0.88,0.91], 0.94, 0.20);
    addPart(BOX, x+1.38,0,z, 0, 0.56,2.50,2.50, [0.86,0.88,0.91], 0.94, 0.20);
  } else if (ref.startsWith('C')) {
    addPart(BOX, x,0,z, 0, 1.12,0.80,0.80, [0.73,0.49,0.25], 0.08, 0.32, { shadow:false });
    addPart(BOX, x-0.68,0,z, 0, 0.32,0.84,0.84, [0.86,0.88,0.91], 0.94, 0.20, { shadow:false });
    addPart(BOX, x+0.68,0,z, 0, 0.32,0.84,0.84, [0.86,0.88,0.91], 0.94, 0.20, { shadow:false });
  } else if (ref.startsWith('R')) {
    if (!fp.dnp) {
      addPart(BOX, x,0,z, 0, 1.12,0.48,0.78, [0.14,0.15,0.18], 0.06, 0.42, { shadow:false });
      addPart(BOX, x-0.68,0,z, 0, 0.30,0.50,0.80, [0.86,0.88,0.91], 0.94, 0.20, { shadow:false });
      addPart(BOX, x+0.68,0,z, 0, 0.30,0.50,0.80, [0.86,0.88,0.91], 0.94, 0.20, { shadow:false });
    }
  } else if (ref === 'FB1') {
    addPart(BOX, x,0,z, 0, 1.12,0.80,0.80, [0.32,0.34,0.38], 0.20, 0.56, { shadow:false });
    addPart(BOX, x-0.68,0,z, 0, 0.30,0.82,0.82, [0.86,0.88,0.91], 0.94, 0.22, { shadow:false });
    addPart(BOX, x+0.68,0,z, 0, 0.30,0.82,0.82, [0.86,0.88,0.91], 0.94, 0.22, { shadow:false });
  } else if (ref === 'L1') {
    addPart(BOX, x,0,z, 0, 0.72,0.50,0.50, [0.74,0.50,0.28], 0.08, 0.36, { shadow:false });
    addPart(BOX, x-0.42,0,z, 0, 0.22,0.52,0.52, [0.86,0.88,0.91], 0.94, 0.22, { shadow:false });
    addPart(BOX, x+0.42,0,z, 0, 0.22,0.52,0.52, [0.86,0.88,0.91], 0.94, 0.22, { shadow:false });
  } else if (ref.startsWith('D')) {
    addPart(BOX, x,0.04,z, 0, 1.8,0.86,1.2, [0.11,0.12,0.14], 0.06, 0.46, { shadow:false });
    addPart(BOX, x-1.05,0,z, 0, 0.40,0.22,0.65, [0.86,0.88,0.90], 0.94, 0.22, { shadow:false });
    addPart(BOX, x+1.05,0,z, 0, 0.40,0.22,0.65, [0.86,0.88,0.90], 0.94, 0.22, { shadow:false });
  }
}

// Optional RPi5 + Active Cooler stack-up geometry (visible in Side Stack mode)
addPart(BOX, 10.0, -18.2, 0.0, 0, 85.0, 1.6, 56.0, [0.06,0.30,0.14], 0.05, 0.42, { isStack:true });
// Active Cooler anodized aluminum heatsink body & fin block
addPart(BOX, 12.0, -16.6, 0.0, 0, 44.0, 13.7, 36.0, [0.36,0.39,0.44], 0.82, 0.36, { isStack:true });
for (let f=0; f<7; f++) {
  addPart(BOX, 12.0, -2.9, -15.0 + f*5.0, 0, 44.0, 0.7, 1.8, [0.54,0.57,0.62], 0.86, 0.30, { isStack:true, shadow:false });
}
// 4x 15 mm brass M2.5 hex standoffs
for (const [hx,hyk] of HOLES) {
  addPart(CYL, wx(hx), -16.6, wz(hyk), 0, 4.8, 15.0, 4.8, [0.86,0.62,0.14], 0.96, 0.22, { isStack:true });
}
// RPi5 40-pin header mating block
addPart(BOX, 0.0, -16.6, -24.5, 0, 50.8, 8.2, 5.08, [0.12,0.13,0.15], 0.04, 0.55, { isStack:true });

// --- Shadow Map FBO (2048x2048) ---
const SM = 2048;
const shTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, shTex);
gl.texImage2D(gl.TEXTURE_2D, 0, gl.DEPTH_COMPONENT24, SM, SM, 0, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT, null);
gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
const shFbo = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, shFbo);
gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shTex, 0);
gl.bindFramebuffer(gl.FRAMEBUFFER, null);

const lightVP = M4.mul(
  M4.ortho(-60,60,-60,60, 10, 180),
  M4.lookAt([42, 72, 34], [0, -2, 0], [0,1,0])
);

// --- Camera & Controls ---
let yaw = -0.62, pitch = 0.62, dist = 104, tgt = [0, 1.0, 0];
let dragging = false, lx = 0, ly = 0;

function setPreset(name) {
  showStack = false;
  if (name === 'iso')    { yaw = -0.58; pitch = 0.60; dist = 122; tgt = [0, 0.6, 0]; }
  if (name === 'top')    { yaw = 0.0;   pitch = 1.54; dist = 108; tgt = [0, 0.0, 0]; }
  if (name === 'bottom') { yaw = 0.0;   pitch = -1.54;dist = 108; tgt = [0, -1.6, 0]; }
  if (name === 'side')   { showStack = true; yaw = 0.14; pitch = 0.14; dist = 136; tgt = [8, -5.5, 0]; }
  if (name === 'power')  { yaw = 0.78;  pitch = 0.52; dist = 50;  tgt = [20, 1.5, -5]; }
  if (name === 'gnss')   { yaw = -0.82; pitch = 0.56; dist = 54;  tgt = [-20, 1.2, -4]; }
  syncBtns(); render();
}
function toggleZoned() { showZoned = !showZoned; syncBtns(); render(); }
function toggleTheme() { darkBg = !darkBg; document.body.classList.toggle('dark', darkBg); syncBtns(); render(); }
function toggleStack() { showStack = !showStack; if (showStack) { yaw=0.35; pitch=0.18; dist=122; tgt=[8,-5,0]; } syncBtns(); render(); }
function syncBtns() {
  document.getElementById('btn-zoned').classList.toggle('active', showZoned);
  document.getElementById('btn-theme').classList.toggle('active', darkBg);
  document.getElementById('btn-stack').classList.toggle('active', showStack);
}

canvas.addEventListener('mousedown', e => { dragging=true; lx=e.clientX; ly=e.clientY; });
window.addEventListener('mouseup', () => dragging=false);
window.addEventListener('mousemove', e => {
  if (!dragging) return;
  yaw -= (e.clientX - lx) * 0.008;
  pitch = Math.max(-1.55, Math.min(1.55, pitch + (e.clientY - ly) * 0.008));
  lx=e.clientX; ly=e.clientY; render();
});
canvas.addEventListener('wheel', e => {
  dist = Math.max(25, Math.min(240, dist * (e.deltaY > 0 ? 1.09 : 0.92)));
  render();
}, { passive: true });
window.addEventListener('resize', () => { resize(); render(); });

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(window.innerWidth * dpr);
  canvas.height = Math.round(window.innerHeight * dpr);
}

function normalMat3(m) {
  return new Float32Array([m[0],m[1],m[2], m[4],m[5],m[6], m[8],m[9],m[10]]);
}

function render() {
  // Update PCB top texture reference
  drawItems[0].tex = showZoned ? TEX_TOP_ZONED : TEX_TOP_PLAIN;

  const cam = [
    tgt[0] + dist * Math.cos(pitch) * Math.sin(yaw),
    tgt[1] + dist * Math.sin(pitch),
    tgt[2] + dist * Math.cos(pitch) * Math.cos(yaw),
  ];
  const bg = darkBg ? [0.06, 0.09, 0.14] : [0.97, 0.98, 0.99];

  // Pass 1: Shadow Map
  gl.bindFramebuffer(gl.FRAMEBUFFER, shFbo);
  gl.viewport(0, 0, SM, SM);
  gl.enable(gl.DEPTH_TEST); gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.useProgram(sProg);
  const sLVP = gl.getUniformLocation(sProg, 'uLightVP');
  const sMod = gl.getUniformLocation(sProg, 'uModel');
  gl.uniformMatrix4fv(sLVP, false, lightVP);
  for (const it of drawItems) {
    if (!it.shadow || (it.isStack && !showStack)) continue;
    gl.uniformMatrix4fv(sMod, false, it.model);
    gl.bindVertexArray(it.mesh.vao);
    gl.drawElements(gl.TRIANGLES, it.mesh.count, gl.UNSIGNED_INT, 0);
  }

  // Pass 2: Main Studio PBR Pass
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(bg[0], bg[1], bg[2], 1.0);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

  const asp = canvas.width / Math.max(1, canvas.height);
  const proj = M4.persp(34 * Math.PI / 180, asp, 1.0, 500.0);
  const view = M4.lookAt(cam, tgt, [0,1,0]);
  const mvp = M4.mul(proj, view);

  gl.useProgram(prog);
  const loc = n => gl.getUniformLocation(prog, n);
  gl.uniformMatrix4fv(loc('uMVP'), false, mvp);
  gl.uniformMatrix4fv(loc('uLightVP'), false, lightVP);
  gl.uniform3fv(loc('uCamPos'), cam);
  gl.uniform3fv(loc('uBgCol'), bg);
  gl.uniform1f(loc('uBotLight'), cam[1] < -2.0 ? 1.0 : 0.0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, shTex);
  gl.uniform1i(loc('uShadowMap'), 1);

  // Studio floor shadow receiver (only draw when viewing from above so bottom view is unobstructed!)
  if (cam[1] > -2.0) {
    const floorY = showStack ? -18.35 : -10.3;
    gl.uniformMatrix4fv(loc('uModel'), false, M4.trs(0, floorY, 0, 0, 260,1,260));
    gl.uniformMatrix3fv(loc('uNrmMat'), false, new Float32Array([1,0,0,0,1,0,0,0,1]));
    gl.uniform1f(loc('uShadowOnly'), 1.0);
    gl.uniform1f(loc('uCutPcb'), 0.0);
    gl.bindVertexArray(QUAD.vao);
    gl.drawElements(gl.TRIANGLES, QUAD.count, gl.UNSIGNED_INT, 0);
    gl.uniform1f(loc('uShadowOnly'), 0.0);
  }

  for (const it of drawItems) {
    if (it.isStack && !showStack) continue;
    gl.uniformMatrix4fv(loc('uModel'), false, it.model);
    gl.uniformMatrix3fv(loc('uNrmMat'), false, normalMat3(it.model));
    gl.uniform3fv(loc('uBaseCol'), it.col);
    gl.uniform1f(loc('uMetal'), it.met);
    gl.uniform1f(loc('uRough'), it.rough);
    gl.uniform1f(loc('uAlpha'), it.alpha);
    gl.uniform1f(loc('uEmit'), it.emit);
    gl.uniform1f(loc('uCutPcb'), it.cutPcb);
    if (it.tex) {
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, it.tex);
      gl.uniform1i(loc('uTex'), 0);
      gl.uniform1f(loc('uUseTex'), 1.0);
    } else {
      gl.uniform1f(loc('uUseTex'), 0.0);
    }
    gl.bindVertexArray(it.mesh.vao);
    gl.drawElements(gl.TRIANGLES, it.mesh.count, gl.UNSIGNED_INT, 0);
  }
  updateStackLabels(mvp);
}

function updateStackLabels(mvp) {
  const el = document.getElementById('stack-labels');
  if (!showStack) { el.style.display = 'none'; return; }
  el.style.display = 'block';
  const pts = [
    ['C14 (tallest 7.7 mm)', [25.0, 10.6, -4.5]],
    ['L2 (4.8 mm)', [31.5, 6.2, -16.0]],
    ['J3 XT30 (5.2 mm)', [-25.5, 7.6, 16.5]],
    ['HAT+ 2-Layer (1.6 mm)', [-24.0, -0.8, 0.0]],
    ['15 mm Brass Standoff', [30.5, -9.0, 24.5]],
    ['RPi5 Active Cooler (~13.7 mm)', [12.0, -9.5, 0.0]],
    ['Raspberry Pi 5 PCB (85×56 mm)', [10.0, -21.2, 0.0]],
  ];
  const proj = p => {
    const x = mvp[0]*p[0]+mvp[4]*p[1]+mvp[8]*p[2]+mvp[12];
    const y = mvp[1]*p[0]+mvp[5]*p[1]+mvp[9]*p[2]+mvp[13];
    const w = mvp[3]*p[0]+mvp[7]*p[1]+mvp[11]*p[2]+mvp[15];
    return [(x/w*0.5+0.5)*window.innerWidth, (0.5-y/w*0.5)*window.innerHeight];
  };
  el.innerHTML = pts.map(([lbl,p]) => {
    const [sx,sy] = proj(p);
    return `<div class="slabel" style="left:${sx.toFixed(1)}px;top:${sy.toFixed(1)}px">${lbl}</div>`;
  }).join('');
}

resize();
if (params.get('view')) setPreset(params.get('view'));
else { syncBtns(); render(); }
window.__RTQI_READY = true;
</script>
</body>
</html>
"""


def write_viewer(fps: list[dict[str, Any]], zoned_data: dict[str, Any], out_path: Path, default_zoned: bool, title: str) -> None:
    html = (
        HTML_TEMPLATE
        .replace("__TITLE__", title)
        .replace("__FPS_JSON__", json.dumps(fps))
        .replace("__ZONED_JSON__", json.dumps(zoned_data))
        .replace("__DEFAULT_ZONED__", "true" if default_zoned else "false")
    )
    out_path.write_text(html, encoding="utf-8")


def capture_views_with_edge(viewer_path: Path) -> None:
    from selenium import webdriver
    from selenium.webdriver.edge.options import Options

    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--enable-unsafe-swiftshader")
    opts.add_argument("--use-gl=angle")
    opts.add_argument("--use-angle=swiftshader")
    opts.add_argument("--force-device-scale-factor=1")
    opts.add_argument("--hide-scrollbars")
    driver = webdriver.Edge(options=opts)

    jobs = [
        ("iso",    0, "light", 1920, 1280, PREV_DIR / "RTQI_RPi5_HAT_3D_Isometric.png"),
        ("top",    0, "light", 1920, 1440, PREV_DIR / "RTQI_RPi5_HAT_3D_Top.png"),
        ("bottom", 0, "light", 1920, 1440, PREV_DIR / "RTQI_RPi5_HAT_3D_Bottom.png"),
        ("side",   0, "light", 1920, 1080, PREV_DIR / "RTQI_RPi5_HAT_3D_Side_Clearance.png"),
        ("iso",    1, "light", 1920, 1280, ZONED_DIR / "RTQI_RPi5_HAT_Zoned_3D_Isometric.png"),
        ("top",    1, "light", 1920, 1440, ZONED_DIR / "RTQI_RPi5_HAT_Zoned_3D_Top.png"),
    ]
    base_url = viewer_path.resolve().as_uri()
    try:
        for view, zoned, bg, w, h, out_png in jobs:
            driver.set_window_size(w, h)
            url = f"{base_url}?view={view}&zoned={zoned}&bg={bg}&hud=0"
            driver.get(url)
            for _ in range(40):
                if driver.execute_script("return window.__RTQI_READY === true;"):
                    break
                time.sleep(0.1)
            time.sleep(0.35)
            driver.save_screenshot(str(out_png))
            print(f"Captured {out_png.relative_to(REPO)} ({w}x{h})")
    finally:
        driver.quit()


def main() -> None:
    fps = parse_footprints()
    zoned_data = parse_zoned_silkscreen()
    print(f"Parsed {len(fps)} unique footprints, {len(zoned_data['lines'])} silkscreen divider lines, {len(zoned_data['labels'])} labels")

    # 1. Build & export realistic multi-part 3D CAD assets (GLB / OBJ / MTL / STL)
    mb, bv, bf = build_realistic_cad_scene(fps)
    merged = mb.merge()
    write_stl_bare(bv, bf, ASM_DIR / "RTQI_RPi5_HAT_Bare.stl")
    write_obj_mtl(merged, ASM_DIR / "RTQI_RPi5_HAT_Rev2_2Layer.obj", ASM_DIR / "RTQI_RPi5_HAT_Rev2_2Layer.mtl")
    write_glb(merged, ASM_DIR / "RTQI_RPi5_HAT_Rev2_2Layer.glb")
    print("Exported realistic GLB / OBJ / MTL / STL to RPI-HAT/3D/Assembly/")

    # 2. Build interactive zero-dependency WebGL2 PBR viewers
    std_viewer = RPI5 / "3D" / "RTQI_RPi5_HAT_3D_Viewer.html"
    zoned_viewer = ZONED_DIR / "RTQI_RPi5_HAT_Zoned_3D_Viewer.html"
    write_viewer(fps, zoned_data, std_viewer, False, "RTQI RPi5 HAT+ Rev2 — Studio WebGL2 3D Viewer")
    write_viewer(fps, zoned_data, zoned_viewer, True, "RTQI RPi5 HAT+ Rev2 — Zoned Silkscreen 3D Viewer")
    print("Generated WebGL2 PBR interactive HTML viewers")

    # 3. Capture ultra-sharp 1920x1280+ studio PNG renders via headless Edge WebGL2
    capture_views_with_edge(std_viewer)
    print("ALL REALISTIC 3D RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
