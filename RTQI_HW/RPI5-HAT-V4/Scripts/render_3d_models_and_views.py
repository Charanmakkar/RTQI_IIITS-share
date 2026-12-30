#!/usr/bin/env python3
"""
RTQI RPi5 HAT V4 — Photorealistic Studio PBR 3D Model Exporter, WebGL2 Viewer & Renders.

Outputs:
  - 3D/Assembly/RTQI_RPi5_V4.glb                  (Multi-part PBR glTF 2.0)
  - 3D/Assembly/RTQI_RPi5_V4.obj / .mtl           (Wavefront OBJ + MTL)
  - 3D/Assembly/RTQI_RPi5_V4_Bare.stl             (Binary STL 65x56x1.6 mm)
  - 3D/RTQI_RPi5_V4_3D_Viewer.html                (Offline zero-dep WebGL2 PBR studio viewer)
  - Previews/RTQI_RPi5_V4_3D_Isometric.png        (2560x1706 studio PBR)
  - Previews/RTQI_RPi5_V4_3D_Top.png              (2560x1920 studio PBR)
  - Previews/RTQI_RPi5_V4_3D_Bottom.png           (2560x1920 studio PBR)
  - Previews/RTQI_RPi5_V4_3D_Side_Clearance.png   (2560x1440 3D RPi5 full-stack render w/ leader lines)
  - Previews/RTQI_RPi5_V4_3D_CloseUp.png          (2560x1600 macro close-up of Buck/Power/GNSS/RF/IMU)
"""
from __future__ import annotations

import json
import math
import struct
import time
from pathlib import Path
from typing import Any

import numpy as np

from design_spec import (
    BOARD_H,
    BOARD_R,
    BOARD_T,
    BOARD_W,
    CRITICAL_TRACES,
    FPC_SLOT,
    MOUNTING_HOLES,
    RF_STITCHING_VIAS,
    ZONES,
    Component,
    build_components,
)

ROOT = Path(__file__).resolve().parent.parent
ASM = ROOT / "3D" / "Assembly"
PREV = ROOT / "Previews"
VIEWER = ROOT / "3D" / "RTQI_RPi5_V4_3D_Viewer.html"
ASM.mkdir(parents=True, exist_ok=True)
PREV.mkdir(parents=True, exist_ok=True)

MATERIALS: dict[str, tuple[float, float, float, float, float, float]] = {
    "pcb_mask":       (0.05, 0.27, 0.14, 0.04, 0.42, 1.0),
    "pcb_edge":       (0.68, 0.62, 0.36, 0.02, 0.72, 1.0),
    "gold":           (0.95, 0.77, 0.28, 0.96, 0.20, 1.0),
    "silver":         (0.84, 0.86, 0.89, 0.94, 0.22, 1.0),
    "brushed_metal":  (0.76, 0.78, 0.82, 0.90, 0.28, 1.0),
    "alum_can":       (0.85, 0.87, 0.90, 0.92, 0.24, 1.0),
    "ic_epoxy":       (0.11, 0.11, 0.13, 0.05, 0.46, 1.0),
    "dark_cavity":    (0.04, 0.05, 0.07, 0.04, 0.92, 1.0),
    "plastic_black":  (0.12, 0.13, 0.15, 0.03, 0.56, 1.0),
    "plastic_blue":   (0.10, 0.36, 0.80, 0.04, 0.45, 1.0),
    "phoenix_green":  (0.06, 0.55, 0.26, 0.03, 0.38, 1.0),
    "inductor_core":  (0.28, 0.30, 0.34, 0.22, 0.60, 1.0),
    "ceramic_cap":    (0.72, 0.49, 0.26, 0.06, 0.34, 1.0),
    "ceramic_white":  (0.92, 0.91, 0.88, 0.04, 0.38, 1.0),
    "res_body":       (0.14, 0.15, 0.18, 0.05, 0.44, 1.0),
    "gnss_subpcb":    (0.08, 0.36, 0.19, 0.06, 0.42, 1.0),
    "copper":         (0.88, 0.52, 0.26, 0.92, 0.26, 1.0),
    "copper_b":       (0.84, 0.52, 0.30, 0.88, 0.30, 1.0),
    "led_green":      (0.14, 0.88, 0.34, 0.08, 0.16, 1.0),
    "led_orange":     (0.98, 0.52, 0.08, 0.08, 0.16, 1.0),
    "brass":          (0.84, 0.68, 0.26, 0.94, 0.26, 1.0),
}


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
            v[:, 0], v[:, 1] = v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c
        v[:, 0] += cx; v[:, 1] += cy; v[:, 2] += z0
        f = np.array([
            [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7],
            [0, 1, 5], [0, 5, 4], [2, 3, 7], [2, 7, 6],
            [1, 2, 6], [1, 6, 5], [3, 0, 4], [3, 4, 7],
        ], dtype=np.uint32)
        self.add(mat, v, f)

    def cylinder(self, mat: str, cx: float, cy: float, z0: float, r: float, h: float, segs: int = 28) -> None:
        ang = np.linspace(0, 2 * math.pi, segs, endpoint=False)
        ring = np.stack([r * np.cos(ang), r * np.sin(ang)], axis=1)
        v = np.array([[x, y, 0.0] for x, y in ring] + [[x, y, h] for x, y in ring] + [[0.0, 0.0, 0.0], [0.0, 0.0, h]], dtype=np.float32)
        v[:, 0] += cx; v[:, 1] += cy; v[:, 2] += z0
        cb, ct = 2 * segs, 2 * segs + 1
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            faces.extend([[i, j, segs + j], [i, segs + j, segs + i], [cb, j, i], [ct, segs + i, segs + j]])
        self.add(mat, v, np.array(faces, dtype=np.uint32))

    def tube(self, mat: str, cx: float, cy: float, z0: float, r_out: float, r_in: float, h: float, segs: int = 24) -> None:
        ang = np.linspace(0, 2 * math.pi, segs, endpoint=False)
        co, si = np.cos(ang), np.sin(ang)
        verts = (
            [[cx + x, cy + y, z0] for x, y in zip(r_out * co, r_out * si)]
            + [[cx + x, cy + y, z0 + h] for x, y in zip(r_out * co, r_out * si)]
            + [[cx + x, cy + y, z0] for x, y in zip(r_in * co, r_in * si)]
            + [[cx + x, cy + y, z0 + h] for x, y in zip(r_in * co, r_in * si)]
        )
        faces = []
        for i in range(segs):
            j = (i + 1) % segs
            ob0, ob1, ot0, ot1 = i, j, segs + i, segs + j
            ib0, ib1, it0, it1 = 2 * segs + i, 2 * segs + j, 3 * segs + i, 3 * segs + j
            faces.extend([
                [ob0, ob1, ot1], [ob0, ot1, ot0], [ib1, ib0, it0], [ib1, it0, it1],
                [ot0, ot1, it1], [ot0, it1, it0], [ib0, ib1, ob1], [ib0, ob1, ob0],
            ])
        self.add(mat, np.array(verts, dtype=np.float32), np.array(faces, dtype=np.uint32))

    def rounded_plate(self, mat: str, w: float, h: float, t: float, r: float, segs: int = 16, slot_y_up: tuple[float, float, float, float] | None = None):
        pts = []
        for cx, cy, a0, a1 in [(w - r, r, -90, 0), (w - r, h - r, 0, 90), (r, h - r, 90, 180), (r, r, 180, 270)]:
            for i in range(segs + 1):
                a = math.radians(a0 + (a1 - a0) * i / segs)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        if slot_y_up is None:
            n = len(pts)
            verts = [[w / 2, h / 2, 0.0], [w / 2, h / 2, t]] + [[x, y, 0.0] for x, y in pts] + [[x, y, t] for x, y in pts]
            faces = []
            for i in range(n):
                j = (i + 1) % n
                b0, b1, t0, t1 = 2 + i, 2 + j, 2 + n + i, 2 + n + j
                faces.extend([[0, b1, b0], [1, t0, t1], [b0, b1, t1], [b0, t1, t0]])
            v, f = np.array(verts, dtype=np.float32), np.array(faces, dtype=np.uint32)
            self.add(mat, v, f)
            return v, f

        # Watertight manifold PCB plate with real punched FPC slot (corner arcs + 4 margin strips + 4 slot-frame rects + walls)
        sx0, sy0, sw, sh = slot_y_up
        sx1, sy1 = sx0 + sw, sy0 + sh
        verts_l: list[list[float]] = []
        faces_l: list[list[int]] = []

        def add_quad_z(x0: float, y0: float, x1: float, y1: float):
            b = len(verts_l)
            verts_l.extend([
                [x0, y0, 0.0], [x1, y0, 0.0], [x1, y1, 0.0], [x0, y1, 0.0],
                [x0, y0, t],   [x1, y0, t],   [x1, y1, t],   [x0, y1, t],
            ])
            faces_l.extend([
                [b + 4, b + 5, b + 6], [b + 4, b + 6, b + 7],  # top (+Z)
                [b + 0, b + 2, b + 1], [b + 0, b + 3, b + 2],  # bottom (-Z)
            ])

        # Outer margin strips
        add_quad_z(0.0, r, r, h - r)
        add_quad_z(w - r, r, w, h - r)
        add_quad_z(r, 0.0, w - r, r)
        add_quad_z(r, h - r, w - r, h)
        # Inner region framed around the FPC slot
        add_quad_z(r, r, w - r, sy0)
        add_quad_z(r, sy1, w - r, h - r)
        add_quad_z(r, sy0, sx0, sy1)
        add_quad_z(sx1, sy0, w - r, sy1)
        # 4 rounded corner quarter-disks
        for cx, cy, a0, a1 in [(w - r, r, -90, 0), (w - r, h - r, 0, 90), (r, h - r, 90, 180), (r, r, 180, 270)]:
            cb = len(verts_l)
            verts_l.append([cx, cy, 0.0])
            ct = len(verts_l)
            verts_l.append([cx, cy, t])
            ring_b, ring_t = [], []
            for i in range(segs + 1):
                a = math.radians(a0 + (a1 - a0) * i / segs)
                px, py = cx + r * math.cos(a), cy + r * math.sin(a)
                ring_b.append(len(verts_l)); verts_l.append([px, py, 0.0])
                ring_t.append(len(verts_l)); verts_l.append([px, py, t])
            for i in range(segs):
                faces_l.append([cb, ring_b[i + 1], ring_b[i]])
                faces_l.append([ct, ring_t[i], ring_t[i + 1]])
        # Outer perimeter vertical wall
        n = len(pts)
        wb = len(verts_l)
        for x, y in pts:
            verts_l.append([x, y, 0.0])
        for x, y in pts:
            verts_l.append([x, y, t])
        for i in range(n):
            j = (i + 1) % n
            faces_l.extend([[wb + i, wb + j, wb + n + j], [wb + i, wb + n + j, wb + n + i]])
        # Inner FPC slot vertical walls (facing inward into slot cavity)
        spts = [(sx0, sy0), (sx0, sy1), (sx1, sy1), (sx1, sy0)]
        sb = len(verts_l)
        for x, y in spts:
            verts_l.append([x, y, 0.0])
        for x, y in spts:
            verts_l.append([x, y, t])
        for i in range(4):
            j = (i + 1) % 4
            faces_l.extend([[sb + i, sb + j, sb + 4 + j], [sb + i, sb + 4 + j, sb + 4 + i]])

        v, f = np.array(verts_l, dtype=np.float32), np.array(faces_l, dtype=np.uint32)
        self.add(mat, v, f)
        return v, f

    def merge(self):
        out = {}
        for m, parts in self.buckets.items():
            vs, fs, off = [], [], 0
            for v, f in parts:
                vs.append(v); fs.append(f + off); off += len(v)
            out[m] = (np.vstack(vs), np.vstack(fs))
        return out


def _load_routed():
    rp = ROOT / "Scripts" / "routed_v4.json"
    return json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None


def build_realistic_cad(comps: list[Component]):
    mb = MeshBuilder()
    fsx, fsy_k, fsw, fsh = FPC_SLOT
    bv, bf = mb.rounded_plate("pcb_mask", BOARD_W, BOARD_H, BOARD_T, BOARD_R, segs=16, slot_y_up=(fsx, BOARD_H - fsy_k - fsh, fsw, fsh))
    # Subtle FR-4 edge rim strip inside FPC slot for crisp material distinction
    mb.box("pcb_edge", fsx + fsw / 2, BOARD_H - fsy_k, 0.0, fsw, 0.06, BOARD_T)
    mb.box("pcb_edge", fsx + fsw / 2, BOARD_H - fsy_k - fsh, 0.0, fsw, 0.06, BOARD_T)
    mb.box("pcb_edge", fsx, BOARD_H - fsy_k - fsh / 2, 0.0, 0.06, fsh, BOARD_T)
    mb.box("pcb_edge", fsx + fsw, BOARD_H - fsy_k - fsh / 2, 0.0, 0.06, fsh, BOARD_T)

    for hx, hy_k, hd in MOUNTING_HOLES:
        hy = BOARD_H - hy_k
        r_in = hd / 2.0
        mb.tube("gold", hx, hy, BOARD_T - 0.01, r_in + 1.35, r_in, 0.05, 24)
        mb.tube("gold", hx, hy, -0.04, r_in + 1.35, r_in, 0.05, 24)
        mb.tube("gold", hx, hy, 0.0, r_in + 0.08, r_in, BOARD_T, 24)

    routed = _load_routed()
    if routed is not None:
        for s in routed["segments"]:
            mat = "copper" if s["ly"] == "F.Cu" else "copper_b"
            z = -0.04 if s["ly"] == "B.Cu" else BOARD_T
            x1, y1 = s["x1"], BOARD_H - s["y1"]
            x2, y2 = s["x2"], BOARD_H - s["y2"]
            mb.box(mat, (x1 + x2) / 2, (y1 + y2) / 2, z, max(math.hypot(x2 - x1, y2 - y1), 0.05), s["w"], 0.04, math.degrees(math.atan2(y2 - y1, x2 - x1)))
        for v in routed["vias"]:
            mb.tube("gold", v["x"], BOARD_H - v["y"], -0.02, v["d"] / 2.0, v["drill"] / 2.0, BOARD_T + 0.04, 10)
    else:
        for net, ly, w, tpts in CRITICAL_TRACES:
            mat = "copper" if ly == "F.Cu" else "copper_b"
            z = -0.04 if ly == "B.Cu" else BOARD_T
            for i in range(len(tpts) - 1):
                x1, y1 = tpts[i][0], BOARD_H - tpts[i][1]
                x2, y2 = tpts[i + 1][0], BOARD_H - tpts[i + 1][1]
                mb.box(mat, (x1 + x2) / 2, (y1 + y2) / 2, z, math.hypot(x2 - x1, y2 - y1), w, 0.04, math.degrees(math.atan2(y2 - y1, x2 - x1)))
        for vx, vy_k, _ in RF_STITCHING_VIAS:
            mb.tube("gold", vx, BOARD_H - vy_k, -0.02, 0.30, 0.15, BOARD_T + 0.04, 12)

    for c in comps:
        x, y, z, rot = c.x, BOARD_H - c.y, BOARD_T, -c.rot
        if c.category == "TestPoint":
            mb.cylinder("gold", x, y, z, 0.75, 0.06, 20)
        elif c.ref == "U4":
            mb.box("gnss_subpcb", x, y, z, 12.2, 16.0, 0.75)
            for k in range(-5, 7):
                mb.box("gold", x - 6.05, y + (k - 0.5) * 1.1, z, 0.65, 0.65, 0.58)
                mb.box("gold", x + 6.05, y + (k - 0.5) * 1.1, z, 0.65, 0.65, 0.58)
            mb.box("brushed_metal", x, y, z + 0.75, 10.8, 13.8, 1.55)
            mb.box("silver", x, y, z + 2.28, 10.2, 13.2, 0.10)
        elif c.ref == "J1":
            mb.box("phoenix_green", x, y, z, 9.8, c.h, 3.2)
            mb.box("phoenix_green", x - 1.5, y, z + 3.2, 6.8, c.h, 6.8)
            mb.box("phoenix_green", x + 2.4, y, z + 7.2, 5.0, c.h, 2.8)
            for k in range(2):
                py = y + (k - 0.5) * 5.08
                mb.box("dark_cavity", x + 3.1, py, z + 2.4, 3.8, 3.8, 4.6)
                mb.box("brass", x + 2.2, py, z + 2.7, 2.2, 3.2, 0.9)
                mb.cylinder("silver", x - 1.5, py, z + 9.9, 1.75, 0.55, 22)
                mb.box("dark_cavity", x - 1.5, py, z + 10.35, 0.45, 3.1, 0.20)
                mb.cylinder("gold", x, py, -2.5, 0.55, 2.6, 10)
        elif c.ref == "C_BULK":
            mb.box("plastic_black", x, y, z, 6.6, 6.6, 0.75)
            mb.box("silver", x - 2.6, y, z, 1.9, 1.2, 0.25)
            mb.box("silver", x + 2.6, y, z, 1.9, 1.2, 0.25)
            mb.cylinder("alum_can", x, y, z + 0.75, 3.12, 6.95, 36)
            mb.box("ic_epoxy", x - 2.4, y, z + 7.68, 1.5, 3.2, 0.06)
        elif c.ref == "Q1":
            mb.box("ic_epoxy", x, y, z + 0.1, 6.5, 5.8, 2.2)
            mb.box("silver", x, y + 3.0, z, 5.4, 1.2, 0.45)
            mb.box("silver", x - 2.28, y - 3.2, z, 0.85, 1.6, 0.45)
            mb.box("silver", x + 2.28, y - 3.2, z, 0.85, 1.6, 0.45)
        elif c.ref == "U2":
            mb.box("ic_epoxy", x, y, z + 0.12, 4.9, 3.9, 1.48)
            for k in range(4):
                px = x - 1.905 + k * 1.27
                mb.box("silver", px, y - 2.45, z, 0.46, 1.2, 0.22)
                mb.box("silver", px, y + 2.45, z, 0.46, 1.2, 0.22)
        elif c.ref == "L2":
            mb.box("inductor_core", x, y, z, 7.0, 6.6, 3.0)
            mb.box("silver", x - 3.3, y, z, 0.65, 3.0, 1.8)
            mb.box("silver", x + 3.3, y, z, 0.65, 3.0, 1.8)
        elif c.ref == "J6":
            mb.box("plastic_black", x, y, -12.0, 50.8, 5.08, 12.0)
            for col in range(20):
                px = x - 24.13 + col * 2.54
                for dy in (-1.27, 1.27):
                    mb.box("gold", px, y + dy, -12.02, 0.86, 0.86, 0.15)
                    mb.box("gold", px, y + dy, BOARD_T, 0.64, 0.64, 2.0)
                    mb.cylinder("silver", px, y + dy, BOARD_T, 0.68, 0.42, 12)
        elif c.ref == "JP1":
            mb.box("plastic_blue", x, y, z, c.w, c.h, 2.54)
            for _, dx, dy, *_ in c.pads:
                mb.box("gold", x + dx, y - dy, z + 2.54, 0.64, 0.64, 5.8)
        elif c.ref == "J_RF":
            mb.box("ceramic_white", x, y, z, 2.6, 2.6, 0.45)
            mb.tube("gold", x, y, z + 0.45, 1.0, 0.66, 0.82, 24)
            mb.cylinder("gold", x, y, z + 0.45, 0.24, 0.80, 14)
        elif c.ref in ("F1", "F2"):
            mb.box("ceramic_white", x, y, z, 4.3, 2.65, 2.6)
            mb.box("silver", x - 2.55, y, z, 1.15, 2.72, 2.66)
            mb.box("silver", x + 2.55, y, z, 1.15, 2.72, 2.66)
        elif c.ref in ("D1", "D2", "D_5V"):
            mb.box("ic_epoxy", x, y, z + 0.08, c.w * 0.82, c.h * 0.94, c.z_h)
            off = c.w * 0.46
            for sgn in (-1, 1):
                mb.box("silver", x + sgn * off, y, z, 0.85, c.h * 0.58, 0.65)
        elif c.category == "LED":
            mb.box("silver", x - 0.62, y, z, 0.36, 0.80, 0.24, rot)
            mb.box("silver", x + 0.62, y, z, 0.36, 0.80, 0.24, rot)
            mb.box(c.mat, x, y, z + 0.12, 0.95, 0.78, 0.48, rot)
        elif c.ref.startswith("C_"):
            mb.box("ceramic_cap", x, y, z, c.w * 0.72, c.h, c.z_h, rot)
            th = math.radians(rot)
            off = c.w * 0.42
            for sgn in (-1, 1):
                mb.box("silver", x + sgn * off * math.cos(th), y + sgn * off * math.sin(th), z, c.w * 0.19, c.h * 1.03, c.z_h * 1.02, rot)
        elif c.ref.startswith("R_") or c.ref in ("L1", "D_RF"):
            mb.box("ceramic_cap" if c.ref == "L1" else "res_body", x, y, z, c.w * 0.72, c.h, c.z_h, rot)
            th = math.radians(rot)
            off = c.w * 0.42
            for sgn in (-1, 1):
                mb.box("silver", x + sgn * off * math.cos(th), y + sgn * off * math.sin(th), z, c.w * 0.19, c.h * 1.03, c.z_h * 1.02, rot)
        else:
            mb.box(c.mat, x, y, z + 0.04, c.w, c.h, c.z_h, rot)
    return mb, bv, bf


def write_stl_bare(bv: np.ndarray, bf: np.ndarray, path: Path) -> None:
    with path.open("wb") as f:
        f.write(b"RTQI RPi5 HAT V4 2-Layer Bare PCB 65x56x1.6mm".ljust(80, b" "))
        f.write(struct.pack("<I", len(bf)))
        for tri in bf:
            p0, p1, p2 = bv[tri[0]], bv[tri[1]], bv[tri[2]]
            n = np.cross(p1 - p0, p2 - p0)
            nl = float(np.linalg.norm(n))
            if nl > 1e-9:
                n = n / nl
            f.write(struct.pack("<12fH", *n, *p0, *p1, *p2, 0))


def write_obj_mtl(merged, obj_path: Path, mtl_path: Path) -> None:
    with mtl_path.open("w", encoding="utf-8") as fm:
        fm.write("# RTQI RPi5 HAT V4 PBR Materials\n")
        for m, (r, g, b, met, rough, alpha) in MATERIALS.items():
            fm.write(f"newmtl {m}\nKd {r:.4f} {g:.4f} {b:.4f}\nKs {0.2 + 0.7 * met:.4f} {0.2 + 0.7 * met:.4f} {0.2 + 0.7 * met:.4f}\nNs {max(8.0, (1.0 - rough) * 320.0):.1f}\nd {alpha:.3f}\nillum 2\n\n")
    with obj_path.open("w", encoding="utf-8") as fo:
        fo.write(f"mtllib {mtl_path.name}\n")
        voff = 1
        for m, (v, f) in merged.items():
            fo.write(f"o {m}\nusemtl {m}\n")
            for p in v:
                fo.write(f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}\n")
            for tri in f:
                fo.write(f"f {tri[0] + voff} {tri[1] + voff} {tri[2] + voff}\n")
            voff += len(v)


def write_glb(merged, path: Path) -> None:
    bin_chunks, buffer_views, accessors, gltf_mats, primitives = [], [], [], [], []
    offset = 0

    def push(arr: np.ndarray, target: int, ctype: int, atype: str, mm: bool = False) -> int:
        nonlocal offset
        raw = arr.tobytes()
        pad = (4 - len(raw) % 4) % 4
        bin_chunks.append(raw + b"\x00" * pad)
        bv = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(raw), "target": target})
        offset += len(raw) + pad
        acc: dict[str, Any] = {"bufferView": bv, "componentType": ctype, "count": int(arr.shape[0]), "type": atype}
        if mm:
            acc["min"] = [float(x) for x in arr.min(axis=0)]
            acc["max"] = [float(x) for x in arr.max(axis=0)]
        ai = len(accessors)
        accessors.append(acc)
        return ai

    for m, (v, f) in merged.items():
        r, g, b, met, rough, alpha = MATERIALS[m]
        mi = len(gltf_mats)
        gltf_mats.append({"name": m, "pbrMetallicRoughness": {"baseColorFactor": [r, g, b, alpha], "metallicFactor": met, "roughnessFactor": rough}, "doubleSided": True})
        tv = v[f]
        fn = np.cross(tv[:, 1] - tv[:, 0], tv[:, 2] - tv[:, 0])
        nl = np.linalg.norm(fn, axis=1, keepdims=True); nl[nl < 1e-9] = 1.0
        ev = tv.reshape(-1, 3).astype(np.float32)
        en = np.repeat((fn / nl).astype(np.float32), 3, axis=0)
        ei = np.arange(ev.shape[0], dtype=np.uint32)
        primitives.append({"attributes": {"POSITION": push(ev, 34962, 5126, "VEC3", True), "NORMAL": push(en, 34962, 5126, "VEC3")},
                           "indices": push(ei, 34963, 5125, "SCALAR"), "material": mi})
    blob = b"".join(bin_chunks)
    gltf = {"asset": {"version": "2.0", "generator": "RTQI_RPi5_V4_Studio_PBR"}, "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0, "name": "RTQI_RPi5_V4"}], "meshes": [{"name": "HAT_V4_Assembly", "primitives": primitives}],
            "materials": gltf_mats, "buffers": [{"byteLength": len(blob)}], "bufferViews": buffer_views, "accessors": accessors}
    js = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    with path.open("wb") as fp:
        fp.write(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob)))
        fp.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        fp.write(struct.pack("<II", len(blob), 0x004E4942) + blob)


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>RTQI RPi5 HAT V4 — Studio WebGL2 PBR 3D Viewer</title>
<style>
  * { box-sizing: border-box; }
  html, body { margin:0; width:100%; height:100%; overflow:hidden; font-family:'Segoe UI',system-ui,sans-serif; background:#f5f7fa; }
  canvas { display:block; width:100%; height:100%; cursor:grab; }
  canvas:active { cursor:grabbing; }
  #hud {
    position:fixed; top:14px; left:14px; z-index:10;
    background:rgba(255,255,255,0.92); backdrop-filter:blur(10px);
    border:1px solid rgba(15,23,42,0.12); border-radius:12px;
    padding:12px 15px; box-shadow:0 10px 30px rgba(15,23,42,0.10);
    max-width:455px; color:#0f172a;
  }
  body.dark #hud { background:rgba(15,23,42,0.88); border-color:rgba(148,163,184,0.22); color:#f1f5f9; }
  #hud h1 { margin:0 0 3px; font-size:14.5px; font-weight:700; }
  #hud p { margin:0 0 9px; font-size:11.5px; opacity:0.78; }
  .btn-row { display:flex; flex-wrap:wrap; gap:5px; margin-top:4px; }
  button { cursor:pointer; border:1px solid rgba(15,23,42,0.18); background:#fff; color:#0f172a; border-radius:7px; padding:4px 9px; font-size:11.5px; font-weight:600; }
  body.dark button { background:#1e293b; color:#e2e8f0; border-color:#475569; }
  button:hover, button.active { background:#0d9488; border-color:#0d9488; color:#fff; }
  #info { position:fixed; bottom:12px; left:14px; z-index:10; font-size:11px; padding:5px 10px; border-radius:8px; background:rgba(255,255,255,0.88); color:#334155; border:1px solid rgba(15,23,42,0.10); }
  #stack-svg { position:fixed; inset:0; width:100%; height:100%; pointer-events:none; display:none; z-index:8; }
  #stack-labels { position:fixed; inset:0; pointer-events:none; display:none; z-index:9; }
  .slabel { position:absolute; transform:translate(-50%,-50%); font-size:15px; font-weight:700; color:#0f172a; background:rgba(255,255,255,0.96); border:1.8px solid rgba(15,23,42,0.24); border-radius:8px; padding:5px 11px; box-shadow:0 5px 16px rgba(15,23,42,0.15); white-space:nowrap; }
  .slabel.accent { border-color:#0284c7; color:#0369a1; background:rgba(240,249,255,0.97); }
  body.hide-hud #hud, body.hide-hud #info { display:none !important; }
</style>
</head>
<body>
<div id="hud">
  <h1>RTQI RPi5 HAT V4 — Low-Cost Non-Isolated (Studio 3D)</h1>
  <p>65.0 × 56.0 × 1.60 mm · 76 Parts · 513 Segs · 139 Vias · 44/44 Nets · 21/21 PASS · ₹2,760 LCSC</p>
  <div class="btn-row">
    <button onclick="setPreset('iso')">Isometric</button>
    <button onclick="setPreset('top')">Top (F.Cu)</button>
    <button onclick="setPreset('bottom')">Bottom (B.Cu)</button>
    <button onclick="setPreset('side')">Side Stack</button>
    <button onclick="setPreset('closeup')">Close-Up</button>
    <button onclick="setPreset('power')">Power / AP64501</button>
    <button onclick="setPreset('gnss')">GNSS / RF</button>
  </div>
  <div class="btn-row" style="margin-top:6px;">
    <button id="btn-theme" onclick="toggleTheme()">Dark Studio</button>
    <button id="btn-stack" onclick="toggleStack()">RPi5 Stack</button>
  </div>
</div>
<div id="info">Offline WebGL2 PBR Engine · Cook-Torrance GGX + 4K PCB Textures + 4096px PCF Shadows</div>
<svg id="stack-svg"></svg>
<div id="stack-labels"></div>
<canvas id="gl"></canvas>
<script>
const SPEC = __SPEC_JSON__;
const BW = SPEC.bw, BH = SPEC.bh, BT = SPEC.bt, BR = SPEC.br;
const CX = BW/2, CZ = BH/2;
const HOLES = SPEC.holes, SLOT = SPEC.slot;
const params = new URLSearchParams(location.search);
let darkBg = params.get('bg') === 'dark';
let showStack = params.get('stack') === '1';
if (params.get('hud') === '0') document.body.classList.add('hide-hud');
if (darkBg) document.body.classList.add('dark');
const canvas = document.getElementById('gl');
const gl = canvas.getContext('webgl2', { antialias:true, preserveDrawingBuffer:true, alpha:false });

const VS = `#version 300 es
precision highp float;
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNrm; layout(location=2) in vec2 aUv;
uniform mat4 uMVP, uModel, uLightVP; uniform mat3 uNrmMat;
out vec3 vWPos, vWNrm; out vec2 vUv; out vec4 vLPos;
void main(){ vec4 wp = uModel * vec4(aPos,1.0); vWPos=wp.xyz; vWNrm=normalize(uNrmMat*aNrm); vUv=aUv; vLPos=uLightVP*wp; gl_Position=uMVP*vec4(aPos,1.0); }`;

const FS = `#version 300 es
precision highp float;
in vec3 vWPos, vWNrm; in vec2 vUv; in vec4 vLPos;
uniform vec3 uCamPos, uBaseCol;
uniform float uMetal, uRough, uAlpha, uUseTex, uShadowOnly, uEmit, uCutPcb, uBotLight;
uniform sampler2D uTex, uShadowMap;
out vec4 fragCol;
const float PI = 3.14159265359;
float D_GGX(float NdH, float r){ float a=r*r; float a2=a*a; float d=NdH*NdH*(a2-1.0)+1.0; return a2/max(PI*d*d,1e-5); }
float G_Schlick(float NdV, float r){ float k=(r+1.0); k=k*k*0.125; return NdV/(NdV*(1.0-k)+k); }
vec3 F_Schlick(float ct, vec3 F0){ return F0+(1.0-F0)*pow(clamp(1.0-ct,0.0,1.0),5.0); }
vec3 studioEnv(vec3 R, float rough){
  float up = clamp(R.y*0.5+0.5, 0.0, 1.0);
  vec3 sky = mix(vec3(0.10,0.12,0.14), vec3(0.50,0.53,0.58), up);
  float s1 = smoothstep(0.76-rough*0.42, 0.97, dot(R, normalize(vec3( 0.55,0.78, 0.30))));
  float s2 = smoothstep(0.74-rough*0.42, 0.97, dot(R, normalize(vec3(-0.72,0.58,-0.38))));
  float s3 = smoothstep(0.82-rough*0.42, 0.98, dot(R, normalize(vec3( 0.05,0.95,-0.28))));
  float s4 = smoothstep(0.72-rough*0.38, 0.95, dot(R, normalize(vec3(-0.20,0.30, 0.92))));
  return sky*0.46 + vec3(2.25,2.20,2.10)*s1 + vec3(0.95,1.03,1.22)*s2 + vec3(1.60,1.60,1.60)*s3 + vec3(0.52,0.56,0.62)*s4;
}
float sampleShadow(vec4 lp){
  vec3 p = lp.xyz/lp.w*0.5+0.5;
  if(p.x<0.0||p.x>1.0||p.y<0.0||p.y>1.0||p.z>1.0) return 1.0;
  float sh=0.0; vec2 texel=1.0/vec2(4096.0); float bias=0.0016;
  for(int x=-2;x<=2;x++) for(int y=-2;y<=2;y++){ float d=texture(uShadowMap, p.xy+vec2(x,y)*texel*1.65).r; sh+=(p.z-bias<=d)?1.0:0.32; }
  return sh/25.0;
}
vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14),0.0,1.0); }
void main(){
  if(uShadowOnly>0.5){ float s=sampleShadow(vLPos); float fade=smoothstep(125.0,38.0,length(vWPos.xz)); fragCol=vec4(0.08,0.10,0.14,(1.0-s)*0.27*fade); return; }
  if(uCutPcb>0.5){
    float lx = vWPos.x + 32.5, lyk = vWPos.z + 28.0;
    for(int i=0;i<4;i++){ vec2 hc=i==0?vec2(3.5,3.5):i==1?vec2(61.5,3.5):i==2?vec2(3.5,52.5):vec2(61.5,52.5); if(length(vec2(lx,lyk)-hc)<1.375) discard; }
    if(lx>41.0 && lx<57.0 && lyk>49.0 && lyk<52.0) discard;
  }
  vec3 N=normalize(vWNrm); if(!gl_FrontFacing) N=-N;
  vec3 V=normalize(uCamPos-vWPos);
  vec3 base=uBaseCol; if(uUseTex>0.5){ vec4 tc=texture(uTex,vUv); base=mix(base,tc.rgb,tc.a); }
  vec3 albedo=pow(max(base,vec3(0.001)),vec3(2.2));
  vec3 F0=mix(vec3(0.04),albedo,uMetal);
  float rough=clamp(uRough,0.06,0.98), yFlip=(uBotLight>0.5)?-1.0:1.0;
  vec3 lD[3]; vec3 lC[3];
  lD[0]=normalize(vec3(0.52,0.84*yFlip,0.38));   lC[0]=vec3(2.10,2.04,1.94);
  lD[1]=normalize(vec3(-0.75,0.50*yFlip,-0.35)); lC[1]=vec3(0.68,0.75,0.90);
  lD[2]=normalize(vec3(0.08,0.35*yFlip,-0.92));  lC[2]=vec3(0.48,0.52,0.58);
  float sh=(uBotLight>0.5)?1.0:sampleShadow(vLPos);
  vec3 Lo=vec3(0.0);
  for(int i=0;i<3;i++){
    vec3 L=lD[i], H=normalize(V+L);
    float NdL=max(dot(N,L),0.0), NdV=max(dot(N,V),0.001), NdH=max(dot(N,H),0.0);
    float D=D_GGX(NdH,rough), G=G_Schlick(NdV,rough)*G_Schlick(NdL,rough);
    vec3 F=F_Schlick(max(dot(H,V),0.0),F0);
    Lo += ((vec3(1.0)-F)*(1.0-uMetal)*albedo/PI + (D*G*F)/max(4.0*NdV*NdL,1e-4))*lC[i]*NdL*((i==0)?sh:1.0);
  }
  vec3 R=reflect(-V,N); float NdV=max(dot(N,V),0.001);
  vec3 env=studioEnv(uBotLight>0.5?vec3(R.x,-R.y,R.z):R,rough);
  vec3 diffEnv=studioEnv(uBotLight>0.5?vec3(N.x,-N.y,N.z):N,0.95)*(1.0-uMetal)*albedo*0.30;
  vec3 specEnv=env*F_Schlick(NdV,F0)*mix(0.92,0.18,rough);
  float ao=(vWPos.y>0.02&&vWPos.y<0.7)?mix(0.60,1.0,(vWPos.y-0.02)/0.68):1.0;
  fragCol=vec4(pow(aces(((Lo+diffEnv+specEnv)*ao+albedo*uEmit)*0.94),vec3(1.0/2.2)),uAlpha);
}`;
const S_VS=`#version 300 es
precision highp float; layout(location=0) in vec3 aPos; uniform mat4 uLightVP,uModel; void main(){ gl_Position=uLightVP*uModel*vec4(aPos,1.0); }`;
const S_FS=`#version 300 es
precision highp float; void main(){}`;

function compile(vs,fs){
  const p=gl.createProgram();
  const s1=gl.createShader(gl.VERTEX_SHADER); gl.shaderSource(s1,vs); gl.compileShader(s1);
  const s2=gl.createShader(gl.FRAGMENT_SHADER); gl.shaderSource(s2,fs); gl.compileShader(s2);
  gl.attachShader(p,s1); gl.attachShader(p,s2); gl.linkProgram(p); return p;
}
const prog=compile(VS,FS), sProg=compile(S_VS,S_FS);
const M4 = {
  mul:(a,b)=>{const o=new Float32Array(16);for(let i=0;i<4;i++)for(let j=0;j<4;j++)o[j*4+i]=a[i]*b[j*4]+a[4+i]*b[j*4+1]+a[8+i]*b[j*4+2]+a[12+i]*b[j*4+3];return o;},
  persp:(fov,asp,n,f)=>{const t=1/Math.tan(fov/2),nf=1/(n-f);return new Float32Array([t/asp,0,0,0,0,t,0,0,0,0,(f+n)*nf,-1,0,0,2*f*n*nf,0]);},
  ortho:(l,r,b,t,n,f)=>new Float32Array([2/(r-l),0,0,0,0,2/(t-b),0,0,0,0,-2/(f-n),0,-(r+l)/(r-l),-(t+b)/(t-b),-(f+n)/(f-n),1]),
  lookAt:(e,t,u)=>{const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],crs=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],nrm=a=>{const l=Math.hypot(...a)||1;return a.map(v=>v/l);};const z=nrm(sub(e,t)),x=nrm(crs(u,z)),y=crs(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,e),-dot(y,e),-dot(z,e),1]);},
  trs:(tx,ty,tz,ry,sx,sy,sz)=>{const c=Math.cos(ry),s=Math.sin(ry);return new Float32Array([c*sx,0,-s*sx,0,0,sy,0,0,s*sz,0,c*sz,0,tx,ty,tz,1]);}
};
function makeMesh(pos,nrm,uv,idx){
  const vao=gl.createVertexArray(); gl.bindVertexArray(vao);
  const b=(l,d,s)=>{const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(d),gl.STATIC_DRAW);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,s,gl.FLOAT,false,0,0);};
  b(0,pos,3); b(1,nrm,3); b(2,uv,2);
  const ib=gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint32Array(idx),gl.STATIC_DRAW);
  gl.bindVertexArray(null); return {vao, count:idx.length};
}
function buildBox(){
  const p=[],n=[],u=[],i=[]; let o=0;
  const fs=[[[0,1,0],[-0.5,1,-0.5],[0.5,1,-0.5],[0.5,1,0.5],[-0.5,1,0.5]],[[0,-1,0],[-0.5,0,0.5],[0.5,0,0.5],[0.5,0,-0.5],[-0.5,0,-0.5]],[[0,0,1],[-0.5,0,0.5],[0.5,0,0.5],[0.5,1,0.5],[-0.5,1,0.5]],[[0,0,-1],[0.5,0,-0.5],[-0.5,0,-0.5],[-0.5,1,-0.5],[0.5,1,-0.5]],[[1,0,0],[0.5,0,0.5],[0.5,0,-0.5],[0.5,1,-0.5],[0.5,1,0.5]],[[-1,0,0],[-0.5,0,-0.5],[-0.5,0,0.5],[-0.5,1,0.5],[-0.5,1,-0.5]]];
  for(const [nm,a,b,c,d] of fs){ for(const v of [a,b,c,d]){p.push(...v);n.push(...nm);} u.push(0,0,1,0,1,1,0,1); i.push(o,o+2,o+1,o,o+3,o+2); o+=4; }
  return makeMesh(p,n,u,i);
}
function buildCyl(segs=36){
  const p=[],n=[],u=[],idx=[]; let o=0;
  for(let s=0;s<segs;s++){const a0=s/segs*Math.PI*2,a1=(s+1)/segs*Math.PI*2,c0=Math.cos(a0),s0=Math.sin(a0),c1=Math.cos(a1),s1=Math.sin(a1);p.push(c0*0.5,0,s0*0.5,c1*0.5,0,s1*0.5,c1*0.5,1,s1*0.5,c0*0.5,1,s0*0.5);n.push(c0,0,s0,c1,0,s1,c1,0,s1,c0,0,s0);u.push(s/segs,0,(s+1)/segs,0,(s+1)/segs,1,s/segs,1);idx.push(o,o+1,o+2,o,o+2,o+3);o+=4;}
  const tc=o;p.push(0,1,0);n.push(0,1,0);u.push(0.5,0.5);o++;for(let s=0;s<=segs;s++){const a=s/segs*Math.PI*2,c=Math.cos(a),si=Math.sin(a);p.push(c*0.5,1,si*0.5);n.push(0,1,0);u.push(0.5+c*0.5,0.5+si*0.5);o++;}for(let s=0;s<segs;s++)idx.push(tc,tc+1+s+1,tc+1+s);
  const bc=o;p.push(0,0,0);n.push(0,-1,0);u.push(0.5,0.5);o++;for(let s=0;s<=segs;s++){const a=s/segs*Math.PI*2,c=Math.cos(a),si=Math.sin(a);p.push(c*0.5,0,si*0.5);n.push(0,-1,0);u.push(0.5+c*0.5,0.5+si*0.5);o++;}for(let s=0;s<segs;s++)idx.push(bc,bc+1+s,bc+1+s+1);
  return makeMesh(p,n,u,idx);
}
function buildTube(rOut,rIn,segs=28){
  const p=[],n=[],u=[],idx=[];let o=0;
  for(let s=0;s<segs;s++){const a0=s/segs*Math.PI*2,a1=(s+1)/segs*Math.PI*2,c0=Math.cos(a0),s0=Math.sin(a0),c1=Math.cos(a1),s1=Math.sin(a1);
    p.push(c0*rOut,0,s0*rOut,c1*rOut,0,s1*rOut,c1*rOut,1,s1*rOut,c0*rOut,1,s0*rOut);n.push(c0,0,s0,c1,0,s1,c1,0,s1,c0,0,s0);u.push(0,0,1,0,1,1,0,1);idx.push(o,o+1,o+2,o,o+2,o+3);o+=4;
    p.push(c1*rIn,0,s1*rIn,c0*rIn,0,s0*rIn,c0*rIn,1,s0*rIn,c1*rIn,1,s1*rIn);n.push(-c1,0,-s1,-c0,0,-s0,-c0,0,-s0,-c1,0,-s1);u.push(0,0,1,0,1,1,0,1);idx.push(o,o+1,o+2,o,o+2,o+3);o+=4;
    p.push(c0*rOut,1,s0*rOut,c1*rOut,1,s1*rOut,c1*rIn,1,s1*rIn,c0*rIn,1,s0*rIn);n.push(0,1,0,0,1,0,0,1,0,0,1,0);u.push(0,0,1,0,1,1,0,1);idx.push(o,o+1,o+2,o,o+2,o+3);o+=4;
    p.push(c0*rIn,0,s0*rIn,c1*rIn,0,s1*rIn,c1*rOut,0,s1*rOut,c0*rOut,0,s0*rOut);n.push(0,-1,0,0,-1,0,0,-1,0,0,-1,0);u.push(0,0,1,0,1,1,0,1);idx.push(o,o+1,o+2,o,o+2,o+3);o+=4;}
  return makeMesh(p,n,u,idx);
}
function buildBoardMeshes(w,h,t,r,segs=12){
  const pts=[];for(const [cx,cy,a0,a1] of [[w/2-r,-h/2+r,-90,0],[w/2-r,h/2-r,0,90],[-w/2+r,h/2-r,90,180],[-w/2+r,-h/2+r,180,270]])for(let i=0;i<=segs;i++){const a=(a0+(a1-a0)*i/segs)*Math.PI/180;pts.push([cx+r*Math.cos(a),cy+r*Math.sin(a)]);}
  const tp=[0,0,0],tn=[0,1,0],tu=[0.5,0.5],ti=[],bp=[0,-t,0],bn=[0,-1,0],bu=[0.5,0.5],bi=[],ep=[],en=[],eu=[],ei=[];
  for(const [x,z] of pts){tp.push(x,0,z);tn.push(0,1,0);tu.push((x+w/2)/w,(z+h/2)/h);bp.push(x,-t,z);bn.push(0,-1,0);bu.push((x+w/2)/w,1-(z+h/2)/h);}
  for(let i=0;i<pts.length;i++){const j=(i+1)%pts.length;ti.push(0,1+j,1+i);bi.push(0,1+i,1+j);const [x0,z0]=pts[i],[x1,z1]=pts[j],dx=x1-x0,dz=z1-z0,l=Math.hypot(dx,dz)||1,o=ep.length/3;ep.push(x0,-t,z0,x1,-t,z1,x1,0,z1,x0,0,z0);en.push(dz/l,0,-dx/l,dz/l,0,-dx/l,dz/l,0,-dx/l,dz/l,0,-dx/l);eu.push(0,0,1,0,1,1,0,1);ei.push(o,o+1,o+2,o,o+2,o+3);}
  return {top:makeMesh(tp,tn,tu,ti),bot:makeMesh(bp,bn,bu,bi),edge:makeMesh(ep,en,eu,ei)};
}
function buildQuad(){ return makeMesh([-0.5,0,-0.5,0.5,0,-0.5,0.5,0,0.5,-0.5,0,0.5],[0,1,0,0,1,0,0,1,0,0,1,0],[0,0,1,0,1,1,0,1],[0,2,1,0,3,2]); }
const BOX=buildBox(), CYL=buildCyl(36), HEX=buildCyl(6), QUAD=buildQuad();
const HOLE_TUBE=buildTube(1.48,1.375,28), ANNULAR=buildTube(2.65,1.375,28), UFL_RING=buildTube(1.0,0.65,24);
const BOARD_M=buildBoardMeshes(BW,BH,BT,BR,12), RPI_M=buildBoardMeshes(85,56,1.6,3.0,10);

function makeTex(cnv){
  const t=gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D,t);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false); gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,cnv);
  gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE); return t;
}
function makeLabelTex(bg, fg, lines, sub='', band=false, circle=false, pin1=false){
  const c=document.createElement('canvas'); c.width=1024; c.height=1024; const g=c.getContext('2d');
  g.fillStyle=bg; g.fillRect(0,0,1024,1024);
  if(band){ g.fillStyle='rgba(230,235,240,0.92)'; g.fillRect(0,0,180,1024); }
  if(circle){ g.strokeStyle='rgba(255,255,255,0.28)'; g.lineWidth=12; g.beginPath(); g.arc(512,512,476,0,Math.PI*2); g.stroke(); g.fillStyle='#1b1e23'; g.beginPath(); g.arc(512,512,496,-0.8,0.8); g.closePath(); g.fill(); }
  g.fillStyle=fg; g.textAlign='center'; g.textBaseline='middle';
  const y0=512-(lines.length-1)*104-(sub?42:0);
  lines.forEach((ln,i)=>{ g.font=(i===0?'bold 156px':'bold 126px')+' Consolas,monospace'; g.fillText(ln,512+(band?72:0),y0+i*192); });
  if(sub){ g.font='bold 84px Consolas,monospace'; g.globalAlpha=0.86; g.fillText(sub,512+(band?72:0),y0+lines.length*192+12); g.globalAlpha=1; }
  if(pin1 && !circle && !band){ g.fillStyle='rgba(241,245,249,0.72)'; g.beginPath(); g.arc(124,124,38,0,Math.PI*2); g.fill(); }
  return makeTex(c);
}

function drawCompPads(g, sx, sy, H, layer, flipY){
  for(const c of SPEC.comps){
    const ang = -c.rot * Math.PI / 180;
    const cs = Math.cos(ang), sn = Math.sin(ang);
    for(const p of c.pads){
      const drawIt = c.tht || (c.layer===layer);
      if(!drawIt) continue;
      const dx=p[1], dy=p[2], pw=p[3], ph=p[4];
      const wx_p = c.x + dx*cs - dy*sn;
      const wy_p = c.y + dx*sn + dy*cs;
      const py = flipY ? (H - sy(wy_p)) : sy(wy_p);
      g.save();
      g.translate(sx(wx_p), py);
      g.rotate(flipY ? -ang : ang);
      g.fillStyle = (c.cat==='TestPoint') ? '#e8c24a' : '#d8b44c';
      if(c.cat==='TestPoint' || (c.tht && p[0]!=='1')){
        g.beginPath(); g.arc(0,0,sx(pw/2),0,Math.PI*2); g.fill();
      } else {
        g.fillRect(-sx(pw/2), -sx(ph/2), sx(pw), sx(ph));
      }
      g.restore();
    }
  }
}

function buildPcbTopTex(){
  const maxTex = Math.min(4096, gl.getParameter(gl.MAX_TEXTURE_SIZE) || 2048);
  const W=maxTex, H=Math.round(maxTex*BH/BW);
  const c=document.createElement('canvas'); c.width=W; c.height=H; const g=c.getContext('2d');
  const sx=x=>x/BW*W, sy=y=>y/BH*H;
  g.fillStyle='#083018'; g.fillRect(0,0,W,H);
  // Subtle FR-4 glassweave sheen
  g.strokeStyle='rgba(255,255,255,0.025)'; g.lineWidth=Math.max(1, W/2048);
  for(let i=0;i<W;i+=Math.round(W/256)){g.beginPath();g.moveTo(i,0);g.lineTo(i,H);g.stroke();}
  for(let j=0;j<H;j+=Math.round(W/256)){g.beginPath();g.moveTo(0,j);g.lineTo(W,j);g.stroke();}
  // Unified copper plane subtle highlight
  g.fillStyle='rgba(18,92,48,0.34)'; g.fillRect(sx(0.8),sy(0.8),sx(BW-1.6),sy(BH-1.6));
  // Subtle dark border inset matching Edge.Cuts copper pullback
  g.strokeStyle='rgba(255,255,255,0.08)'; g.lineWidth=sx(0.10); g.strokeRect(sx(0.45),sy(0.45),sx(BW-0.9),sy(BH-0.9));
  // RF CPWG ground flank strip (exposed copper mask opening look)
  g.fillStyle='rgba(38,136,78,0.45)'; g.fillRect(sx(4.8),sy(26.9),sx(7.2),sy(4.0));
  // F.Cu routed traces
  for(const tr of SPEC.traces){
    if(tr.ly!=='F.Cu') continue;
    if(tr.net==='RF_ANT') g.strokeStyle='#39e5a8';
    else if(tr.net==='3V3') g.strokeStyle='#34d399';
    else if(tr.net.includes('VIN')||tr.net.includes('5V')) g.strokeStyle='#c7853e';
    else g.strokeStyle='#2c9c60';
    g.lineWidth=sx(tr.w); g.lineCap='round'; g.lineJoin='round';
    g.beginPath(); tr.pts.forEach((p,i)=>i?g.lineTo(sx(p[0]),sy(p[1])):g.moveTo(sx(p[0]),sy(p[1]))); g.stroke();
  }
  // Real SMD/THT pads under components
  drawCompPads(g, sx, sy, H, 'F.Cu', false);
  // Vias with gold annular ring & dark plated bore
  for(const v of SPEC.vias){ const r=(v[2]||0.6)/2; g.fillStyle='#deb853'; g.beginPath(); g.arc(sx(v[0]),sy(v[1]),sx(r),0,Math.PI*2); g.fill(); g.fillStyle='#081c10'; g.beginPath(); g.arc(sx(v[0]),sy(v[1]),sx(r*0.48),0,Math.PI*2); g.fill(); }
  // Silkscreen zone outlines & non-overlapping labels!
  g.strokeStyle='rgba(248,250,252,0.88)'; g.lineWidth=sx(0.14); g.setLineDash([sx(0.75),sx(0.45)]);
  for(const z of SPEC.zones){
    const [x1,y1,x2,y2]=z.rect; g.strokeRect(sx(x1),sy(y1),sx(x2-x1),sy(y2-y1));
    g.fillStyle='rgba(248,250,252,0.96)';
    g.font=`bold ${Math.round(sx(0.62))}px Segoe UI,sans-serif`;
    if(z.title.startsWith('ZONE A')){
      g.textAlign='right'; g.textBaseline='bottom';
      g.fillText('ZONE A: RPI5 40-PIN, F2/D2, JP1 & 100R', sx(x2-0.5), sy(y2-0.25));
    } else if(z.title.startsWith('ZONE B')){
      g.textAlign='left'; g.textBaseline='top';
      g.fillText(z.title, sx(x1+0.5), sy(y1+0.25));
    } else {
      g.textAlign='left'; g.textBaseline='top';
      g.fillText(z.title, sx(x1+0.5), sy(y1+0.25));
    }
  }
  g.setLineDash([]);
  // Crisp JP1 callout clear of both J6 pins and JP1 blue housing
  g.fillStyle='rgba(8,48,24,0.92)'; g.fillRect(sx(22.9), sy(6.02), sx(5.4), sy(0.68));
  g.fillStyle='#f8fafc'; g.textAlign='center'; g.textBaseline='middle';
  g.font=`bold ${Math.round(sx(0.46))}px Consolas,monospace`;
  g.fillText('JP1: CLOSE=BATT', sx(25.6), sy(6.36));
  // J1 polarity markers
  g.font=`bold ${Math.round(sx(0.82))}px Consolas,monospace`;
  g.fillText('+', sx(53.0), sy(18.0)); g.fillText('−', sx(53.0), sy(22.1));
  // Main board silkscreen title (centered cleanly inside Zone D2 left of TP7/3V3!)
  g.font=`bold ${Math.round(sx(0.72))}px Segoe UI,sans-serif`;
  g.fillText('RTQI RPi5 HAT V4 · UNIFIED GND · 11–24V', sx(15.2), sy(54.05));
  // Test pad silkscreen labels
  g.font=`bold ${Math.round(sx(0.60))}px Consolas,monospace`; g.fillStyle='#fef08a';
  for(const c of SPEC.comps){ if(c.cat==='TestPoint') g.fillText(c.tp_label, sx(c.x), sy(c.y+1.28)); }
  // Clean component reference silkscreen
  g.fillStyle='rgba(248,250,252,0.92)'; g.font=`bold ${Math.round(sx(0.54))}px Consolas,monospace`;
  for(const c of SPEC.comps){ if(['J1','D1','D2','D_5V','Q1','U2','U3','U4','U5','L2','C_BULK','J_RF'].includes(c.ref)) g.fillText(c.ref, sx(c.x), sy(c.y-c.h/2-0.58)); }
  // FPC cutout silkscreen outline
  g.strokeStyle='#e2e8f0'; g.lineWidth=sx(0.18); g.strokeRect(sx(SLOT[0]-0.18),sy(SLOT[1]-0.18),sx(SLOT[2]+0.36),sy(SLOT[3]+0.36));
  return makeTex(c);
}

function buildPcbBotTex(){
  const maxTex = Math.min(4096, gl.getParameter(gl.MAX_TEXTURE_SIZE) || 2048);
  const W=maxTex, H=Math.round(maxTex*BH/BW);
  const c=document.createElement('canvas'); c.width=W; c.height=H; const g=c.getContext('2d');
  const sx=x=>x/BW*W, sy=y=>y/BH*H;
  g.fillStyle='#093219'; g.fillRect(0,0,W,H);
  g.strokeStyle='rgba(255,255,255,0.020)'; g.lineWidth=Math.max(1, W/2048);
  for(let i=0;i<W;i+=Math.round(W/256)){g.beginPath();g.moveTo(i,0);g.lineTo(i,H);g.stroke();}
  for(let j=0;j<H;j+=Math.round(W/256)){g.beginPath();g.moveTo(0,j);g.lineTo(W,j);g.stroke();}
  g.fillStyle='rgba(20,96,48,0.34)'; g.fillRect(sx(0.8),sy(0.8),sx(BW-1.6),sy(BH-1.6));
  // Soft copper traces under silkscreen for maximum readability
  for(const tr of SPEC.traces){
    if(tr.ly!=='B.Cu') continue;
    g.strokeStyle = tr.net.includes('5V') ? 'rgba(224,154,104,0.36)' : (tr.net.includes('VIN') ? 'rgba(205,130,85,0.36)' : 'rgba(63,181,216,0.36)');
    g.lineWidth=sx(tr.w); g.lineCap='round'; g.lineJoin='round';
    g.beginPath(); tr.pts.forEach((p,i)=>i?g.lineTo(sx(p[0]),H-sy(p[1])):g.moveTo(sx(p[0]),H-sy(p[1]))); g.stroke();
  }
  drawCompPads(g, sx, sy, H, 'B.Cu', true);
  for(const v of SPEC.vias){ const r=(v[2]||0.6)/2; g.fillStyle='rgba(218,180,82,0.72)'; g.beginPath(); g.arc(sx(v[0]),H-sy(v[1]),sx(r),0,Math.PI*2); g.fill(); g.fillStyle='#081c10'; g.beginPath(); g.arc(sx(v[0]),H-sy(v[1]),sx(r*0.48),0,Math.PI*2); g.fill(); }
  // Clean translucent dark solder-mask legend plate so silkscreen is 100% crisp with ZERO via interference!
  const px0=sx(11.0), py0=H*0.365, pw=sx(43.0), ph=H*0.335;
  g.fillStyle='rgba(8,40,21,0.82)'; g.beginPath(); g.roundRect(px0, py0, pw, ph, sx(1.2)); g.fill();
  g.strokeStyle='rgba(248,250,252,0.38)'; g.lineWidth=sx(0.14); g.stroke();
  g.fillStyle='#f8fafc'; g.textAlign='center'; g.textBaseline='middle';
  g.font=`bold ${Math.round(sx(1.55))}px Segoe UI,sans-serif`;
  g.fillText('RTQI RPi5 HAT V4 · 2-LAYER (B.Cu)', sx(32.5), H*0.415);
  g.font=`bold ${Math.round(sx(0.95))}px Consolas,monospace`; g.fillStyle='#86efac';
  g.fillText('SINGLE UNIFIED GND PLANE · NO ISOLATION MOAT', sx(32.5), H*0.478);
  g.fillStyle='#e2e8f0';
  g.fillText('MODE A (USB-C → HAT): JP1 = OPEN', sx(32.5), H*0.540);
  g.fillStyle='#fde68a';
  g.fillText('MODE B (BATT 5.1V → RPi5): JP1 = CLOSED (NO USB-C!)', sx(32.5), H*0.592);
  g.fillStyle='#cbd5e1'; g.font=`bold ${Math.round(sx(0.86))}px Consolas,monospace`;
  g.fillText('1 oz Cu · LF-HASL · 50.24Ω CPWG (W=0.95, S=0.25) · 44/44 NETS', sx(32.5), H*0.648);
  // Header legend strip
  g.fillStyle='rgba(8,40,21,0.82)'; g.beginPath(); g.roundRect(sx(15.5), H*0.790, sx(34.0), H*0.056, sx(0.6)); g.fill();
  g.fillStyle='#f8fafc'; g.font=`bold ${Math.round(sx(0.90))}px Consolas,monospace`;
  g.fillText('J6 2×20 RPi5 STACKING HEADER (20 mm STANDOFFS)', sx(32.5), H*0.818);
  // FPC slot crisp outline
  g.strokeStyle='#e2e8f0'; g.lineWidth=sx(0.18); g.strokeRect(sx(SLOT[0]-0.18), H-sy(SLOT[1]+SLOT[3])-sx(0.18), sx(SLOT[2]+0.36), sx(SLOT[3]+0.36));
  return makeTex(c);
}

const TEX_TOP = buildPcbTopTex(), TEX_BOT = buildPcbBotTex();
const LBL = {
  U4: makeLabelTex('#b9bec4','#111827',['u-blox','NEO-F10N'],'01B · L1/L5',false,false,true),
  U2: makeLabelTex('#1b1d22','#e2e8f0',['DIODES','AP64501'],'5.1V 5A',false,false,true),
  U3: makeLabelTex('#1b1d22','#e2e8f0',['AP2112K','3.3V'],'',false,false,true),
  U5: makeLabelTex('#1b1d22','#e2e8f0',['ISM330','DHCX'],'',false,false,true),
  Q1: makeLabelTex('#1b1d22','#e2e8f0',['AOD409','-60V P'],'',false,false,true),
  L2: makeLabelTex('#4c5158','#f1f5f9',['4R7','FXL0630']),
  C_BULK: makeLabelTex('#dde1e7','#111827',['47','63V'],'FK',false,true),
  D1: makeLabelTex('#1b1d22','#f1f5f9',['SMCJ','26CA'],'',true),
  D2: makeLabelTex('#1b1d22','#f1f5f9',['SMBJ','5.0A'],'',true),
  D_5V: makeLabelTex('#1b1d22','#f1f5f9',['SMBJ','5.0A'],'',true),
  F1: makeLabelTex('#f1f5f9','#0f172a',['LF','6.3A']),
  F2: makeLabelTex('#f1f5f9','#0f172a',['LF','5A']),
};

const SH_SZ=4096;
const shTex=gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D,shTex);
gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT24,SH_SZ,SH_SZ,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
const shFbo=gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER,shFbo);
gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,shTex,0);
gl.bindFramebuffer(gl.FRAMEBUFFER,null);

const items=[];
function add(mesh, tx,ty,tz, ry, sx,sy,sz, col, metal, rough, tex=null, cutPcb=0, alpha=1, emit=0){ items.push({mesh, model:M4.trs(tx,ty,tz,ry,sx,sy,sz), col, metal, rough, tex, cutPcb, alpha, emit}); }
const wx=kx=>kx-CX, wz=ky=>ky-CZ;

add(BOARD_M.top, 0,0,0, 0, 1,1,1, [0.06,0.28,0.14], 0.04, 0.42, TEX_TOP, 1);
add(BOARD_M.bot, 0,0,0, 0, 1,1,1, [0.06,0.28,0.14], 0.04, 0.42, TEX_BOT, 1);
add(BOARD_M.edge,0,0,0, 0, 1,1,1, [0.68,0.62,0.36], 0.02, 0.72);
// Real interior FR-4 milled cavity walls around CSI/PCIe FPC slot
add(BOX, wx(SLOT[0]+SLOT[2]/2), -BT, wz(SLOT[1]),         0, SLOT[2], BT, 0.14, [0.56,0.50,0.28], 0.02, 0.78);
add(BOX, wx(SLOT[0]+SLOT[2]/2), -BT, wz(SLOT[1]+SLOT[3]), 0, SLOT[2], BT, 0.14, [0.56,0.50,0.28], 0.02, 0.78);
add(BOX, wx(SLOT[0]),           -BT, wz(SLOT[1]+SLOT[3]/2), 0, 0.14, BT, SLOT[3], [0.56,0.50,0.28], 0.02, 0.78);
add(BOX, wx(SLOT[0]+SLOT[2]),   -BT, wz(SLOT[1]+SLOT[3]/2), 0, 0.14, BT, SLOT[3], [0.56,0.50,0.28], 0.02, 0.78);
for(const [hx,hy] of HOLES){
  add(ANNULAR, wx(hx), 0.005, wz(hy), 0, 1,0.04,1, [0.95,0.77,0.28], 0.96, 0.20);
  add(ANNULAR, wx(hx), -BT-0.03, wz(hy), 0, 1,0.04,1, [0.95,0.77,0.28], 0.96, 0.20);
  add(HOLE_TUBE, wx(hx), -BT, wz(hy), 0, 1,BT,1, [0.95,0.77,0.28], 0.96, 0.22);
}

for(const c of SPEC.comps){
  const x=wx(c.x), z=wz(c.y), ry=c.rot*Math.PI/180;
  if(c.cat==='TestPoint'){ add(CYL, x, 0.008, z, 0, 1.50, 0.06, 1.50, [0.95,0.78,0.26], 0.96, 0.18); }
  else if(c.ref==='U4'){
    add(BOX, x,0,z, 0, 12.2,0.75,16.0, [0.08,0.38,0.20], 0.05, 0.42);
    for(let k=-5;k<=6;k++){ add(BOX, x-6.05,0,z+(k-0.5)*1.1, 0, 0.65,0.58,0.65, [0.95,0.78,0.28], 0.96, 0.20); add(BOX, x+6.05,0,z+(k-0.5)*1.1, 0, 0.65,0.58,0.65, [0.95,0.78,0.28], 0.96, 0.20); }
    add(BOX, x,0.75,z, 0, 10.8,1.55,13.8, [0.76,0.79,0.83], 0.90, 0.28);
    add(QUAD, x,2.31,z, 0, 10.6,1,13.6, [0.80,0.82,0.85], 0.85, 0.28, LBL.U4);
  } else if(c.ref==='J1'){
    add(BOX, x,0,z, 0, 9.8,3.2,c.h, [0.06,0.55,0.26], 0.03, 0.36);
    add(BOX, x-1.5,3.2,z, 0, 6.8,6.8,c.h, [0.06,0.55,0.26], 0.03, 0.36);
    add(BOX, x+2.4,7.2,z, 0, 5.0,2.8,c.h, [0.06,0.55,0.26], 0.03, 0.36);
    for(let k=0;k<2;k++){ const dz=z+(k-0.5)*5.08; add(BOX, x+3.1,2.4,dz, 0, 3.8,4.6,3.8, [0.04,0.05,0.07], 0.05, 0.90); add(BOX, x+2.2,2.7,dz, 0, 2.2,0.9,3.2, [0.84,0.68,0.26], 0.92, 0.26); add(CYL, x-1.5,9.9,dz, 0, 3.4,0.55,3.4, [0.85,0.87,0.90], 0.95, 0.20); add(BOX, x-1.5,10.36,dz, 0, 0.45,0.20,3.1, [0.15,0.17,0.20], 0.4, 0.7); add(CYL, x,-BT-2.8,dz, 0, 1.1,2.8,1.1, [0.95,0.77,0.28], 0.95, 0.22); }
  } else if(c.ref==='C_BULK'){
    add(BOX, x,0,z, 0, 6.6,0.75,6.6, [0.11,0.12,0.14], 0.03, 0.56); add(BOX, x-2.6,0,z, 0, 1.9,0.25,1.2, [0.84,0.86,0.89], 0.94, 0.22); add(BOX, x+2.6,0,z, 0, 1.9,0.25,1.2, [0.84,0.86,0.89], 0.94, 0.22);
    add(CYL, x,0.75,z, 0, 6.24,6.95,6.24, [0.86,0.88,0.91], 0.94, 0.22); add(CYL, x,7.71,z, 0, 6.08,0.04,6.08, [0.88,0.90,0.92], 0.88, 0.26, LBL.C_BULK);
  } else if(c.ref==='Q1'){
    add(BOX, x,0.10,z, 0, 6.5,2.20,5.8, [0.10,0.10,0.12], 0.05, 0.46);
    add(QUAD, x,2.31,z, 0, 6.1,1,5.4, [0.10,0.10,0.12], 0.05, 0.46, LBL.Q1);
    add(BOX, x,0,z-3.0, 0, 5.4,0.45,1.2, [0.85,0.87,0.90], 0.95, 0.20);
    add(BOX, x-2.28,0,z+3.2, 0, 0.85,0.45,1.6, [0.85,0.87,0.90], 0.95, 0.20);
    add(BOX, x+2.28,0,z+3.2, 0, 0.85,0.45,1.6, [0.85,0.87,0.90], 0.95, 0.20);
  } else if(c.ref==='U2'){
    add(BOX, x,0.12,z, 0, 4.9,1.48,3.9, [0.10,0.10,0.12], 0.05, 0.46);
    add(QUAD, x,1.61,z, 0, 4.6,1,3.6, [0.11,0.11,0.13], 0.05, 0.46, LBL.U2);
    for(let k=0;k<4;k++){ const px=x-1.905+k*1.27; add(BOX, px,0,z-2.45, 0, 0.46,0.22,1.2, [0.85,0.87,0.90], 0.95, 0.20); add(BOX, px,0,z+2.45, 0, 0.46,0.22,1.2, [0.85,0.87,0.90], 0.95, 0.20); }
  } else if(c.ref==='L2'){
    add(BOX, x,0,z, 0, 7.0,3.0,6.6, [0.30,0.32,0.36], 0.22, 0.58);
    add(QUAD, x,3.02,z, 0, 6.5,1,6.0, [0.30,0.32,0.36], 0.20, 0.58, LBL.L2);
    add(BOX, x-3.3,0,z, 0, 0.65,1.8,3.0, [0.84,0.86,0.89], 0.94, 0.22); add(BOX, x+3.3,0,z, 0, 0.65,1.8,3.0, [0.84,0.86,0.89], 0.94, 0.22);
  } else if(c.ref==='J6'){
    add(BOX, x,-BT-12.0,z, 0, 50.8,12.0,5.08, [0.11,0.12,0.14], 0.03, 0.56);
    for(let col=0;col<20;col++){ const px=x-24.13+col*2.54; for(const dz of [-1.27,1.27]){ add(BOX, px,-BT-12.02,z+dz, 0, 0.86,0.14,0.86, [0.95,0.78,0.28], 0.96, 0.20); add(BOX, px,0,z+dz, 0, 0.64,1.9,0.64, [0.95,0.78,0.28], 0.96, 0.20); add(CYL, px,0,z+dz, 0, 1.35,0.42,1.35, [0.86,0.88,0.90], 0.94, 0.22); } }
  } else if(c.ref==='JP1'){
    add(BOX, x,0,z, 0, c.w,2.54,c.h, [0.10,0.36,0.80], 0.04, 0.46);
    for(const p of c.pads) add(BOX, x+p[1],2.54,z+p[2], 0, 0.64,5.8,0.64, [0.95,0.78,0.28], 0.96, 0.20);
  } else if(c.ref==='J_RF'){
    add(BOX, x,0,z, 0, 2.6,0.45,2.6, [0.92,0.91,0.88], 0.04, 0.40); add(UFL_RING, x,0.45,z, 0, 1,0.82,1, [0.95,0.78,0.28], 0.96, 0.20); add(CYL, x,0.45,z, 0, 0.48,0.80,0.48, [0.95,0.78,0.28], 0.96, 0.20);
  } else if(c.ref==='F1'||c.ref==='F2'){
    add(BOX, x,0,z, 0, 4.3,2.6,2.65, [0.92,0.91,0.88], 0.04, 0.38); add(QUAD, x,2.62,z, 0, 4.1,1,2.5, [0.92,0.91,0.88], 0.04, 0.38, LBL[c.ref]);
    add(BOX, x-2.55,0,z, 0, 1.15,2.66,2.72, [0.85,0.87,0.90], 0.95, 0.20); add(BOX, x+2.55,0,z, 0, 1.15,2.66,2.72, [0.85,0.87,0.90], 0.95, 0.20);
  } else if(['D1','D2','D_5V'].includes(c.ref)){
    add(BOX, x,0.08,z, 0, c.w*0.82,c.z_h,c.h*0.94, [0.10,0.10,0.12], 0.05, 0.46); add(QUAD, x,c.z_h+0.09,z, 0, c.w*0.78,1,c.h*0.90, [0.10,0.10,0.12], 0.05, 0.46, LBL[c.ref]);
    for(const sg of [-1,1]) add(BOX, x+sg*c.w*0.46,0,z, 0, 0.85,0.65,c.h*0.58, [0.85,0.87,0.90], 0.95, 0.20);
  } else if(c.ref==='U3'||c.ref==='U5'){
    add(BOX, x,0.05,z, 0, c.w,c.z_h,c.h, [0.11,0.11,0.13], 0.06, 0.44); add(QUAD, x,c.z_h+0.06,z, 0, c.w*0.92,1,c.h*0.92, [0.11,0.11,0.13], 0.06, 0.44, LBL[c.ref]);
  } else if(c.cat==='LED'){
    const lc=c.mat==='led_orange'?[0.99,0.52,0.08]:[0.14,0.90,0.34];
    add(BOX, x-0.62,0,z, ry, 0.36,0.24,0.80, [0.85,0.87,0.90], 0.94, 0.22); add(BOX, x+0.62,0,z, ry, 0.36,0.24,0.80, [0.85,0.87,0.90], 0.94, 0.22); add(BOX, x,0.12,z, ry, 0.96,0.48,0.78, lc, 0.08, 0.14, null, 0, 1, 0.25);
  } else if(c.ref.startsWith('C_')){
    add(BOX, x,0,z, ry, c.w*0.70,c.z_h,c.h, [0.72,0.49,0.26], 0.06, 0.34);
    const off=c.w*0.42, cs=Math.cos(ry), sn=Math.sin(ry);
    for(const sg of [-1,1]) add(BOX, x+sg*off*cs,0,z-sg*off*sn, ry, c.w*0.20,c.z_h*1.02,c.h*1.03, [0.85,0.87,0.90], 0.94, 0.22);
  } else if(c.ref.startsWith('R_')||c.ref==='L1'||c.ref==='D_RF'){
    add(BOX, x,0,z, ry, c.w*0.70,c.z_h,c.h, c.ref==='L1'?[0.72,0.49,0.26]:[0.14,0.15,0.18], 0.06, 0.44);
    const off=c.w*0.42, cs=Math.cos(ry), sn=Math.sin(ry);
    for(const sg of [-1,1]) add(BOX, x+sg*off*cs,0,z-sg*off*sn, ry, c.w*0.20,c.z_h*1.02,c.h*1.03, [0.85,0.87,0.90], 0.94, 0.22);
  } else { add(BOX, x,0.04,z, ry, c.w,c.z_h,c.h, [0.12,0.12,0.14], 0.06, 0.48); }
}

// 3D RPi5 + Active Cooler (with blower fan hub/blades) + detailed USB/ETH ports + 20mm Standoffs
const stackItems=[];
function sAdd(mesh, tx,ty,tz, ry, sx,sy,sz, col, metal, rough, alpha=1){ stackItems.push({mesh, model:M4.trs(tx,ty,tz,ry,sx,sy,sz), col, metal, rough, tex:null, cutPcb:0, alpha, emit:0}); }
const Z_RPI = -BT - 20.0;
sAdd(RPI_M.top, 10.0,Z_RPI,0, 0, 1,1,1, [0.09,0.44,0.22], 0.05, 0.40);
sAdd(RPI_M.bot, 10.0,Z_RPI,0, 0, 1,1,1, [0.09,0.44,0.22], 0.05, 0.40);
sAdd(RPI_M.edge,10.0,Z_RPI,0, 0, 1,1,1, [0.68,0.62,0.36], 0.02, 0.72);
// Active Cooler body + anodized fins + blower fan ring
sAdd(BOX, 3.0, Z_RPI, 0, 0, 39.0, 11.2, 34.0, [0.60,0.63,0.68], 0.88, 0.30);
for(let k=-6;k<=6;k++) sAdd(BOX, 3.0+k*2.9, Z_RPI+11.2, 0, 0, 1.2, 1.8, 33.5, [0.76,0.79,0.84], 0.92, 0.24);
sAdd(CYL, -9.5, Z_RPI+12.2, 0.0, 0, 17.5, 0.9, 17.5, [0.16,0.18,0.21], 0.15, 0.50);
sAdd(CYL, -9.5, Z_RPI+12.8, 0.0, 0, 5.2, 0.5, 5.2, [0.36,0.39,0.43], 0.60, 0.35);
// Detailed USB 2.0 / USB 3.0 / GbE shields with dark port cavities
sAdd(BOX, 42.5, Z_RPI, -14.5, 0, 16.0, 15.6, 13.8, [0.74,0.77,0.82], 0.92, 0.26);
sAdd(BOX, 50.3, Z_RPI+2.0, -14.5, 0, 0.55, 5.0, 11.6, [0.06,0.07,0.09], 0.05, 0.90);
sAdd(BOX, 50.3, Z_RPI+8.8, -14.5, 0, 0.55, 5.0, 11.6, [0.06,0.07,0.09], 0.05, 0.90);
sAdd(BOX, 42.5, Z_RPI,   2.0, 0, 16.0, 15.6, 13.8, [0.74,0.77,0.82], 0.92, 0.26);
sAdd(BOX, 50.3, Z_RPI+2.0,   2.0, 0, 0.55, 5.0, 11.6, [0.06,0.07,0.09], 0.05, 0.90);
sAdd(BOX, 50.3, Z_RPI+8.8,   2.0, 0, 0.55, 5.0, 11.6, [0.06,0.07,0.09], 0.05, 0.90);
sAdd(BOX, 50.6, Z_RPI+3.5,   2.0, 0, 0.45, 1.4, 10.6, [0.10,0.44,0.92], 0.05, 0.40);
sAdd(BOX, 50.6, Z_RPI+10.3,  2.0, 0, 0.45, 1.4, 10.6, [0.10,0.44,0.92], 0.05, 0.40);
sAdd(BOX, 43.0, Z_RPI,  17.5, 0, 21.0, 13.8, 16.0, [0.78,0.80,0.85], 0.92, 0.24);
sAdd(BOX, 53.3, Z_RPI+2.6,  17.5, 0, 0.55, 9.6, 12.6, [0.05,0.06,0.08], 0.05, 0.92);
// Side USB-C & micro-HDMI ports on south RPi5 edge
sAdd(BOX, -20.5, Z_RPI, 26.2, 0, 9.0, 3.2, 6.2, [0.78,0.80,0.84], 0.92, 0.25);
sAdd(BOX,  -7.5, Z_RPI, 26.5, 0, 6.5, 3.0, 5.4, [0.78,0.80,0.84], 0.92, 0.25);
sAdd(BOX,   6.0, Z_RPI, 26.5, 0, 6.5, 3.0, 5.4, [0.78,0.80,0.84], 0.92, 0.25);
// 20 mm M2.5 brass hex standoffs + end collars
for(const [hx,hy] of HOLES){
  sAdd(HEX, wx(hx), Z_RPI, wz(hy), 0.3, 4.8, 20.0, 4.8, [0.85,0.68,0.24], 0.94, 0.22);
  sAdd(HEX, wx(hx), Z_RPI, wz(hy), 0.3, 5.4, 0.8, 5.4, [0.90,0.74,0.30], 0.95, 0.20);
  sAdd(HEX, wx(hx), -BT-0.8, wz(hy), 0.3, 5.4, 0.8, 5.4, [0.90,0.74,0.30], 0.95, 0.20);
}

let yaw=-0.50, pitch=0.72, dist=118, tgt=[0,0.8,0], fov=0.62;
function setPreset(p){
  showStack=(p==='side');
  if(p==='iso')     { yaw=-0.46; pitch=0.68; dist=114; tgt=[0,1.0,0.5]; }
  if(p==='top')     { yaw=0.00;  pitch=0.015;dist=106; tgt=[0,0,0]; }
  if(p==='bottom')  { yaw=0.00;  pitch=3.125;dist=106; tgt=[0,-BT,0]; }
  if(p==='side')    { yaw=0.22;  pitch=1.34; dist=148; tgt=[10,-8.5,0]; }
  if(p==='closeup') { yaw=0.38;  pitch=0.72; dist=58;  tgt=[8.5,1.8,6.5]; }
  if(p==='power')   { yaw=0.50;  pitch=0.76; dist=58;  tgt=[16,2.0,4]; }
  if(p==='gnss')    { yaw=-0.62; pitch=0.72; dist=54;  tgt=[-16,1.5,-2]; }
  syncBtns(); render();
}
function toggleTheme(){ darkBg=!darkBg; document.body.classList.toggle('dark',darkBg); syncBtns(); render(); }
function toggleStack(){ showStack=!showStack; syncBtns(); render(); }
function syncBtns(){ document.getElementById('btn-theme').classList.toggle('active',darkBg); document.getElementById('btn-stack').classList.toggle('active',showStack); }
function project(pt, MVP){ const [x,y,z]=pt; const cx=MVP[0]*x+MVP[4]*y+MVP[8]*z+MVP[12],cy=MVP[1]*x+MVP[5]*y+MVP[9]*z+MVP[13],cw=MVP[3]*x+MVP[7]*y+MVP[11]*z+MVP[15]; return [(cx/cw*0.5+0.5)*canvas.clientWidth,(0.5-cy/cw*0.5)*canvas.clientHeight]; }

function render(){
  const dpr=window.devicePixelRatio||1, cw=Math.max(1,canvas.clientWidth), ch=Math.max(1,canvas.clientHeight);
  if(canvas.width!==Math.round(cw*dpr)||canvas.height!==Math.round(ch*dpr)){ canvas.width=Math.round(cw*dpr); canvas.height=Math.round(ch*dpr); }
  const ex=tgt[0]+dist*Math.sin(pitch)*Math.sin(yaw), ey=tgt[1]+dist*Math.cos(pitch), ez=tgt[2]+dist*Math.sin(pitch)*Math.cos(yaw);
  const up=Math.abs(Math.cos(pitch))>0.995?(pitch>1.5?[0,0,1]:[0,0,-1]):[0,1,0], botMode=pitch>Math.PI*0.65;
  const lightVP=M4.mul(M4.ortho(-68,68,-68,68,20,240), M4.lookAt([55,105,40],[0,0,0],[0,1,0]));
  const drawList=showStack?items.concat(stackItems):items;

  gl.bindFramebuffer(gl.FRAMEBUFFER,shFbo); gl.viewport(0,0,SH_SZ,SH_SZ); gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.useProgram(sProg); gl.uniformMatrix4fv(gl.getUniformLocation(sProg,'uLightVP'),false,lightVP);
  for(const it of drawList){ gl.uniformMatrix4fv(gl.getUniformLocation(sProg,'uModel'),false,it.model); gl.bindVertexArray(it.mesh.vao); gl.drawElements(gl.TRIANGLES,it.mesh.count,gl.UNSIGNED_INT,0); }
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);

  gl.viewport(0,0,canvas.width,canvas.height);
  const bg=darkBg?[0.07,0.09,0.13]:[0.955,0.963,0.975];
  gl.clearColor(bg[0],bg[1],bg[2],1.0); gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
  gl.useProgram(prog);
  const VP=M4.mul(M4.persp(fov,canvas.width/canvas.height,0.5,600), M4.lookAt([ex,ey,ez],tgt,up));
  gl.uniform3f(gl.getUniformLocation(prog,'uCamPos'),ex,ey,ez);
  gl.uniformMatrix4fv(gl.getUniformLocation(prog,'uLightVP'),false,lightVP);
  gl.uniform1f(gl.getUniformLocation(prog,'uBotLight'),botMode?1.0:0.0);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D,shTex); gl.uniform1i(gl.getUniformLocation(prog,'uShadowMap'),1);
  if(!botMode){
    const fy=showStack?Z_RPI-0.06:-BT-0.12;
    gl.uniformMatrix4fv(gl.getUniformLocation(prog,'uModel'),false,M4.trs(0,fy,0,0,340,1,340));
    gl.uniformMatrix4fv(gl.getUniformLocation(prog,'uMVP'),false,M4.mul(VP,M4.trs(0,fy,0,0,340,1,340)));
    gl.uniformMatrix3fv(gl.getUniformLocation(prog,'uNrmMat'),false,new Float32Array([1,0,0,0,1,0,0,0,1]));
    gl.uniform1f(gl.getUniformLocation(prog,'uShadowOnly'),1.0); gl.uniform1f(gl.getUniformLocation(prog,'uCutPcb'),0.0);
    gl.bindVertexArray(QUAD.vao); gl.drawElements(gl.TRIANGLES,QUAD.count,gl.UNSIGNED_INT,0); gl.uniform1f(gl.getUniformLocation(prog,'uShadowOnly'),0.0);
  }
  for(const it of drawList){
    const m=it.model;
    gl.uniformMatrix4fv(gl.getUniformLocation(prog,'uModel'),false,m); gl.uniformMatrix4fv(gl.getUniformLocation(prog,'uMVP'),false,M4.mul(VP,m));
    gl.uniformMatrix3fv(gl.getUniformLocation(prog,'uNrmMat'),false,new Float32Array([m[0],m[1],m[2],m[4],m[5],m[6],m[8],m[9],m[10]]));
    gl.uniform3fv(gl.getUniformLocation(prog,'uBaseCol'),it.col); gl.uniform1f(gl.getUniformLocation(prog,'uMetal'),it.metal); gl.uniform1f(gl.getUniformLocation(prog,'uRough'),it.rough);
    gl.uniform1f(gl.getUniformLocation(prog,'uAlpha'),it.alpha); gl.uniform1f(gl.getUniformLocation(prog,'uEmit'),it.emit); gl.uniform1f(gl.getUniformLocation(prog,'uCutPcb'),it.cutPcb);
    if(it.tex){ gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D,it.tex); gl.uniform1i(gl.getUniformLocation(prog,'uTex'),0); gl.uniform1f(gl.getUniformLocation(prog,'uUseTex'),1.0); } else gl.uniform1f(gl.getUniformLocation(prog,'uUseTex'),0.0);
    gl.bindVertexArray(it.mesh.vao); gl.drawElements(gl.TRIANGLES,it.mesh.count,gl.UNSIGNED_INT,0);
  }
  const sl=document.getElementById('stack-labels');
  const ssvg=document.getElementById('stack-svg');
  if(showStack){
    sl.style.display='block'; ssvg.style.display='block';
    const cw=canvas.clientWidth, ch=canvas.clientHeight;
    ssvg.setAttribute('viewBox',`0 0 ${cw} ${ch}`);
    const defs=[
      ['J1 Green Terminal (10.0 mm)',    [26.1, 10.2, -8.4],  [cw*0.66, ch*0.11], ''],
      ['C_BULK 47µF / 63V (7.7 mm)',     [26.1,  7.7,  1.2],  [cw*0.80, ch*0.18], ''],
      ['L2 4.7µH FXL0630 (3.0 mm)',      [20.5,  3.1, 11.2],  [cw*0.69, ch*0.26], ''],
      ['NEO-F10N L1/L5 GNSS',            [-14.5, 2.3, -3.5],  [cw*0.26, ch*0.18], ''],
      ['+7.0 mm Air (Active Cooler)',    [ 3.0, -5.0,  2.0],  [cw*0.44, ch*0.44], 'accent'],
      ['RPi5 Active Cooler (13.0 mm)',   [ 2.0,-14.0, 14.0],  [cw*0.38, ch*0.58], ''],
      ['USB / GbE Fully Clear (No Wing)',[46.0, -8.0,  2.0],  [cw*0.81, ch*0.38], 'accent'],
      ['20 mm M2.5 Brass Standoffs',     [29.0,-13.0,-24.5],  [cw*0.63, ch*0.53], ''],
      ['Raspberry Pi 5 PCB (85×56 mm)',  [-4.0, Z_RPI, 26.5], [cw*0.34, ch*0.79], ''],
    ];
    let svgHtml='', lblHtml='';
    for(const [txt,pt,lxy,cls] of defs){
      const [ax,ay]=project(pt,VP);
      const col=cls==='accent'?'#0284c7':'#334155';
      svgHtml+=`<line x1="${ax.toFixed(1)}" y1="${ay.toFixed(1)}" x2="${lxy[0].toFixed(1)}" y2="${lxy[1].toFixed(1)}" stroke="${col}" stroke-width="2" stroke-opacity="0.82" stroke-dasharray="5,4"/>`;
      svgHtml+=`<circle cx="${ax.toFixed(1)}" cy="${ay.toFixed(1)}" r="4.5" fill="${col}" stroke="#fff" stroke-width="1.5"/>`;
      lblHtml+=`<div class="slabel ${cls}" style="left:${lxy[0].toFixed(1)}px;top:${lxy[1].toFixed(1)}px">${txt}</div>`;
    }
    ssvg.innerHTML=svgHtml;
    sl.innerHTML=lblHtml;
  } else { sl.style.display='none'; ssvg.style.display='none'; }
}

let drag=false,lx=0,ly=0;
canvas.onmousedown=e=>{drag=true;lx=e.clientX;ly=e.clientY;};
window.onmouseup=()=>{drag=false;};
window.onmousemove=e=>{if(!drag)return;yaw-=(e.clientX-lx)*0.007;pitch=Math.max(0.015,Math.min(3.125,pitch-(e.clientY-ly)*0.007));lx=e.clientX;ly=e.clientY;render();};
canvas.onwheel=e=>{dist=Math.max(24,Math.min(300,dist+e.deltaY*0.10));render();};
window.onresize=render;
if(params.get('view')) setPreset(params.get('view')); else { syncBtns(); render(); }
window.__RTQI_READY=true;
</script>
</body>
</html>
"""


def write_viewer(comps: list[Component], out_path: Path) -> None:
    routed = _load_routed()
    if routed is not None:
        traces = [{"net": s["net"], "ly": s["ly"], "w": s["w"], "pts": [[s["x1"], s["y1"]], [s["x2"], s["y2"]]]} for s in routed["segments"]]
        vias = [[v["x"], v["y"], v["d"]] for v in routed["vias"]]
    else:
        traces = [{"net": n, "ly": l, "w": w, "pts": pts} for n, l, w, pts in CRITICAL_TRACES]
        vias = [[vx, vy, 0.60] for vx, vy, _ in RF_STITCHING_VIAS]
    spec = {
        "bw": BOARD_W, "bh": BOARD_H, "bt": BOARD_T, "br": BOARD_R,
        "holes": [[hx, hy] for hx, hy, _ in MOUNTING_HOLES],
        "slot": list(FPC_SLOT),
        "zones": [{"rect": list(z["rect"]), "title": z["title"]} for z in ZONES.values()],
        "traces": traces,
        "vias": vias,
        "comps": [
            {"ref": c.ref, "cat": c.category, "layer": c.layer, "tht": c.tht, "x": c.x, "y": c.y, "rot": c.rot, "w": c.w, "h": c.h, "z_h": c.z_h,
             "mat": c.mat, "tp_label": c.tp_label, "pads": [[p[0], p[1], p[2], p[3], p[4]] for p in c.pads]}
            for c in comps
        ],
    }
    out_path.write_text(HTML_TEMPLATE.replace("__SPEC_JSON__", json.dumps(spec, separators=(",", ":"))), encoding="utf-8")


def capture_views_selenium(viewer_path: Path) -> None:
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
        ("iso",     2560, 1706, PREV / "RTQI_RPi5_V4_3D_Isometric.png"),
        ("top",     2560, 1920, PREV / "RTQI_RPi5_V4_3D_Top.png"),
        ("bottom",  2560, 1920, PREV / "RTQI_RPi5_V4_3D_Bottom.png"),
        ("side",    2560, 1440, PREV / "RTQI_RPi5_V4_3D_Side_Clearance.png"),
        ("closeup", 2560, 1600, PREV / "RTQI_RPi5_V4_3D_CloseUp.png"),
    ]
    base_url = viewer_path.resolve().as_uri()
    try:
        for view, w, h, out_png in jobs:
            driver.set_window_size(w, h)
            driver.get(f"{base_url}?view={view}&bg=light&hud=0")
            for _ in range(60):
                if driver.execute_script("return window.__RTQI_READY === true;"):
                    break
                time.sleep(0.1)
            time.sleep(0.75)
            driver.save_screenshot(str(out_png))
            print(f"Captured {out_png.name} ({w}x{h})")
    finally:
        driver.quit()


def main() -> None:
    t0 = time.time()
    comps = build_components()
    mb, bv, bf = build_realistic_cad(comps)
    merged = mb.merge()
    write_stl_bare(bv, bf, ASM / "RTQI_RPi5_V4_Bare.stl")
    write_obj_mtl(merged, ASM / "RTQI_RPi5_V4.obj", ASM / "RTQI_RPi5_V4.mtl")
    write_glb(merged, ASM / "RTQI_RPi5_V4.glb")
    write_viewer(comps, VIEWER)
    capture_views_selenium(VIEWER)
    print(f"ALL V4 STUDIO PBR 3D ASSETS & 2K+ RENDERS COMPLETE in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
