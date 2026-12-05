#!/usr/bin/env python3
"""
Gate 3 High-Resolution Engineering Cross-Sections & Full-Train Multi-View Render Suite.

Generates all 5 Championship-Spec engineering PNGs in `renders/`:
  1. `renders/full_system_air_train_iso.png`
  2. `renders/tail_insertion_cross_section_XZ.png`
  3. `renders/tail_insertion_cross_section_YZ.png`
  4. `renders/collector_internal_vanes_cutaway.png`
  5. `renders/printable_kit_build_plate_layout.png`
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
RENDERS_DIR = PROJECT_ROOT / "renders"
EXPORTS_DIR = PROJECT_ROOT / "cad_exports"
sys.path.insert(0, str(SCRIPT_DIR))

import v100_cooling_system as vcs  # noqa: E402
from mesh_section_utils import (  # noqa: E402
    cq_to_trimesh,
    draw_sliced_solid_on_ax,
    render_meshes_vtk_offscreen,
    slice_mesh_to_2d_loops,
)


plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.edgecolor": "#334155",
    "axes.linewidth": 1.0,
})


def load_stl_or_tessellate(stl_name: str, builder_fn) -> trimesh.Trimesh:
    p = EXPORTS_DIR / stl_name
    if p.exists():
        return trimesh.load_mesh(str(p), process=True)
    return cq_to_trimesh(builder_fn())


# ==============================================================================
# 1. `renders/full_system_air_train_iso.png`
# ==============================================================================

def render_full_system_air_train_iso() -> Path:
    print("Rendering 1/5: full_system_air_train_iso.png ...")
    P_gpu = 50.0
    boot_tm = load_stl_or_tessellate("boot_v100_tail.stl", lambda: vcs.build_tail_boot(0.45, 0.0))
    gasket_tm = cq_to_trimesh(vcs.build_face_gasket(0.45, 1.50), tolerance=0.10)
    foam_tm = cq_to_trimesh(vcs.build_stub_foam_band(4.8, 3.0, True, 0.0), tolerance=0.10)
    coll_tm = load_stl_or_tessellate("collector_5card.stl", lambda: vcs.build_collector_manifold(5, P_gpu, 3.0, 0.0))

    card_body_tm = cq_to_trimesh(vcs._build_v100_card_body(266.7, True), tolerance=0.18, angular_tolerance=0.25)
    eps_cable_tm = cq_to_trimesh(vcs.build_realistic_eps_plug_and_cable(0.0), tolerance=0.12)

    upstream_cq = vcs.build_upstream_air_train(P_gpu=P_gpu, eps_dx=0.0)
    upstream_tms = {
        k: cq_to_trimesh(v, tolerance=0.28, angular_tolerance=0.25)
        for k, v in upstream_cq.items()
    }

    scene_items: List[Tuple[trimesh.Trimesh, Tuple[float, float, float], float]] = []
    # 5x V100 cards, EPS harnesses, risers, gaskets, boots, foam bands
    mb_slots_z = [-40.64, -20.32, 0.0, +20.32, +40.64]
    for i in range(5):
        dz = vcs.card_z_rig_offset(i, 5, P_gpu)
        t_mat = np.eye(4)
        t_mat[2, 3] = dz

        cb = card_body_tm.copy()
        cb.apply_transform(t_mat)
        scene_items.append((cb, (0.20, 0.22, 0.25), 1.0))

        # Gold champagne top bar accent on V100 shroud for visual clarity
        champagne = trimesh.creation.box(extents=[165.0, 26.0, 1.4])
        champagne.apply_translation([-125.0, 98.0, dz + 38.6])
        scene_items.append((champagne, (0.83, 0.72, 0.48), 1.0))

        ec = eps_cable_tm.copy()
        ec.apply_transform(t_mat)
        scene_items.append((ec, (0.82, 0.22, 0.18), 1.0))

        gk = gasket_tm.copy()
        gk.apply_transform(t_mat)
        scene_items.append((gk, (0.10, 0.10, 0.12), 1.0))

        bt = boot_tm.copy()
        bt.apply_transform(t_mat)
        scene_items.append((bt, (0.14, 0.46, 0.76), 1.0))

        fm = foam_tm.copy()
        fm.apply_transform(t_mat)
        scene_items.append((fm, (0.15, 0.15, 0.18), 1.0))

        riser_tm = cq_to_trimesh(vcs.build_pcie_riser_30cm(dz + 3.5, mb_slots_z[i]), tolerance=0.22)
        scene_items.append((riser_tm, (0.14, 0.15, 0.17), 1.0))

    # Collector manifold & upstream components
    scene_items.append((coll_tm, (0.13, 0.62, 0.50), 1.0))
    scene_items.append((upstream_tms["gantry_2020_frame"], (0.64, 0.68, 0.73), 1.0))
    scene_items.append((upstream_tms["flex_duct_6in_r6"], (0.76, 0.79, 0.83), 1.0))
    scene_items.append((upstream_tms["ac_sdr86_reducer"], (0.68, 0.72, 0.76), 1.0))
    scene_items.append((upstream_tms["ac_rca8_coupler_j2"], (0.16, 0.17, 0.19), 1.0))
    scene_items.append((upstream_tms["ac_dsa8_silencer"], (0.50, 0.54, 0.59), 1.0))
    scene_items.append((upstream_tms["ac_rca8_coupler_j1"], (0.16, 0.17, 0.19), 1.0))
    scene_items.append((upstream_tms["ai_cls8_blower"], (0.18, 0.20, 0.24), 1.0))

    # Wide full-train isometric render
    img_full = render_meshes_vtk_offscreen(
        scene_items,
        camera_pos=(520.0, 690.0, 1520.0),
        focal_point=(670.0, -15.0, 0.0),
        view_up=(0.0, 1.0, 0.0),
        width=2600,
        height=1050,
        bg_color=(0.968, 0.976, 0.988),
    )

    # Close-up isometric zoom on 5x V100 + Tail Boots + EPS Harnesses + Collector + 2020 Gantry
    img_zoom = render_meshes_vtk_offscreen(
        scene_items,
        camera_pos=(260.0, 310.0, 430.0),
        focal_point=(15.0, 35.0, 5.0),
        view_up=(0.0, 1.0, 0.0),
        width=1350,
        height=850,
        bg_color=(0.955, 0.966, 0.982),
    )

    fig = plt.figure(figsize=(16.0, 10.2), dpi=200, facecolor="#f8fafc")
    gs = GridSpec(2, 2, height_ratios=[1.35, 1.0], width_ratios=[1.18, 1.0], hspace=0.14, wspace=0.10,
                  left=0.025, right=0.975, top=0.92, bottom=0.03)

    fig.suptitle(
        "5× NVIDIA Tesla V100 Quiet Forced-Air Cooling System — Complete End-to-End Air Train (CS-0…CS-7)",
        fontsize=14.5, fontweight="bold", color="#0f172a", y=0.972,
    )
    fig.text(
        0.5, 0.942,
        "Primary 8\"→6\" Architecture: AI-CLS8 EC Blower (69% RPM, ~28–30 dBA) → AC-RCA8 → AC-DSA8 Silencer → AC-RCA8 → AC-SDR86 Reducer → 6\" R6 Flex → Vaned Collector → 5× Tail Boots",
        ha="center", fontsize=9.5, color="#334155",
    )

    # Panel A: Full Air Train Overview
    ax_top = fig.add_subplot(gs[0, :])
    ax_top.imshow(img_full)
    ax_top.axis("off")
    ax_top.set_title(
        "A) Complete 2.0 m Acoustic Air Train & Open-Air 2020 Gantry Rig (True Scale CAD Assembly)",
        fontsize=11.0, fontweight="bold", color="#0f172a", loc="left", pad=6,
    )

    # Clean non-overlapping callout badges in open sky/floor bands of img_full (2600 x 1050 px)
    badge_style = dict(boxstyle="round,pad=0.32", fc="#ffffff", ec="#1e293b", lw=1.0, alpha=0.95)
    arrow_style = dict(arrowstyle="->", color="#0f172a", lw=1.2, connectionstyle="arc3,rad=0.06")

    callouts_top = [
        ("5× Tesla V100 PCIe 32GB\n(P_gpu = 50.0 mm, 11.2 mm gap\n+ 5× 30cm Straight Gen4 Risers)", (690, 560), (190, 165)),
        ("5× Tail Boots + EPS-12V Harnesses\n(3mm fin spigot, Z≥20.2 bridge,\nopen 31mm cable/latch channel)", (965, 470), (735, 130)),
        ("5-Port Vaned Collector\n(Ø150/142mm 6\" beaded spigot,\n4 cosine vanes, M5 2020 gantry)", (1095, 465), (1295, 130)),
        ("AC-DSA8 8\" Duct Silencer\n(684×278 mm wave-crest foam,\n-7 to -9 dBA attenuation)", (1790, 555), (1835, 150)),
        ("AI-CLS8 8\" EC Blower + Guard\n(807 CFM / 746 Pa max;\n225 CFM @ 69% RPM, ~22W)", (2260, 575), (2330, 165)),
        ("TYAN S8030GM2NE ATX + Risers\n(165 mm open under-card loop)", (760, 745), (360, 945)),
        ("J4/J3: 6\" R6 Insulated Flex Duct\n(45° vertical X–Y vibration break)", (1325, 520), (1080, 935)),
        ("J3/J2: AC-SDR86 8\"→6\" Cone\n+ 2× AC-RCA8 NBR Butt-Couplers", (1545, 548), (1730, 935)),
    ]
    for txt, xy_target, xy_box in callouts_top:
        ax_top.annotate(
            txt, xy=xy_target, xytext=xy_box,
            fontsize=7.8, fontweight="medium", color="#0f172a",
            ha="center", va="center", bbox=badge_style, arrowprops=arrow_style,
        )

    # Panel B: Close-Up Detail of Manifold, Boots, EPS Cables & Gantry
    ax_bl = fig.add_subplot(gs[1, 0])
    ax_bl.imshow(img_zoom)
    ax_bl.axis("off")
    ax_bl.set_title(
        "B) Detail: Zero-Cantilever 2020 Gantry, Slip Joints & Upward (+Y) EPS-12V Routing",
        fontsize=10.5, fontweight="bold", color="#0f172a", loc="left", pad=5,
    )
    zoom_callouts = [
        ("Upward (+Y) 16AWG EPS-12V Harnesses\n(0.000 mm³ keep-out collision)", (560, 310), (260, 95)),
        ("4-Vane Collector on 2020 Crossbar\n(±4 mm axial / ±1.5 mm radial float)", (885, 355), (1050, 95)),
        ("M5×10 Gantry Feet + 3mm EPDM\n(Zero weight on GPUs or risers!)", (790, 560), (1055, 765)),
    ]
    for txt, xy_t, xy_b in zoom_callouts:
        ax_bl.annotate(
            txt, xy=xy_t, xytext=xy_b,
            fontsize=7.8, color="#0f172a", ha="center", va="center",
            bbox=badge_style, arrowprops=arrow_style,
        )

    # Panel C: Engineering Specification & Joint Verification Matrix
    ax_br = fig.add_subplot(gs[1, 1])
    ax_br.set_facecolor("#ffffff")
    for sp in ax_br.spines.values():
        sp.set_color("#cbd5e1")
    ax_br.set_xticks([])
    ax_br.set_yticks([])
    ax_br.set_title(
        "C) Locked End-to-End Air-Train & Thermal Design Verification",
        fontsize=10.5, fontweight="bold", color="#0f172a", loc="left", pad=5,
    )

    rows = [
        ["J0 Intake", "AC-FGS8 Guard → AI-CLS8 Inlet", "200.5 ID / 199.0 OD", "SS Worm Clamp"],
        ["J1 Blow→Sil", "AI-CLS8 ↔ AC-DSA8 (199 OD)", "AC-RCA8 (200.9 ID)", "NBR + 2mm gap"],
        ["J2 Sil→Red", "AC-DSA8 ↔ AC-SDR86 (199.5 OD)", "AC-RCA8 (200.9 ID)", "NBR + 2mm gap"],
        ["J3 Red→Flex", "AC-SDR86 6\" ← 6\" R6 Flex", "152.4 ID / 149.5 OD", "Clamp + Foil Tape"],
        ["J4 Flex→Col", "6\" R6 Flex → Collector Spigot", "152.4 ID / 150.0 OD", "Ø153 Bead + Clamp"],
        ["Slip Joints", "5× Stubs ↔ 5× Collector Sockets", "102×27.6 / 108×33.6", "4.8→3.0mm EPDM"],
        ["Card Tails", "5× 3mm Spigots → V100 Windows", "0.45 mm/side clr", "1.5mm EPDM + 3×M3"],
    ]
    tbl = ax_br.table(
        cellText=rows,
        colLabels=["Joint", "Mating Components", "Interface (mm)", "Seal & Isolation"],
        colWidths=[0.16, 0.35, 0.25, 0.24],
        loc="upper center",
        bbox=[0.02, 0.33, 0.96, 0.63],
        cellLoc="left",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(7.2)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#cbd5e1")
        if r == 0:
            cell.set_facecolor("#0f172a")
            cell.set_text_props(color="#ffffff", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#f1f5f9")
        else:
            cell.set_facecolor("#ffffff")

    summary_txt = (
        "• Thermal Design Point (30 °C indoor ambient, 5×250W peak / 5×225W continuous):\n"
        "  Q = 225 CFM (45 CFM/card, ±0.24%..±0.84% balance) @ ΔP = 254–268 Pa\n"
        "  → T_die ≈ 65.4–69.3 °C (<83 °C limit), T_HBM2 ≈ 67.2–71.3 °C (<85 °C limit).\n"
        "• Control: TYAN SYS_FAN_4 (0x05) → 5V-to-10V → UIS AC-EXC3 (100% 0x64 fail-safe)."
    )
    ax_br.text(0.025, 0.16, summary_txt, fontsize=7.2, color="#1e293b", va="center", ha="left",
               bbox=dict(boxstyle="round,pad=0.38", fc="#ecfdf5", ec="#10b981", lw=1.0))

    out = RENDERS_DIR / "full_system_air_train_iso.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


# ==============================================================================
# 2. `renders/tail_insertion_cross_section_XZ.png`
# ==============================================================================

def render_tail_insertion_cross_section_xz() -> Path:
    print("Rendering 2/5: tail_insertion_cross_section_XZ.png ...")
    metro = vcs.load_metrology()

    card_tm = cq_to_trimesh(vcs._build_v100_card_body(48.0, False), tolerance=0.05)
    boot_tm = load_stl_or_tessellate("boot_v100_tail.stl", lambda: vcs.build_tail_boot(0.45, 0.0))
    gasket_tm = cq_to_trimesh(vcs.build_face_gasket(0.45, 1.50), tolerance=0.05)
    foam_tm = cq_to_trimesh(vcs.build_stub_foam_band(4.8, 3.0, True, 0.0), tolerance=0.05)

    # Translate collector_5card Card #3 socket back into Card #3 local frame (Z_local = Z_rig + 19.40)
    coll_local_tm = load_stl_or_tessellate("collector_5card.stl", lambda: vcs.build_collector_manifold(5, 50.0, 3.0, 0.0)).copy()
    coll_local_tm.apply_translation([0.0, 0.0, +19.40])

    screw_h2_tm = cq_to_trimesh(vcs.build_iso7380_m3x8_screw(27.33, 8.80, head_seat_x=5.0), tolerance=0.03)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(15.5, 10.6), dpi=200, facecolor="#f8fafc")
    fig.subplots_adjust(left=0.06, right=0.97, top=0.91, bottom=0.055, hspace=0.28)

    fig.suptitle(
        "V100 Tail Insertion, Screw Clearance & EPS-12V Keep-Out Verification — True CAD X–Z Cross-Sections",
        fontsize=14.0, fontweight="bold", color="#0f172a", y=0.968,
    )
    fig.text(
        0.5, 0.936,
        "Card-Local Frame: X = 0 Outer Tail Face (+X East toward Collector) | Z = 0 Backplate → Z = 38.80 mm Window Face | 0.000000 mm³ Interference @ eps_dx = 0 & +5.0 mm",
        ha="center", fontsize=9.3, color="#334155",
    )

    # --- Panel A: Y = 78.95 mm (Exact EPS-12V Receptacle & Plug Centerline) ---
    y_sec1 = 78.95
    for tm, fc, ec, lw, zo, lbl in [
        (card_tm, "#475569", "#0f172a", 1.2, 3, "V100 Card Body & Stepped Fins (X ≤ -6.5)"),
        (gasket_tm, "#1e293b", "#000000", 0.9, 5, "EPDM Gasket (1.5 mm) & Stub Foam (3.0 mm)"),
        (foam_tm, "#1e293b", "#000000", 0.9, 5, None),
        (boot_tm, "#2563eb", "#1e3a8a", 1.3, 6, "V100 Tail Boot (MJF PA12 / ASA)"),
        (coll_local_tm, "#0d9488", "#115e59", 1.3, 7, "5-Port Collector Socket & Bellmouth"),
    ]:
        loops = slice_mesh_to_2d_loops(tm, (0.0, y_sec1, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        draw_sliced_solid_on_ax(ax1, loops, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zo, label=lbl)

    # Draw exact Gate-1 keepout boxes sliced at Y = 78.95 mm + dashed +5.0 mm parallax shift!
    ko_styles = [
        ("eps_header_on_card", "#ec4899", "EPS-12V Header (X=-13..0.5, Z=3.15..15.8)"),
        ("eps_plug_mated_shell", "#f97316", "Mated EPS Plug (X=0..16, Z=2.65..16.3)"),
        ("eps_latch_arm_and_finger", "#ef4444", "Latch & Finger Zone (X=0..18, Z=-10..3.15)"),
        ("eps_16awg_bundle_straight", "#eab308", "16AWG Straight (X=16..30, Z≤18.8)"),
        ("eps_16awg_bundle_bend_to_+Y", "#a855f7", "16AWG +Y Bend (X=20..50, Z≤19.3)"),
    ]
    for kname, col, klbl in ko_styles:
        box = metro["eps12v"]["keepout_solids_XYZ"][kname]
        if box["y"][0] <= y_sec1 <= box["y"][1]:
            x0, x1 = box["x"]
            z0, z1 = box["z"]
            rect = mpatches.Rectangle((x0, z0), x1 - x0, z1 - z0, facecolor=col, edgecolor=col,
                                      alpha=0.28, lw=1.5, zorder=4, label=klbl)
            ax1.add_patch(rect)
            ax1.plot([x0, x1, x1, x0, x0], [z0, z0, z1, z1, z0], color=col, lw=1.4, zorder=4)
    # Dashed +5.0 mm parallax-shifted ceiling envelope (X up to +55.0, Z = 19.30)
    ax1.plot([5.0, 55.0, 55.0], [19.30, 19.30, 0.15], color="#9333ea", ls="--", lw=1.5, zorder=5,
             label="+5.0 mm eps_dx Shifted Keep-Out (X≤55.0, Z≤19.3)")

    ax1.axvline(0.0, color="#64748b", ls=":", lw=1.0, zorder=1)
    ax1.axhline(38.80, color="#94a3b8", ls="--", lw=0.9, zorder=1)
    ax1.set_xlim(-38.0, 128.0)
    ax1.set_ylim(-16.0, 50.5)
    ax1.set_aspect("equal", adjustable="box")
    ax1.grid(True, color="#e2e8f0", lw=0.6, zorder=0)
    ax1.set_ylabel("Card-Local Z [mm]", fontsize=9.5, fontweight="bold")
    ax1.set_title(
        "A) True CAD Section at Y = 78.95 mm (Through Molex Mini-Fit Jr. 2×4 EPS-12V Receptacle, Plug, -Z Latch & +Y Cable Bend)",
        fontsize=10.5, fontweight="bold", color="#0f172a", loc="left", pad=6,
    )

    b_style = dict(boxstyle="round,pad=0.28", fc="#ffffff", ec="#1e293b", lw=0.95, alpha=0.96)
    arr = dict(arrowstyle="->", color="#0f172a", lw=1.15)
    ax1.annotate("3.0 mm Spigot Above Notch\n(X=-3..0, Z_out=17.0 > 16.3 plug;\nfins stepped to X ≤ -6.5 mm)",
                 xy=(-1.5, 17.5), xytext=(-20.0, 44.0), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax1.annotate("EPS Bridge Ramp 17.0→20.2 mm\n(X=4.5..9.5; holds Z_out=20.20 > 19.30\nclearing +5 mm eps_dx shift!)",
                 xy=(14.0, 20.2), xytext=(24.0, 44.0), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax1.annotate("C1 Loft (X=55.5..63) + Witness @ X=60\n+ Compressed 3.0 mm Foam Slip Joint",
                 xy=(68.0, 38.2), xytext=(69.0, 44.2), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax1.annotate("Unobstructed -Z Finger Access\n(Z = -10.0..+3.15 mm; Boot Z ≥ 3.50)",
                 xy=(9.0, -3.5), xytext=(-14.0, -11.5), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax1.annotate("Airflow\n45 CFM →", xy=(-8.0, 27.5), xytext=(38.0, 28.5), fontsize=8.3, fontweight="bold",
                 color="#1d4ed8", ha="center", va="center",
                 arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=2.0), zorder=10)
    # Place legend cleanly in dedicated right-hand margin (X = 86..127) with zero geometry overlap!
    ax1.legend(loc="center right", fontsize=6.8, ncol=1, framealpha=0.97, edgecolor="#cbd5e1")

    # --- Panel B: Y = 27.33 mm (Exact H2 Bottom-Rail M3 Fastener Centerline) ---
    y_sec2 = 27.33
    for tm, fc, ec, lw, zo, lbl in [
        (card_tm, "#475569", "#0f172a", 1.2, 3, "V100 Card Frame, Rail & Fins (X ≤ -6.5)"),
        (gasket_tm, "#1e293b", "#000000", 0.9, 5, "Compressed EPDM Gasket (X=0..1.5)"),
        (foam_tm, "#1e293b", "#000000", 0.9, 5, None),
        (screw_h2_tm, "#d97706", "#78350f", 1.2, 8, "ISO 7380 M3×8 Screw (Ø5.7, Z_top=11.65)"),
        (boot_tm, "#2563eb", "#1e3a8a", 1.3, 6, "Tail Boot (Ø6.5×1.5 Boss & [F-A1] Floor)"),
        (coll_local_tm, "#0d9488", "#115e59", 1.3, 7, "Collector Socket (X=60..78) & Bellmouth"),
    ]:
        loops = slice_mesh_to_2d_loops(tm, (0.0, y_sec2, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        draw_sliced_solid_on_ax(ax2, loops, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zo, label=lbl)

    # Straight 2.0 mm Hex Key Insertion Line along Z = 8.80 mm
    ax2.plot([6.2, 84.0], [8.80, 8.80], color="#dc2626", ls="-.", lw=1.3, zorder=9,
             label="2.0 mm Hex-Key Axis (Z = 8.80 mm)")
    ax2.axvline(0.0, color="#64748b", ls=":", lw=1.0, zorder=1)
    ax2.set_xlim(-38.0, 128.0)
    ax2.set_ylim(-8.5, 50.5)
    ax2.set_aspect("equal", adjustable="box")
    ax2.grid(True, color="#e2e8f0", lw=0.6, zorder=0)
    ax2.set_xlabel("Axial Coordinate X [mm] (X = 0.0: V100 East Tail Face)", fontsize=9.8, fontweight="bold")
    ax2.set_ylabel("Card-Local Z [mm]", fontsize=9.5, fontweight="bold")
    ax2.set_title(
        "B) True CAD Section at Y = 27.33 mm (Through H2 Bottom-Rail M3 Screw, Limiter Boss & [F-A1] Floor Step)",
        fontsize=10.5, fontweight="bold", color="#0f172a", loc="left", pad=6,
    )

    ax2.annotate("3.0 mm Recessed Fin-Window Spigot\n(Z_out = 11.25..36.05, 0.45 mm/side clr;\n3.5 mm axial margin to X = -6.5 fins)",
                 xy=(-1.8, 35.8), xytext=(-19.5, 44.0), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax2.annotate("Ø6.5×1.5 Printed Compression Limiter\n(Sets 2.0→1.5 mm EPDM crush; Ø4.4 hole)",
                 xy=(0.8, 5.5), xytext=(-17.0, -4.2), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax2.annotate("[F-A1] Floor Z_out = 12.20 mm (X ≥ +5.0)\nClears ISO 7380 Ø5.7 Head (Z = 11.65)\nwith Zero Washer Collision!",
                 xy=(5.9, 12.0), xytext=(28.0, 44.0), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax2.annotate("3×30° Socket Lead-In + 0.8 mm Foam Ridges\n(±4 mm X float, ±1.5 mm Y/Z radial float)",
                 xy=(62.5, 10.2), xytext=(33.0, -4.0), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)
    ax2.legend(loc="center right", fontsize=6.9, framealpha=0.97, edgecolor="#cbd5e1")

    out = RENDERS_DIR / "tail_insertion_cross_section_XZ.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


# ==============================================================================
# 3. `renders/tail_insertion_cross_section_YZ.png`
# ==============================================================================

def render_tail_insertion_cross_section_yz() -> Path:
    print("Rendering 3/5: tail_insertion_cross_section_YZ.png ...")
    metro = vcs.load_metrology()
    P_gpu = 50.0

    card_tm = cq_to_trimesh(vcs._build_v100_card_body(48.0, False), tolerance=0.05)
    boot_tm = load_stl_or_tessellate("boot_v100_tail.stl", lambda: vcs.build_tail_boot(0.45, 0.0))
    foam_tm = cq_to_trimesh(vcs.build_stub_foam_band(4.8, 3.0, True, 0.0), tolerance=0.05)
    coll_tm = load_stl_or_tessellate("collector_5card.stl", lambda: vcs.build_collector_manifold(5, P_gpu, 3.0, 0.0))

    fig = plt.figure(figsize=(16.0, 11.2), dpi=200, facecolor="#f8fafc")
    gs = GridSpec(2, 2, height_ratios=[1.0, 1.08], hspace=0.30, wspace=0.16,
                  left=0.055, right=0.975, top=0.91, bottom=0.055)

    fig.suptitle(
        "V100 Transverse Y–Z Cross-Sections — Window Spigot (X=-1.5), Ramp (X=+10) & 5-Card Slip Joint (X=+68 mm)",
        fontsize=13.8, fontweight="bold", color="#0f172a", y=0.968,
    )
    fig.text(
        0.5, 0.936,
        "Seen from +X (Manifold Side): Y = 0 PCIe Edge → Y = 111.15 mm Top Spine | Panel C in Global Rig Z_rig (P_gpu = 50.0 mm, Card #3 Mid-Plane Z_rig = 0)",
        ha="center", fontsize=9.2, color="#334155",
    )

    b_style = dict(boxstyle="round,pad=0.26", fc="#ffffff", ec="#1e293b", lw=0.95, alpha=0.96)
    arr = dict(arrowstyle="->", color="#0f172a", lw=1.1)

    # --- Panel A: X = -1.5 mm (Inside Recessed Fin Window) ---
    ax_a = fig.add_subplot(gs[0, 0])
    x_a = -1.5
    loops_card_a = slice_mesh_to_2d_loops(card_tm, (x_a, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    loops_boot_a = slice_mesh_to_2d_loops(boot_tm, (x_a, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    draw_sliced_solid_on_ax(ax_a, loops_card_a, "#475569", "#0f172a", 1.2, zorder=3, label="V100 Tail Frame & Rail")
    draw_sliced_solid_on_ax(ax_a, loops_boot_a, "#2563eb", "#1e3a8a", 1.3, zorder=5, label="Spigot & [F-A2] Y-Cradles")

    # EPS header on card at X = -1.5 mm
    hb = metro["eps12v"]["keepout_solids_XYZ"]["eps_header_on_card"]
    ax_a.add_patch(mpatches.Rectangle(
        (hb["y"][0], hb["z"][0]), hb["y"][1] - hb["y"][0], hb["z"][1] - hb["z"][0],
        fc="#ec4899", ec="#be185d", alpha=0.35, lw=1.4, zorder=4, label="EPS-12V Header (Z=3.15..15.8)",
    ))
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        ax_a.plot(h["Y"], h["Z"], "o", color="#f59e0b", ms=5, mec="#78350f", zorder=6)

    ax_a.set_xlim(-10.0, 122.0)
    ax_a.set_ylim(-6.0, 50.0)
    ax_a.set_aspect("equal", adjustable="box")
    ax_a.grid(True, color="#e2e8f0", lw=0.6, zorder=0)
    ax_a.set_xlabel("Card-Local Y [mm]", fontsize=9.0, fontweight="bold")
    ax_a.set_ylabel("Card-Local Z [mm]", fontsize=9.0, fontweight="bold")
    ax_a.set_title("A) Section X = -1.5 mm (Inside Recessed Fin Window)", fontsize=10.5, fontweight="bold", loc="left")

    ax_a.annotate("1.6 mm Stepped Spigot\n(0.45 mm/side window clr;\nA_throat ≈ 2,080 mm²)",
                  xy=(34.0, 35.8), xytext=(30.0, 44.5), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_a.annotate("EPS Notch Z_out = 17.0\n(+1.2 mm over header)",
                  xy=(78.95, 17.2), xytext=(82.0, 44.5), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_a.annotate("[F-A2] Rib-Free Y-Cradles\n(0.60 mm/side anti-rock guide)",
                  xy=(112.5, 24.0), xytext=(88.0, -2.2), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_a.legend(loc="lower left", fontsize=6.9, framealpha=0.95)

    # --- Panel B: X = +10.0 mm (Mid-Ramp Section Over EPS Plug & H1-H3 Zone) ---
    ax_b = fig.add_subplot(gs[0, 1])
    x_b = 10.0
    loops_boot_b = slice_mesh_to_2d_loops(boot_tm, (x_b, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    draw_sliced_solid_on_ax(ax_b, loops_boot_b, "#2563eb", "#1e3a8a", 1.3, zorder=5, label="Tail Boot @ X = +10.0 mm")

    pb = metro["eps12v"]["keepout_solids_XYZ"]["eps_plug_mated_shell"]
    lb = metro["eps12v"]["keepout_solids_XYZ"]["eps_latch_arm_and_finger"]
    ax_b.add_patch(mpatches.Rectangle(
        (pb["y"][0], pb["z"][0]), pb["y"][1] - pb["y"][0], pb["z"][1] - pb["z"][0],
        fc="#f97316", ec="#c2410c", alpha=0.32, lw=1.4, zorder=4, label="Mated EPS-12V Plug (Z≤16.3)",
    ))
    ax_b.add_patch(mpatches.Rectangle(
        (lb["y"][0], lb["z"][0]), lb["y"][1] - lb["y"][0], lb["z"][1] - lb["z"][0],
        fc="#ef4444", ec="#b91c1c", alpha=0.25, lw=1.2, ls="--", zorder=4, label="-Z Latch & Finger Zone",
    ))
    ax_b.plot([0, 111.15, 111.15, 0, 0], [0, 0, 38.80, 38.80, 0], color="#94a3b8", ls=":", lw=1.0, label="Card Envelope (0..38.8)")

    ax_b.set_xlim(-10.0, 122.0)
    ax_b.set_ylim(-15.5, 51.0)
    ax_b.set_aspect("equal", adjustable="box")
    ax_b.grid(True, color="#e2e8f0", lw=0.6, zorder=0)
    ax_b.set_xlabel("Card-Local Y [mm]", fontsize=9.0, fontweight="bold")
    ax_b.set_ylabel("Card-Local Z [mm]", fontsize=9.0, fontweight="bold")
    ax_b.set_title("B) Section X = +10.0 mm (EPS Bridge @ Z=20.2 & +Y 40° Pocket Ramp)", fontsize=10.5, fontweight="bold", loc="left")

    ax_b.annotate("[F-A1] Lower Lobe Floor\n(Z_out = 12.20; clears M3 heads)",
                  xy=(45.0, 12.2), xytext=(48.0, -7.5), fontsize=7.2, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_b.annotate("EPS Bridge @ Z_out = 20.20 mm\n(+3.9 mm above mated plug)",
                  xy=(78.0, 20.2), xytext=(46.0, 45.0), fontsize=7.3, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_b.annotate("+Y Pocket 40° Ramp\n(Rising 11.25 → 20.20 by X=13.5)",
                  xy=(101.0, 17.1), xytext=(95.5, 45.0), fontsize=7.3, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_b.legend(loc="lower left", fontsize=6.6, framealpha=0.95)

    # --- Panel C: X = +68.0 mm Across All 5 Cards (Z_rig horizontal, Y vertical!) ---
    ax_c = fig.add_subplot(gs[1, :])
    x_c = 68.0
    # Project onto (Z_rig, Y) so the 5 horizontal GPU bays sit side-by-side naturally!
    loops_coll_c = slice_mesh_to_2d_loops(coll_tm, (x_c, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
    draw_sliced_solid_on_ax(ax_c, loops_coll_c, "#0d9488", "#115e59", 1.3, zorder=6,
                            label="Collector Sockets (108.0×33.6 R10, 2.5mm wall, Z_width=238.6mm)")

    for i in range(5):
        dz = vcs.card_z_rig_offset(i, 5, P_gpu)
        bt_i = boot_tm.copy()
        bt_i.apply_translation([0.0, 0.0, dz])
        fm_i = foam_tm.copy()
        fm_i.apply_translation([0.0, 0.0, dz])

        l_fm = slice_mesh_to_2d_loops(fm_i, (x_c, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
        l_bt = slice_mesh_to_2d_loops(bt_i, (x_c, 0, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0))
        draw_sliced_solid_on_ax(ax_c, l_fm, "#f59e0b", "#92400e", 0.9, alpha=0.88, zorder=5,
                                label="4.8→3.0 mm EPDM Band (37.5% crush)" if i == 0 else None)
        draw_sliced_solid_on_ax(ax_c, l_bt, "#2563eb", "#1e3a8a", 1.2, zorder=7,
                                label="5× Convex Stubs (102×27.6 R7, ID 98×23.6)" if i == 0 else None)

        z_port = 4.60 + (i - 2) * P_gpu
        ax_c.text(z_port, 55.0, f"#{i+1}\n{z_port:+.1f}", ha="center", va="center",
                  fontsize=6.8, fontweight="bold", color="#0f172a",
                  bbox=dict(boxstyle="round,pad=0.15", fc="#eff6ff", ec="#93c5fd", lw=0.7), zorder=8)

    # Pitch dimension arrow between Card #1 and Card #2 (clear of upper-right legend!)
    ax_c.annotate("", xy=(-95.4, 118.0), xytext=(-45.4, 118.0),
                  arrowprops=dict(arrowstyle="<->", color="#0f172a", lw=1.4))
    ax_c.text(-70.4, 123.5, "P_gpu = 50.0 mm (40.64–60.0 mm)", fontsize=7.8,
              fontweight="bold", ha="center", color="#0f172a")

    ax_c.annotate("11.4 mm Inter-Socket Clear Gap\n(2.04 mm clear even @ P=40.64 mm!)",
                  xy=(29.6, 20.0), xytext=(68.0, -14.5), fontsize=7.5, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_c.annotate("3.0 mm Radial Foam Gland All Around\n(Absorbs ±1.5 mm Y/Z jitter w/ 0 N riser load)",
                  xy=(-95.4 + 15.3, 82.0), xytext=(-72.0, -14.5), fontsize=7.5, ha="center", va="center", bbox=b_style, arrowprops=arr)

    ax_c.set_xlim(-134.0, 142.0)
    ax_c.set_ylim(-24.0, 134.0)
    ax_c.set_aspect("equal", adjustable="box")
    ax_c.grid(True, color="#e2e8f0", lw=0.6, zorder=0)
    ax_c.set_xlabel("Global Rig Z_rig [mm] (Card #3 Mid-Plane Z_rig = 0.0 mm; Port Centerline Z_rig = +4.60 mm)", fontsize=9.2, fontweight="bold")
    ax_c.set_ylabel("Vertical Y [mm]", fontsize=9.2, fontweight="bold")
    ax_c.set_title("C) Section X = +68.0 mm Across All 5 Docked Slip Joints (Compliant EPDM Radial Seal Engagement)", fontsize=10.5, fontweight="bold", loc="left")
    ax_c.legend(loc="upper right", fontsize=7.0, framealpha=0.96)

    out = RENDERS_DIR / "tail_insertion_cross_section_YZ.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


# ==============================================================================
# 4. `renders/collector_internal_vanes_cutaway.png`
# ==============================================================================

def render_collector_internal_vanes_cutaway() -> Path:
    print("Rendering 4/5: collector_internal_vanes_cutaway.png ...")
    P_gpu = 50.0
    coll5_tm = load_stl_or_tessellate("collector_5card.stl", lambda: vcs.build_collector_manifold(5, P_gpu, 3.0, 0.0))
    coll4_tm = load_stl_or_tessellate("collector_4card.stl", lambda: vcs.build_collector_manifold(4, P_gpu, 3.0, 0.0))
    boot_tm = load_stl_or_tessellate("boot_v100_tail.stl", lambda: vcs.build_tail_boot(0.45, 0.0))
    foam_tm = cq_to_trimesh(vcs.build_stub_foam_band(4.8, 3.0, True, 0.0), tolerance=0.06)
    plug_tm = load_stl_or_tessellate("blank_plug.stl", lambda: vcs.build_blank_plug(3.0))

    fig = plt.figure(figsize=(16.0, 10.6), dpi=200, facecolor="#f8fafc")
    gs = GridSpec(2, 2, width_ratios=[1.42, 1.0], height_ratios=[1.0, 1.05], hspace=0.25, wspace=0.14,
                  left=0.055, right=0.975, top=0.905, bottom=0.055)

    fig.suptitle(
        "Vaned 5-Port Collector Manifold — Internal Cosine S-Curve Splitter Vanes, Bellmouths & 4-Card Cutaway (CS-4 & CS-5)",
        fontsize=13.5, fontweight="bold", color="#0f172a", y=0.968,
    )
    fig.text(
        0.5, 0.935,
        "True CAD Horizontal Cutaway at Y = +63.0 mm (Exact 6\" Spigot Axis) | Flow Uniformity: ±0.24% (Carbon) / ±0.84% (Fable) @ 225 CFM",
        ha="center", fontsize=9.2, color="#334155",
    )

    b_style = dict(boxstyle="round,pad=0.28", fc="#ffffff", ec="#1e293b", lw=0.95, alpha=0.96)
    arr = dict(arrowstyle="->", color="#0f172a", lw=1.15)

    # --- Main Left Panel (spans both rows): X-Z Section at Y = +63.0 mm ---
    ax_main = fig.add_subplot(gs[:, 0])
    y_cut = 63.0
    loops_c5 = slice_mesh_to_2d_loops(coll5_tm, (0, y_cut, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1))
    draw_sliced_solid_on_ax(ax_main, loops_c5, "#0d9488", "#115e59", 1.3, zorder=6,
                            label="collector_5card Shell, V-Saddles & 4× Cosine Vanes (t=2.0 mm)")

    for i in range(5):
        dz = vcs.card_z_rig_offset(i, 5, P_gpu)
        bt_i = boot_tm.copy()
        bt_i.apply_translation([0, 0, dz])
        fm_i = foam_tm.copy()
        fm_i.apply_translation([0, 0, dz])
        draw_sliced_solid_on_ax(
            ax_main, slice_mesh_to_2d_loops(fm_i, (0, y_cut, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1)),
            "#f59e0b", "#92400e", 0.9, zorder=5, label="3.0 mm Compressed EPDM Seal" if i == 0 else None,
        )
        draw_sliced_solid_on_ax(
            ax_main, slice_mesh_to_2d_loops(bt_i, (0, y_cut, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1)),
            "#2563eb", "#1e3a8a", 1.15, zorder=7, label="5× Docked V100 Tail Boots" if i == 0 else None,
        )

    # Draw smooth cosine S-curve streamlines through the 5 bays (flow in -X direction!)
    bay_le_z = [-53.0, -23.2, 0.0, +23.2, +53.0]
    bay_te_z = [-100.0, -50.0, 0.0, +50.0, +100.0]
    xs_st = np.linspace(222.0, 62.0, 90)
    for b_idx, (zle, zte) in enumerate(zip(bay_le_z, bay_te_z)):
        zs_st = []
        for x in xs_st:
            if x >= 175.0:
                zr = zle
            elif x >= 105.0:
                u = (175.0 - x) / 70.0
                zr = zle + (zte - zle) * 0.5 * (1.0 - math.cos(math.pi * u))
            else:
                zr = zte
            zs_st.append(4.60 + zr)
        ax_main.plot(xs_st, zs_st, color="#0284c7", ls="--", lw=1.2, alpha=0.75, zorder=3,
                     label="5-Bay Streamlines (45.0 CFM/bay)" if b_idx == 0 else None)
        ax_main.annotate("", xy=(50.0, 4.60 + zte + 2.5), xytext=(66.0, 4.60 + zte + 2.5),
                         arrowprops=dict(arrowstyle="->", color="#0284c7", lw=1.5), zorder=4)
        ax_main.text(28.0, 4.60 + zte + 2.5, f"P#{b_idx+1}: 45 CFM", fontsize=6.7, fontweight="bold",
                     color="#1e3a8a", ha="center", va="center",
                     bbox=dict(boxstyle="round,pad=0.14", fc="#eff6ff", ec="#93c5fd", lw=0.75), zorder=8)

    # Stage boundary guidelines
    for xv, lbl_x in [(80.0, "X=80"), (105.0, "X=105"), (175.0, "X=175"), (177.0, "X=177"), (227.0, "X=227")]:
        ax_main.axvline(xv, color="#94a3b8", ls=":", lw=0.85, zorder=1)

    ax_main.annotate("Gate-1 Locked 6\" Beaded Spigot\n(OD 150.0 / ID 142.0, 4.0 mm wall, L=50 mm;\nØ153.0 mm 45° bead @ 12 mm from tip)",
                     xy=(215.0, 4.6 + 76.5), xytext=(190.0, 146.0), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_main.annotate("4× Cosine S-Curve Vanes (X=175→105)\n(t=2.0 mm, R1.0 LE @ Z_rel=[±11.4, ±35.1]\n→ TE @ Z_rel=[±25.0, ±75.0 mm])",
                     xy=(142.0, 4.6 - 55.0), xytext=(150.0, -124.0), fontsize=7.3, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_main.annotate("25.0 mm Shared Equalization Plenum\n(X=105→80: balances 4-card capped flow!)",
                     xy=(92.5, 4.6 + 75.0), xytext=(78.0, 146.0), fontsize=7.4, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_main.annotate("R8 Contoured Bellmouths &\n40° V-Saddles (Support-Free)",
                     xy=(81.0, 4.6 - 25.0), xytext=(52.0, -135.0), fontsize=7.3, ha="center", va="center", bbox=b_style, arrowprops=arr)

    ax_main.set_xlim(6.0, 244.0)
    ax_main.set_ylim(-176.0, 168.0)
    ax_main.set_aspect("equal", adjustable="box")
    ax_main.grid(True, color="#e2e8f0", lw=0.6, zorder=0)
    ax_main.set_xlabel("Axial Rig X [mm] (Flow Direction: -X from 6\" Spigot into 5× V100 Tails)", fontsize=9.3, fontweight="bold")
    ax_main.set_ylabel("Global Rig Z_rig [mm] (Spigot & Port Centerline Z_rig = +4.60 mm)", fontsize=9.3, fontweight="bold")
    ax_main.set_title("A) Horizontal Cutaway at Y = +63.0 mm (5-Port Collector + 5× Docked Tail Boots)", fontsize=10.3, fontweight="bold", loc="left")
    ax_main.legend(loc="lower right", fontsize=6.7, ncol=2, framealpha=0.96)

    # --- Top-Right Panel: 3D Isometric Sliced Cutaway of Collector ---
    ax_tr = fig.add_subplot(gs[0, 1])
    coll_cut_cq = vcs.build_collector_manifold(5, P_gpu, 3.0, 0.0).cut(
        vcs.box_xyz(55.0, 235.0, 63.0, 150.0, -140.0, 150.0)
    )
    coll_cut_tm = cq_to_trimesh(coll_cut_cq, tolerance=0.14)
    img_cut3d = render_meshes_vtk_offscreen(
        [(coll_cut_tm, (0.13, 0.60, 0.49), 1.0)],
        camera_pos=(65.0, 275.0, 245.0),
        focal_point=(132.0, 32.0, 4.6),
        view_up=(0.0, 1.0, 0.0),
        width=1200,
        height=760,
        bg_color=(0.958, 0.968, 0.984),
    )
    ax_tr.imshow(img_cut3d)
    ax_tr.axis("off")
    ax_tr.set_title("B) 3D Isometric Cutaway @ Y = +63 mm (Vanes & Feet)",
                    fontsize=9.6, fontweight="bold", loc="left", pad=4)
    ax_tr.annotate("4× Vertical Print-Safe\nCosine Vanes (0 Supports)", xy=(620, 355), xytext=(935, 125),
                   fontsize=7.5, ha="center", va="center", bbox=b_style, arrowprops=arr)
    ax_tr.annotate("Underside M5×16 X-Slot\nGantry Foot (Z_rig = +80)", xy=(445, 585), xytext=(255, 675),
                   fontsize=7.5, ha="center", va="center", bbox=b_style, arrowprops=arr)

    # --- Bottom-Right Panel: 4-Card Blanked Mode + Dedicated `collector_4card` Inset ---
    ax_br = fig.add_subplot(gs[1, 1])
    draw_sliced_solid_on_ax(ax_br, loops_c5, "#0d9488", "#115e59", 1.1, alpha=0.85, zorder=5,
                            label="5-Card Collector w/ Port #5 Blanked (180 CFM, ±0.45%..±1.10%)")
    plug_p5 = plug_tm.copy()
    plug_p5.apply_translation([60.0, 0.0, 104.6 - 24.0])
    loops_plug = slice_mesh_to_2d_loops(plug_p5, (0, y_cut, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1))
    draw_sliced_solid_on_ax(ax_br, loops_plug, "#dc2626", "#7f1d1d", 1.25, zorder=8,
                            label="blank_plug Seated in Socket #5 (5-sec Tool-Free Cap)")

    loops_c4 = slice_mesh_to_2d_loops(coll4_tm, (0, y_cut, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1))
    for idx_lp, lp in enumerate(loops_c4):
        ax_br.plot(lp[:, 0], lp[:, 1], color="#7c3aed", ls="--", lw=1.2, alpha=0.85, zorder=7,
                   label="Dedicated collector_4card (3 Vanes: Z_LE=[0, ±28.68])" if idx_lp == 0 else None)

    ax_br.annotate("", xy=(92.0, 58.0), xytext=(98.0, 96.0),
                   arrowprops=dict(arrowstyle="->", color="#dc2626", lw=2.0, connectionstyle="arc3,rad=-0.25"), zorder=9)
    ax_br.annotate("blank_plug w/ Ø5 Lanyard Tab\n(Blocks Port #5; Bay #5 flow glides\nacross 25mm chamber to Ports #1–#4)",
                   xy=(52.0, 104.6), xytext=(142.0, 138.0), fontsize=7.2, ha="center", va="center", bbox=b_style, arrowprops=arr, zorder=10)

    ax_br.set_xlim(28.0, 240.0)
    ax_br.set_ylim(-158.0, 165.0)
    ax_br.set_aspect("equal", adjustable="box")
    ax_br.grid(True, color="#e2e8f0", lw=0.6, zorder=0)
    ax_br.set_xlabel("Axial Rig X [mm]", fontsize=8.8, fontweight="bold")
    ax_br.set_ylabel("Global Rig Z_rig [mm]", fontsize=8.8, fontweight="bold")
    ax_br.set_title("C) 4-Card Mode: Blanked Port #5 vs. 3-Vane collector_4card",
                    fontsize=9.6, fontweight="bold", loc="left")
    ax_br.legend(loc="lower right", fontsize=6.5, framealpha=0.96)

    out = RENDERS_DIR / "collector_internal_vanes_cutaway.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


# ==============================================================================
# 5. `renders/printable_kit_build_plate_layout.png`
# ==============================================================================

def _orient_mesh_for_bed(tm: trimesh.Trimesh, rot_matrix_3x3: np.ndarray, bed_xy: Tuple[float, float]) -> trimesh.Trimesh:
    m = tm.copy()
    t4 = np.eye(4)
    t4[:3, :3] = rot_matrix_3x3
    m.apply_transform(t4)
    bmin, bmax = m.bounds
    cx = 0.5 * (bmin[0] + bmax[0])
    cy = 0.5 * (bmin[1] + bmax[1])
    m.apply_translation([bed_xy[0] - cx, bed_xy[1] - cy, -bmin[2]])
    return m


def render_printable_kit_build_plate_layout() -> Path:
    print("Rendering 5/5: printable_kit_build_plate_layout.png ...")
    manifest_path = EXPORTS_DIR / "export_manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    coll5_raw = trimesh.load_mesh(str(EXPORTS_DIR / "collector_5card.stl"), process=True)
    boot_raw = trimesh.load_mesh(str(EXPORTS_DIR / "boot_v100_tail.stl"), process=True)
    plug_raw = trimesh.load_mesh(str(EXPORTS_DIR / "blank_plug.stl"), process=True)
    gauge_raw = trimesh.load_mesh(str(EXPORTS_DIR / "gauge_card_fit.stl"), process=True)
    coupon_raw = trimesh.load_mesh(str(EXPORTS_DIR / "coupon_slip_joint.stl"), process=True)
    hook_raw = trimesh.load_mesh(str(EXPORTS_DIR / "eps_latch_hook.stl"), process=True)

    # Rotation matrices placing each part in its exact 100% support-free print orientation on XY bed (Z_bed >= 0):
    # Collector: X_cad=+60 sockets DOWN -> Z_bed = +X_cad, X_bed = Z_cad (238.6 mm), Y_bed = Y_cad (153 mm)!
    rot_coll = np.array([[0, 0, 1], [0, 1, 0], [1, 0, 0]], dtype=float)
    # Boot & Blank Plug: +X_cad stub DOWN -> Z_bed = -X_cad, X_bed = Y_cad (115.6 mm), Y_bed = Z_cad (35.1 mm)!
    rot_stub_down = np.array([[0, 1, 0], [0, 0, 1], [-1, 0, 0]], dtype=float)
    # Gauge: +X_cad datum plate DOWN -> Z_bed = -X_cad, X_bed = Y_cad (117.7 mm), Y_bed = Z_cad (35.3 mm)
    # Coupon & Hook: already flat on XY plane (Z_bed = +Z_cad)!
    rot_id = np.eye(3)

    # Plate 1 (256 x 256 mm): 1x collector_5card centered at (128, 128)
    coll_bed = _orient_mesh_for_bed(coll5_raw, rot_coll, (128.0, 128.0))

    # Plate 2 (256 x 256 mm): 5x boot_v100_tail + 1x blank_plug + 1x gauge + 1x coupon + 1x hook
    plate2_parts = []
    boot_positions = [
        (66.0, 224.0),
        (66.0, 178.0),
        (66.0, 132.0),
        (66.0, 86.0),
        (66.0, 38.0),
    ]
    for idx, pos in enumerate(boot_positions):
        plate2_parts.append((f"Tail Boot #{idx+1}", _orient_mesh_for_bed(boot_raw, rot_stub_down, pos), (0.14, 0.46, 0.76)))

    # Blank plug: handle tip X=-14 DOWN -> Z_bed = +X_cad
    rot_plug = np.array([[0, 1, 0], [0, 0, -1], [1, 0, 0]], dtype=float)
    plate2_parts.append(("Blank Plug", _orient_mesh_for_bed(plug_raw, rot_plug, (192.0, 222.0)), (0.82, 0.22, 0.20)))
    plate2_parts.append(("$2 Fit Gauge", _orient_mesh_for_bed(gauge_raw, rot_stub_down, (192.0, 172.0)), (0.88, 0.56, 0.12)))
    plate2_parts.append(("Slip Coupon", _orient_mesh_for_bed(coupon_raw, rot_id, (192.0, 102.0)), (0.48, 0.32, 0.76)))
    plate2_parts.append(("EPS Latch Hook", _orient_mesh_for_bed(hook_raw, rot_id, (192.0, 26.0)), (0.16, 0.62, 0.42)))

    # Render VTK 3D build-plate views for Plate 1 and Plate 2
    bed_slab = trimesh.creation.box(extents=[256.0, 256.0, 3.0])
    bed_slab.apply_translation([128.0, 128.0, -1.6])

    img_p1_3d = render_meshes_vtk_offscreen(
        [(bed_slab, (0.22, 0.25, 0.30), 1.0), (coll_bed, (0.13, 0.62, 0.50), 1.0)],
        camera_pos=(128.0, -185.0, 275.0),
        focal_point=(128.0, 128.0, 68.0),
        view_up=(0.0, 0.0, 1.0),
        width=950,
        height=640,
        bg_color=(0.960, 0.970, 0.985),
    )
    p2_vtk = [(bed_slab, (0.22, 0.25, 0.30), 1.0)] + [(m, col, 1.0) for _, m, col in plate2_parts]
    img_p2_3d = render_meshes_vtk_offscreen(
        p2_vtk,
        camera_pos=(128.0, -175.0, 255.0),
        focal_point=(128.0, 125.0, 32.0),
        view_up=(0.0, 0.0, 1.0),
        width=950,
        height=640,
        bg_color=(0.960, 0.970, 0.985),
    )

    fig = plt.figure(figsize=(16.2, 10.2), dpi=200, facecolor="#f8fafc")
    gs = GridSpec(2, 3, width_ratios=[1.0, 1.0, 1.15], height_ratios=[1.22, 0.85],
                  hspace=0.22, wspace=0.15, left=0.04, right=0.98, top=0.90, bottom=0.05)

    fig.suptitle(
        "Complete Printable Cooling Kit — 256 × 256 × 256 mm Build-Plate Layout, Support-Free Orientations & Masses",
        fontsize=13.8, fontweight="bold", color="#0f172a", y=0.966,
    )
    fig.text(
        0.5, 0.934,
        "100% Support-Free Across Both Commercial MJF PA12 (JLC3DP ~$230–$250 Shipped) and Enclosed Desktop FDM ASA (Bambu X1C/P1S ~$22 Filament, 2 Plates)",
        ha="center", fontsize=9.2, color="#334155",
    )

    def _setup_bed_2d(ax, title: str):
        ax.set_facecolor("#1e293b")
        ax.add_patch(mpatches.Rectangle((0, 0), 256, 256, fc="#f8fafc", ec="#0f172a", lw=2.0, zorder=1))
        for g in range(32, 256, 32):
            ax.plot([g, g], [0, 256], color="#cbd5e1", lw=0.6, zorder=2)
            ax.plot([0, 256], [g, g], color="#cbd5e1", lw=0.6, zorder=2)
        ax.set_xlim(-8, 264)
        ax.set_ylim(-8, 264)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("Bed X [mm] (256 mm max)", fontsize=8.5, fontweight="bold")
        ax.set_ylabel("Bed Y [mm] (256 mm max)", fontsize=8.5, fontweight="bold")
        ax.set_title(title, fontsize=10.0, fontweight="bold", loc="left", pad=5)

    # Top-Left: Plate 1 2D Footprint
    ax_p1 = fig.add_subplot(gs[0, 0])
    _setup_bed_2d(ax_p1, "Plate 1: collector_5card (5-Sockets-Down)")
    bmin_c, bmax_c = coll_bed.bounds
    w_c, h_c, z_c = bmax_c[0] - bmin_c[0], bmax_c[1] - bmin_c[1], bmax_c[2] - bmin_c[2]
    # 8 mm ASA brim envelope
    ax_p1.add_patch(mpatches.FancyBboxPatch(
        (bmin_c[0] - 8.0, bmin_c[1] - 8.0), w_c + 16.0, h_c + 16.0,
        boxstyle="round,pad=0.0,rounding_size=16.0", fc="#ccfbf1", ec="#0d9488", ls="--", lw=1.3, zorder=3,
        label=f"8 mm ASA Brim ({w_c+16:.1f}×{h_c+16:.1f} < 256 mm!)",
    ))
    ax_p1.add_patch(mpatches.FancyBboxPatch(
        (bmin_c[0], bmin_c[1]), w_c, h_c,
        boxstyle="round,pad=0.0,rounding_size=12.5", fc="#14b8a6", ec="#115e59", alpha=0.82, lw=1.6, zorder=4,
    ))
    cm_info = manifest["parts"]["collector_5card"]
    ax_p1.text(
        128.0, 128.0,
        f"collector_5card\n{w_c:.1f} × {h_c:.1f} mm footprint\nZ_height = {z_c:.1f} mm (< 256 mm)\n"
        f"Vol = {cm_info['volume_cm3']:.1f} cm³\nPA12: {cm_info['mass_mjf_pa12_g']:.0f} g | ASA: {cm_info['mass_fdm_asa_g']:.0f} g\n0 Supports",
        ha="center", va="center", fontsize=8.0, fontweight="bold", color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.35", fc="#ffffff", ec="#115e59", lw=1.0, alpha=0.95), zorder=6,
    )
    ax_p1.legend(loc="lower center", fontsize=7.3, framealpha=0.95)

    # Top-Center: Plate 2 2D Footprint
    ax_p2 = fig.add_subplot(gs[0, 1])
    _setup_bed_2d(ax_p2, "Plate 2: 5× Boots + Plug + $2 Gauge + Tools")
    for lbl, m_bed, col_rgb in plate2_parts:
        mn, mx = m_bed.bounds
        hex_c = "#{:02x}{:02x}{:02x}".format(int(col_rgb[0]*255), int(col_rgb[1]*255), int(col_rgb[2]*255))
        ax_p2.add_patch(mpatches.FancyBboxPatch(
            (mn[0], mn[1]), mx[0] - mn[0], mx[1] - mn[1],
            boxstyle="round,pad=0.0,rounding_size=4.0", fc=hex_c, ec="#0f172a", alpha=0.80, lw=1.1, zorder=4,
        ))
        if "Hook" in lbl:
            ax_p2.text(
                0.5 * (mn[0] + mx[0]), mx[1] + 8.5,
                f"{lbl} ({mx[0]-mn[0]:.0f}×{mx[1]-mn[1]:.0f}×{mx[2]-mn[2]:.0f} mm)",
                ha="center", va="center", fontsize=6.8, fontweight="bold", color="#0f172a", zorder=6,
            )
        else:
            ax_p2.text(
                0.5 * (mn[0] + mx[0]), 0.5 * (mn[1] + mx[1]),
                f"{lbl}\n({mx[0]-mn[0]:.0f}×{mx[1]-mn[1]:.0f}×{mx[2]-mn[2]:.0f})",
                ha="center", va="center", fontsize=6.7, fontweight="bold",
                color="#ffffff" if "Gauge" not in lbl else "#0f172a", zorder=6,
            )

    # Bottom-Left & Bottom-Center: 3D Isometric Build Plate Previews
    ax_p1_3d = fig.add_subplot(gs[1, 0])
    ax_p1_3d.imshow(img_p1_3d)
    ax_p1_3d.axis("off")
    ax_p1_3d.set_title("Plate 1 Isometric (Sockets-Down, 6\" Beaded Spigot Up)", fontsize=9.3, fontweight="bold", loc="left")

    ax_p2_3d = fig.add_subplot(gs[1, 1])
    ax_p2_3d.imshow(img_p2_3d)
    ax_p2_3d.axis("off")
    ax_p2_3d.set_title("Plate 2 Isometric (Stubs-Down, 45° Gussets, Zero Supports)", fontsize=9.3, fontweight="bold", loc="left")

    # Right Column (spans both rows): Live Manifest Mass/Volume Table & Workflow Notes
    ax_tbl = fig.add_subplot(gs[:, 2])
    ax_tbl.set_facecolor("#ffffff")
    for sp in ax_tbl.spines.values():
        sp.set_color("#cbd5e1")
    ax_tbl.set_xticks([])
    ax_tbl.set_yticks([])
    ax_tbl.set_title("Verified CAD Export Manifest Summary", fontsize=10.8, fontweight="bold", loc="left", pad=6)

    p_dict = manifest["parts"]
    table_rows = []
    spec_items = [
        ("gauge_card_fit", "1 (Print 1st!)", "Plate-Down"),
        ("coupon_slip_joint", "1 (Optional)", "Flat XY"),
        ("boot_v100_tail", "5", "Stub-Down"),
        ("collector_5card", "1", "Sockets-Down"),
        ("blank_plug", "1", "Tab-Down"),
        ("eps_latch_hook", "1", "Flat XY"),
        ("collector_4card", "Alt (4-GPU)", "Sockets-Down"),
    ]
    for key, qty_str, orient_str in spec_items:
        it = p_dict[key]
        bb = it["bounding_box"]
        dims = f"{bb['xlen_mm']:.1f}×{bb['ylen_mm']:.1f}×{bb['zlen_mm']:.1f}"
        vol = f"{it['volume_cm3']:.1f}"
        m_pa = f"{it['mass_mjf_pa12_g']:.1f} g"
        m_as = f"{it['mass_fdm_asa_g']:.1f} g"
        table_rows.append([key, qty_str, dims, vol, m_pa, m_as, orient_str])

    ksum = manifest["kit_5card_summary"]
    table_rows.append([
        "5-CARD KIT TOTAL",
        "8 pcs",
        "Fits 2× 256³",
        f"{ksum['total_rigid_volume_cm3']:.1f}",
        f"{ksum['total_mass_mjf_pa12_g']:.0f} g",
        f"{ksum['total_mass_fdm_asa_g']:.0f} g",
        "100% 0-Supp",
    ])

    tbl = ax_tbl.table(
        cellText=table_rows,
        colLabels=["Part Name", "Qty", "BBox (mm)", "cm³", "PA12", "ASA", "Bed Orient"],
        loc="upper center",
        bbox=[0.015, 0.42, 0.97, 0.54],
        cellLoc="center",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(6.9)
    tbl.auto_set_column_width(col=list(range(7)))
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor("#cbd5e1")
        if r == 0:
            cell.set_facecolor("#0f172a")
            cell.set_text_props(color="#ffffff", fontweight="bold")
        elif r == len(table_rows):
            cell.set_facecolor("#dbeafe")
            cell.set_text_props(color="#1e3a8a", fontweight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#f8fafc")

    notes = (
        "MANDATORY BUILD SEQUENCE & MATERIAL RULES (CS-0 & CS-7):\n\n"
        "1. Print gauge_card_fit FIRST (~USD 0.15 PLA/PETG or ~USD 2 MJF, ~15 min):\n"
        "   • Verify V1 outer flushness (111.15 × 38.80 mm), V2 EPS header window\n"
        "     via sight notches, V3 spigot slide-in feeler pads (0.30 / 0.45 / 0.80 mm),\n"
        "     V4 H1–H3 screw thread (M3 vs M2.5), & V5 6.5 mm fin-depth tongue.\n\n"
        "2. Production Material Selection:\n"
        "   • Primary Commercial: HP MJF PA12 (JLC3DP PA12-HP dyed black,\n"
        "     HDT 175 °C = +100 °C margin over 75 °C GPU tail soak; ~USD 230–250).\n"
        "   • Primary Self-Print: Enclosed FDM ASA (Bambu X1C/P1S, HDT 97 °C,\n"
        "     55–60 °C chamber, 4 wall loops, 8 mm brim, 100.35% XY shrink comp;\n"
        "     ~USD 22 filament across 2 plates).\n"
        "   • STRICT RULE: Never print boot_v100_tail in PETG (HDT 68 °C creeps!).\n\n"
        "3. Soft Seals (Cut / Wrap at Assembly):\n"
        "   • gasket_v100_tail.dxf: 2.0 mm Shore 00 30–40 closed-cell EPDM sponge.\n"
        "   • Stub Seal Band: 4.8 × 9.5 mm PSA closed-cell EPDM foam tape (~260 mm/stub)."
    )
    ax_tbl.text(0.03, 0.20, notes, fontsize=7.45, color="#1e293b", va="center", ha="left",
                bbox=dict(boxstyle="round,pad=0.45", fc="#fffbeb", ec="#f59e0b", lw=1.0))

    out = RENDERS_DIR / "printable_kit_build_plate_layout.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


def main() -> int:
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [
        render_full_system_air_train_iso(),
        render_tail_insertion_cross_section_xz(),
        render_tail_insertion_cross_section_yz(),
        render_collector_internal_vanes_cutaway(),
        render_printable_kit_build_plate_layout(),
    ]
    print("\n=== ALL 5 ENGINEERING RENDERS COMPLETED ===")
    for p in outputs:
        print(f"  -> {p} ({p.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
