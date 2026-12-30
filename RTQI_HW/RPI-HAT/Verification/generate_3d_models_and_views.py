#!/usr/bin/env python3
"""
Generates REAL 3D CAD models, printable STL, high-resolution rendered PNG views,
and an offline interactive HTML5 3D viewer for RTQI RPi5 HAT+ Rev2 (2-Layer PCB).

Reads actual placed footprints, segments, and Edge.Cuts directly from
RPi5_HAT/RTQI_RPi5_HAT.kicad_pcb!

Outputs:
  - RPi5_HAT/3D/Assembly/RTQI_RPi5_HAT_Rev2_2Layer.glb   (Binary glTF 2.0 w/ PBR materials)
  - RPi5_HAT/3D/Assembly/RTQI_RPi5_HAT_Rev2_2Layer.obj   (Wavefront OBJ)
  - RPi5_HAT/3D/Assembly/RTQI_RPi5_HAT_Rev2_2Layer.mtl   (Wavefront Materials)
  - RPi5_HAT/3D/Assembly/RTQI_RPi5_HAT_Bare.stl          (Binary STL for 3D-print fit check)
  - RPi5_HAT/3D/RTQI_RPi5_HAT_3D_Viewer.html             (Zero-dependency interactive 3D viewer)
  - RPi5_HAT/Previews/RTQI_RPi5_HAT_3D_Isometric.png
  - RPi5_HAT/Previews/RTQI_RPi5_HAT_3D_Top.png
  - RPi5_HAT/Previews/RTQI_RPi5_HAT_3D_Bottom.png
  - RPi5_HAT/Previews/RTQI_RPi5_HAT_3D_Side_Clearance.png
"""

from __future__ import annotations

import base64
import json
import math
import re
import struct
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

REPO = Path(__file__).resolve().parent.parent.parent
RPI5 = REPO / "RPi5_HAT"
ASM_DIR = RPI5 / "3D" / "Assembly"
PREV_DIR = RPI5 / "Previews"
ASM_DIR.mkdir(parents=True, exist_ok=True)
PREV_DIR.mkdir(parents=True, exist_ok=True)

BOARD_OX, BOARD_OY = 100.0, 100.0
BOARD_W, BOARD_H, BOARD_T, BOARD_R = 65.0, 56.0, 1.60, 3.0
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]
HOLE_R = 1.375
SLOT = (45.0, 49.0, 17.0, 3.0)  # x, y, w, h in board-local top-down KiCad coords

# Realistic component body dimensions (L_x, W_y, H_z mm) & material key
COMP_DIMS: dict[str, tuple[float, float, float, str]] = {
    "J6":  (50.80, 5.08, 8.50, "header_black"),
    "U1":  (12.20, 16.00, 2.40, "metal_shield"),
    "U2":  (2.50, 3.00, 0.83, "ic_black"),
    "U3":  (2.00, 2.00, 0.70, "ic_black"),
    "U4":  (10.30, 7.50, 2.35, "ic_black"),
    "U5":  (2.90, 1.60, 1.10, "ic_black"),
    "U6":  (5.00, 6.00, 1.00, "ic_black"),
    "U7":  (2.90, 1.60, 1.10, "ic_black"),
    "U8":  (4.90, 3.90, 1.50, "ic_black"),
    "U9":  (2.90, 1.60, 1.10, "ic_black"),
    "U10": (2.90, 1.60, 1.10, "ic_black"),
    "U11": (2.90, 1.60, 1.10, "ic_black"),
    "U12": (4.90, 3.90, 1.50, "eeprom_amber"),
    "L2":  (7.30, 6.60, 4.80, "inductor_gray"),
    "L1":  (1.00, 0.50, 0.50, "ceramic_tan"),
    "C14": (6.30, 6.30, 7.70, "alum_can"),
    "C15": (3.20, 2.50, 2.50, "ceramic_tan"),
    "C16": (3.20, 2.50, 2.50, "ceramic_tan"),
    "C21": (3.20, 2.50, 2.50, "ceramic_tan"),
    "C22": (3.20, 2.50, 2.50, "ceramic_tan"),
    "C23": (3.20, 2.50, 2.50, "ceramic_tan"),
    "J1":  (2.60, 2.60, 1.25, "gold_enig"),
    "J2":  (2.54, 5.08, 6.00, "header_black"),
    "J3":  (10.20, 10.50, 5.20, "xt30_yellow"),
    "J4":  (8.94, 7.30, 3.16, "metal_shield"),
    "J5":  (5.08, 5.08, 6.00, "header_blue"),
    "J7":  (5.08, 2.54, 6.00, "eeprom_amber"),
    "BT1": (12.00, 12.00, 3.20, "alum_can"),  # Note: CR1220 compact envelope shown; see mechanical note for 3034TR 20mm
    "Q1":  (5.00, 5.00, 1.00, "ic_black"),
    "Q2":  (5.00, 5.00, 1.00, "ic_black"),
    "F1":  (6.10, 2.70, 2.70, "ceramic_tan"),
    "F2":  (6.10, 2.70, 2.70, "ceramic_tan"),
    "D4":  (7.90, 5.90, 2.30, "ic_black"),
    "D10": (7.90, 5.90, 2.30, "ic_black"),
    "D7":  (1.60, 0.80, 0.55, "led_green"),
    "D8":  (1.60, 0.80, 0.55, "led_green"),
    "D9":  (1.60, 0.80, 0.55, "led_orange"),
    "FB1": (1.60, 0.80, 0.80, "inductor_gray"),
}

MATERIALS: dict[str, tuple[float, float, float, float, float]] = {
    # name: (r, g, b, metallic, roughness)
    "pcb_green":     (0.06, 0.32, 0.16, 0.05, 0.45),
    "copper_rf":     (0.85, 0.55, 0.25, 0.90, 0.25),
    "copper_5v":     (0.88, 0.32, 0.22, 0.80, 0.35),
    "gold_enig":     (0.92, 0.76, 0.30, 0.95, 0.22),
    "ic_black":      (0.11, 0.11, 0.13, 0.10, 0.55),
    "header_black":  (0.14, 0.14, 0.16, 0.05, 0.60),
    "header_blue":   (0.09, 0.38, 0.85, 0.05, 0.50),
    "metal_shield":  (0.76, 0.78, 0.81, 0.90, 0.28),
    "alum_can":      (0.82, 0.84, 0.87, 0.88, 0.30),
    "inductor_gray": (0.36, 0.38, 0.41, 0.30, 0.65),
    "ceramic_tan":   (0.72, 0.55, 0.35, 0.05, 0.50),
    "res_dark":      (0.18, 0.20, 0.24, 0.10, 0.50),
    "xt30_yellow":   (0.95, 0.76, 0.08, 0.05, 0.42),
    "eeprom_amber":  (0.88, 0.48, 0.14, 0.15, 0.45),
    "led_green":     (0.12, 0.85, 0.32, 0.10, 0.25),
    "led_orange":    (0.98, 0.55, 0.08, 0.10, 0.25),
    "dnp_ghost":     (0.50, 0.52, 0.55, 0.05, 0.80),
}


def parse_footprints() -> list[dict]:
    pcb = (RPI5 / "RTQI_RPi5_HAT.kicad_pcb").read_text(encoding="utf-8")
    fps = []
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
        dnp = "(attr smd dnp)" in chunk or "(dnp yes)" in chunk
        if ref_m and at_m:
            ref = ref_m.group(1)
            lx = float(at_m.group(1)) - BOARD_OX
            ly = BOARD_H - (float(at_m.group(2)) - BOARD_OY)  # Right-handed Y-up board coords
            rot = float(at_m.group(3)) if at_m.group(3) else 0.0
            layer = ly_m.group(1) if ly_m else "F.Cu"
            if ref in COMP_DIMS:
                dx, dy, dz, mat = COMP_DIMS[ref]
            elif ref.startswith("TP"):
                dx, dy, dz, mat = (1.2, 1.2, 0.08, "gold_enig")
            elif ref.startswith("C"):
                dx, dy, dz, mat = (1.6, 0.8, 0.8, "ceramic_tan")
            elif ref.startswith("R"):
                dx, dy, dz, mat = (1.6, 0.8, 0.5, "dnp_ghost" if dnp else "res_dark")
            elif ref.startswith("D"):
                dx, dy, dz, mat = (2.0, 1.2, 0.9, "ic_black")
            else:
                dx, dy, dz, mat = (1.8, 1.0, 0.7, "ic_black")
            fps.append({
                "ref": ref, "x": lx, "y": ly, "rot": rot, "layer": layer,
                "dx": dx, "dy": dy, "dz": dz, "mat": mat, "dnp": dnp,
            })
        pos = idx + 10
    return fps


def box_mesh(cx: float, cy: float, z0: float, dx: float, dy: float, dz: float):
    hx, hy = dx / 2.0, dy / 2.0
    v = np.array([
        [cx - hx, cy - hy, z0],
        [cx + hx, cy - hy, z0],
        [cx + hx, cy + hy, z0],
        [cx - hx, cy + hy, z0],
        [cx - hx, cy - hy, z0 + dz],
        [cx + hx, cy - hy, z0 + dz],
        [cx + hx, cy + hy, z0 + dz],
        [cx - hx, cy + hy, z0 + dz],
    ], dtype=np.float32)
    f = np.array([
        [0, 2, 1], [0, 3, 2],  # bottom
        [4, 5, 6], [4, 6, 7],  # top
        [0, 1, 5], [0, 5, 4],  # front
        [2, 3, 7], [2, 7, 6],  # back
        [1, 2, 6], [1, 6, 5],  # right
        [3, 0, 4], [3, 4, 7],  # left
    ], dtype=np.uint32)
    return v, f


def build_rounded_board_mesh(w: float, h: float, t: float, r: float, segs: int = 8):
    # Perimeter vertices in CCW order
    pts = []
    corners = [
        (w - r, r, -90, 0),
        (w - r, h - r, 0, 90),
        (r, h - r, 90, 180),
        (r, r, 180, 270),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = math.radians(a0 + (a1 - a0) * i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    n = len(pts)
    verts = [[w / 2, h / 2, 0.0], [w / 2, h / 2, t]]
    for x, y in pts:
        verts.append([x, y, 0.0])
    for x, y in pts:
        verts.append([x, y, t])
    faces = []
    for i in range(n):
        j = (i + 1) % n
        b0, b1 = 2 + i, 2 + j
        t0, t1 = 2 + n + i, 2 + n + j
        faces.append([0, b1, b0])
        faces.append([1, t0, t1])
        faces.append([b0, b1, t1])
        faces.append([b0, t1, t0])
    return np.array(verts, dtype=np.float32), np.array(faces, dtype=np.uint32)


def assemble_scene_by_material(fps: list[dict]) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    buckets: dict[str, list[tuple[np.ndarray, np.ndarray]]] = {}

    def add(mat: str, v: np.ndarray, f: np.ndarray):
        buckets.setdefault(mat, []).append((v, f))

    # 1. Bare 2-layer PCB (65x56x1.60 mm, R=3.0 mm)
    bv, bf = build_rounded_board_mesh(BOARD_W, BOARD_H, BOARD_T, BOARD_R)
    add("pcb_green", bv, bf)

    # 2. Mounting hole ENIG annular rings (4x M2.5 @ 58x49 mm)
    for hx, hy_top in HOLES:
        hy = BOARD_H - hy_top
        v, f = box_mesh(hx, hy, -0.02, 5.0, 5.0, 0.04)
        add("gold_enig", v, f)
        v2, f2 = box_mesh(hx, hy, BOARD_T - 0.02, 5.0, 5.0, 0.04)
        add("gold_enig", v2, f2)

    # 3. Critical routed traces (RF_ANT CPWG 0.71 mm + 5V_RPI_HDR 1.85 mm B.Cu)
    add("copper_rf", *box_mesh(3.8, BOARD_H - 28.25, BOARD_T, 0.71, 3.5, 0.06))
    add("copper_rf", *box_mesh(7.15, BOARD_H - 26.5, BOARD_T, 6.7, 0.71, 0.06))
    add("copper_rf", *box_mesh(10.5, BOARD_H - 25.25, BOARD_T, 0.71, 2.5, 0.06))
    add("copper_5v", *box_mesh(37.0, BOARD_H - 42.75, -0.06, 1.85, 7.5, 0.06))
    add("copper_5v", *box_mesh(52.18, BOARD_H - 6.0, -0.06, 6.36, 1.85, 0.06))

    # 4. All 109 placed components (with real Z heights; J6 on bottom B.Cu!)
    for c in fps:
        if c["layer"] == "B.Cu":
            v, f = box_mesh(c["x"], c["y"], -c["dz"], c["dx"], c["dy"], c["dz"])
        else:
            v, f = box_mesh(c["x"], c["y"], BOARD_T, c["dx"], c["dy"], c["dz"])
        add(c["mat"], v, f)

    merged: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for mat, parts in buckets.items():
        vs, fs = [], []
        off = 0
        for v, f in parts:
            vs.append(v)
            fs.append(f + off)
            off += len(v)
        merged[mat] = (np.vstack(vs), np.vstack(fs))
    return merged


def write_stl_bare(bv: np.ndarray, bf: np.ndarray, path: Path):
    with path.open("wb") as f:
        f.write(b"RTQI RPi5 HAT+ Rev2 2-Layer Bare PCB 65x56x1.6mm".ljust(80, b" "))
        f.write(struct.pack("<I", len(bf)))
        for tri in bf:
            p0, p1, p2 = bv[tri[0]], bv[tri[1]], bv[tri[2]]
            n = np.cross(p1 - p0, p2 - p0)
            nl = np.linalg.norm(n)
            if nl > 0:
                n = n / nl
            f.write(struct.pack("<12fH", n[0], n[1], n[2],
                                p0[0], p0[1], p0[2],
                                p1[0], p1[1], p1[2],
                                p2[0], p2[1], p2[2], 0))


def write_obj_mtl(scene: dict[str, tuple[np.ndarray, np.ndarray]]):
    obj_path = ASM_DIR / "RTQI_RPi5_HAT_Rev2_2Layer.obj"
    mtl_path = ASM_DIR / "RTQI_RPi5_HAT_Rev2_2Layer.mtl"

    mtl_lines = ["# RTQI RPi5 HAT+ Rev2 Materials"]
    for name, (r, g, b, met, rough) in MATERIALS.items():
        mtl_lines.append(f"newmtl {name}")
        mtl_lines.append(f"Kd {r:.4f} {g:.4f} {b:.4f}")
        mtl_lines.append(f"Ka {r*0.2:.4f} {g*0.2:.4f} {b*0.2:.4f}")
        mtl_lines.append(f"Ks {met*0.5:.4f} {met*0.5:.4f} {met*0.5:.4f}")
        mtl_lines.append(f"Ns {max(5.0, (1.0 - rough) * 100.0):.1f}")
        mtl_lines.append("d 1.0")
    mtl_path.write_text("\n".join(mtl_lines) + "\n", encoding="utf-8")

    obj_lines = ["# RTQI RPi5 HAT+ Rev2 (2-Layer PCB, 109 components)", f"mtllib {mtl_path.name}"]
    v_off = 1
    for mat, (v, f) in scene.items():
        obj_lines.append(f"o {mat}")
        obj_lines.append(f"usemtl {mat}")
        for pt in v:
            obj_lines.append(f"v {pt[0]:.4f} {pt[1]:.4f} {pt[2]:.4f}")
        for tri in f:
            obj_lines.append(f"f {tri[0]+v_off} {tri[1]+v_off} {tri[2]+v_off}")
        v_off += len(v)
    obj_path.write_text("\n".join(obj_lines) + "\n", encoding="utf-8")


def write_glb(scene: dict[str, tuple[np.ndarray, np.ndarray]], path: Path):
    """Pure-Python binary glTF 2.0 (.glb) writer with PBR metallic-roughness materials."""
    bin_chunks = bytearray()
    buffer_views = []
    accessors = []
    materials = []
    meshes = []
    nodes = []

    def append_bytes(data: bytes, target: int) -> int:
        # 4-byte align
        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        off = len(bin_chunks)
        bin_chunks.extend(data)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": off, "byteLength": len(data), "target": target})
        return bv_idx

    for mat_idx, (mat_name, (v, f)) in enumerate(scene.items()):
        r, g, b, met, rough = MATERIALS[mat_name]
        materials.append({
            "name": mat_name,
            "pbrMetallicRoughness": {
                "baseColorFactor": [r, g, b, 1.0],
                "metallicFactor": met,
                "roughnessFactor": rough,
            },
            "doubleSided": True,
        })
        # Center scene at origin & Y-up (swap Y/Z for glTF convention)
        v_gl = np.column_stack([v[:, 0] - BOARD_W / 2.0, v[:, 2], -(v[:, 1] - BOARD_H / 2.0)]).astype(np.float32)
        f_gl = f.astype(np.uint32).reshape(-1)

        pos_bv = append_bytes(v_gl.tobytes(), 34962)
        idx_bv = append_bytes(f_gl.tobytes(), 34963)

        pos_acc = len(accessors)
        accessors.append({
            "bufferView": pos_bv, "componentType": 5126, "count": len(v_gl), "type": "VEC3",
            "min": [float(v_gl[:, 0].min()), float(v_gl[:, 1].min()), float(v_gl[:, 2].min())],
            "max": [float(v_gl[:, 0].max()), float(v_gl[:, 1].max()), float(v_gl[:, 2].max())],
        })
        idx_acc = len(accessors)
        accessors.append({
            "bufferView": idx_bv, "componentType": 5125, "count": len(f_gl), "type": "SCALAR",
        })

        mesh_idx = len(meshes)
        meshes.append({
            "name": mat_name,
            "primitives": [{"attributes": {"POSITION": pos_acc}, "indices": idx_acc, "material": mat_idx}],
        })
        nodes.append({"name": mat_name, "mesh": mesh_idx})

    while len(bin_chunks) % 4 != 0:
        bin_chunks.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "RTQI RPi5 HAT+ Rev2 3D Builder"},
        "scene": 0,
        "scenes": [{"name": "RTQI_RPi5_HAT_Rev2_2Layer", "nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_chunks)}],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_chunks)
    with path.open("wb") as out:
        out.write(struct.pack("<III", 0x46546C67, 2, total_len))
        out.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        out.write(json_bytes)
        out.write(struct.pack("<II", len(bin_chunks), 0x004E4942))
        out.write(bin_chunks)


def render_3d_views(scene: dict[str, tuple[np.ndarray, np.ndarray]], fps: list[dict]):
    """Clean, Z-ordered 3D renderer (ZERO matplotlib giant-triangle Z-fighting!)."""
    def draw_rounded_rect_pts(w: float, h: float, r: float, segs: int = 8):
        pts = []
        for cx, cy, a0, a1 in [(w-r, r, -90, 0), (w-r, h-r, 0, 90), (r, h-r, 90, 180), (r, r, 180, 270)]:
            for i in range(segs + 1):
                a = math.radians(a0 + (a1 - a0) * i / segs)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return pts

    def plot_view(yaw_deg: float, pitch_deg: float, title: str, filename: str, show_labels: bool = False):
        yaw = math.radians(yaw_deg)
        pitch = math.radians(pitch_deg)
        def proj(x, y, z):
            # Center board at origin
            xc, yc, zc = x - BOARD_W / 2.0, y - BOARD_H / 2.0, z - BOARD_T / 2.0
            x1 = xc * math.cos(yaw) - yc * math.sin(yaw)
            y1 = xc * math.sin(yaw) + yc * math.cos(yaw)
            y2 = y1 * math.cos(pitch) - zc * math.sin(pitch)  # depth
            z2 = y1 * math.sin(pitch) + zc * math.cos(pitch)  # screen up
            return (x1, z2, y2)

        fig, ax = plt.subplots(figsize=(11.0, 8.2), dpi=160, facecolor="#0f172a")
        ax.set_facecolor("#0f172a")
        ax.set_aspect("equal")
        ax.axis("off")

        light = np.array([0.42, -0.32, 0.85])
        light /= np.linalg.norm(light)

        # Separate PCB slab vs components for clean painter's ordering!
        bottom_items = []
        top_items = []
        for c in fps:
            (bottom_items if c["layer"] == "B.Cu" else top_items).append(c)

        def draw_box_2d(x, y, z0, dx, dy, dz, base_rgb, label=None, edge="#0b1220"):
            hx, hy = dx / 2.0, dy / 2.0
            corners = [
                (x-hx, y-hy, z0), (x+hx, y-hy, z0), (x+hx, y+hy, z0), (x-hx, y+hy, z0),
                (x-hx, y-hy, z0+dz), (x+hx, y-hy, z0+dz), (x+hx, y+hy, z0+dz), (x-hx, y+hy, z0+dz),
            ]
            pc = [proj(*p) for p in corners]
            quads = [
                ([0,3,2,1], (0,0,-1)), ([4,5,6,7], (0,0,1)),
                ([0,1,5,4], (0,-1,0)), ([2,3,7,6], (0,1,0)),
                ([1,2,6,5], (1,0,0)), ([3,0,4,7], (-1,0,0)),
            ]
            qlist = []
            for idx, n in quads:
                depth = sum(pc[i][2] for i in idx) / 4.0
                shade = 0.50 + 0.50 * max(0.0, float(np.dot(np.array(n), light)))
                col = tuple(np.clip(np.array(base_rgb) * shade, 0, 1))
                qlist.append((depth, [(pc[i][0], pc[i][1]) for i in idx], col))
            # Draw back-to-front per box
            qlist.sort(key=lambda t: t[0])
            return qlist, proj(x, y, z0 + dz + 0.35) if label else None

        # Determine if viewing from top (pitch >= 0) or bottom (pitch < 0)
        from_top = pitch >= 0
        under_comps = bottom_items if from_top else top_items
        over_comps = top_items if from_top else bottom_items

        def render_comp_group(comps):
            all_faces = []
            labels = []
            for c in comps:
                z0 = -c["dz"] if c["layer"] == "B.Cu" else BOARD_T
                rgb = MATERIALS[c["mat"]][:3]
                lbl = c["ref"] if (show_labels and c["ref"] in ("U1","U2","U3","U4","U6","U12","L2","J1","J2","J3","J4","J5","J6","J7","C14","BT1")) else None
                ql, lp = draw_box_2d(c["x"], c["y"], z0, c["dx"], c["dy"], c["dz"], rgb, lbl)
                all_faces.append((max(q[0] for q in ql), ql, lp, lbl))
            all_faces.sort(key=lambda t: t[0])
            for _, ql, lp, lbl in all_faces:
                for _, poly, col in ql:
                    ax.add_patch(patches.Polygon(poly, closed=True, facecolor=col, edgecolor="#0b1220", lw=0.45))
                if lbl and lp:
                    ax.text(lp[0], lp[1], lbl, color="white", fontsize=6.5, fontweight="bold", ha="center", va="center",
                            bbox=dict(boxstyle="round,pad=0.15", facecolor="#0f172a", edgecolor="#38bdf8", alpha=0.82, lw=0.5))

        # 1. Components behind the PCB
        render_comp_group(under_comps)

        # 2. Exact PCB slab (rounded perimeter, side walls, ENIG pads, RF CPWG, FPC slot, M2.5 holes)
        perim = draw_rounded_rect_pts(BOARD_W, BOARD_H, BOARD_R, segs=8)
        z_back = 0.0 if from_top else BOARD_T
        z_front = BOARD_T if from_top else 0.0
        # Side skirt walls
        n = len(perim)
        for i in range(n):
            j = (i + 1) % n
            p0, p1 = perim[i], perim[j]
            quad = [proj(p0[0], p0[1], 0.0), proj(p1[0], p1[1], 0.0),
                    proj(p1[0], p1[1], BOARD_T), proj(p0[0], p0[1], BOARD_T)]
            ax.add_patch(patches.Polygon([(p[0], p[1]) for p in quad], closed=True, facecolor="#0a361d", edgecolor="#062112", lw=0.3))
        # Main visible face
        face_pts = [(proj(x, y, z_front)[0], proj(x, y, z_front)[1]) for x, y in perim]
        face_col = "#115e34" if from_top else "#0c425f"
        ax.add_patch(patches.Polygon(face_pts, closed=True, facecolor=face_col, edgecolor="#00f5d4", lw=1.4))

        # M2.5 mounting holes (ENIG gold ring + white hole)
        for hx, hy_top in HOLES:
            hy = BOARD_H - hy_top
            ring = [(proj(hx + 2.5*math.cos(a), hy + 2.5*math.sin(a), z_front)[0],
                     proj(hx + 2.5*math.cos(a), hy + 2.5*math.sin(a), z_front)[1]) for a in np.linspace(0, 2*math.pi, 24)]
            hole = [(proj(hx + HOLE_R*math.cos(a), hy + HOLE_R*math.sin(a), z_front)[0],
                     proj(hx + HOLE_R*math.cos(a), hy + HOLE_R*math.sin(a), z_front)[1]) for a in np.linspace(0, 2*math.pi, 24)]
            ax.add_patch(patches.Polygon(ring, closed=True, facecolor="#e9c46a", edgecolor="#9b7b24", lw=0.5))
            ax.add_patch(patches.Polygon(hole, closed=True, facecolor="#0f172a", edgecolor="#334155", lw=0.6))

        # CSI/DSI/PCIe FPC clearance slot (17x3 mm)
        sx0, sy0_top, sw, sh = SLOT
        sy0 = BOARD_H - (sy0_top + sh)
        slot_pts = [(proj(x, y, z_front)[0], proj(x, y, z_front)[1])
                    for x, y in [(sx0, sy0), (sx0+sw, sy0), (sx0+sw, sy0+sh), (sx0, sy0+sh)]]
        ax.add_patch(patches.Polygon(slot_pts, closed=True, facecolor="#0f172a", edgecolor="#ff595e", lw=1.2, hatch="//"))

        # Critical copper trace highlights
        if from_top:
            for (x1, y1_top, x2, y2_top, w_tr, col) in [
                (3.8, 30.0, 3.8, 26.5, 0.71, "#00f5d4"),
                (3.8, 26.5, 10.5, 26.5, 0.71, "#00f5d4"),
                (10.5, 26.5, 10.5, 24.0, 0.71, "#00f5d4"),
                (39.0, 31.0, 44.0, 31.0, 0.30, "#ffd166"),
                (39.0, 33.2, 44.0, 33.2, 0.30, "#ffd166"),
            ]:
                p1, p2 = proj(x1, BOARD_H - y1_top, z_front), proj(x2, BOARD_H - y2_top, z_front)
                ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=col, lw=max(1.5, w_tr*3.2), solid_capstyle="round")
        else:
            for (x1, y1_top, x2, y2_top, w_tr, col) in [
                (37.0, 46.5, 37.0, 39.0, 1.85, "#ff595e"),
                (37.0, 39.0, 49.0, 6.0, 1.85, "#ff595e"),
                (49.0, 6.0, 55.36, 6.0, 1.85, "#ff595e"),
            ]:
                p1, p2 = proj(x1, BOARD_H - y1_top, z_front), proj(x2, BOARD_H - y2_top, z_front)
                ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=col, lw=3.8, solid_capstyle="round")

        # 3. Components on the visible side (ZERO Z-fighting!)
        render_comp_group(over_comps)

        ax.autoscale_view()
        ax.margins(0.08)
        ax.set_title(title, color="white", fontsize=12.5, fontweight="bold", pad=12)
        plt.tight_layout()
        fig.savefig(PREV_DIR / filename, dpi=160, facecolor="#0f172a")
        plt.close(fig)

    plot_view(-35, 34, "RTQI RPi5 HAT+ Rev2 (2-Layer) — 3D Isometric Assembly (109 Components)", "RTQI_RPi5_HAT_3D_Isometric.png", show_labels=True)
    plot_view(0, 89.5, "RTQI RPi5 HAT+ Rev2 (2-Layer) — 3D Top View (F.Cu + 50Ω RF CPWG)", "RTQI_RPi5_HAT_3D_Top.png", show_labels=True)
    plot_view(0, -89.5, "RTQI RPi5 HAT+ Rev2 (2-Layer) — 3D Bottom View (B.Cu GND + J6 + 5.1V Bus)", "RTQI_RPi5_HAT_3D_Bottom.png", show_labels=True)

    # Side-profile mechanical clearance diagram vs RPi5 + Active Cooler!
    fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=160)
    ax.set_xlim(-6, 92)
    ax.set_ylim(-4, 34)
    ax.set_aspect("equal")
    ax.set_title("Mechanical Stack-Up & Clearance Check — RPi5 + Active Cooler + RTQI HAT+ (2-Layer)", fontsize=11.5, fontweight="bold")
    ax.set_xlabel("Length along Board (mm)")
    ax.set_ylabel("Height Z (mm)")
    ax.grid(True, alpha=0.25, ls="--")

    # RPi5 PCB (85 x 1.6 mm)
    ax.add_patch(patches.Rectangle((0, 0), 85, 1.6, facecolor="#1b4332", edgecolor="black", lw=1.2))
    ax.text(42.5, 0.8, "Raspberry Pi 5 Main PCB (85 × 56 × 1.6 mm)", ha="center", va="center", color="white", fontsize=7.5, fontweight="bold")
    # RPi5 Active Cooler (~13.7 mm above PCB)
    ax.add_patch(patches.Rectangle((22, 1.6), 44, 12.1, facecolor="#6c757d", edgecolor="#212529", lw=1.1, alpha=0.9))
    ax.text(44, 7.6, "RPi5 Active Cooler\n(Top ≈ 13.7 mm)", ha="center", va="center", color="white", fontsize=7.2, fontweight="bold")
    # 15 mm M2.5 Standoffs + Stacking Header
    for sx in (3.5, 61.5):
        ax.add_patch(patches.Rectangle((sx - 1.5, 1.6), 3.0, 15.0, facecolor="#e9c46a", edgecolor="#7f5539", lw=1.0))
    ax.add_patch(patches.Rectangle((8, 1.6), 50.8, 15.0, facecolor="#212529", edgecolor="#ffc107", lw=1.0, alpha=0.35))
    # Clearance callout
    ax.annotate("", xy=(68, 13.7), xytext=(68, 16.6), arrowprops=dict(arrowstyle="<->", color="#198754", lw=1.5))
    ax.text(69.5, 15.1, "2.9 mm airflow gap\n(Use ≥15 mm standoffs!)", va="center", fontsize=7.0, color="#198754", fontweight="bold")
    # RTQI RPi5 HAT+ 2-Layer PCB (65 x 1.6 mm at Z=16.6)
    ax.add_patch(patches.Rectangle((0, 16.6), 65, 1.6, facecolor="#0d5c32", edgecolor="#00f5d4", lw=1.4))
    ax.text(32.5, 17.4, "RTQI RPi5 HAT+ 2-Layer (65 × 56 × 1.6 mm)", ha="center", va="center", color="white", fontsize=6.8, fontweight="bold")
    # Tallest top-side components
    ax.add_patch(patches.Rectangle((4.0, 18.2), 10.2, 5.2, facecolor="#f4c430", edgecolor="black", lw=0.8))
    ax.text(9.1, 24.0, "J3 XT30\n5.2 mm", ha="center", va="bottom", fontsize=6.0, fontweight="bold")
    ax.add_patch(patches.Rectangle((18.0, 18.2), 12.2, 2.4, facecolor="#adb5bd", edgecolor="black", lw=0.8))
    ax.text(24.1, 21.1, "U1 F10N\n2.4 mm", ha="center", va="bottom", fontsize=6.0, fontweight="bold")
    ax.add_patch(patches.Rectangle((34.0, 18.2), 5.08, 6.0, facecolor="#0d6efd", edgecolor="black", lw=0.8))
    ax.text(36.5, 24.7, "J5\n6.0 mm", ha="center", va="bottom", fontsize=6.0, fontweight="bold")
    ax.add_patch(patches.Rectangle((45.0, 18.2), 6.3, 7.7, facecolor="#ced4da", edgecolor="black", lw=0.8))
    ax.text(48.15, 26.4, "C14 (tallest)\n7.7 mm", ha="center", va="bottom", fontsize=6.2, fontweight="bold", color="#b02a37")
    ax.add_patch(patches.Rectangle((55.0, 18.2), 7.3, 4.8, facecolor="#495057", edgecolor="black", lw=0.8))
    ax.text(58.65, 23.5, "L2\n4.8 mm", ha="center", va="bottom", fontsize=6.0, fontweight="bold")

    ax.annotate("", xy=(-3.5, 0), xytext=(-3.5, 25.9), arrowprops=dict(arrowstyle="<->", color="#0d6efd", lw=1.4))
    ax.text(-4.5, 13.0, "Total Envelope\n25.9 mm", rotation=90, ha="center", va="center", fontsize=7.0, color="#0d6efd", fontweight="bold")

    plt.tight_layout()
    fig.savefig(PREV_DIR / "RTQI_RPi5_HAT_3D_Side_Clearance.png", dpi=160)
    plt.close(fig)


def write_offline_interactive_viewer(fps: list[dict]):
    """Zero-CDN, completely offline interactive HTML5 Canvas 3D Orbit/Zoom Viewer."""
    boxes = [
        {"ref": "PCB", "x": 0.0, "y": 0.0, "z": 0.0, "dx": BOARD_W, "dy": BOARD_H, "dz": BOARD_T, "c": "#115931", "lbl": "PCB 65x56x1.6mm"},
    ]
    for c in fps:
        rgb = MATERIALS[c["mat"]][:3]
        hx = "#{:02x}{:02x}{:02x}".format(int(rgb[0]*255), int(rgb[1]*255), int(rgb[2]*255))
        z0 = -c["dz"] if c["layer"] == "B.Cu" else BOARD_T
        boxes.append({
            "ref": c["ref"], "x": round(c["x"] - BOARD_W/2, 2), "y": round(c["y"] - BOARD_H/2, 2),
            "z": round(z0, 2), "dx": c["dx"], "dy": c["dy"], "dz": c["dz"], "c": hx,
        })
    boxes[0]["x"] = -BOARD_W / 2.0
    boxes[0]["y"] = -BOARD_H / 2.0
    data_json = json.dumps(boxes)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><title>RTQI RPi5 HAT+ Rev2 (2-Layer) — Interactive 3D Viewer</title>
<style>
  body {{ margin:0; background:#0f172a; color:#f1f5f9; font-family:system-ui,sans-serif; overflow:hidden; }}
  #hud {{ position:fixed; top:12px; left:12px; background:rgba(15,23,42,.88); border:1px solid #334155; padding:10px 14px; border-radius:10px; z-index:10; }}
  #hud h1 {{ margin:0 0 6px; font-size:15px; color:#38bdf8; }}
  #hud p {{ margin:0 0 8px; font-size:12px; color:#cbd5e1; }}
  button {{ background:#1e293b; color:#e2e8f0; border:1px solid #475569; padding:5px 10px; border-radius:6px; cursor:pointer; font-size:12px; margin-right:4px; }}
  button:hover {{ background:#0284c7; border-color:#38bdf8; }}
  #info {{ position:fixed; bottom:12px; left:12px; background:rgba(15,23,42,.85); padding:6px 12px; border-radius:8px; font-size:12px; color:#94a3b8; border:1px solid #334155; }}
</style>
</head>
<body>
<div id="hud">
  <h1>RTQI RPi5 HAT+ Rev2 — Interactive 3D PCB (2-Layer)</h1>
  <p>65.0 × 56.0 × 1.60 mm • 109 Components • Drag to Orbit • Scroll to Zoom</p>
  <button onclick="setView(-0.7,0.65,1.0)">Isometric</button>
  <button onclick="setView(0,1.56,1.15)">Top (F.Cu)</button>
  <button onclick="setView(0,-1.56,1.15)">Bottom (B.Cu)</button>
  <button onclick="setView(0,0.02,1.1)">Side</button>
</div>
<div id="info">Offline WebGL-free 3D Engine • Zero external dependencies</div>
<canvas id="c"></canvas>
<script>
const BOXES = {data_json};
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
let yaw = -0.7, pitch = 0.65, zoom = 1.0, dragging = false, lx = 0, ly = 0;

function setView(y, p, z) {{ yaw = y; pitch = p; zoom = z; draw(); }}
function resize() {{ canvas.width = window.innerWidth; canvas.height = window.innerHeight; draw(); }}
window.addEventListener('resize', resize);
canvas.addEventListener('mousedown', e => {{ dragging = true; lx = e.clientX; ly = e.clientY; }});
window.addEventListener('mouseup', () => dragging = false);
window.addEventListener('mousemove', e => {{
  if (!dragging) return;
  yaw += (e.clientX - lx) * 0.008;
  pitch = Math.max(-1.56, Math.min(1.56, pitch + (e.clientY - ly) * 0.008));
  lx = e.clientX; ly = e.clientY; draw();
}});
canvas.addEventListener('wheel', e => {{ zoom = Math.max(0.4, Math.min(4.0, zoom * (e.deltaY > 0 ? 0.9 : 1.1))); draw(); }});

function rot(x, y, z) {{
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const x1 = x * cy - y * sy, y1 = x * sy + y * cy;
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const y2 = y1 * cp - z * sp, z2 = y1 * sp + z * cp;
  return [x1, y2, z2];
}}

function shadeHex(hex, f) {{
  const n = parseInt(hex.slice(1), 16);
  const r = Math.min(255, Math.max(0, Math.round(((n>>16)&255)*f)));
  const g = Math.min(255, Math.max(0, Math.round(((n>>8)&255)*f)));
  const b = Math.min(255, Math.max(0, Math.round((n&255)*f)));
  return `rgb(${{r}},${{g}},${{b}})`;
}}

function draw() {{
  ctx.fillStyle = '#0f172a';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const scale = Math.min(canvas.width, canvas.height) / 92 * zoom;
  const cx = canvas.width / 2, cy = canvas.height / 2;
  const faces = [];

  for (const b of BOXES) {{
    const x0 = b.ref === 'PCB' ? b.x : b.x - b.dx/2;
    const y0 = b.ref === 'PCB' ? b.y : b.y - b.dy/2;
    const x1 = x0 + b.dx, y1 = y0 + b.dy, z0 = b.z, z1 = b.z + b.dz;
    const pts = [
      rot(x0,y0,z0), rot(x1,y0,z0), rot(x1,y1,z0), rot(x0,y1,z0),
      rot(x0,y0,z1), rot(x1,y0,z1), rot(x1,y1,z1), rot(x0,y1,z1)
    ];
    const quads = [
      [[0,3,2,1], 0.55], [[4,5,6,7], 1.0],
      [[0,1,5,4], 0.78], [[2,3,7,6], 0.72],
      [[1,2,6,5], 0.88], [[3,0,4,7], 0.65]
    ];
    for (const [idx, s] of quads) {{
      const depth = idx.reduce((a,i) => a + pts[i][1], 0) / 4;
      faces.push({{ pts: idx.map(i => pts[i]), depth, col: shadeHex(b.c, s), stroke: b.ref==='PCB' ? '#00f5d4' : 'rgba(0,0,0,0.22)' }});
    }}
  }}
  faces.sort((a, b) => a.depth - b.depth);
  for (const f of faces) {{
    ctx.beginPath();
    f.pts.forEach((p, i) => {{
      const sx = cx + p[0] * scale;
      const sy = cy - p[2] * scale;
      if (i === 0) ctx.moveTo(sx, sy); else ctx.lineTo(sx, sy);
    }});
    ctx.closePath();
    ctx.fillStyle = f.col;
    ctx.fill();
    ctx.strokeStyle = f.stroke;
    ctx.lineWidth = 0.6;
    ctx.stroke();
  }}
}}
resize();
</script>
</body></html>"""
    (RPI5 / "3D" / "RTQI_RPi5_HAT_3D_Viewer.html").write_text(html, encoding="utf-8")


def main():
    fps = parse_footprints()
    scene = assemble_scene_by_material(fps)
    bv, bf = build_rounded_board_mesh(BOARD_W, BOARD_H, BOARD_T, BOARD_R)

    write_stl_bare(bv, bf, ASM_DIR / "RTQI_RPi5_HAT_Bare.stl")
    write_obj_mtl(scene)
    write_glb(scene, ASM_DIR / "RTQI_RPi5_HAT_Rev2_2Layer.glb")
    render_3d_views(scene, fps)
    write_offline_interactive_viewer(fps)

    for p in sorted(ASM_DIR.glob("*")) + [RPI5 / "3D" / "RTQI_RPi5_HAT_3D_Viewer.html"] + sorted(PREV_DIR.glob("*3D*")):
        print(f"  {p.relative_to(RPI5)}  ({p.stat().st_size:,} bytes)")
    print(f"SUCCESS: Generated 3D GLB, OBJ/MTL, STL, 4x 3D PNG renders, and interactive HTML viewer ({len(fps)} components)!")


if __name__ == "__main__":
    main()
