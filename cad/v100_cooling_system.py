"""
Parametric CadQuery 3D Engine for the 5x NVIDIA Tesla V100 Quiet Cooling System.

Implements 100% of the Locked Gate 1 Metrology (`specs/v100_tail_interface.json`),
Upstream Duct-Train Interface (`specs/duct_train_and_electrical_bom.md`), and
Agreed Gate 2 Championship Specification (`CS-0` through `CS-7` in
`specs/concept_carbon.md` and `specs/concept_fable.md`).

Coordinate Systems:
  - Card-Local `(X, Y, Z)`:
      * `X = 0.0 mm`: V100 outer East tail face (`+X` toward collector manifold; card body at `X <= 0`).
      * `Y = 0.0 mm`: Bottom PCIe x16 edge-finger datum (`+Y` UP to `Y = 111.15 mm` top spine).
      * `Z = 0.0 mm`: Backplate outer plane (`+Z` across card thickness to `Z = 38.80 mm` window face).
  - Global Rig `(X_rig, Y_rig, Z_rig)`:
      * `X_rig = X`, `Y_rig = Y`.
      * `Z_rig = 0.0 mm` at Card #3 mid-plane (`Z_local = 19.40 mm` for `card_count = 5`).
      * Card `i` (`0 .. card_count - 1`) mid-plane: `Z_mid_i = (i - (card_count - 1) / 2.0) * P_gpu`.
      * Card `i` local-to-rig transform: `Z_rig = Z_mid_i - 19.40 + Z_local`.
      * Port / stub center (`Z_local = 24.00 mm`) sits at `Z_port_i = Z_mid_i + 4.60 mm`
        (symmetric around `Z_rig = +4.60 mm`, matching the 6" inlet spigot axis).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cadquery as cq
import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

PROJECT_ROOT = Path(__file__).resolve().parent.parent
METROLOGY_JSON_PATH = PROJECT_ROOT / "specs" / "v100_tail_interface.json"


def load_metrology() -> dict:
    """Load Gate 1 V100 tail metrology JSON specification."""
    with open(METROLOGY_JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


# ==============================================================================
# Low-Level Exact Analytical Wire & Loft Helpers (OCCT-Robust)
# ==============================================================================

def make_yz_plane(x_offset: float) -> cq.Plane:
    """Right-handed plane at X = x_offset where 2D (u, v) = (Y, Z) and normal = +X."""
    return cq.Plane(origin=(x_offset, 0.0, 0.0), xDir=(0.0, 1.0, 0.0), normal=(1.0, 0.0, 0.0))


def make_xy_plane(z_offset: float) -> cq.Plane:
    """Right-handed plane at Z = z_offset where 2D (u, v) = (X, Y) and normal = +Z."""
    return cq.Plane(origin=(0.0, 0.0, z_offset), xDir=(1.0, 0.0, 0.0), normal=(0.0, 0.0, 1.0))


def extrude_xz_y(xz_pts: List[Tuple[float, float]], y0: float, y1: float) -> cq.Workplane:
    """Extrude a closed 2D polygon in exact world `(X, Z)` coordinates from `Y = y0` to `Y = y1`."""
    pts3 = [cq.Vector(float(x), float(y0), float(z)) for x, z in xz_pts]
    edges = [cq.Edge.makeLine(pts3[i], pts3[(i + 1) % len(pts3)]) for i in range(len(pts3))]
    wire = cq.Wire.assembleEdges(edges)
    face = cq.Face.makeFromWires(wire)
    solid = cq.Solid.extrudeLinear(face, cq.Vector(0.0, float(y1 - y0), 0.0))
    return cq.Workplane("XY").newObject([solid])


def cylinder_along_y(xc: float, zc: float, radius: float, y0: float, y1: float) -> cq.Workplane:
    """Create a cylinder centered at world `(X = xc, Z = zc)` spanning `Y = y0 .. y1`."""
    # Plane with normal = +Y, xDir = +Z -> yDir = normal x xDir = (0,1,0)x(0,0,1) = (+1,0,0)
    pl = cq.Plane(origin=(xc, y0, zc), xDir=(0.0, 0.0, 1.0), normal=(0.0, 1.0, 0.0))
    return cq.Workplane(pl).circle(radius).extrude(y1 - y0)


def slot_x_along_y(xc: float, zc: float, len_x: float, width_z: float, y0: float, y1: float) -> cq.Workplane:
    """Create a stadium slot elongated along `X` (`len_x x width_z`) centered at `(xc, zc)` spanning `Y = y0..y1`."""
    r = 0.5 * width_z
    dx_line = max(0.01, 0.5 * (len_x - width_z))
    p_tl = cq.Vector(xc - dx_line, y0, zc + r)
    p_tr = cq.Vector(xc + dx_line, y0, zc + r)
    p_rm = cq.Vector(xc + dx_line + r, y0, zc)
    p_br = cq.Vector(xc + dx_line, y0, zc - r)
    p_bl = cq.Vector(xc - dx_line, y0, zc - r)
    p_lm = cq.Vector(xc - dx_line - r, y0, zc)
    wire = cq.Wire.assembleEdges([
        cq.Edge.makeLine(p_tl, p_tr),
        cq.Edge.makeThreePointArc(p_tr, p_rm, p_br),
        cq.Edge.makeLine(p_br, p_bl),
        cq.Edge.makeThreePointArc(p_bl, p_lm, p_tl),
    ])
    face = cq.Face.makeFromWires(wire)
    solid = cq.Solid.extrudeLinear(face, cq.Vector(0.0, y1 - y0, 0.0))
    return cq.Workplane("XY").newObject([solid])


def rounded_polygon_points_2d(
    pts_with_radii: List[Tuple[float, float, float]],
    arc_segments: int = 10,
) -> List[Tuple[float, float]]:
    """
    Sample a closed 2D polygon `(u, v, r)` with exact circular corner fillets `r >= 0`
    at every vertex (supporting both convex and concave corners).
    """
    n = len(pts_with_radii)
    out: List[Tuple[float, float]] = []
    for i in range(n):
        u_prev, v_prev, _ = pts_with_radii[(i - 1) % n]
        u_curr, v_curr, r_curr = pts_with_radii[i]
        u_next, v_next, _ = pts_with_radii[(i + 1) % n]

        p_curr = np.array([u_curr, v_curr], dtype=float)
        v1 = np.array([u_prev - u_curr, v_prev - v_curr], dtype=float)
        v2 = np.array([u_next - u_curr, v_next - v_curr], dtype=float)
        len1 = float(np.linalg.norm(v1))
        len2 = float(np.linalg.norm(v2))
        if r_curr <= 1e-6 or len1 <= 1e-6 or len2 <= 1e-6:
            out.append((u_curr, v_curr))
            continue

        d1 = v1 / len1
        d2 = v2 / len2
        cos_theta = float(np.clip(np.dot(d1, d2), -0.999999, 0.999999))
        theta = math.acos(cos_theta)
        half_theta = 0.5 * theta
        tan_half = math.tan(half_theta)
        sin_half = math.sin(half_theta)
        if tan_half <= 1e-6 or sin_half <= 1e-6:
            out.append((u_curr, v_curr))
            continue

        r_eff = min(r_curr, 0.4998 * len1 * tan_half, 0.4998 * len2 * tan_half)
        t_dist = r_eff / tan_half
        t_start = p_curr + t_dist * d1
        t_end = p_curr + t_dist * d2
        bisector = d1 + d2
        b_norm = float(np.linalg.norm(bisector))
        if b_norm <= 1e-8:
            out.append((u_curr, v_curr))
            continue
        b_unit = bisector / b_norm
        center = p_curr + (r_eff / sin_half) * b_unit

        a_start = math.atan2(t_start[1] - center[1], t_start[0] - center[0])
        a_end = math.atan2(t_end[1] - center[1], t_end[0] - center[0])
        da = (a_end - a_start + math.pi) % (2.0 * math.pi) - math.pi
        for k in range(arc_segments + 1):
            ang = a_start + da * (k / arc_segments)
            out.append((float(center[0] + r_eff * math.cos(ang)), float(center[1] + r_eff * math.sin(ang))))
    return out


def rounded_polygon_wire(
    plane: cq.Plane,
    pts_with_radii: List[Tuple[float, float, float]],
) -> cq.Wire:
    """
    Construct an exact analytical `cq.Wire` (lines + 3-point circular arcs) on `plane`
    from `[(u, v, radius), ...]`.
    """
    n = len(pts_with_radii)
    corners = []
    for i in range(n):
        u_prev, v_prev, _ = pts_with_radii[(i - 1) % n]
        u_curr, v_curr, r_curr = pts_with_radii[i]
        u_next, v_next, _ = pts_with_radii[(i + 1) % n]

        p_curr = np.array([u_curr, v_curr], dtype=float)
        v1 = np.array([u_prev - u_curr, v_prev - v_curr], dtype=float)
        v2 = np.array([u_next - u_curr, v_next - v_curr], dtype=float)
        len1 = float(np.linalg.norm(v1))
        len2 = float(np.linalg.norm(v2))
        if r_curr <= 1e-5 or len1 <= 1e-6 or len2 <= 1e-6:
            corners.append((p_curr, None, p_curr))
            continue

        d1 = v1 / len1
        d2 = v2 / len2
        cos_theta = float(np.clip(np.dot(d1, d2), -0.999999, 0.999999))
        half_theta = 0.5 * math.acos(cos_theta)
        tan_half = math.tan(half_theta)
        sin_half = math.sin(half_theta)
        r_eff = min(r_curr, 0.4998 * len1 * tan_half, 0.4998 * len2 * tan_half)
        t_dist = r_eff / tan_half
        t_start = p_curr + t_dist * d1
        t_end = p_curr + t_dist * d2
        b_unit = (d1 + d2) / float(np.linalg.norm(d1 + d2))
        center = p_curr + (r_eff / sin_half) * b_unit
        m_arc = center - r_eff * b_unit
        corners.append((t_start, m_arc, t_end))

    def to3d(pt2: np.ndarray) -> cq.Vector:
        return plane.toWorldCoords((float(pt2[0]), float(pt2[1])))

    edges: List[cq.Edge] = []
    for i in range(n):
        _, _, prev_end = corners[(i - 1) % n]
        curr_start, curr_mid, curr_end = corners[i]
        if float(np.linalg.norm(curr_start - prev_end)) > 1e-5:
            edges.append(cq.Edge.makeLine(to3d(prev_end), to3d(curr_start)))
        if curr_mid is not None:
            edges.append(cq.Edge.makeThreePointArc(to3d(curr_start), to3d(curr_mid), to3d(curr_end)))
    return cq.Wire.assembleEdges(edges)


def rounded_rect_wire_yz(
    x_offset: float,
    yc: float,
    zc: float,
    h_y: float,
    w_z: float,
    radius: float,
) -> cq.Wire:
    """Create a stadium / rounded-rectangle wire on `X = x_offset` centered at `(yc, zc)`."""
    y0, y1 = yc - 0.5 * h_y, yc + 0.5 * h_y
    z0, z1 = zc - 0.5 * w_z, zc + 0.5 * w_z
    r = max(0.0, min(radius, 0.499 * h_y, 0.499 * w_z))
    pts = [(y0, z0, r), (y1, z0, r), (y1, z1, r), (y0, z1, r)]
    return rounded_polygon_wire(make_yz_plane(x_offset), pts)


def extrude_wire_x(wire: cq.Wire, dx: float) -> cq.Workplane:
    """Extrude a planar YZ wire by `dx` along `+X` into a `cq.Workplane` solid."""
    face = cq.Face.makeFromWires(wire)
    solid = cq.Solid.extrudeLinear(face, cq.Vector(dx, 0.0, 0.0))
    return cq.Workplane("XY").newObject([solid])


def loft_wires(wires: List[cq.Wire], ruled: bool = False) -> cq.Workplane:
    """Loft a list of closed planar wires into a solid `cq.Workplane`."""
    solid = cq.Solid.makeLoft(wires, ruled=ruled)
    return cq.Workplane("XY").newObject([solid])


def resample_closed_perimeter_by_angle(
    pts: List[Tuple[float, float]],
    center: Tuple[float, float],
    num_samples: int = 96,
) -> np.ndarray:
    """
    Sample a star-shaped closed 2D contour `(u, v)` at `num_samples` uniform ray angles
    from `center = (uc, vc)` so two dissimilar contours (e.g., stepped L-duct and
    convex stadium stub) share a 1-to-1 twist-free correspondence for C1 spline lofting.
    """
    poly = np.asarray(pts, dtype=float)
    if np.linalg.norm(poly[0] - poly[-1]) > 1e-8:
        poly = np.vstack([poly, poly[0]])
    uc, vc = center
    angles = np.linspace(0.0, 2.0 * math.pi, num_samples, endpoint=False)
    sampled = np.zeros((num_samples, 2), dtype=float)

    p0 = poly[:-1]
    p1 = poly[1:]
    seg = p1 - p0

    for idx, ang in enumerate(angles):
        ray = np.array([math.cos(ang), math.sin(ang)], dtype=float)
        best_t = None
        for i in range(len(seg)):
            # Solve center + t * ray = p0[i] + s * seg[i], t > 0, s in [0, 1]
            denom = ray[0] * (-seg[i, 1]) - ray[1] * (-seg[i, 0])
            if abs(denom) < 1e-12:
                continue
            rhs = p0[i] - np.array([uc, vc])
            t = (rhs[0] * (-seg[i, 1]) - rhs[1] * (-seg[i, 0])) / denom
            s = (ray[0] * rhs[1] - ray[1] * rhs[0]) / denom
            if t > 0.0 and -1e-7 <= s <= 1.0 + 1e-7:
                if best_t is None or t < best_t:
                    best_t = t
        if best_t is None:
            raise ValueError(f"Ray at angle {ang:.3f} failed to intersect closed contour.")
        sampled[idx, 0] = uc + best_t * ray[0]
        sampled[idx, 1] = vc + best_t * ray[1]
    return sampled


def make_c1_blended_loft_yz(
    x_start: float,
    pts_start: List[Tuple[float, float, float]],
    x_end: float,
    pts_end: List[Tuple[float, float, float]],
    ray_center: Tuple[float, float] = (55.0, 28.5),
    num_samples: int = 96,
    overlap_start: float = 0.0,
    overlap_end: float = 0.0,
) -> cq.Workplane:
    """
    Construct a smooth C1-tangent transition loft along X from `pts_start` at `x_start`
    to `pts_end` at `x_end` using a Hermite/cosine S-blend (`dw/dx = 0` at both ends).
    """
    raw_a = rounded_polygon_points_2d(pts_start, arc_segments=12)
    raw_b = rounded_polygon_points_2d(pts_end, arc_segments=12)
    sa = resample_closed_perimeter_by_angle(raw_a, ray_center, num_samples=num_samples)
    sb = resample_closed_perimeter_by_angle(raw_b, ray_center, num_samples=num_samples)

    stations: List[Tuple[float, float]] = []
    if overlap_start > 1e-6:
        stations.append((x_start - overlap_start, 0.0))
    for u in [0.0, 0.20, 0.50, 0.80, 1.0]:
        w = 0.5 * (1.0 - math.cos(math.pi * u))
        stations.append((x_start + (x_end - x_start) * u, w))
    if overlap_end > 1e-6:
        stations.append((x_end + overlap_end, 1.0))

    wires: List[cq.Wire] = []
    for x_pos, w in stations:
        blended = (1.0 - w) * sa + w * sb
        plane = make_yz_plane(x_pos)
        pts3d = [plane.toWorldCoords((float(p[0]), float(p[1]))) for p in blended]
        edge = cq.Edge.makeSpline(pts3d, periodic=True)
        wires.append(cq.Wire.assembleEdges([edge]))

    return loft_wires(wires, ruled=False)


def box_xyz(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> cq.Workplane:
    """Create an axis-aligned box spanning `[x0, x1] x [y0, y1] x [z0, z1]`."""
    return (
        cq.Workplane(make_xy_plane(z0))
        .moveTo(0.5 * (x0 + x1), 0.5 * (y0 + y1))
        .rect(x1 - x0, y1 - y0)
        .extrude(z1 - z0)
    )


# ==============================================================================
# 1. Mandatory Reference Solids: V100 Dummy & Full Card with EPS-12V Keep-Outs
# ==============================================================================

def build_eps_keepout_union(eps_dx: float = 0.0) -> cq.Workplane:
    """
    Build the exact union of all 5 `keepout_solids_XYZ` from Gate 1 `v100_tail_interface.json`,
    shifted axially in `+X` by `eps_dx` (`0.0 mm` nominal, `+5.0 mm` parallax stress test).
    """
    metro = load_metrology()
    solids_spec = metro["eps12v"]["keepout_solids_XYZ"]
    acc: Optional[cq.Workplane] = None
    # Tiny 1e-3 mm inward overlap on face-touching boxes at X=16.0 and Z=3.15 guarantees
    # a single clean manifold solid in OCCT without shrinking any external envelope boundary.
    for name, box in solids_spec.items():
        x0, x1 = float(box["x"][0]) + eps_dx, float(box["x"][1]) + eps_dx
        y0, y1 = float(box["y"][0]), float(box["y"][1])
        z0, z1 = float(box["z"][0]), float(box["z"][1])
        if name == "eps_16awg_bundle_straight":
            x0 -= 0.05  # overlaps into eps_plug_mated_shell [0..16] without changing outer keepout!
        elif name == "eps_latch_arm_and_finger":
            z1 += 0.05  # overlaps 0.05 mm into plug/header [2.65..16.3] for clean 1-solid union!
        b = box_xyz(x0, x1, y0, y1, z0, z1)
        acc = b if acc is None else acc.union(b)
    assert acc is not None
    return acc


def _build_v100_card_body(card_length_x: float = 266.7, include_front_io: bool = True) -> cq.Workplane:
    """
    Internal builder for passive NVIDIA Tesla V100 PCIe 32GB mechanical body (`X in [-L, 0]`)
    anchored directly to `specs/v100_tail_interface.json`:
      - Envelope: `Y = 0..111.15 mm`, `Z = 0..38.80 mm`, `X = -card_length_x..0.0 mm`
      - Backplate `Z = 0.0..2.7 mm`, PCB `Z = 2.7..4.3 mm` w/ latch notch `Y = 78.72..83.24`
      - Recessed fin window `Y = 1.5..110.6, Z = 10.8..36.5` (corner radii 2.5, 2.5, 5.0, 1.0)
      - Aluminum heatsink fins recessed at `X <= -6.5 mm` (stepped over EPS pocket `Y=66.5..90.5`)
      - Bottom rail `H1-H3` threaded M3 holes (`(5.18,8.98), (27.33,8.80), (49.43,8.82)`)
      - Optional PCIe x16 edge fingers & dual-slot front I/O bracket when `include_front_io=True`.
    """
    metro = load_metrology()
    h_y = float(metro["envelope"]["height_Y"])       # 111.15 mm
    t_z = float(metro["envelope"]["thickness_Z"])    # 38.80 mm
    fw = metro["tail_face"]["fin_window_clean"]

    # Main dual-slot card envelope X in [-card_length_x, 0.0]
    body = box_xyz(-card_length_x, 0.0, 0.0, h_y, 0.0, t_z)

    # Cut PCB/backplate EPS latch notch at tail face: Y in [78.72, 83.24], Z in [0.0, 4.5], X in [-6.0, 0.1]
    notch_y0, notch_y1 = metro["eps12v"]["pcb_notch_Y"]
    body = body.cut(box_xyz(-6.0, 0.1, float(notch_y0), float(notch_y1), -0.1, 4.5))

    # Cut recessed tail fin window (depth 38 mm into card; fins start back at X = -6.5 mm)
    recess_pocket_depth = min(card_length_x - 5.0, 38.0)
    win_pts = [
        (float(fw["y_min"]), float(fw["z_min"]), float(fw["corner_radii"]["bottom_left"])),
        (float(fw["y_max"]), float(fw["z_min"]), float(fw["corner_radii"]["bottom_right"])),
        (float(fw["y_max"]), float(fw["z_max"]), float(fw["corner_radii"]["top_right(near spine)"])),
        (float(fw["y_min"]), float(fw["z_max"]), float(fw["corner_radii"]["top_left"])),
    ]
    win_wire = rounded_polygon_wire(make_yz_plane(-recess_pocket_depth), win_pts)
    win_void = extrude_wire_x(win_wire, recess_pocket_depth + 0.2)
    body = body.cut(win_void)

    # Cut bottom-rail notch where EPS-12V right-angle PCB header sits (Y=67.37..89.49, Z=4.3..11.5, X=-14..0)
    hdr = metro["eps12v"]["header_face_photo_box"]
    body = body.cut(box_xyz(-14.0, 0.2, float(hdr["y_min"]), float(hdr["y_max"]), 4.3, 12.0))

    # Add internal aluminum heatsink fin array starting strictly at X <= -6.5 mm (Gate 1 recess_depth)
    fin_x0 = -recess_pocket_depth - 0.5
    fin_x1 = -6.5
    if fin_x1 > fin_x0 + 1.0:
        fins: Optional[cq.Workplane] = None
        # 24 representative axial aluminum fins (0.6 mm thick, ~4.3 mm pitch for clean boolean speed)
        for fy in np.linspace(4.0, 107.5, 24):
            # Step fin bottom up to Z = 17.5 over the EPS-12V header pocket (Y in [66.0, 91.0])
            fz0 = 17.5 if (66.0 <= fy <= 91.0) else 11.2
            fz1 = 36.0 if fy <= 105.0 else 33.5
            f_plate = box_xyz(fin_x0, fin_x1, float(fy) - 0.3, float(fy) + 0.3, fz0, fz1)
            fins = f_plate if fins is None else fins.union(f_plate)
        if fins is not None:
            body = body.union(fins)

    # Drill H1-H3 M3 holes on bottom rail (X = -10.0 .. 0.0 mm)
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        hole = (
            cq.Workplane(make_yz_plane(-10.0))
            .moveTo(float(h["Y"]), float(h["Z"]))
            .circle(1.5)
            .extrude(10.2)
        )
        body = body.cut(hole)

    # Top-spine Torx screw recesses along Y = 111.15 mm
    for sc in metro["m3_holes"]["top_spine_shroud_screws_XZ_on_Y111.15"]:
        sx = float(sc["X"])
        sz = float(sc["Z"])
        if sx > -card_length_x + 4.0:
            dimple = cylinder_along_y(sx, sz, 1.8, h_y - 2.0, h_y + 0.2)
            body = body.cut(dimple)

    if include_front_io and card_length_x >= 200.0:
        # PCIe x16 edge connector goldfingers along bottom PCB plane (Z = 2.7..4.3, Y = -8.5..0.0)
        pcie_key1 = box_xyz(-254.0, -242.0, -8.5, 0.5, 2.7, 4.3)
        pcie_main = box_xyz(-239.5, -165.0, -8.5, 0.5, 2.7, 4.3)
        pcie_hook = box_xyz(-162.0, -155.0, -5.5, 0.5, 2.7, 4.3)
        body = body.union(pcie_key1).union(pcie_main).union(pcie_hook)

        # Dual-slot front PCIe I/O bracket at West end (X = -268.3 .. -266.7)
        io_plate = box_xyz(-268.3, -266.2, -12.0, 120.0, 1.5, 38.2)
        io_top_tab = box_xyz(-268.3, -256.5, 118.4, 120.0, 1.5, 38.2)
        # Cut exhaust louver grille windows in front I/O bracket
        grille_voids: Optional[cq.Workplane] = None
        for gy in np.linspace(12.0, 98.0, 9):
            gv = box_xyz(-269.0, -265.0, float(gy) - 3.2, float(gy) + 3.2, 11.5, 35.0)
            grille_voids = gv if grille_voids is None else grille_voids.union(gv)
        if grille_voids is not None:
            io_plate = io_plate.cut(grille_voids)
        body = body.union(io_plate).union(io_top_tab)

    return body


def build_v100_tail_dummy_with_eps_cable(eps_dx: float = 0.0) -> cq.Workplane:
    """
    Mandatory Gate 3 Reference Solid (`X = -48.0 .. +50.0+eps_dx mm`):
    Combines the exact Gate 1 V100 tail frame, PCB/backplate, recessed fin window,
    internal fins at `X <= -6.5 mm`, `H1-H3` rail holes, AND all 5 `keepout_solids_XYZ`
    for automated boolean collision verification (`0.000000 mm^3` required).
    """
    tail_body = _build_v100_card_body(card_length_x=48.0, include_front_io=False)
    keepout = build_eps_keepout_union(eps_dx=eps_dx)
    return tail_body.union(keepout)


def build_v100_full_card_with_eps_cable(
    eps_dx: float = 0.0,
    include_keepout_boxes: bool = True,
) -> cq.Workplane:
    """
    Full `266.7 x 111.15 x 38.8 mm` NVIDIA Tesla V100 PCIe card (`X = -266.7 .. 0.0 mm`)
    with backplate, PCB, PCIe x16 edge fingers, front dual-slot perforated I/O bracket,
    recessed East fin window, internal fins, and all 5 EPS-12V keepout solids (or realistic
    sculpted Molex plug + curved 16AWG harness when `include_keepout_boxes=False`).
    """
    full_body = _build_v100_card_body(card_length_x=266.7, include_front_io=True)
    if include_keepout_boxes:
        return full_body.union(build_eps_keepout_union(eps_dx=eps_dx))
    return full_body.union(build_realistic_eps_plug_and_cable(eps_dx=eps_dx))


def build_realistic_eps_plug_and_cable(eps_dx: float = 0.0) -> cq.Workplane:
    """
    Build a physically realistic Molex Mini-Fit Jr. 2x4 EPS-12V card header, mated female plug
    with `-Z` latch clip, and smooth upward-curving (`+Y`) 8x16AWG power harness strictly
    contained inside the Gate 1 keepout envelope (for renders and 3D WebGL visualization).
    """
    # Header + mated plug housing (Y = 69.95..87.95, Z = 5.25..15.45, X = -12..+15.5)
    plug = box_xyz(-12.0 + eps_dx, 15.5 + eps_dx, 69.5, 88.4, 4.8, 15.6)
    # -Z release latch clip on female plug (Z = 2.65..4.8, Y = 75.5..82.4, X = 1.5..14.0)
    latch = box_xyz(1.5 + eps_dx, 14.0 + eps_dx, 75.5, 82.4, 2.7, 5.0)
    # Smooth curved 16AWG bundle sweeping from (X=15.0, Y=78.95, Z=10.3) -> (X=34.0, Y=135.0, Z=10.3)
    pts_path = [
        cq.Vector(14.5 + eps_dx, 78.95, 10.35),
        cq.Vector(23.0 + eps_dx, 80.5, 10.35),
        cq.Vector(31.5 + eps_dx, 92.0, 10.35),
        cq.Vector(34.5 + eps_dx, 112.0, 10.35),
        cq.Vector(35.0 + eps_dx, 142.0, 10.35),
    ]
    path_wire = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts_path)])
    prof_plane = cq.Plane(origin=pts_path[0], xDir=(0, 1, 0), normal=(1, 0, 0))
    prof_wire = rounded_polygon_wire(
        prof_plane,
        [(-7.0, -4.0, 2.5), (7.0, -4.0, 2.5), (7.0, 4.0, 2.5), (-7.0, 4.0, 2.5)],
    )
    cable = cq.Workplane("XY").newObject([cq.Solid.sweep(prof_wire, [], path_wire)])
    return plug.union(latch).union(cable)


def build_iso7380_m3x8_screw(hy: float, hz: float, head_seat_x: float = 5.0) -> cq.Workplane:
    """
    Build an ISO 7380 M3 x 8 mm button-head socket screw (`Ø5.7 mm` head x `1.65 mm` tall,
    `Ø3.0 mm` x `8.0 mm` shank) seated at `X = head_seat_x` pointing in `-X` into `(hy, hz)`.
    Verifies `[F-A1]` head clearance (`Z_top <= 8.98 + 2.85 = 11.83 < 12.20 mm`).
    """
    shank = cq.Workplane(make_yz_plane(head_seat_x - 8.0)).moveTo(hy, hz).circle(1.50).extrude(8.0)
    head = (
        cq.Workplane(make_yz_plane(head_seat_x))
        .moveTo(hy, hz)
        .circle(2.85)
        .workplane(offset=1.65)
        .circle(2.10)
        .loft(ruled=True)
    )
    hex_socket = cq.Workplane(make_yz_plane(head_seat_x + 0.65)).moveTo(hy, hz).polygon(6, 2.30).extrude(1.2)
    return shank.union(head).cut(hex_socket)


# ==============================================================================
# 2. V100 Tail Boot (`CS-1` & `CS-2`) + Face Gasket & Stub Foam Band
# ==============================================================================

def _spigot_outer_pts(spigot_clr: float = 0.45, inset: float = 0.0) -> List[Tuple[float, float, float]]:
    """CCW outer YZ contour of the internal stepped fin-window spigot (`CS-1`)."""
    c = spigot_clr + inset
    y0 = 1.50 + c
    y1 = 110.60 - c
    z0 = 10.80 + c
    z1 = 36.50 - c
    yn0 = 65.00 - inset
    yn1 = 92.00 + inset
    zn = 17.00 + inset
    return [
        (y0, z0, max(0.4, 2.50 - c)),
        (yn0, z0, 0.8),
        (yn0, zn, 0.6),
        (yn1, zn, 0.6),
        (yn1, z0, 0.8),
        (y1, z0, max(0.4, 2.50 - c)),
        (y1, z1, max(0.8, 5.00 - c)),
        (y0, z1, max(0.4, 1.00 - min(0.5, c))),
    ]


def _spigot_inner_pts(spigot_clr: float = 0.45, wall: float = 1.60) -> List[Tuple[float, float, float]]:
    """CCW inner YZ aperture contour of the spigot (`CS-1`, `A_aperture ~ 2,042-2,080 mm^2`)."""
    c = spigot_clr + wall
    y0 = 1.50 + c
    y1 = 110.60 - c
    z0 = 10.80 + c
    z1 = 36.50 - c
    yn0 = 65.00 - wall
    yn1 = 92.00 + wall
    zn = 17.00 + wall
    return [
        (y0, z0, max(0.4, 2.50 - c + 0.4)),
        (yn0, z0, 0.6),
        (yn0, zn, 0.8),
        (yn1, zn, 0.8),
        (yn1, z0, 0.6),
        (y1, z0, max(0.4, 2.50 - c + 0.4)),
        (y1, z1, max(0.8, 5.00 - c)),
        (y0, z1, 0.5),
    ]


def build_tail_boot(
    spigot_clr: float = 0.45,
    eps_dx: float = 0.0,
) -> cq.Workplane:
    """
    Build the Locked Gate 2 Championship Spec V100 Tail Boot (`CS-1` & `CS-2`):
      - Mandatory `3.0 mm` internal fin-window spigot (`X = -3.0..0.0`, `1.6 mm` wall,
        `spigot_clr = 0.45 mm/side`, `0.6 x 45 deg` tip lead-in, EPS notch `Y=65..92` to `Z=17.0`).
      - `[F-A2]` Rib-free `0.60 mm/side` `Y`-cradles (`X = -8.0..+1.5`, `Z = 12.0..36.0`,
        `Y = [-2.20, -0.60]` & `[111.75, 113.35]`).
      - `3.5 mm` End Plate (`X = +1.5..+5.0`) with `Ø6.5 x 1.5` compression-limiter bosses
        (`X = 0.0..+1.5`) & `Ø4.4` holes at `H1-H3` (`Z_min = 3.50 > 3.15`).
      - `[F-A1]` Lower boot outer floor `Z_out >= 12.20 mm` for `X >= +5.0 mm` clearing
        `ISO 7380 M3x8` button heads (`Z_head <= 11.83 mm`).
      - `+Y` pocket rigid feed (`Y = 92.0..110.15`) sealing down to `Z_out = 11.25` over
        `X = -3.0..+3.5` then ramping at `~40 deg` to `Z_out = 20.20` by `X = +13.5 mm`;
        EPS bridge ramping `17.0 -> 20.2` over `X = +4.5..+9.5 mm`.
      - L-duct (`X = +13.5..+55.5+eps_dx`, `1.8 mm` wall) -> C1 transition loft
        (`X = +55.5..+63.0`) -> Convex `102.0 x 27.6 mm` (`R7`, `2.0 mm` wall) stadium stub
        (`X = +63.0..+78.0`) centered at `(Y=55.0, Z=24.0)` with `0.8 mm` foam keeper ridges
        (`Z_max = 38.60 < 38.80 mm`) and `0.5 x 0.5 mm` witness groove at `X = +60.0 mm`.
    """
    metro = load_metrology()
    wall_spig = 1.60
    wall_duct = 1.80
    wall_stub = 2.00

    x_loft0 = 55.5 + eps_dx
    x_stub0 = 63.0 + eps_dx
    x_stub1 = 78.0 + eps_dx
    x_witness = 60.0 + eps_dx

    y0_s = 1.50 + spigot_clr     # 1.95 at clr=0.45
    y1_s = 110.60 - spigot_clr   # 110.15 at clr=0.45
    z0_s = 10.80 + spigot_clr    # 11.25 at clr=0.45

    # --- A. Spigot (X = -3.0 .. +2.0 mm) with 0.6 x 45 deg lead-in chamfer ---
    w_sp_tip = rounded_polygon_wire(make_yz_plane(-3.0), _spigot_outer_pts(spigot_clr, inset=0.60))
    w_sp_nom = rounded_polygon_wire(make_yz_plane(-2.4), _spigot_outer_pts(spigot_clr, inset=0.0))
    w_sp_end = rounded_polygon_wire(make_yz_plane(2.0), _spigot_outer_pts(spigot_clr, inset=0.0))
    # Single continuous multi-section ruled loft avoids zero-thickness coplanar seam at X = -2.4!
    spig_outer = loft_wires([w_sp_tip, w_sp_nom, w_sp_end], ruled=True)

    w_sp_in0 = rounded_polygon_wire(make_yz_plane(-3.2), _spigot_inner_pts(spigot_clr, wall=wall_spig))
    spig_void = extrude_wire_x(w_sp_in0, 5.4)  # X = -3.2 .. +2.2
    spigot_shell = spig_outer.cut(spig_void)

    # --- B. Rib-free Y-Cradles ([F-A2], X = -8.0 .. +2.0 mm, Z = 12.0 .. 36.0 mm) ---
    # 0.60 mm/side clearance to [0.0, 111.15] -> [-2.20, -0.60] and [111.75, 113.35]
    cradle_bot = (
        cq.Workplane(make_xy_plane(12.0))
        .polyline([(-8.0, -2.20), (2.0, -2.20), (2.0, -0.60), (-7.4, -0.60), (-8.0, -1.20)])
        .close()
        .extrude(24.0)
    )
    cradle_top = (
        cq.Workplane(make_xy_plane(12.0))
        .polyline([(-8.0, 113.35), (2.0, 113.35), (2.0, 111.75), (-7.4, 111.75), (-8.0, 112.35)])
        .close()
        .extrude(24.0)
    )

    # --- C. End Plate (X = +1.5 .. +5.0 mm) + Compression Limiters + 45 deg Wing Gussets ---
    plate_pts = [
        (-0.90, 3.50, 1.0),
        (65.00, 3.50, 0.8),
        (65.00, 17.00, 0.5),
        (92.00, 17.00, 0.5),
        (92.00, 7.80, 0.8),
        (112.60, 7.80, 1.0),
        (112.60, 38.45, 2.2),
        (-0.90, 38.45, 2.0),
    ]
    plate_main = extrude_wire_x(rounded_polygon_wire(make_yz_plane(1.5), plate_pts), 3.5)
    # 45-deg print-safe gusset behind the +Y bottom rail apron (X = 5.0..8.45, Y = 92.0..110.15, Z = 7.80..11.25)
    apron_plus_y_gusset = extrude_xz_y(
        [(4.8, 7.80), (5.0, 7.80), (8.45, z0_s + 0.2), (4.8, z0_s + 0.2)],
        92.00,
        y1_s - 1.5,
    )
    # Cradle mounting wings on End Plate (Z = 12.0..36.0) + 45 deg print-safe gussets on +X side
    wing_bot = (
        cq.Workplane(make_xy_plane(12.0))
        .polyline([(1.5, -2.20), (5.0, -2.20), (5.0 + (y0_s + 2.20), y0_s + 0.5), (1.5, y0_s + 0.5)])
        .close()
        .extrude(24.0)
    )
    wing_top = (
        cq.Workplane(make_xy_plane(12.0))
        .polyline([(1.5, 113.35), (5.0, 113.35), (5.0, y1_s - 0.5), (1.5, y1_s - 0.5)])
        .close()
        .extrude(24.0)
    )
    # Upper +Y wing 45 deg gusset kept strictly at Z >= 20.20 mm so it stays 100% outside keepouts
    wing_top_gusset = (
        cq.Workplane(make_xy_plane(20.20))
        .polyline([(4.8, 113.35), (5.0 + (113.35 - y1_s), y1_s - 0.5), (4.8, y1_s - 0.5)])
        .close()
        .extrude(15.80)
    )
    plate_solid = plate_main.union(apron_plus_y_gusset).union(wing_bot).union(wing_top).union(wing_top_gusset)

    # Ø6.5 x 1.5 mm printed compression-limiter bosses at H1-H3 (X = 0.0 .. +1.5 mm)
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        hy, hz = float(h["Y"]), float(h["Z"])
        boss = cq.Workplane(make_yz_plane(0.0)).moveTo(hy, hz).circle(3.25).extrude(1.8)
        plate_solid = plate_solid.union(boss)

    # Drill Ø4.4 mm clearance holes through limiters & End Plate (X = -0.2 .. +5.2 mm)
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        hy, hz = float(h["Y"]), float(h["Z"])
        hole = cq.Workplane(make_yz_plane(-0.2)).moveTo(hy, hz).circle(2.20).extrude(5.4)
        plate_solid = plate_solid.cut(hole)

    # --- D. L-Duct + [F-A1] Floor + +Y Pocket 40-deg Ramp + EPS Bridge Ramp (X = +1.5..x_loft0) ---
    # Over X = 50.5..55.5 (where Z_out >= 20.20 > 19.30 keepout ceiling), gently pre-align Y from
    # [1.95, 110.15] to [4.00, 106.00] so full +4.0 mm axial x ±1.5 mm radial float enters the
    # 108.0 x 33.6 R10 collector mouth at X = 60.0 with 0.000000 mm^3 rigid interference!
    x_ytaper = x_loft0 - 5.0  # 50.5 + eps_dx
    lduct_out_pts = [
        (y0_s, 12.20, 2.2),
        (63.80, 12.20, 1.5),
        (63.80, 20.20, 0.4),
        (y1_s, 20.20, 2.2),
        (y1_s, 38.00, 4.8),
        (y0_s, 38.00, 2.2),
    ]
    lduct_out_east_pts = [
        (4.00, 12.20, 4.5),
        (63.80, 12.20, 1.5),
        (63.80, 20.20, 0.4),
        (106.00, 20.20, 4.5),
        (106.00, 37.80, 7.0),
        (4.00, 37.80, 6.8),
    ]
    lduct_in_pts = [
        (y0_s + wall_duct, 12.20 + wall_duct, 1.2),
        (63.80 - wall_duct, 12.20 + wall_duct, 1.0),
        (63.80 - wall_duct, 20.20 + wall_duct, 0.8),
        (y1_s - wall_duct, 20.20 + wall_duct, 1.2),
        (y1_s - wall_duct, 38.00 - wall_duct, 3.0),
        (y0_s + wall_duct, 38.00 - wall_duct, 1.2),
    ]
    lduct_in_east_pts = [
        (4.00 + wall_duct, 12.20 + wall_duct, 3.0),
        (63.80 - wall_duct, 12.20 + wall_duct, 1.0),
        (63.80 - wall_duct, 20.20 + wall_duct, 0.8),
        (106.00 - wall_duct, 20.20 + wall_duct, 3.0),
        (106.00 - wall_duct, 37.80 - wall_duct, 5.0),
        (4.00 + wall_duct, 37.80 - wall_duct, 5.0),
    ]
    lduct_outer = loft_wires([
        rounded_polygon_wire(make_yz_plane(4.6), lduct_out_pts),
        rounded_polygon_wire(make_yz_plane(x_ytaper), lduct_out_pts),
        rounded_polygon_wire(make_yz_plane(x_loft0), lduct_out_east_pts),
    ], ruled=True)

    # +Y Pocket outer feed & 40-deg ramp: Y in [92.00, y1_s], Z_out = z0_s (X<=3.5) -> 20.20 (X=13.5)
    pocket_outer = extrude_xz_y(
        [(1.5, z0_s), (3.5, z0_s), (13.5, 20.20), (13.5, 24.5), (1.5, 24.5)],
        91.50,
        y1_s - 2.2,
    )
    # EPS Bridge outer ramp: Y in [63.80, 92.00], Z_out = 17.00 (X<=4.5) -> 20.20 (X=9.5)
    bridge_outer = extrude_xz_y(
        [(4.3, 17.00), (9.5, 20.20), (9.5, 24.5), (4.3, 24.5)],
        63.80,
        92.20,
    )

    # Internal air-path void across End Plate + Ramps + L-Duct (X = +1.4 .. x_loft0 + 0.1)
    w_in_plate_west = rounded_polygon_wire(make_yz_plane(1.4), _spigot_inner_pts(spigot_clr, wall=wall_spig))
    plate_in_east_pts = [
        (y0_s + wall_duct, 12.20 + wall_duct, 1.2),
        (65.00 - wall_spig, 12.20 + wall_duct, 0.6),
        (65.00 - wall_spig, 18.80, 0.8),
        (92.00 + wall_spig, 18.80, 0.8),
        (92.00 + wall_spig, z0_s + wall_spig + 0.6, 0.6),
        (y1_s - wall_duct, z0_s + wall_spig + 0.6, 1.2),
        (y1_s - wall_duct, 38.00 - wall_duct, 3.0),
        (y0_s + wall_duct, 38.00 - wall_duct, 1.2),
    ]
    w_in_plate_east = rounded_polygon_wire(make_yz_plane(5.2), plate_in_east_pts)
    plate_core_void = loft_wires([w_in_plate_west, w_in_plate_east], ruled=True)

    lduct_core_void = loft_wires([
        rounded_polygon_wire(make_yz_plane(4.8), lduct_in_pts),
        rounded_polygon_wire(make_yz_plane(x_ytaper), lduct_in_pts),
        rounded_polygon_wire(make_yz_plane(x_loft0 + 0.15), lduct_in_east_pts),
    ], ruled=True)
    pocket_in_void = extrude_xz_y(
        [
            (1.4, z0_s + wall_spig),
            (3.5, z0_s + wall_spig),
            (13.5, 20.20 + wall_duct),
            (13.5, 26.0),
            (1.4, 26.0),
        ],
        92.00 + wall_duct,
        y1_s - wall_duct,
    )
    bridge_in_void = extrude_xz_y(
        [
            (1.4, 17.00 + wall_spig),
            (4.3, 17.00 + wall_spig),
            (9.5, 20.20 + wall_duct),
            (9.5, 26.0),
            (1.4, 26.0),
        ],
        63.80 - wall_duct,
        92.00 + wall_spig,
    )

    duct_section = (
        plate_solid.union(lduct_outer).union(pocket_outer).union(bridge_outer)
        .cut(plate_core_void)
        .cut(lduct_core_void)
        .cut(pocket_in_void)
        .cut(bridge_in_void)
    )

    # --- E. Analytical C1 Transition Loft (X = x_loft0 .. x_stub0) ---
    # Stub OD = 102.0 (Y) x 27.6 (Z), R_out = 7.0, ID = 98.0 x 23.6, R_in = 5.0 @ (Y=55.0, Z=24.0)
    def _boot_loft_pts(w: float, wall_off: float = 0.0) -> List[Tuple[float, float, float]]:
        y0 = 4.00 + wall_off
        y_step = (63.80 - wall_off) * (1.0 - w) + 63.80 * w
        y1 = 106.00 - wall_off
        z_bot_lo = (12.20 + wall_off) * (1.0 - w) + (10.20 + wall_off) * w
        z_bot_hi = (20.20 + wall_off) * (1.0 - w) + (10.20 + wall_off) * w
        z_top = 37.80 - wall_off
        r_c = (4.5 - 0.8 * wall_off) * (1.0 - w) + (7.0 - wall_off) * w
        r_tr = 7.0 - wall_off
        return [
            (y0, z_bot_lo, r_c),
            (y_step, z_bot_lo, max(0.35, 1.5 * (1.0 - w))),
            (y_step, z_bot_hi, max(0.35, 0.4 + 0.4 * (1.0 - w))),
            (y1, z_bot_hi, r_c),
            (y1, z_top, r_tr),
            (y0, z_top, r_tr - 0.2 * (1.0 - w)),
        ]

    # Taper the overlap tail 0.35 mm INTO the 2.0 mm stub wall at x_stub0 + 0.45 so the union
    # with stub_shell meets transversely (zero tangential NURBS-vs-cylinder grazing edges!)
    loft_outer = loft_wires([
        rounded_polygon_wire(make_yz_plane(x_loft0 - 0.25), _boot_loft_pts(0.0, +0.25)),
        rounded_polygon_wire(make_yz_plane(x_loft0 + 0.05), _boot_loft_pts(0.0, 0.0)),
        rounded_polygon_wire(make_yz_plane(x_loft0 + 1.80), _boot_loft_pts(0.18, 0.0)),
        rounded_polygon_wire(make_yz_plane(x_stub0 - 1.60), _boot_loft_pts(0.84, 0.0)),
        rounded_rect_wire_yz(x_stub0 - 0.02, 55.0, 24.0, 102.0, 27.6, 7.0),
        rounded_rect_wire_yz(x_stub0 + 0.45, 55.0, 24.0, 101.2, 26.8, 6.6),
    ], ruled=False)

    loft_inner = loft_wires([
        rounded_polygon_wire(make_yz_plane(x_loft0 - 0.45), _boot_loft_pts(0.0, wall_duct - 0.20)),
        rounded_polygon_wire(make_yz_plane(x_loft0 + 0.05), _boot_loft_pts(0.0, wall_duct)),
        rounded_polygon_wire(make_yz_plane(x_loft0 + 1.80), _boot_loft_pts(0.18, 1.84)),
        rounded_polygon_wire(make_yz_plane(x_stub0 - 1.60), _boot_loft_pts(0.84, 1.96)),
        rounded_rect_wire_yz(x_stub0 - 0.02, 55.0, 24.0, 98.0, 23.6, 5.0),
        rounded_rect_wire_yz(x_stub0 + 0.65, 55.0, 24.0, 98.5, 24.1, 5.25),
    ], ruled=False)

    stub_void = extrude_wire_x(rounded_rect_wire_yz(x_stub0 - 0.05, 55.0, 24.0, 98.0, 23.6, 5.0), 15.4)
    lduct_end_void = extrude_wire_x(rounded_polygon_wire(make_yz_plane(x_loft0 - 0.4), lduct_in_east_pts), 0.50)
    loft_shell = loft_outer.cut(loft_inner).cut(stub_void).cut(lduct_end_void)

    # Cut 45-deg print-safe 0.5 x 0.5 mm Docking Witness Groove around outer perimeter at X = 60.0 + eps_dx
    w_gro_out0 = rounded_rect_wire_yz(x_witness - 0.35, 55.0, 25.0, 108.0, 34.0, 9.0)
    w_gro_out1 = rounded_rect_wire_yz(x_witness + 0.35, 55.0, 25.0, 108.0, 34.0, 9.0)
    w_gro_in0 = rounded_rect_wire_yz(x_witness - 0.35, 55.0, 24.0, 103.2, 28.8, 7.6)
    w_gro_mid = rounded_rect_wire_yz(x_witness, 55.0, 24.0, 101.0, 26.6, 6.5)
    w_gro_in1 = rounded_rect_wire_yz(x_witness + 0.35, 55.0, 24.0, 103.2, 28.8, 7.6)
    witness_cutter = loft_wires([w_gro_out0, w_gro_out1], ruled=True).cut(
        loft_wires([w_gro_in0, w_gro_mid], ruled=True).union(loft_wires([w_gro_mid, w_gro_in1], ruled=True))
    )
    loft_shell = loft_shell.cut(witness_cutter)

    # --- F. Convex Stadium Stub (X = x_stub0 .. x_stub1) + 0.8 mm Foam Keeper Ridges ---
    stub_base = extrude_wire_x(rounded_rect_wire_yz(x_stub0 - 0.05, 55.0, 24.0, 102.0, 27.6, 7.0), 14.05)
    stub_tip = loft_wires([
        rounded_rect_wire_yz(x_stub1 - 1.1, 55.0, 24.0, 102.0, 27.6, 7.0),
        rounded_rect_wire_yz(x_stub1, 55.0, 24.0, 100.2, 25.8, 6.1),
    ], ruled=True)
    stub_outer = stub_base.union(stub_tip)
    for xr in [64.0 + eps_dx, 74.5 + eps_dx]:
        r_collar = (
            loft_wires([
                rounded_rect_wire_yz(xr - 0.5, 55.0, 24.0, 101.0, 26.6, 6.5),
                rounded_rect_wire_yz(xr + 0.25, 55.0, 24.0, 103.6, 29.2, 7.8),
            ], ruled=True)
            .union(extrude_wire_x(rounded_rect_wire_yz(xr + 0.2, 55.0, 24.0, 103.6, 29.2, 7.8), 0.6))
            .union(loft_wires([
                rounded_rect_wire_yz(xr + 0.75, 55.0, 24.0, 103.6, 29.2, 7.8),
                rounded_rect_wire_yz(xr + 1.5, 55.0, 24.0, 101.0, 26.6, 6.5),
            ], ruled=True))
        )
        stub_outer = stub_outer.union(r_collar)

    stub_shell = stub_outer.cut(stub_void)

    boot = (
        spigot_shell
        .union(cradle_bot)
        .union(cradle_top)
        .union(duct_section)
        .union(loft_shell)
        .union(stub_shell)
    )
    return boot


def _face_gasket_c_profile_pts(spigot_clr: float = 0.45) -> List[Tuple[float, float, float]]:
    """
    CCW single-loop die-cuttable C-profile for `gasket_v100_tail` (`CS-1` & `CS-7`):
    Open across the `Y = 64.5..92.5` EPS notch (where no `X=0` card wall exists above the header)
    with >= 1.80..3.00 mm minimum land width on every rail, side, and roof strip!
    """
    y_in0 = 1.50 + spigot_clr - 0.25   # 1.70 mm at clr=0.45 (-Y side strip = 2.50 mm wide)
    y_in1 = 110.60 - spigot_clr + 0.25 # 110.40 mm at clr=0.45 (+Y spine strip = 2.15 mm wide)
    z_in0 = 10.80 + spigot_clr - 0.25  # 11.00 mm at clr=0.45 (+Y bottom strip = 3.00 mm wide)
    z_in1 = 36.50 - spigot_clr + 0.20  # 36.25 mm at clr=0.45 (top roof strip = 2.20 mm wide)
    return [
        (-0.80, 3.00, 0.9),     # -Y bottom-left outer (gives >=1.80 mm ligament below Ø8 H1-H3 holes!)
        (64.50, 3.00, 0.8),     # -Y rail right end before EPS notch
        (64.50, z_in0, 0.8),    # step into inner window bottom
        (y_in0, z_in0, 1.5),    # inner bottom-left corner
        (y_in0, z_in1, 0.8),    # inner top-left corner
        (y_in1, z_in1, 4.2),    # inner top-right corner
        (y_in1, z_in0, 1.5),    # inner bottom-right corner
        (92.50, z_in0, 0.8),    # +Y rail inner left end
        (92.50, 8.00, 0.8),     # +Y rail outer bottom-left (3.00 mm wide land!)
        (112.55, 8.00, 0.9),    # +Y bottom-right outer
        (112.55, 38.45, 2.2),   # +Y top-right outer
        (-0.80, 38.45, 1.8),    # -Y top-left outer
    ]


def build_face_gasket(
    spigot_clr: float = 0.45,
    thickness: float = 2.0,
) -> cq.Workplane:
    """
    Build the `2.0 mm` (compressing to `1.5 mm` at `X = 0.0..+1.5 mm`) soft closed-cell
    EPDM C-frame face gasket (`CS-1` & `CS-7`), with >= 1.8 mm land width everywhere,
    open EPS notch, and `Ø8.0 mm` holes clearing the `Ø6.5 mm` `H1-H3` limiter bosses.
    """
    metro = load_metrology()
    c_pts = _face_gasket_c_profile_pts(spigot_clr)
    gasket = extrude_wire_x(rounded_polygon_wire(make_yz_plane(0.0), c_pts), thickness)
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        hy, hz = float(h["Y"]), float(h["Z"])
        gasket = gasket.cut(cq.Workplane(make_yz_plane(-0.2)).moveTo(hy, hz).circle(4.0).extrude(thickness + 0.4))
    return gasket


def build_face_gasket_2d_section(spigot_clr: float = 0.45) -> cq.Workplane:
    """Return a planar XY 2D profile at exact `Z = 0.0` for 1:1 laser/die-cut DXF export."""
    metro = load_metrology()
    c_pts = _face_gasket_c_profile_pts(spigot_clr)
    xy = make_xy_plane(0.0)
    flat = cq.Workplane("XY").newObject([cq.Face.makeFromWires(rounded_polygon_wire(xy, c_pts))]).extrude(0.5)
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        flat = flat.cut(cq.Workplane("XY").workplane(offset=-0.1).moveTo(float(h["Y"]), float(h["Z"])).circle(4.0).extrude(0.8))
    return flat.section(0.25).translate((0.0, 0.0, -0.25))


def build_stub_foam_band(
    foam_t: float = 4.8,
    slip_gap: float = 3.0,
    compressed: bool = True,
    eps_dx: float = 0.0,
) -> cq.Workplane:
    """
    Build the `4.8 x 9.5 mm` closed-cell EPDM PSA foam seal band (`X = 65.0..74.5 mm`)
    on the convex `102.0 x 27.6 mm` (`R7`) stub (`compressed=True` -> `3.0 mm` docked radial thickness).
    """
    rad_t = slip_gap if compressed else foam_t
    x0 = 65.0 + eps_dx
    w_out = rounded_rect_wire_yz(x0, 55.0, 24.0, 102.0 + 2.0 * rad_t, 27.6 + 2.0 * rad_t, 7.0 + rad_t)
    w_in = rounded_rect_wire_yz(x0 - 0.1, 55.0, 24.0, 102.0, 27.6, 7.0)
    return extrude_wire_x(w_out, 9.5).cut(extrude_wire_x(w_in, 9.7))


# ==============================================================================
# 3. Vaned Collector Manifold (`CS-3` & `CS-4`, Parametric `card_count=5|4`, `P_gpu`)
# ==============================================================================

def _build_cosine_vane_solid(
    x_te: float,
    x_le: float,
    z_te_rig: float,
    z_le_rig: float,
    thickness: float = 2.0,
    y_min: float = -18.0,
    y_max: float = 145.0,
) -> cq.Workplane:
    """
    Build a planar-in-Y cosine S-curve splitter vane (`t = 2.0 mm`) with an exact `R = 1.0 mm`
    rounded leading edge at `X = x_le` (`+175.0 mm`) and square trailing edge at `X = x_te` (`+105.0 mm`).
    """
    r_le = 0.5 * thickness
    x_arc_center = x_le - r_le  # cosine curve runs from x_te to x_arc_center; R1.0 nose reaches x_le!
    length = x_arc_center - x_te
    n_pts = 45
    xs = np.linspace(x_te, x_arc_center, n_pts)
    upper_pts: List[Tuple[float, float]] = []
    lower_pts: List[Tuple[float, float]] = []

    for x in xs:
        u = (x_arc_center - float(x)) / length  # 0 at LE, 1 at TE
        zc = z_le_rig + (z_te_rig - z_le_rig) * 0.5 * (1.0 - math.cos(math.pi * u))
        dz_dx = -(z_te_rig - z_le_rig) * (0.5 * math.pi / length) * math.sin(math.pi * u)
        # Normal to tangent (1, dz_dx) in (X, Z) is (-dz_dx, 1) / hypot(1, dz_dx)
        inv_norm = 1.0 / math.hypot(1.0, dz_dx)
        nx = -dz_dx * inv_norm
        nz = 1.0 * inv_norm
        upper_pts.append((float(x) + r_le * nx, zc + r_le * nz))
        lower_pts.append((float(x) - r_le * nx, zc - r_le * nz))

    p3 = lambda xz: cq.Vector(float(xz[0]), float(y_min), float(xz[1]))

    e_upper = cq.Edge.makeSpline([p3(p) for p in upper_pts])
    # Semicircular R = 1.0 mm leading edge around (x_arc_center, z_le_rig) reaching (x_le, z_le_rig)
    e_le_arc = cq.Edge.makeThreePointArc(
        p3(upper_pts[-1]),
        p3((x_le, z_le_rig)),
        p3(lower_pts[-1]),
    )
    e_lower = cq.Edge.makeSpline([p3(p) for p in reversed(lower_pts)])
    e_te_flat = cq.Edge.makeLine(p3(lower_pts[0]), p3(upper_pts[0]))

    wire = cq.Wire.assembleEdges([e_upper, e_le_arc, e_lower, e_te_flat])
    face = cq.Face.makeFromWires(wire)
    solid = cq.Solid.extrudeLinear(face, cq.Vector(0.0, y_max - y_min, 0.0))
    return cq.Workplane("XY").newObject([solid])


def build_collector_manifold(
    card_count: int = 5,
    P_gpu: float = 50.0,
    slip_gap: float = 3.0,
    eps_dx: float = 0.0,
) -> cq.Workplane:
    """
    Build the Locked Gate 2 Championship Spec Vaned Collector Manifold (`CS-3` & `CS-4`):
      - `card_count` (`5` or `4`) female sockets: `108.0 x 33.6 mm` (`R10`, `18.0 mm` deep
        `X = +60..+78`, `3.0 x 30 deg` mouth chamfer, `2.5 mm` walls -> `113.0 x 38.6 mm` OD).
      - `R = 8.0 mm` contoured bellmouth entries with `40 deg` gothic-arch V-saddles (`X = +80->+78`).
      - `25.0 mm` shared cross-flow equalization chamber (`X = +105.0 -> +80.0 mm`).
      - Cosine S-curve `2.0 mm` splitter vanes (`X = +175.0 -> +105.0 mm`, `R1.0` LE):
          * `card_count == 5`: 4 vanes `Z_LE = [±11.4, ±35.1] -> Z_TE = [±0.5*P, ±1.5*P]`
          * `card_count == 4`: 3 vanes `Z_LE = [0.0, ±28.68] -> Z_TE = [0.0, ±1.0*P]`
      - Gate 1 locked `150.0 / 142.0 mm` (`4.0 mm` wall, `L = 50.0 mm` `X = +177..+227`,
        `5 mm` tip taper `148.5->150.0`, `Ø153.0 mm` `45 deg` bead @ `12.0 mm` from tip,
        `35.0 mm` clamp landing, `R3.0` root transition) 6" inlet spigot at `(Y_c=63.0, Z_rig=+4.60)`.
      - Two underside `M5` (`5.5 x 16.0 mm` axial X-slot) gantry mounting feet at `Y = -12.0 mm`
        (`Z_rig = ±80.0 mm` for `card_count=5`).
      - Follows `concept_carbon.md` §3.4 (`hollow each axial sub-stage individually before unioning`)
        for 100% `isValid() == True` across `P_gpu = 40.64 .. 60.0 mm`.
    """
    if card_count not in (4, 5):
        raise ValueError(f"card_count must be 4 or 5, got {card_count}")
    if not (40.60 <= P_gpu <= 60.5):
        raise ValueError(f"P_gpu={P_gpu} outside supported range [40.64, 60.0] mm")

    dx = eps_dx
    y_port = 55.0
    z_port_center = 4.60  # Card #3 Z_local=24.00 -> Z_rig = 24.00 - 19.40 = +4.60 mm
    y_spig = 63.0
    z_spig = 4.60
    t_wall = 2.50

    h_bore = 102.0 + 2.0 * slip_gap    # 108.0 mm
    w_bore = 27.6 + 2.0 * slip_gap     # 33.6 mm
    r_bore = 7.0 + slip_gap            # 10.0 mm
    h_sock_out = h_bore + 2.0 * t_wall  # 113.0 mm (Y in [-1.5, 111.5])
    w_sock_out = w_bore + 2.0 * t_wall  # 38.6 mm (< 40.64 mm!)
    r_sock_out = r_bore + t_wall        # 12.5 mm

    port_z_centers = [
        z_port_center + (i - 0.5 * (card_count - 1)) * P_gpu
        for i in range(card_count)
    ]

    # --- Stage 1: Female Slip Sockets + R8 Bellmouths + 40-deg V-Saddles (X = 60..80+dx) ---
    sockets_outer: Optional[cq.Workplane] = None
    sockets_void: Optional[cq.Workplane] = None
    chamfer_dr = 3.0 * math.tan(math.radians(30.0))  # 1.732 mm radial lead-in

    for zc in port_z_centers:
        # Outer socket barrel X = 60..80.0, tapering 0.4 mm inward into the X=80..82.5 bulkhead over X=80..80.8
        # so the union with Stage 2 meets transversely with zero tangential grazing!
        s_w0 = rounded_rect_wire_yz(60.0 + dx, y_port, zc, h_sock_out, w_sock_out, r_sock_out)
        s_w1 = rounded_rect_wire_yz(80.05 + dx, y_port, zc, h_sock_out, w_sock_out, r_sock_out)
        s_w2 = rounded_rect_wire_yz(80.9 + dx, y_port, zc, h_sock_out - 1.0, w_sock_out - 1.0, r_sock_out - 0.5)
        s_out = extrude_wire_x(s_w0, 20.05).union(loft_wires([s_w1, s_w2], ruled=True))
        sockets_outer = s_out if sockets_outer is None else sockets_outer.union(s_out)

        # Socket bore: 3x30 deg mouth chamfer (X=60..63), full unobstructed 108.0x33.6 R10 straight
        # bore through X=82.8 (+4.8 mm past nominal X=78.0 stub tip, guaranteeing 0.000 mm^3 collision
        # across full CS-3 ±4.0 mm axial & ±1.5 mm radial float!), then outward R=8.0 bellmouth flare
        # (X=82.5..90.5) meeting adjacent bays in 40-deg V-saddles!
        w_mouth0 = rounded_rect_wire_yz(
            59.8 + dx, y_port, zc, h_bore + 2.0 * chamfer_dr, w_bore + 2.0 * chamfer_dr, r_bore + chamfer_dr
        )
        w_mouth1 = rounded_rect_wire_yz(63.0 + dx, y_port, zc, h_bore, w_bore, r_bore)
        void_mouth = loft_wires([w_mouth0, w_mouth1], ruled=True)
        void_bore = extrude_wire_x(rounded_rect_wire_yz(62.9 + dx, y_port, zc, h_bore, w_bore, r_bore), 19.9)

        # Outward-only R=8.0 mm bellmouth flare from full 108.0 x 33.6 R10 bore at X=82.5 into bay width
        bell_wires = []
        z_flare_max = max(w_bore + 4.0, min(P_gpu + 2.5, w_bore + 2.0 * 8.0))
        for ang_deg in [0.0, 22.5, 45.0, 67.5, 90.0]:
            ang = math.radians(ang_deg)
            xb = 82.5 + dx + 8.0 * math.sin(ang)
            wb = w_bore + (z_flare_max - w_bore) * (1.0 - math.cos(ang))
            bell_wires.append(rounded_rect_wire_yz(xb, y_port, zc, h_bore, wb, r_bore))
        void_bell = loft_wires(bell_wires, ruled=False)

        s_void = void_mouth.union(void_bore).union(void_bell)
        sockets_void = s_void if sockets_void is None else sockets_void.union(s_void)

    # Support-free 40-deg external gothic-arch bridges between adjacent sockets (printed X=60 down)
    for i in range(card_count - 1):
        z_mid_gap = 0.5 * (port_z_centers[i] + port_z_centers[i + 1])
        half_gap = 0.5 * (P_gpu - w_sock_out) + 2.5
        arch_dx = half_gap / math.tan(math.radians(40.0))
        x_arch_base = max(61.0 + dx, 80.0 + dx - arch_dx)
        arch = extrude_xz_y(
            [
                (x_arch_base, z_mid_gap - half_gap),
                (80.2 + dx, z_mid_gap),
                (x_arch_base, z_mid_gap + half_gap),
                (80.6 + dx, z_mid_gap + half_gap),
                (80.6 + dx, z_mid_gap - half_gap),
            ],
            y_port - 0.5 * h_sock_out + 6.0,
            y_port + 0.5 * h_sock_out - 6.0,
        )
        assert sockets_outer is not None
        sockets_outer = sockets_outer.union(arch)

    assert sockets_outer is not None and sockets_void is not None
    stage1_sockets = sockets_outer.cut(sockets_void)

    # --- Stages 2, 3 & 4: Continuous Equalization Chamber (X=80..105) + Diffuser (X=105..177) + 6" Spigot (X=177..227) ---
    w_plen_out = (card_count - 1) * P_gpu + w_sock_out  # 238.6 mm at N=5, P=50
    w_plen_in = w_plen_out - 2.0 * t_wall
    h_plen_in = h_sock_out - 2.0 * t_wall               # 108.0 mm

    u_diff = [0.0, 0.14, 0.28, 0.42, 0.58, 0.72, 0.86, 1.0]

    def _make_body_wires(
        x_start_chamber: float,
        h0: float,
        w0: float,
        r0: float,
        d_spig: float,
        include_spigot_end: bool,
        tip_d: Optional[float] = None,
    ) -> List[cq.Wire]:
        r_spig = 0.5 * d_spig - 0.05
        ws = [rounded_rect_wire_yz(x_start_chamber + dx, y_port, z_port_center, h0, w0, r0)]
        for u in u_diff:
            w = 0.5 * (1.0 - math.cos(math.pi * u))
            xp = 105.0 + dx + 72.0 * u
            yc = y_port * (1.0 - w) + y_spig * w
            hh = h0 * (1.0 - w) + d_spig * w
            ww = w0 * (1.0 - w) + d_spig * w
            rr = r0 * (1.0 - w) + r_spig * w
            ws.append(rounded_rect_wire_yz(xp, yc, z_spig, hh, ww, rr))
        if include_spigot_end:
            if tip_d is not None:
                ws.append(rounded_rect_wire_yz(222.0 + dx, y_spig, z_spig, d_spig, d_spig, r_spig))
                ws.append(rounded_rect_wire_yz(227.0 + dx, y_spig, z_spig, tip_d, tip_d, 0.5 * tip_d - 0.05))
            else:
                ws.append(rounded_rect_wire_yz(227.5 + dx, y_spig, z_spig, d_spig, d_spig, r_spig))
        return ws

    body_outer = loft_wires(
        _make_body_wires(80.0, h_sock_out, w_plen_out, r_sock_out, 150.0, True, tip_d=148.5),
        ruled=True,
    )
    body_inner = loft_wires(
        _make_body_wires(84.5, h_plen_in, w_plen_in, r_bore, 142.0, True, tip_d=None),
        ruled=True,
    )
    vane_clip_vol = loft_wires(
        _make_body_wires(104.5, h_plen_in + 1.8, w_plen_in + 1.8, r_bore + 0.9, 143.8, False),
        ruled=True,
    )
    plen_clip = extrude_wire_x(
        rounded_rect_wire_yz(79.5 + dx, y_port, z_port_center, h_plen_in, w_plen_in, r_bore),
        12.5,
    )

    def _spig_wire(x_pos: float, rad: float) -> cq.Wire:
        return rounded_rect_wire_yz(x_pos, y_spig, z_spig, 2.0 * rad, 2.0 * rad, rad - 0.05)

    spig_bead = (
        loft_wires([_spig_wire(212.5 + dx, 74.20), _spig_wire(214.6 + dx, 76.50)], ruled=True)
        .union(extrude_wire_x(_spig_wire(214.5 + dx, 76.50), 1.0))
        .union(loft_wires([_spig_wire(215.4 + dx, 76.50), _spig_wire(217.5 + dx, 74.20)], ruled=True))
    )

    if card_count == 5:
        vane_pairs_rel = [
            (-1.5 * P_gpu, -35.1),
            (-0.5 * P_gpu, -11.4),
            (+0.5 * P_gpu, +11.4),
            (+1.5 * P_gpu, +35.1),
        ]
    else:
        vane_pairs_rel = [
            (-1.0 * P_gpu, -28.68),
            (0.0, 0.0),
            (+1.0 * P_gpu, +28.68),
        ]

    vanes_acc: Optional[cq.Workplane] = None
    for z_te_rel, z_le_rel in vane_pairs_rel:
        v = _build_cosine_vane_solid(
            x_te=105.0 + dx,
            x_le=175.0 + dx,
            z_te_rig=z_port_center + z_te_rel,
            z_le_rig=z_spig + z_le_rel,
            thickness=2.0,
        )
        vanes_acc = v if vanes_acc is None else vanes_acc.union(v)

    assert vanes_acc is not None
    vanes_clipped = vanes_acc.intersect(vane_clip_vol)
    stage234_body = (
        body_outer.union(spig_bead)
        .cut(body_inner)
        .cut(sockets_void.intersect(plen_clip))
        .union(vanes_clipped)
    )

    # --- Stage 5: Two Underside M5 Gantry Mounting Feet (Y = -12.0 mm, Z_rig = ±80.0 mm) ---
    z_foot_mag = 80.0 if card_count == 5 else min(80.0, 0.5 * w_plen_out - 18.0)
    feet_acc: Optional[cq.Workplane] = None
    for zf in [-z_foot_mag if card_count == 5 else (z_port_center - z_foot_mag),
               +z_foot_mag if card_count == 5 else (z_port_center + z_foot_mag)]:
        foot_body = (
            cq.Workplane(make_xy_plane(zf - 15.0))
            .polyline([
                (69.5 + dx, -0.5),
                (80.0 + dx, -12.0),
                (106.0 + dx, -12.0),
                (112.0 + dx, -6.0),
                (112.0 + dx, 0.4),
                (69.5 + dx, 0.4),
            ])
            .close()
            .extrude(30.0)
        )
        head_pocket = box_xyz(79.0 + dx, 107.0 + dx, -6.0, -1.6, zf - 6.5, zf + 6.5)
        m5_slot = slot_x_along_y(93.0 + dx, zf, 16.0, 5.5, -13.0, -4.5)
        f_part = foot_body.cut(head_pocket).cut(m5_slot).cut(body_inner).cut(sockets_void)
        feet_acc = f_part if feet_acc is None else feet_acc.union(f_part)

    assert feet_acc is not None
    collector = (
        stage1_sockets
        .union(stage234_body)
        .union(feet_acc)
    )
    return collector


# ==============================================================================
# 4. Auxiliary Tooling (`CS-7`): Blank Plug, $2 Fit Gauge, Slip Coupon, Latch Hook
# ==============================================================================

def build_blank_plug(slip_gap: float = 3.0) -> cq.Workplane:
    """
    Build the 4-Card Port Blanking Plug (`CS-7`):
      - `102.0 x 27.6 mm` (`R7`) closed-end stub replica (`16.0 mm` insertion depth `X = 0..16.0`,
        `2.4 mm` wall, closed cap at `X = 16.0`), `0.8 mm` foam keeper ridges,
      - `3.0 mm` dust-stop flange (`113.0 x 38.6 mm` `R12.5` at `X = -3.0..0.0`),
      - Print-safe finger pull-tab (`32.0 x 10.0 x 11.0 mm` at `X = -14.0..-3.0`) with `Ø5.0 mm` lanyard hole.
    """
    flange = extrude_wire_x(
        rounded_rect_wire_yz(-3.0, 55.0, 24.0, 108.0 + 5.0, 33.6 + 5.0, 12.5),
        3.0,
    )
    stub_base = extrude_wire_x(rounded_rect_wire_yz(0.0, 55.0, 24.0, 102.0, 27.6, 7.0), 15.0)
    stub_tip = loft_wires([
        rounded_rect_wire_yz(15.0, 55.0, 24.0, 102.0, 27.6, 7.0),
        rounded_rect_wire_yz(16.0, 55.0, 24.0, 100.0, 25.6, 6.0),
    ], ruled=True)
    stub_hollow = extrude_wire_x(rounded_rect_wire_yz(0.0, 55.0, 24.0, 97.2, 22.8, 4.6), 13.5)

    ridges: Optional[cq.Workplane] = None
    for xr0 in [2.0, 12.5]:
        rw0 = rounded_rect_wire_yz(xr0 - 0.5, 55.0, 24.0, 102.0, 27.6, 7.0)
        rw1 = rounded_rect_wire_yz(xr0 + 0.3, 55.0, 24.0, 103.6, 29.2, 7.8)
        rw2 = rounded_rect_wire_yz(xr0 + 0.7, 55.0, 24.0, 103.6, 29.2, 7.8)
        rw3 = rounded_rect_wire_yz(xr0 + 1.5, 55.0, 24.0, 102.0, 27.6, 7.0)
        r_seg = (
            loft_wires([rw0, rw1], ruled=True)
            .union(extrude_wire_x(rw1, 0.4))
            .union(loft_wires([rw2, rw3], ruled=True))
        )
        ridges = r_seg if ridges is None else ridges.union(r_seg)

    # Pull handle on -X side (printed handle-tip down at X=-14.0 with 45-deg flare into flange!)
    tab = loft_wires([
        rounded_rect_wire_yz(-14.0, 55.0, 24.0, 34.0, 9.0, 3.0),
        rounded_rect_wire_yz(-3.0, 55.0, 24.0, 46.0, 14.0, 4.0),
    ], ruled=True)
    lanyard = cylinder_along_y(-9.0, 24.0, 2.5, 35.0, 75.0)

    assert ridges is not None
    return flange.union(stub_base).union(stub_tip).union(ridges).cut(stub_hollow).union(tab.cut(lanyard))


def build_card_fit_gauge(spigot_clr: float = 0.45) -> cq.Workplane:
    """
    Build the `$2` 1-Card Caliper & Fit Verification Gauge (`CS-7`):
      1. `3.0 mm` stepped L-spigot ring (`X = -3.0..0.0`) at `0.45 mm` nominal clearance
         with calibrated `0.30 mm` (`+0.15` proud pad) and `0.80 mm` (`-0.35` recessed step)
         feeler zones along the window edges.
      2. `1.6 mm` datum plate (`X = 0.0..+1.6`, flush with `Y = 0..111.15`, `Z = 3.5..38.80` for `V1`).
      3. `1.0 mm` pitch vernier tick combs (`0.4 mm` raised ticks, every 5th tick elongated)
         along the aperture edges on `+X` face.
      4. `Ø3.20 mm` `H1-H3` screw pin-check holes at `(5.18,8.98), (27.33,8.80), (49.43,8.82)`.
      5. Graduated `2.0 mm` EPS sight notches along `Y = 65..92` + `X = 0` header-face datum bridge.
      6. `6.5 mm` stepped fin-depth probe tongue (`3.0 / 5.0 / 6.5 mm` steps) on the `+Y` end.
    """
    metro = load_metrology()
    # 1.6 mm Datum Plate X = 0.0 .. +1.6 mm (flush to Y=0.0..111.15, Z=3.5..38.80)
    plate_pts = [
        (0.00, 3.50, 0.8),
        (65.00, 3.50, 0.5),
        (65.00, 17.00, 0.5),
        (92.00, 17.00, 0.5),
        (92.00, 10.80, 0.5),
        (111.15, 10.80, 0.8),
        (111.15, 38.80, 1.0),
        (0.00, 38.80, 1.0),
    ]
    plate = extrude_wire_x(rounded_polygon_wire(make_yz_plane(0.0), plate_pts), 1.60)

    # 3.0 mm Spigot Ring X = -3.0 .. +0.1 mm at nominal 0.45 mm clearance
    sp_out = extrude_wire_x(rounded_polygon_wire(make_yz_plane(-3.0), _spigot_outer_pts(spigot_clr, 0.0)), 3.2)
    ap_void = extrude_wire_x(rounded_polygon_wire(make_yz_plane(-3.5), _spigot_inner_pts(spigot_clr, 1.80)), 6.0)
    gauge = plate.union(sp_out).cut(ap_void)

    # Calibrated 0.30 mm clearance feeler pads (+0.15 mm outward from 0.45 nominal) on top & bottom edges
    pad_030_top = box_xyz(-2.0, 0.1, 18.0, 32.0, 35.0, 36.50 - 0.30)
    pad_030_bot = box_xyz(-2.0, 0.1, 18.0, 32.0, 10.80 + 0.30, 12.2)
    gauge = gauge.union(pad_030_top).union(pad_030_bot)
    # Calibrated 0.80 mm clearance relief step (-0.35 mm inward from 0.45 nominal) at Y = 38..52
    rel_080_top = box_xyz(-3.2, -0.5, 38.0, 52.0, 36.50 - 0.80, 37.0)
    rel_080_bot = box_xyz(-3.2, -0.5, 38.0, 52.0, 10.5, 10.80 + 0.80)
    gauge = gauge.cut(rel_080_top).cut(rel_080_bot)

    # Ø3.20 mm H1-H3 pin-check holes
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        gauge = gauge.cut(
            cq.Workplane(make_yz_plane(-0.5)).moveTo(float(h["Y"]), float(h["Z"])).circle(1.60).extrude(3.0)
        )

    # 1.0 mm Vernier tick comb along top aperture bar (Y = 10..100, every 1 mm; every 5th tick longer)
    ticks: Optional[cq.Workplane] = None
    for mm in range(10, 101):
        t_len = 2.8 if (mm % 5 == 0) else 1.5
        tk = box_xyz(1.5, 1.95, float(mm) - 0.20, float(mm) + 0.20, 38.80 - t_len, 38.80)
        ticks = tk if ticks is None else ticks.union(tk)
    # EPS sight notches every 2.0 mm along Y = 66..90 on the Z = 17.0 bridge edge
    for ym in range(66, 91, 2):
        n_depth = 1.6 if (ym % 10 == 0) else 0.8
        gauge = gauge.cut(box_xyz(-3.5, 2.5, float(ym) - 0.35, float(ym) + 0.35, 17.0, 17.0 + n_depth))

    # 6.5 mm Stepped Fin-Depth Probe Tongue on +Y end (Y = 111.15 .. 117.65, steps at 3.0, 5.0, 6.5 mm)
    probe_65 = box_xyz(0.0, 1.60, 111.0, 111.15 + 6.50, 20.0, 26.0)
    probe_50 = box_xyz(0.0, 1.60, 111.0, 111.15 + 5.00, 26.0, 30.0)
    probe_30 = box_xyz(0.0, 1.60, 111.0, 111.15 + 3.00, 30.0, 34.0)

    assert ticks is not None
    return gauge.union(ticks).union(probe_65).union(probe_50).union(probe_30).cut(ap_void)


def build_slip_joint_coupon(slip_gap: float = 3.0) -> cq.Workplane:
    """
    Build the `$0.40` Slip-Joint Verification Coupon (`CS-7`):
    Combines a `20.0 mm` convex stub ring (`102.0 x 27.6 R7`, `2.0 mm` wall, `0.8 mm` keeper ridges)
    and a `25.0 mm` female socket ring (`108.0 x 33.6 R10` bore, `3x30 deg` mouth chamfer, `2.5 mm` wall)
    joined on the print bed (`Z = 0`) by a thin `1.6 mm` breakaway sprue tab (`1` connected solid).
    """
    xy0 = make_xy_plane(0.0)
    # Male stub ring centered at (X=0, Y=0), extruded +20 mm in +Z
    st_pts_out = [(-51.0, -13.8, 7.0), (51.0, -13.8, 7.0), (51.0, 13.8, 7.0), (-51.0, 13.8, 7.0)]
    st_pts_in = [(-49.0, -11.8, 5.0), (49.0, -11.8, 5.0), (49.0, 11.8, 5.0), (-49.0, 11.8, 5.0)]
    stub = cq.Workplane("XY").newObject([cq.Face.makeFromWires(rounded_polygon_wire(xy0, st_pts_out))]).extrude(20.0)
    for zr in [3.5, 14.0]:
        rw0 = rounded_polygon_wire(make_xy_plane(zr - 0.5), st_pts_out)
        rw1 = rounded_polygon_wire(
            make_xy_plane(zr + 0.3),
            [(-51.8, -14.6, 7.8), (51.8, -14.6, 7.8), (51.8, 14.6, 7.8), (-51.8, 14.6, 7.8)],
        )
        rw2 = rounded_polygon_wire(
            make_xy_plane(zr + 0.7),
            [(-51.8, -14.6, 7.8), (51.8, -14.6, 7.8), (51.8, 14.6, 7.8), (-51.8, 14.6, 7.8)],
        )
        rw3 = rounded_polygon_wire(make_xy_plane(zr + 1.5), st_pts_out)
        stub = stub.union(loft_wires([rw0, rw1], True)).union(loft_wires([rw1, rw2], True)).union(loft_wires([rw2, rw3], True))
    stub_in = cq.Workplane("XY").newObject([
        cq.Face.makeFromWires(rounded_polygon_wire(make_xy_plane(-0.2), st_pts_in))
    ]).extrude(20.5)
    stub = stub.cut(stub_in)

    # Female socket ring centered at (X=0, Y=42.0), extruded +25 mm in +Z
    hb = 51.0 + slip_gap       # 54.0 -> 108.0
    wb = 13.8 + slip_gap       # 16.8 -> 33.6
    rb = 7.0 + slip_gap        # 10.0
    ho, wo, ro = hb + 2.5, wb + 2.5, rb + 2.5
    yc_s = 42.0
    so_pts = [(-ho, yc_s - wo, ro), (ho, yc_s - wo, ro), (ho, yc_s + wo, ro), (-ho, yc_s + wo, ro)]
    si_pts = [(-hb, yc_s - wb, rb), (hb, yc_s - wb, rb), (hb, yc_s + wb, rb), (-hb, yc_s + wb, rb)]
    dr = 3.0 * math.tan(math.radians(30.0))
    sm_pts = [(-hb - dr, yc_s - wb - dr, rb + dr), (hb + dr, yc_s - wb - dr, rb + dr),
              (hb + dr, yc_s + wb + dr, rb + dr), (-hb - dr, yc_s + wb + dr, rb + dr)]
    sthr_pts = [(-49.0, yc_s - 11.8, 5.0), (49.0, yc_s - 11.8, 5.0), (49.0, yc_s + 11.8, 5.0), (-49.0, yc_s + 11.8, 5.0)]

    sock_out = cq.Workplane("XY").newObject([cq.Face.makeFromWires(rounded_polygon_wire(xy0, so_pts))]).extrude(25.0)
    sock_bore = cq.Workplane("XY").newObject([cq.Face.makeFromWires(rounded_polygon_wire(make_xy_plane(-0.1), si_pts))]).extrude(18.2)
    sock_chamf = loft_wires([
        rounded_polygon_wire(make_xy_plane(22.0), si_pts),
        rounded_polygon_wire(make_xy_plane(25.1), sm_pts),
    ], ruled=True)
    sock_bore_top = cq.Workplane("XY").newObject([cq.Face.makeFromWires(rounded_polygon_wire(make_xy_plane(6.8), si_pts))]).extrude(15.4)
    sock_throat = cq.Workplane("XY").newObject([cq.Face.makeFromWires(rounded_polygon_wire(make_xy_plane(-0.2), sthr_pts))]).extrude(25.5)
    sock = sock_out.cut(sock_bore_top).cut(sock_chamf).cut(sock_throat)

    # Scored 1.6 mm breakaway sprue tab on Z = 0..1.4 mm connecting Y=13.5..23.5
    sprue = box_xyz(-3.0, 3.0, 13.0, yc_s - wo + 1.0, 0.0, 1.4)
    return stub.union(sock).union(sprue)


def build_eps_latch_hook() -> cq.Workplane:
    """
    Build the `$0.10` EPS-12V Release Latch Hook Tool (`CS-7`):
    `120.0 x 8.0 x 3.0 mm` flat-printed spatula with a `2.0 mm` latch-depressing hook tip
    and a `Ø4.5 mm` lanyard hole on the handle end.
    """
    pts = [
        (0.0, -4.0, 3.8),
        (106.0, -4.0, 1.0),
        (118.0, -2.5, 0.5),
        (120.0, -2.5, 0.4),
        (120.0, 2.2, 0.4),
        (117.6, 2.2, 0.4),
        (117.6, 0.2, 0.5),
        (106.0, 2.5, 2.0),
        (95.0, 4.0, 2.0),
        (0.0, 4.0, 3.8),
    ]
    hook = cq.Workplane("XY").newObject([cq.Face.makeFromWires(rounded_polygon_wire(make_xy_plane(0.0), pts))]).extrude(3.0)
    hole = cq.Workplane("XY").workplane(offset=-0.2).moveTo(7.0, 0.0).circle(2.25).extrude(3.4)
    return hook.cut(hole)


# ==============================================================================
# 5. Upstream Air Train, 2020 Gantry & Risers (Full-System Visualization)
# ==============================================================================

def _revolve_profile_along_axis(
    p0: Tuple[float, float, float],
    axis_dir: Tuple[float, float, float],
    xr_inner_outer: List[Tuple[float, float, float]],
) -> cq.Workplane:
    """Build a hollow or solid axisymmetric component along `(p0, axis_dir)` from `(s, r_in, r_out)` stations."""
    ax = np.array(axis_dir, dtype=float)
    ax = ax / float(np.linalg.norm(ax))
    up = np.array([0.0, 0.0, 1.0]) if abs(ax[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
    xdir = np.cross(up, ax)
    xdir = xdir / float(np.linalg.norm(xdir))
    orig = np.array(p0, dtype=float)

    outer_acc: Optional[cq.Workplane] = None
    inner_acc: Optional[cq.Workplane] = None
    for i in range(len(xr_inner_outer) - 1):
        sa, ria, roa = xr_inner_outer[i]
        sb, rib, rob = xr_inner_outer[i + 1]
        pa = cq.Plane(origin=tuple(orig + sa * ax), xDir=tuple(xdir), normal=tuple(ax))
        pb = cq.Plane(origin=tuple(orig + sb * ax), xDir=tuple(xdir), normal=tuple(ax))
        wa_o = cq.Workplane(pa).circle(roa).val()
        wb_o = cq.Workplane(pb).circle(rob).val()
        seg_o = loft_wires([wa_o, wb_o], ruled=True)
        outer_acc = seg_o if outer_acc is None else outer_acc.union(seg_o)
        if ria > 0.5 and rib > 0.5:
            wa_i = cq.Workplane(pa).circle(ria).val()
            wb_i = cq.Workplane(pb).circle(rib).val()
            seg_i = loft_wires([wa_i, wb_i], ruled=True)
            inner_acc = seg_i if inner_acc is None else inner_acc.union(seg_i)

    assert outer_acc is not None
    return outer_acc.cut(inner_acc) if inner_acc is not None else outer_acc


def build_pcie_riser_30cm(z_rig_card_pcb: float, z_rig_mb_slot: float) -> cq.Workplane:
    """
    Model an EZDIY-FAB 30 cm Straight (180 deg) PCIe Gen 4 x16 Riser Cable
    hanging straight down (`-Y`) from the V100 goldfingers (`Y = -8.5 mm`) and sweeping
    smoothly into the TYAN S8030GM2NE ATX motherboard slot at `Y = -165.0 mm`.
    """
    gpu_sock = box_xyz(-256.0, -153.0, -23.0, -1.0, z_rig_card_pcb - 4.2, z_rig_card_pcb + 5.8)
    mb_plug = box_xyz(-256.0, -153.0, -168.0, -150.0, z_rig_mb_slot - 3.5, z_rig_mb_slot + 4.5)
    pts = [
        cq.Vector(-205.0, -22.0, z_rig_card_pcb + 0.8),
        cq.Vector(-205.0, -58.0, z_rig_card_pcb + 0.25 * (z_rig_mb_slot - z_rig_card_pcb)),
        cq.Vector(-205.0, -115.0, z_rig_card_pcb + 0.75 * (z_rig_mb_slot - z_rig_card_pcb)),
        cq.Vector(-205.0, -152.0, z_rig_mb_slot + 0.5),
    ]
    path = cq.Wire.assembleEdges([cq.Edge.makeSpline(pts)])
    pl = cq.Plane(origin=pts[0], xDir=(1, 0, 0), normal=(0, -1, 0))
    prof = rounded_polygon_wire(pl, [(-44.0, -1.1, 0.4), (44.0, -1.1, 0.4), (44.0, 1.1, 0.4), (-44.0, 1.1, 0.4)])
    ribbon = cq.Workplane("XY").newObject([cq.Solid.sweep(prof, [], path)])
    return gpu_sock.union(mb_plug).union(ribbon)


def build_upstream_air_train(
    P_gpu: float = 50.0,
    eps_dx: float = 0.0,
) -> Dict[str, cq.Workplane]:
    """
    Build the complete physical upstream air train & 2020 T-slot gantry (`specs/duct_train_and_electrical_bom.md`):
      1. `gantry_2020_frame`: Veddha 2020 frame rails + Rear Manifold Support Crossbar (`Y=-35..-15`)
         + `3 mm` EPDM isolation pad (`Y=-15..-12`) + `M5x10` gantry bolts + TYAN ATX motherboard deck.
      2. `flex_duct_6in_r6`: `6"` R6 insulated acoustic flex duct with smooth `45 deg` vertical-plane
         (`X-Y`) bend (`CS-5` installation rule) from Collector `Y=63.0` spigot to upstream axis `Y=5.0`.
      3. `ac_sdr86_reducer`: `AC-SDR86` `8" -> 6"` galvanized steel reducer (`L=213 mm`, `149.5 -> 199.5 OD`).
      4. `ac_rca8_coupler_1` & `ac_rca8_coupler_2`: `2x AC-RCA8` `8"` NBR rubber vibration couplers (`W=70 mm`).
      5. `ac_dsa8_silencer`: `AC-DSA8` `8"` wave-crest acoustic duct silencer (`684 x 278 mm` OD).
      6. `ai_cls8_blower`: `AI-CLS8` AC Infinity CLOUDLINE PRO S8 `8"` EC mixed-flow blower + `AC-FGS8` guard.
    """
    dx = eps_dx
    z_spig = 4.60
    y_spig = 63.0
    y_train = 5.0  # Places AC-DSA8 (R=139 -> Y_bot = -134 mm) nicely near lower frame bench plane!

    # 1. 2020 T-Slot Gantry & Frame Structure
    # Rear Manifold Support Crossbar (400 mm long along Z, centered at X=93+dx, Y=-35..-15)
    rear_bar = box_xyz(83.0 + dx, 103.0 + dx, -35.0, -15.0, -200.0, 200.0)
    epdm_pad_l = box_xyz(80.0 + dx, 106.0 + dx, -15.0, -12.0, -96.0, -64.0)
    epdm_pad_r = box_xyz(80.0 + dx, 106.0 + dx, -15.0, -12.0, 64.0, 96.0)
    # Two vertical 2020 gantry uprights at Z = ±190 mm (Y = -195 .. +105)
    up_l = box_xyz(83.0 + dx, 103.0 + dx, -195.0, 105.0, -200.0, -180.0)
    up_r = box_xyz(83.0 + dx, 103.0 + dx, -195.0, 105.0, 180.0, 200.0)
    # Front GPU I/O bracket 2020 rail (at X = -278..-258, Y = 100..120) & front card nose bar
    front_io_bar = box_xyz(-278.0, -258.0, 98.4, 118.4, -200.0, 200.0)
    front_nose_bar = box_xyz(-120.0, -100.0, -20.0, 0.0, -200.0, 200.0)
    # Lower Veddha side rails (X = -278 .. +103, Y = -195..-175, Z = ±190) & motherboard tray
    base_l = box_xyz(-278.0, 103.0 + dx, -195.0, -175.0, -200.0, -180.0)
    base_r = box_xyz(-278.0, 103.0 + dx, -195.0, -175.0, 180.0, 200.0)
    base_f = box_xyz(-278.0, -258.0, -195.0, -175.0, -200.0, 200.0)
    base_b = box_xyz(83.0 + dx, 103.0 + dx, -195.0, -175.0, -200.0, 200.0)
    mb_board = box_xyz(-270.0, -19.0, -173.0, -168.0, -152.5, 152.5)

    gantry = (
        rear_bar.union(epdm_pad_l).union(epdm_pad_r)
        .union(up_l).union(up_r)
        .union(front_io_bar).union(front_nose_bar)
        .union(base_l).union(base_r).union(base_f).union(base_b)
        .union(mb_board)
    )

    # 2. 6" R6 Insulated Acoustic Flex Duct (X = 182+dx .. 540+dx, smooth 45-deg vertical S-bend Y=63 -> Y=5)
    x_flex0 = 182.0 + dx
    x_flex1 = 540.0 + dx
    flex_pts = [
        cq.Vector(x_flex0, y_spig, z_spig),
        cq.Vector(x_flex0 + 75.0, y_spig, z_spig),
        cq.Vector(x_flex0 + 180.0, 0.5 * (y_spig + y_train), z_spig),
        cq.Vector(x_flex1 - 75.0, y_train, z_spig),
        cq.Vector(x_flex1, y_train, z_spig),
    ]
    flex_path = cq.Wire.assembleEdges([cq.Edge.makeSpline(flex_pts)])
    pl_f = make_yz_plane(x_flex0)
    flex_outer = cq.Workplane("XY").newObject([
        cq.Solid.sweep(cq.Workplane(pl_f).moveTo(y_spig, z_spig).circle(92.0).val(), [], flex_path)
    ])
    flex_inner = cq.Workplane("XY").newObject([
        cq.Solid.sweep(cq.Workplane(pl_f).moveTo(y_spig, z_spig).circle(75.5).val(), [], flex_path)
    ])
    # Worm-gear SS clamps at J4 (manifold spigot X=196) and J3 (reducer collar X=522)
    clamp_j4 = _revolve_profile_along_axis((194.0 + dx, y_spig, z_spig), (1, 0, 0), [(0, 75.2, 80.5), (14, 75.2, 80.5)])
    clamp_j3 = _revolve_profile_along_axis((x_flex1 - 24.0, y_train, z_spig), (1, 0, 0), [(0, 75.2, 80.5), (14, 75.2, 80.5)])
    flex_duct = flex_outer.cut(flex_inner).union(clamp_j4).union(clamp_j3)

    # 3. AC-SDR86 8"->6" Galvanized Tapered Reducer (L = 213 mm: X = 502+dx .. 715+dx)
    # 38 mm 6" collar (OD 149.5) + 137 mm cone + 38 mm 8" collar (OD 199.5)
    x_red0 = x_flex1 - 38.0  # 502.0 + dx (slips 38 mm inside 6" flex duct!)
    reducer = _revolve_profile_along_axis(
        (x_red0, y_train, z_spig),
        (1, 0, 0),
        [
            (0.0, 73.2, 74.75),
            (38.0, 73.2, 74.75),
            (175.0, 98.2, 99.75),
            (213.0, 98.2, 99.75),
        ],
    )

    # 4. Joint J2: AC-RCA8 #1 (8" NBR Rubber Coupler, W=70 mm, 2 mm vibration gap at X = 715..717)
    x_rca_a = x_red0 + 213.0 - 34.0  # 681.0 + dx .. 751.0 + dx
    coupler_j2 = _revolve_profile_along_axis(
        (x_rca_a, y_train, z_spig),
        (1, 0, 0),
        [
            (0.0, 99.8, 106.0),
            (8.0, 99.8, 109.0),
            (22.0, 99.8, 109.0),
            (24.0, 99.8, 106.0),
            (46.0, 99.8, 106.0),
            (48.0, 99.8, 109.0),
            (62.0, 99.8, 109.0),
            (70.0, 99.8, 106.0),
        ],
    )

    # 5. AC-DSA8 8" Inline Duct Silencer (Overall L = 684 mm, Shell OD = 278 mm, 2x 38.1 mm collars OD = 199.0)
    x_sil0 = x_red0 + 213.0 + 2.0  # 717.0 + dx .. 1401.0 + dx
    silencer = _revolve_profile_along_axis(
        (x_sil0, y_train, z_spig),
        (1, 0, 0),
        [
            (0.0, 98.25, 99.50),
            (38.1, 98.25, 99.50),
            (41.0, 98.25, 139.00),
            (643.0, 98.25, 139.00),
            (645.9, 98.25, 99.50),
            (684.0, 98.25, 99.50),
        ],
    )

    # 6. Joint J1: AC-RCA8 #2 (8" NBR Rubber Coupler between Silencer & Blower, 2 mm gap at X = 1401..1403)
    x_rca_b = x_sil0 + 684.0 - 34.0  # 1367.0 + dx .. 1437.0 + dx
    coupler_j1 = _revolve_profile_along_axis(
        (x_rca_b, y_train, z_spig),
        (1, 0, 0),
        [
            (0.0, 99.8, 106.0),
            (8.0, 99.8, 109.0),
            (22.0, 99.8, 109.0),
            (24.0, 99.8, 106.0),
            (46.0, 99.8, 106.0),
            (48.0, 99.8, 109.0),
            (62.0, 99.8, 109.0),
            (70.0, 99.8, 106.0),
        ],
    )

    # 7. AI-CLS8 AC Infinity CLOUDLINE PRO S8 8" EC Mixed-Flow Blower (L = 303 mm: X = 1403..1706+dx) + Pedestal + Guard
    x_blw0 = x_sil0 + 684.0 + 2.0  # 1403.0 + dx
    blower_body = _revolve_profile_along_axis(
        (x_blw0, y_train, z_spig),
        (1, 0, 0),
        [
            (0.0, 96.5, 99.50),
            (38.0, 96.5, 99.50),
            (68.0, 95.0, 126.0),
            (151.5, 65.0, 132.0),  # mixed-flow motor hub & outer volute
            (235.0, 95.0, 126.0),
            (265.0, 96.5, 99.50),
            (303.0, 96.5, 99.50),
        ],
    )
    blower_foot = box_xyz(x_blw0 + 85.0, x_blw0 + 218.0, y_train - 142.0, y_train - 115.0, z_spig - 95.0, z_spig + 95.0)
    uis_box = box_xyz(x_blw0 + 125.0, x_blw0 + 185.0, y_train + 122.0, y_train + 146.0, z_spig - 28.0, z_spig + 28.0)
    intake_guard = _revolve_profile_along_axis(
        (x_blw0 + 295.0, y_train, z_spig),
        (1, 0, 0),
        [(0.0, 99.6, 103.5), (14.0, 99.6, 103.5), (18.0, 10.0, 101.0)],
    )
    blower = blower_body.union(blower_foot).union(uis_box).union(intake_guard)

    return {
        "gantry_2020_frame": gantry,
        "flex_duct_6in_r6": flex_duct,
        "ac_sdr86_reducer": reducer,
        "ac_rca8_coupler_j2": coupler_j2,
        "ac_dsa8_silencer": silencer,
        "ac_rca8_coupler_j1": coupler_j1,
        "ai_cls8_blower": blower,
    }


# ==============================================================================
# 6. Multi-Card Assembly Builders & Automated Verification Suite
# ==============================================================================

def card_z_rig_offset(card_idx: int, card_count: int = 5, P_gpu: float = 50.0) -> float:
    """
    Return the rig `Z_rig` coordinate corresponding to `Z_local = 0.0 mm` (backplate)
    for card `card_idx` (`0 .. card_count - 1`).
    At `card_count = 5, P_gpu = 50.0`, Card #2 (`card_idx=2`, 3rd card) has mid-plane `Z_rig = 0.0`,
    so `Z_local = 0.0` sits at `Z_rig = -19.40 mm`.
    """
    z_mid = (card_idx - 0.5 * (card_count - 1)) * P_gpu
    return z_mid - 19.40


def translate_card_to_rig(part: cq.Workplane, card_idx: int, card_count: int = 5, P_gpu: float = 50.0) -> cq.Workplane:
    """Translate a card-local `(X, Y, Z)` CadQuery object into global rig coordinates."""
    dz = card_z_rig_offset(card_idx, card_count=card_count, P_gpu=P_gpu)
    return part.translate((0.0, 0.0, dz))


def boolean_intersection_volume_mm3(a: cq.Workplane, b: cq.Workplane) -> float:
    """
    Compute exact 3D OCCT boolean intersection volume (`mm^3`) between `a` and `b`.
    Fast-rejects non-overlapping bounding boxes and safely handles empty `TopoDS_Shape` results.
    """
    va = a.val()
    vb = b.val()
    bba = va.BoundingBox()
    bbb = vb.BoundingBox()
    if (
        bba.xmax < bbb.xmin - 1e-6 or bbb.xmax < bba.xmin - 1e-6
        or bba.ymax < bbb.ymin - 1e-6 or bbb.ymax < bba.ymin - 1e-6
        or bba.zmax < bbb.zmin - 1e-6 or bbb.zmax < bba.zmin - 1e-6
    ):
        return 0.0
    op = BRepAlgoAPI_Common(va.wrapped, vb.wrapped)
    op.Build()
    if not op.IsDone():
        raise RuntimeError("OCCT BRepAlgoAPI_Common failed to complete.")
    shp = op.Shape()
    if shp is None or shp.IsNull():
        return 0.0
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shp, props)
    vol = float(props.Mass())
    return 0.0 if abs(vol) < 1e-9 else vol


def build_5card_assembly(
    P_gpu: float = 50.0,
    eps_dx: float = 0.0,
    spigot_clr: float = 0.45,
    slip_gap: float = 3.0,
    foam_t: float = 4.8,
) -> cq.Assembly:
    """
    Build the complete 5-Card Assembly (`assembly_5card.step`) with `5x` V100 tail dummies
    with EPS-12V keepout solids, `5x` EPDM face gaskets, `15x` ISO 7380 M3x8 screws,
    `5x` V100 tail boots, `5x` compressed stub foam bands, and `1x` 5-port vaned collector.
    """
    metro = load_metrology()
    assy = cq.Assembly(name="v100_5card_cooling_assembly")

    dummy_local = build_v100_tail_dummy_with_eps_cable(eps_dx=eps_dx)
    gasket_local = build_face_gasket(spigot_clr=spigot_clr, thickness=1.50)
    boot_local = build_tail_boot(spigot_clr=spigot_clr, eps_dx=eps_dx)
    foam_local = build_stub_foam_band(foam_t=foam_t, slip_gap=slip_gap, compressed=True, eps_dx=eps_dx)
    collector = build_collector_manifold(card_count=5, P_gpu=P_gpu, slip_gap=slip_gap, eps_dx=eps_dx)

    screws_local: Optional[cq.Workplane] = None
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        sc = build_iso7380_m3x8_screw(float(h["Y"]), float(h["Z"]), head_seat_x=5.0)
        screws_local = sc if screws_local is None else screws_local.union(sc)

    for idx in range(5):
        dz = card_z_rig_offset(idx, card_count=5, P_gpu=P_gpu)
        loc = cq.Location(cq.Vector(0.0, 0.0, dz))
        assy.add(dummy_local, name=f"v100_dummy_card_{idx+1}", loc=loc, color=cq.Color(0.22, 0.24, 0.27, 1.0))
        assy.add(gasket_local, name=f"face_gasket_{idx+1}", loc=loc, color=cq.Color(0.10, 0.10, 0.10, 1.0))
        if screws_local is not None:
            assy.add(screws_local, name=f"m3_screws_{idx+1}", loc=loc, color=cq.Color(0.78, 0.80, 0.82, 1.0))
        assy.add(boot_local, name=f"tail_boot_{idx+1}", loc=loc, color=cq.Color(0.16, 0.42, 0.68, 1.0))
        assy.add(foam_local, name=f"stub_foam_band_{idx+1}", loc=loc, color=cq.Color(0.15, 0.15, 0.15, 1.0))

    assy.add(collector, name="collector_5card", loc=cq.Location(cq.Vector(0, 0, 0)), color=cq.Color(0.18, 0.55, 0.45, 1.0))
    return assy
