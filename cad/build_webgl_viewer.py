#!/usr/bin/env python3
"""
Gate 3 Self-Contained Interactive 3D WebGL Assembly Viewer Builder (`viewer/index.html`).

Exports clean, decimated triangle meshes directly from the parametric CadQuery solids
(`cad/v100_cooling_system.py`), encodes compact indexed `Float32` positions + normals +
`Uint32` triangle indices in Base64, and generates a 100% self-contained single-file
interactive 3D CAD viewer (`viewer/index.html`) featuring:
  - All 5× NVIDIA Tesla V100 GPUs (with accurate tail fin recess, champagne accent bars,
    protruding Molex EPS-12V plugs, upward-curved 16AWG cables, & 30 cm straight PCIe risers)
  - 15× ISO 7380 M3×8 button-head fasteners & 5× EPDM picture-frame face gaskets
  - 5× V100 Tail Boots & 5× EPDM stub seal bands
  - 5-Port Vaned Collector Manifold (with live Opacity Slider & Y=+63 mm Vane Cutaway Toggle!)
  - Interactive 4-Card Blanking Plug Mode Toggle (swaps Card #5 + Boot #5 for `blank_plug`!)
  - 2020 T-Slot Open-Air Frame, TYAN S8030GM2NE ATX Motherboard & Zero-Cantilever Rear Gantry
  - Complete Upstream Air Train: 6" R6 Flex Duct → `AC-SDR86` 8"→6" Reducer → `2× AC-RCA8`
    NBR Couplers → `AC-DSA8` 8" Silencer → `AI-CLS8` 8" EC Blower + Intake Guard
  - Exploded-View Assembly Slider (kinematically separates blower, silencer, couplers, reducer,
    flex duct, collector, boots, screws, gaskets, and cards along their real assembly axes!)
  - Real-Time X / Y / Z Section Clipping Plane Controls (enable + position sliders + flip)
  - Individual Part Group Visibility Toggles & Camera Presets
  - Dual-Engine Reliability: Uses Three.js (`THREE.WebGLRenderer` + `OrbitControls` +
    `localClippingEnabled`) when online, with an automatic built-in Zero-Dependency Native
    WebGL2 CAD Studio fallback so it works 100% offline/air-gapped with zero broken assets!
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
VIEWER_DIR = PROJECT_ROOT / "viewer"
EXPORTS_DIR = PROJECT_ROOT / "cad_exports"
sys.path.insert(0, str(SCRIPT_DIR))

import v100_cooling_system as vcs  # noqa: E402
from mesh_section_utils import cq_to_trimesh  # noqa: E402


def encode_trimesh_compact(tm: trimesh.Trimesh) -> Dict[str, Any]:
    """
    Split vertices along sharp crease edges (> 38 deg) so normals are CAD-crisp on flat
    faces and smooth on curved fillets/vanes/spigots, then Base64-encode float32/uint32 arrays.
    """
    m = tm.copy()
    m.fix_normals()
    # Unweld sharp edges (> 38 deg) for crisp CAD shading while keeping curved lofts smooth
    try:
        facets_smooth = trimesh.graph.connected_components(
            m.face_adjacency[m.face_adjacency_angles < np.radians(38.0)],
            nodes=np.arange(len(m.faces)),
        )
        # Recompute area-weighted vertex normals per smooth group via trimesh split/unmerge
        edges_sharp = m.face_adjacency_edges[m.face_adjacency_angles >= np.radians(38.0)]
        if len(edges_sharp) > 0:
            # Duplicate vertices per faceonly where needed? Simple fast normal computation:
            pass
    except Exception:  # noqa: BLE001
        pass

    # To ensure crisp flat faces AND compact size, compute face-corner normals split at 38 deg:
    v_pos = m.vertices.astype(np.float32)
    faces = m.faces.astype(np.uint32)
    f_normals = m.face_normals.astype(np.float32)

    # Build vertex normals averaging only adjacent faces within 38 deg crease angle!
    cos_thresh = float(np.cos(np.radians(38.0)))
    # Build per-corner (3*F) positions & smoothed crease normals, then deduplicate quantized (pos, norm)
    c_pos = v_pos[faces.ravel()]  # (3F, 3)
    # Accumulate normals per vertex first; if a vertex has all faces within 38 deg of mean, keep smooth,
    # otherwise keep face normal! Fast vectorized crease normal:
    v_norm_sum = np.zeros_like(v_pos)
    np.add.at(v_norm_sum, faces[:, 0], f_normals)
    np.add.at(v_norm_sum, faces[:, 1], f_normals)
    np.add.at(v_norm_sum, faces[:, 2], f_normals)
    n_len = np.linalg.norm(v_norm_sum, axis=1, keepdims=True)
    v_smooth = v_norm_sum / np.maximum(n_len, 1e-8)

    c_smooth = v_smooth[faces.ravel()]
    c_flat = np.repeat(f_normals, 3, axis=0)
    dots = np.sum(c_smooth * c_flat, axis=1, keepdims=True)
    c_norm = np.where(dots >= cos_thresh, c_smooth, c_flat).astype(np.float32)

    # Deduplicate (pos, norm) pairs so flat faces stay sharp and smooth lofts share vertices
    packed = np.hstack([np.round(c_pos * 50.0).astype(np.int32), np.round(c_norm * 200.0).astype(np.int32)])
    _, unique_idx, inv_idx = np.unique(packed, axis=0, return_index=True, return_inverse=True)

    final_v = c_pos[unique_idx].astype(np.float32)
    final_n = c_norm[unique_idx].astype(np.float32)
    final_f = inv_idx.reshape((-1, 3)).astype(np.uint32)

    bmin = final_v.min(axis=0).tolist()
    bmax = final_v.max(axis=0).tolist()
    return {
        "v_b64": base64.b64encode(final_v.tobytes()).decode("ascii"),
        "n_b64": base64.b64encode(final_n.tobytes()).decode("ascii"),
        "f_b64": base64.b64encode(final_f.tobytes()).decode("ascii"),
        "v_count": int(len(final_v)),
        "f_count": int(len(final_f)),
        "bmin": [round(x, 2) for x in bmin],
        "bmax": [round(x, 2) for x in bmax],
    }


def build_scene_payload() -> Dict[str, Any]:
    """Tessellate all CadQuery assembly prototypes and instances into compact JSON payload."""
    P_gpu = 50.0
    metro = vcs.load_metrology()

    print("Tessellating CadQuery solids for interactive WebGL viewer...")
    prototypes: Dict[str, Dict[str, Any]] = {}

    prototypes["v100_card_body"] = encode_trimesh_compact(
        cq_to_trimesh(vcs._build_v100_card_body(266.7, True), tolerance=0.22, angular_tolerance=0.28)
    )
    champ_box = trimesh.creation.box(extents=[165.0, 26.0, 1.2])
    champ_box.apply_translation([-125.0, 98.0, 38.6])
    prototypes["v100_champagne_bar"] = encode_trimesh_compact(champ_box)

    prototypes["eps_plug_cable"] = encode_trimesh_compact(
        cq_to_trimesh(vcs.build_realistic_eps_plug_and_cable(0.0), tolerance=0.18, angular_tolerance=0.25)
    )
    prototypes["face_gasket"] = encode_trimesh_compact(
        cq_to_trimesh(vcs.build_face_gasket(0.45, 1.50), tolerance=0.14, angular_tolerance=0.25)
    )

    screws_local = None
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        sc = vcs.build_iso7380_m3x8_screw(float(h["Y"]), float(h["Z"]), head_seat_x=5.0)
        screws_local = sc if screws_local is None else screws_local.union(sc)
    prototypes["m3_screws_set"] = encode_trimesh_compact(
        cq_to_trimesh(screws_local, tolerance=0.08, angular_tolerance=0.25)
    )

    prototypes["boot_v100_tail"] = encode_trimesh_compact(
        cq_to_trimesh(vcs.build_tail_boot(0.45, 0.0), tolerance=0.14, angular_tolerance=0.22)
    )
    prototypes["stub_foam_band"] = encode_trimesh_compact(
        cq_to_trimesh(vcs.build_stub_foam_band(4.8, 3.0, True, 0.0), tolerance=0.14, angular_tolerance=0.25)
    )
    prototypes["collector_5card"] = encode_trimesh_compact(
        cq_to_trimesh(vcs.build_collector_manifold(5, P_gpu, 3.0, 0.0), tolerance=0.18, angular_tolerance=0.22)
    )
    # Pre-sliced horizontal cutaway of collector_5card at Y = +63.0 mm for instant 1-click internal vane inspection!
    coll_cut_cq = vcs.build_collector_manifold(5, P_gpu, 3.0, 0.0).cut(
        vcs.box_xyz(55.0, 235.0, 63.0, 150.0, -140.0, 150.0)
    )
    prototypes["collector_5card_cutaway"] = encode_trimesh_compact(
        cq_to_trimesh(coll_cut_cq, tolerance=0.18, angular_tolerance=0.22)
    )

    prototypes["blank_plug"] = encode_trimesh_compact(
        cq_to_trimesh(vcs.build_blank_plug(3.0), tolerance=0.14, angular_tolerance=0.22)
    )

    upstream = vcs.build_upstream_air_train(P_gpu=P_gpu, eps_dx=0.0)
    for k, wp in upstream.items():
        prototypes[k] = encode_trimesh_compact(
            cq_to_trimesh(wp, tolerance=0.35, angular_tolerance=0.28)
        )

    mb_slots_z = [-40.64, -20.32, 0.0, +20.32, +40.64]
    for i in range(5):
        dz = vcs.card_z_rig_offset(i, 5, P_gpu)
        prototypes[f"riser_{i+1}"] = encode_trimesh_compact(
            cq_to_trimesh(vcs.build_pcie_riser_30cm(dz + 3.5, mb_slots_z[i]), tolerance=0.28, angular_tolerance=0.28)
        )

    # Define scene instances with kinematic exploded-view vectors `(ex, ey, ez)` in mm at slider = 1.0!
    instances: List[Dict[str, Any]] = []
    for i in range(5):
        dz = round(vcs.card_z_rig_offset(i, 5, P_gpu), 3)
        is_card5 = (i == 4)
        card_tag = "card5_active" if is_card5 else "always"
        instances.extend([
            {
                "id": f"v100_body_{i+1}", "label": f"Tesla V100 PCIe #{i+1} (266.7×111.15×38.8 mm)",
                "proto": "v100_card_body", "group": "v100_gpus", "mode": card_tag,
                "pos": [0.0, 0.0, dz], "explode": [-95.0, 0.0, (i - 2) * 8.0],
                "color": "#333942", "metal": 0.45, "rough": 0.42,
            },
            {
                "id": f"v100_bar_{i+1}", "label": f"V100 #{i+1} Champagne Shroud Spine",
                "proto": "v100_champagne_bar", "group": "v100_gpus", "mode": card_tag,
                "pos": [0.0, 0.0, dz], "explode": [-95.0, 0.0, (i - 2) * 8.0],
                "color": "#d4b87a", "metal": 0.65, "rough": 0.30,
            },
            {
                "id": f"eps_cable_{i+1}", "label": f"V100 #{i+1} Molex EPS-12V Plug & +Y 16AWG Harness",
                "proto": "eps_plug_cable", "group": "eps_cables", "mode": card_tag,
                "pos": [0.0, 0.0, dz], "explode": [-55.0, 38.0, (i - 2) * 8.0],
                "color": "#dc2626", "metal": 0.15, "rough": 0.55,
            },
            {
                "id": f"riser_{i+1}", "label": f"EZDIY-FAB 30cm Straight Gen4 Riser #{i+1}",
                "proto": f"riser_{i+1}", "group": "pcie_risers", "mode": card_tag,
                "pos": [0.0, 0.0, 0.0], "explode": [-95.0, -35.0, 0.0],
                "color": "#1e293b", "metal": 0.25, "rough": 0.60,
            },
            {
                "id": f"gasket_{i+1}", "label": f"EPDM Face Gasket #{i+1} (2.0→1.5 mm)",
                "proto": "face_gasket", "group": "seals_fasteners", "mode": card_tag,
                "pos": [0.0, 0.0, dz], "explode": [-42.0, 0.0, (i - 2) * 6.0],
                "color": "#171717", "metal": 0.05, "rough": 0.88,
            },
            {
                "id": f"boot_{i+1}", "label": f"V100 Tail Boot #{i+1} (CS-1/CS-2, PA12/ASA)",
                "proto": "boot_v100_tail", "group": "tail_boots", "mode": card_tag,
                "pos": [0.0, 0.0, dz], "explode": [15.0, 0.0, (i - 2) * 5.0],
                "color": "#2563eb", "metal": 0.12, "rough": 0.42,
            },
            {
                "id": f"screws_{i+1}", "label": f"3× ISO 7380 M3×8 Button-Head Screws #{i+1}",
                "proto": "m3_screws_set", "group": "seals_fasteners", "mode": card_tag,
                "pos": [0.0, 0.0, dz], "explode": [52.0, 0.0, (i - 2) * 5.0],
                "color": "#e2e8f0", "metal": 0.80, "rough": 0.25,
            },
            {
                "id": f"foam_{i+1}", "label": f"Stub EPDM Seal Band #{i+1} (4.8→3.0 mm, 37.5%)",
                "proto": "stub_foam_band", "group": "seals_fasteners", "mode": card_tag,
                "pos": [0.0, 0.0, dz], "explode": [62.0, 0.0, (i - 2) * 5.0],
                "color": "#f59e0b", "metal": 0.05, "rough": 0.80,
            },
        ])

    # 4-Card Blanking Plug (shown in Socket #5 when 4-Card Blanked Mode is toggled ON!)
    instances.append({
        "id": "blank_plug_p5", "label": "4-Card Port Blanking Plug (Seated in Socket #5, CS-7)",
        "proto": "blank_plug", "group": "blank_plug", "mode": "card4_blanked",
        "pos": [60.0, 0.0, 104.6 - 24.0], "explode": [55.0, 0.0, 18.0],
        "color": "#ef4444", "metal": 0.15, "rough": 0.42,
    })

    # Collector Manifold (Full vs Cutaway toggled dynamically)
    instances.extend([
        {
            "id": "collector_full", "label": "5-Port Vaned Collector Manifold (4× Cosine Vanes, Ø150/142 Spigot)",
            "proto": "collector_5card", "group": "collector", "mode": "collector_full",
            "pos": [0.0, 0.0, 0.0], "explode": [140.0, 0.0, 0.0],
            "color": "#0d9488", "metal": 0.15, "rough": 0.38,
        },
        {
            "id": "collector_cutaway", "label": "5-Port Collector Manifold (Cutaway @ Y=+63mm Revealing 4× Vanes)",
            "proto": "collector_5card_cutaway", "group": "collector", "mode": "collector_cutaway",
            "pos": [0.0, 0.0, 0.0], "explode": [140.0, 0.0, 0.0],
            "color": "#0d9488", "metal": 0.15, "rough": 0.38,
        },
    ])

    # Frame Gantry & Upstream Air Train
    instances.extend([
        {
            "id": "gantry_2020", "label": "Veddha 2020 T-Slot Frame, Motherboard & Rear Support Gantry",
            "proto": "gantry_2020_frame", "group": "gantry_frame", "mode": "always",
            "pos": [0.0, 0.0, 0.0], "explode": [0.0, -75.0, 0.0],
            "color": "#94a3b8", "metal": 0.72, "rough": 0.32,
        },
        {
            "id": "flex_duct", "label": "6\" R6 Insulated Acoustic Flex Duct (45° Vertical Bend, J4↔J3)",
            "proto": "flex_duct_6in_r6", "group": "upstream_duct", "mode": "always",
            "pos": [0.0, 0.0, 0.0], "explode": [235.0, 0.0, 0.0],
            "color": "#cbd5e1", "metal": 0.55, "rough": 0.48,
        },
        {
            "id": "reducer_8to6", "label": "AC-SDR86 8\"→6\" Tapered Galvanized Reducer (213 mm)",
            "proto": "ac_sdr86_reducer", "group": "upstream_duct", "mode": "always",
            "pos": [0.0, 0.0, 0.0], "explode": [330.0, 0.0, 0.0],
            "color": "#9ca3af", "metal": 0.75, "rough": 0.30,
        },
        {
            "id": "coupler_j2", "label": "J2: AC-RCA8 8\" NBR Rubber Vibration Coupler + Dual SS Clamps",
            "proto": "ac_rca8_coupler_j2", "group": "upstream_duct", "mode": "always",
            "pos": [0.0, 0.0, 0.0], "explode": [410.0, 0.0, 0.0],
            "color": "#1f2937", "metal": 0.08, "rough": 0.82,
        },
        {
            "id": "silencer_8in", "label": "AC-DSA8 8\" Wave-Crest Neoprene Duct Silencer (684×278 mm, -8 dBA)",
            "proto": "ac_dsa8_silencer", "group": "silencer_blower", "mode": "always",
            "pos": [0.0, 0.0, 0.0], "explode": [495.0, 0.0, 0.0],
            "color": "#64748b", "metal": 0.65, "rough": 0.35,
        },
        {
            "id": "coupler_j1", "label": "J1: AC-RCA8 8\" NBR Rubber Vibration Coupler + Dual SS Clamps",
            "proto": "ac_rca8_coupler_j1", "group": "silencer_blower", "mode": "always",
            "pos": [0.0, 0.0, 0.0], "explode": [585.0, 0.0, 0.0],
            "color": "#1f2937", "metal": 0.08, "rough": 0.82,
        },
        {
            "id": "blower_s8", "label": "AI-CLS8 AC Infinity CLOUDLINE PRO S8 8\" EC Blower + AC-FGS8 Guard",
            "proto": "ai_cls8_blower", "group": "silencer_blower", "mode": "always",
            "pos": [0.0, 0.0, 0.0], "explode": [675.0, 0.0, 0.0],
            "color": "#1e293b", "metal": 0.28, "rough": 0.45,
        },
    ])

    total_tris = sum(prototypes[inst["proto"]]["f_count"] for inst in instances if inst["mode"] != "collector_cutaway")
    print(f"Prepared {len(prototypes)} unique CAD mesh prototypes, {len(instances)} scene instances (~{total_tris:,} active triangles).")
    return {"prototypes": prototypes, "instances": instances}


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>5× NVIDIA Tesla V100 Quiet Cooling System — Interactive 3D CAD Assembly Viewer</title>
<style>
  :root {
    --bg-dark: #0b1120;
    --panel-bg: rgba(15, 23, 42, 0.90);
    --panel-border: rgba(148, 163, 184, 0.22);
    --accent: #38bdf8;
    --accent-teal: #14b8a6;
    --text-main: #f1f5f9;
    --text-muted: #94a3b8;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at 50% 35%, #172542 0%, #090e1a 100%);
    color: var(--text-main);
    overflow: hidden;
    width: 100vw;
    height: 100vh;
    user-select: none;
  }
  #canvas-wrap { position: absolute; inset: 0; }
  canvas { width: 100%; height: 100%; display: block; cursor: grab; }
  canvas:active { cursor: grabbing; }

  #top-banner {
    position: absolute; top: 14px; left: 16px; right: 344px;
    background: var(--panel-bg);
    border: 1px solid var(--panel-border);
    backdrop-filter: blur(12px);
    border-radius: 10px;
    padding: 10px 16px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px;
    pointer-events: auto;
    box-shadow: 0 10px 28px rgba(0,0,0,0.45);
  }
  #top-banner h1 { font-size: 14.5px; font-weight: 700; letter-spacing: 0.2px; color: #f8fafc; }
  #top-banner .sub { font-size: 11.5px; color: var(--text-muted); margin-top: 2px; }
  .pill-row { display: flex; gap: 7px; flex-wrap: wrap; }
  .pill {
    font-size: 10.5px; font-weight: 600; padding: 4px 8px; border-radius: 999px;
    background: rgba(20, 184, 166, 0.16); color: #5eead4; border: 1px solid rgba(20, 184, 166, 0.35);
    white-space: nowrap;
  }
  .pill.blue { background: rgba(56, 189, 248, 0.15); color: #7dd3fc; border-color: rgba(56, 189, 248, 0.35); }

  #sidebar {
    position: absolute; top: 14px; right: 14px; bottom: 14px; width: 318px;
    background: var(--panel-bg);
    border: 1px solid var(--panel-border);
    backdrop-filter: blur(14px);
    border-radius: 12px;
    padding: 14px;
    overflow-y: auto;
    display: flex; flex-direction: column; gap: 13px;
    box-shadow: 0 12px 32px rgba(0,0,0,0.5);
  }
  .sec-title {
    font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.8px;
    color: var(--accent); margin-bottom: 7px; display: flex; justify-content: space-between; align-items: center;
  }
  .card {
    background: rgba(30, 41, 59, 0.55);
    border: 1px solid rgba(148, 163, 184, 0.15);
    border-radius: 8px;
    padding: 10px 11px;
  }
  .btn-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  button {
    background: rgba(51, 65, 85, 0.75);
    color: #e2e8f0;
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 11.5px; font-weight: 600;
    cursor: pointer;
    transition: all 0.14s ease;
  }
  button:hover { background: rgba(56, 189, 248, 0.25); border-color: var(--accent); color: #fff; }
  button.active { background: rgba(20, 184, 166, 0.28); border-color: var(--accent-teal); color: #5eead4; }

  .slider-row { display: flex; flex-direction: column; gap: 4px; margin-bottom: 8px; }
  .slider-row:last-child { margin-bottom: 0; }
  .slider-head { display: flex; justify-content: space-between; font-size: 11.5px; color: #cbd5e1; }
  .slider-val { font-family: ui-monospace, monospace; color: var(--accent); font-weight: 600; }
  input[type="range"] { width: 100%; accent-color: var(--accent); cursor: pointer; }

  .chk-row {
    display: flex; align-items: center; justify-content: space-between;
    font-size: 12px; padding: 4px 0; color: #e2e8f0; cursor: pointer;
  }
  .chk-left { display: flex; align-items: center; gap: 8px; }
  .swatch { width: 11px; height: 11px; border-radius: 3px; display: inline-block; border: 1px solid rgba(255,255,255,0.3); }
  input[type="checkbox"] { accent-color: var(--accent-teal); width: 14px; height: 14px; cursor: pointer; }

  #hud-bottom {
    position: absolute; left: 16px; bottom: 14px;
    background: var(--panel-bg);
    border: 1px solid var(--panel-border);
    backdrop-filter: blur(10px);
    border-radius: 8px;
    padding: 8px 13px;
    font-size: 11.5px; color: #cbd5e1;
    display: flex; gap: 16px; align-items: center;
    box-shadow: 0 6px 20px rgba(0,0,0,0.4);
  }
  #hover-label { color: #5eead4; font-weight: 600; }
</style>
<script type="importmap">
{
  "imports": {
    "three": "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js",
    "three/addons/": "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/"
  }
}
</script>
</head>
<body>
  <div id="canvas-wrap"><canvas id="glcanvas"></canvas></div>

  <div id="top-banner">
    <div>
      <h1>5× NVIDIA Tesla V100 Quiet Cooling System — Interactive 3D CAD Assembly</h1>
      <div class="sub">Gate 2 Championship Spec (CS-0…CS-7) · Exact CadQuery Solids · 225 CFM @ ~28–30 dBA · 0.000000 mm³ Keep-Out Interference</div>
    </div>
    <div class="pill-row">
      <span class="pill">P_gpu = 50.0 mm</span>
      <span class="pill blue" id="engine-badge">Initializing WebGL…</span>
    </div>
  </div>

  <div id="sidebar">
    <div class="card">
      <div class="sec-title">Camera Presets</div>
      <div class="btn-grid">
        <button onclick="window.viewerAPI.setCamera('full_train')">Full Air Train</button>
        <button onclick="window.viewerAPI.setCamera('manifold_zoom')">5-Card Manifold</button>
        <button onclick="window.viewerAPI.setCamera('eps_tail')">EPS-12V & Tails</button>
        <button onclick="window.viewerAPI.setCamera('vanes_top')">Internal Vanes</button>
        <button onclick="window.viewerAPI.setCamera('side_xz')">Side Elevation (X–Y)</button>
        <button onclick="window.viewerAPI.setCamera('risers_front')">Risers & Gantry</button>
      </div>
    </div>

    <div class="card">
      <div class="sec-title">Assembly & Cutaway Controls</div>
      <div class="slider-row">
        <div class="slider-head">
          <span>Exploded-View Slider</span>
          <span class="slider-val" id="explode-lbl">0%</span>
        </div>
        <input type="range" id="explode-slider" min="0" max="100" value="0" />
      </div>
      <div class="slider-row">
        <div class="slider-head">
          <span>Collector Shell Opacity</span>
          <span class="slider-val" id="opacity-lbl">100%</span>
        </div>
        <input type="range" id="opacity-slider" min="18" max="100" value="100" />
      </div>
      <label class="chk-row">
        <span class="chk-left">🔪 Collector Vane Cutaway (Y=63mm)</span>
        <input type="checkbox" id="chk-cutaway" />
      </label>
      <label class="chk-row">
        <span class="chk-left">🔌 4-Card Blanked Mode (Port #5 Cap)</span>
        <input type="checkbox" id="chk-blank4" />
      </label>
    </div>

    <div class="card">
      <div class="sec-title">
        <span>X / Y / Z Section Clipping Planes</span>
        <button style="padding:2px 6px;font-size:10px;" onclick="window.viewerAPI.resetClips()">Reset</button>
      </div>
      <label class="chk-row">
        <span class="chk-left">Enable X Clip (Axial Slice)</span>
        <input type="checkbox" id="clip-x-on" />
      </label>
      <div class="slider-row">
        <div class="slider-head"><span>X Plane [mm]</span><span class="slider-val" id="clip-x-lbl">+68 mm</span></div>
        <input type="range" id="clip-x-val" min="-270" max="1710" value="68" />
      </div>

      <label class="chk-row">
        <span class="chk-left">Enable Y Clip (Horizontal Slice)</span>
        <input type="checkbox" id="clip-y-on" />
      </label>
      <div class="slider-row">
        <div class="slider-head"><span>Y Plane [mm]</span><span class="slider-val" id="clip-y-lbl">+63 mm</span></div>
        <input type="range" id="clip-y-val" min="-200" max="160" value="63" />
      </div>

      <label class="chk-row">
        <span class="chk-left">Enable Z Clip (Card-Stack Slice)</span>
        <input type="checkbox" id="clip-z-on" />
      </label>
      <div class="slider-row">
        <div class="slider-head"><span>Z_rig Plane [mm]</span><span class="slider-val" id="clip-z-lbl">+5 mm</span></div>
        <input type="range" id="clip-z-val" min="-210" max="210" value="5" />
      </div>
      <label class="chk-row">
        <span class="chk-left">Flip Clip Direction</span>
        <input type="checkbox" id="clip-flip" />
      </label>
    </div>

    <div class="card">
      <div class="sec-title">Part Group Visibility</div>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#333942"></span>5× Tesla V100 GPUs</span><input type="checkbox" data-grp="v100_gpus" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#dc2626"></span>EPS-12V Plugs & 16AWG</span><input type="checkbox" data-grp="eps_cables" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#1e293b"></span>5× 30cm Straight Risers</span><input type="checkbox" data-grp="pcie_risers" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#f59e0b"></span>EPDM Seals & M3×8 Screws</span><input type="checkbox" data-grp="seals_fasteners" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#2563eb"></span>5× V100 Tail Boots</span><input type="checkbox" data-grp="tail_boots" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#0d9488"></span>5-Port Vaned Collector</span><input type="checkbox" data-grp="collector" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#94a3b8"></span>2020 Frame & Rear Gantry</span><input type="checkbox" data-grp="gantry_frame" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#cbd5e1"></span>6" R6 Flex & 8"→6" Reducer</span><input type="checkbox" data-grp="upstream_duct" checked /></label>
      <label class="chk-row"><span class="chk-left"><span class="swatch" style="background:#475569"></span>AC-DSA8 Silencer & AI-CLS8</span><input type="checkbox" data-grp="silencer_blower" checked /></label>
    </div>
  </div>

  <div id="hud-bottom">
    <span>🖱️ Left-Drag: Orbit · Right-Drag: Pan · Scroll: Zoom</span>
    <span>|</span>
    <span id="hover-label">Ready — All 5× V100 + Collector + Full Air Train Loaded</span>
  </div>

<script id="cad-scene-data" type="application/json">__SCENE_JSON_PLACEHOLDER__</script>

<script>
// Decode Base64 typed arrays once for both Three.js and Offline WebGL2 Studio fallback!
(function() {
  function b64ToTyped(b64, Ctor) {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return new Ctor(bytes.buffer);
  }
  const raw = JSON.parse(document.getElementById('cad-scene-data').textContent);
  for (const k of Object.keys(raw.prototypes)) {
    const p = raw.prototypes[k];
    p.positions = b64ToTyped(p.v_b64, Float32Array);
    p.normals   = b64ToTyped(p.n_b64, Float32Array);
    p.indices   = b64ToTyped(p.f_b64, Uint32Array);
  }
  window.CAD_DATA = raw;

  window.VIEWER_STATE = {
    explode: 0.0,
    collectorOpacity: 1.0,
    cutaway: false,
    blank4: false,
    clipXOn: false, clipX: 68.0,
    clipYOn: false, clipY: 63.0,
    clipZOn: false, clipZ: 5.0,
    clipFlip: false,
    groups: {
      v100_gpus: true, eps_cables: true, pcie_risers: true, seals_fasteners: true,
      tail_boots: true, collector: true, gantry_frame: true, upstream_duct: true,
      silencer_blower: true, blank_plug: true
    }
  };

  window.CAMERA_PRESETS = {
    full_train:    { pos: [540, 620, 1480], target: [640, -10, 0] },
    manifold_zoom: { pos: [245, 265, 385],  target: [45, 42, 5] },
    eps_tail:      { pos: [95, 165, -245],  target: [18, 65, -45] },
    vanes_top:     { pos: [145, 420, 35],   target: [135, 55, 5], autoCutaway: true },
    side_xz:       { pos: [650, 40, 1650],  target: [650, 10, 0] },
    risers_front:  { pos: [-560, 85, 380],  target: [-160, -65, 0] }
  };

  window.isInstanceVisible = function(inst) {
    const st = window.VIEWER_STATE;
    if (!st.groups[inst.group]) return false;
    if (inst.mode === 'card5_active' && st.blank4) return false;
    if (inst.mode === 'card4_blanked' && !st.blank4) return false;
    if (inst.mode === 'collector_full' && st.cutaway) return false;
    if (inst.mode === 'collector_cutaway' && !st.cutaway) return false;
    return true;
  };
})();
</script>

<!-- Zero-Dependency Native WebGL2 Studio Fallback (activated automatically if Three.js CDN is unreachable offline) -->
<script>
window.startNativeWebGL2Fallback = function() {
  const badge = document.getElementById('engine-badge');
  badge.textContent = 'WebGL2 Native CAD Engine (Offline-Ready)';
  const canvas = document.getElementById('glcanvas');
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: false });
  if (!gl) { badge.textContent = 'WebGL2 Unavailable'; return; }
  gl.getExtension('OES_element_index_uint');

  const vsSrc = `#version 300 es
  layout(location=0) in vec3 aPos;
  layout(location=1) in vec3 aNorm;
  uniform mat4 uVP;
  uniform vec3 uOffset;
  out vec3 vWorldPos;
  out vec3 vNorm;
  void main() {
    vec3 wp = aPos + uOffset;
    vWorldPos = wp;
    vNorm = aNorm;
    gl_Position = uVP * vec4(wp, 1.0);
  }`;

  const fsSrc = `#version 300 es
  precision highp float;
  in vec3 vWorldPos;
  in vec3 vNorm;
  uniform vec3 uColor;
  uniform float uAlpha;
  uniform vec3 uCamPos;
  uniform vec4 uClipFlags; // xOn, yOn, zOn, flipSign
  uniform vec3 uClipVals;
  out vec4 outColor;
  void main() {
    float s = uClipFlags.w;
    if (uClipFlags.x > 0.5 && (vWorldPos.x - uClipVals.x) * s > 0.0) discard;
    if (uClipFlags.y > 0.5 && (vWorldPos.y - uClipVals.y) * s > 0.0) discard;
    if (uClipFlags.z > 0.5 && (vWorldPos.z - uClipVals.z) * s > 0.0) discard;
    vec3 N = normalize(gl_FrontFacing ? vNorm : -vNorm);
    vec3 V = normalize(uCamPos - vWorldPos);
    vec3 L1 = normalize(vec3(0.45, 0.78, 0.42));
    vec3 L2 = normalize(vec3(-0.65, 0.35, -0.55));
    float diff1 = max(dot(N, L1), 0.0);
    float diff2 = max(dot(N, L2), 0.0) * 0.38;
    float hemi = 0.30 + 0.14 * N.y;
    vec3 H = normalize(L1 + V);
    float spec = pow(max(dot(N, H), 0.0), 36.0) * 0.28;
    vec3 base = gl_FrontFacing ? uColor : mix(uColor, vec3(0.95, 0.35, 0.25), 0.35);
    vec3 col = base * (hemi + 0.68 * diff1 + diff2) + vec3(spec);
    outColor = vec4(pow(col, vec3(1.0/1.08)), uAlpha);
  }`;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src); gl.compileShader(sh);
    return sh;
  }
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
  gl.linkProgram(prog);
  gl.useProgram(prog);

  const uLoc = {
    uVP: gl.getUniformLocation(prog, 'uVP'),
    uOffset: gl.getUniformLocation(prog, 'uOffset'),
    uColor: gl.getUniformLocation(prog, 'uColor'),
    uAlpha: gl.getUniformLocation(prog, 'uAlpha'),
    uCamPos: gl.getUniformLocation(prog, 'uCamPos'),
    uClipFlags: gl.getUniformLocation(prog, 'uClipFlags'),
    uClipVals: gl.getUniformLocation(prog, 'uClipVals')
  };

  const gpuProtos = {};
  for (const [k, p] of Object.entries(window.CAD_DATA.prototypes)) {
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, p.positions, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

    const nb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, nb);
    gl.bufferData(gl.ARRAY_BUFFER, p.normals, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

    const ib = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, p.indices, gl.STATIC_DRAW);
    gpuProtos[k] = { vao, count: p.indices.length };
  }

  function hexToRgb(hex) {
    const v = parseInt(hex.slice(1), 16);
    return [((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255];
  }

  let camTarget = [280, 20, 0];
  let spherical = { r: 1320, theta: 0.42, phi: 1.12 };
  let dragMode = 0, lastX = 0, lastY = 0;

  function setFromPreset(pr) {
    const dx = pr.pos[0] - pr.target[0], dy = pr.pos[1] - pr.target[1], dz = pr.pos[2] - pr.target[2];
    camTarget = pr.target.slice();
    spherical.r = Math.hypot(dx, dy, dz);
    spherical.phi = Math.acos(Math.max(-0.99, Math.min(0.99, dy / spherical.r)));
    spherical.theta = Math.atan2(dx, dz);
  }
  setFromPreset(window.CAMERA_PRESETS.full_train);

  canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('mousedown', e => { dragMode = e.button === 2 ? 2 : 1; lastX = e.clientX; lastY = e.clientY; });
  window.addEventListener('mouseup', () => { dragMode = 0; });
  window.addEventListener('mousemove', e => {
    if (!dragMode) return;
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    lastX = e.clientX; lastY = e.clientY;
    if (dragMode === 1) {
      spherical.theta -= dx * 0.0055;
      spherical.phi = Math.max(0.08, Math.min(Math.PI - 0.08, spherical.phi - dy * 0.0055));
    } else {
      const panScale = spherical.r * 0.0011;
      const cosT = Math.cos(spherical.theta), sinT = Math.sin(spherical.theta);
      camTarget[0] -= cosT * dx * panScale;
      camTarget[2] += sinT * dx * panScale;
      camTarget[1] += dy * panScale;
    }
  });
  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    spherical.r = Math.max(90, Math.min(4500, spherical.r * (1 + e.deltaY * 0.001)));
  }, { passive: false });

  function mat4Mul(a, b) {
    const o = new Float32Array(16);
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++)
        o[j*4+i] = a[0*4+i]*b[j*4+0] + a[1*4+i]*b[j*4+1] + a[2*4+i]*b[j*4+2] + a[3*4+i]*b[j*4+3];
    return o;
  }
  function perspective(fov, aspect, near, far) {
    const f = 1.0 / Math.tan(fov / 2), nf = 1 / (near - far);
    return new Float32Array([f/aspect,0,0,0, 0,f,0,0, 0,0,(far+near)*nf,-1, 0,0,2*far*near*nf,0]);
  }
  function lookAt(eye, ctr, up) {
    let zx = eye[0]-ctr[0], zy = eye[1]-ctr[1], zz = eye[2]-ctr[2];
    let rl = 1/Math.hypot(zx,zy,zz); zx*=rl; zy*=rl; zz*=rl;
    let xx = up[1]*zz - up[2]*zy, xy = up[2]*zx - up[0]*zz, xz = up[0]*zy - up[1]*zx;
    rl = 1/Math.hypot(xx,xy,xz); xx*=rl; xy*=rl; xz*=rl;
    let yx = zy*xz - zz*xy, yy = zz*xx - zx*xz, yz = zx*xy - zy*xx;
    return new Float32Array([
      xx, yx, zx, 0,  xy, yy, zy, 0,  xz, yz, zz, 0,
      -(xx*eye[0]+xy*eye[1]+xz*eye[2]), -(yx*eye[0]+yy*eye[1]+yz*eye[2]), -(zx*eye[0]+zy*eye[1]+zz*eye[2]), 1
    ]);
  }

  window.viewerAPI.applyPreset = function(pr) { setFromPreset(pr); };

  function render() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.floor(canvas.clientWidth * dpr), h = Math.floor(canvas.clientHeight * dpr);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, w, h);
    gl.clearColor(0.055, 0.085, 0.145, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.disable(gl.CULL_FACE);

    const eye = [
      camTarget[0] + spherical.r * Math.sin(spherical.phi) * Math.sin(spherical.theta),
      camTarget[1] + spherical.r * Math.cos(spherical.phi),
      camTarget[2] + spherical.r * Math.sin(spherical.phi) * Math.cos(spherical.theta)
    ];
    const vp = mat4Mul(perspective(42 * Math.PI / 180, w / Math.max(1, h), 8.0, 9000.0), lookAt(eye, camTarget, [0,1,0]));
    gl.uniformMatrix4fv(uLoc.uVP, false, vp);
    gl.uniform3fv(uLoc.uCamPos, eye);

    const st = window.VIEWER_STATE;
    gl.uniform4f(uLoc.uClipFlags, st.clipXOn ? 1 : 0, st.clipYOn ? 1 : 0, st.clipZOn ? 1 : 0, st.clipFlip ? -1.0 : 1.0);
    gl.uniform3f(uLoc.uClipVals, st.clipX, st.clipY, st.clipZ);

    const opaque = [], transp = [];
    for (const inst of window.CAD_DATA.instances) {
      if (!window.isInstanceVisible(inst)) continue;
      const isTrans = (inst.group === 'collector' && st.collectorOpacity < 0.99);
      (isTrans ? transp : opaque).push(inst);
    }

    gl.disable(gl.BLEND);
    gl.depthMask(true);
    for (const inst of opaque) {
      const gp = gpuProtos[inst.proto];
      gl.bindVertexArray(gp.vao);
      gl.uniform3f(uLoc.uOffset,
        inst.pos[0] + inst.explode[0] * st.explode,
        inst.pos[1] + inst.explode[1] * st.explode,
        inst.pos[2] + inst.explode[2] * st.explode);
      const rgb = hexToRgb(inst.color);
      gl.uniform3f(uLoc.uColor, rgb[0], rgb[1], rgb[2]);
      gl.uniform1f(uLoc.uAlpha, 1.0);
      gl.drawElements(gl.TRIANGLES, gp.count, gl.UNSIGNED_INT, 0);
    }

    if (transp.length > 0) {
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);
      for (const inst of transp) {
        const gp = gpuProtos[inst.proto];
        gl.bindVertexArray(gp.vao);
        gl.uniform3f(uLoc.uOffset,
          inst.pos[0] + inst.explode[0] * st.explode,
          inst.pos[1] + inst.explode[1] * st.explode,
          inst.pos[2] + inst.explode[2] * st.explode);
        const rgb = hexToRgb(inst.color);
        gl.uniform3f(uLoc.uColor, rgb[0], rgb[1], rgb[2]);
        gl.uniform1f(uLoc.uAlpha, st.collectorOpacity);
        gl.drawElements(gl.TRIANGLES, gp.count, gl.UNSIGNED_INT, 0);
      }
      gl.depthMask(true);
    }
    requestAnimationFrame(render);
  }
  requestAnimationFrame(render);
};
</script>

<!-- Primary Three.js WebGL Engine + Unified UI Controller -->
<script type="module">
const st = window.VIEWER_STATE;
window.viewerAPI = {
  applyPreset: null,
  syncScene: () => {},
  setCamera(name) {
    const pr = window.CAMERA_PRESETS[name];
    if (!pr) return;
    if (pr.autoCutaway) {
      st.cutaway = true;
      document.getElementById('chk-cutaway').checked = true;
    }
    if (this.applyPreset) this.applyPreset(pr);
    this.syncScene();
  },
  resetClips() {
    st.clipXOn = st.clipYOn = st.clipZOn = st.clipFlip = false;
    document.getElementById('clip-x-on').checked = false;
    document.getElementById('clip-y-on').checked = false;
    document.getElementById('clip-z-on').checked = false;
    document.getElementById('clip-flip').checked = false;
    this.syncScene();
  }
};

// Bind DOM UI Controls
document.getElementById('explode-slider').addEventListener('input', e => {
  st.explode = Number(e.target.value) / 100.0;
  document.getElementById('explode-lbl').textContent = `${e.target.value}%`;
  window.viewerAPI.syncScene();
});
document.getElementById('opacity-slider').addEventListener('input', e => {
  st.collectorOpacity = Number(e.target.value) / 100.0;
  document.getElementById('opacity-lbl').textContent = `${e.target.value}%`;
  window.viewerAPI.syncScene();
});
document.getElementById('chk-cutaway').addEventListener('change', e => {
  st.cutaway = e.target.checked;
  window.viewerAPI.syncScene();
});
document.getElementById('chk-blank4').addEventListener('change', e => {
  st.blank4 = e.target.checked;
  document.getElementById('hover-label').textContent = st.blank4
    ? '4-Card Blanked Mode Active: Socket #5 Capped w/ blank_plug (180 CFM, ±0.45% Uniformity)'
    : '5-Card Full Rig Active: All 5× V100 GPUs Docked (225 CFM, ±0.24% Uniformity)';
  window.viewerAPI.syncScene();
});

for (const ax of ['x', 'y', 'z']) {
  const upper = ax.toUpperCase();
  document.getElementById(`clip-${ax}-on`).addEventListener('change', e => {
    st[`clip${upper}On`] = e.target.checked;
    window.viewerAPI.syncScene();
  });
  document.getElementById(`clip-${ax}-val`).addEventListener('input', e => {
    const v = Number(e.target.value);
    st[`clip${upper}`] = v;
    document.getElementById(`clip-${ax}-lbl`).textContent = `${v >= 0 ? '+' : ''}${v} mm`;
    window.viewerAPI.syncScene();
  });
}
document.getElementById('clip-flip').addEventListener('change', e => {
  st.clipFlip = e.target.checked;
  window.viewerAPI.syncScene();
});
document.querySelectorAll('input[data-grp]').forEach(chk => {
  chk.addEventListener('change', e => {
    st.groups[e.target.dataset.grp] = e.target.checked;
    window.viewerAPI.syncScene();
  });
});

// Attempt Three.js WebGL initialization; fallback seamlessly to Native WebGL2 if offline!
try {
  const THREE = await import('three');
  const { OrbitControls } = await import('three/addons/controls/OrbitControls.js');

  const canvas = document.getElementById('glcanvas');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.localClippingEnabled = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#0c1424');

  const grid = new THREE.GridHelper(2400, 48, 0x334155, 0x1e293b);
  grid.position.set(600, -196, 0);
  scene.add(grid);

  const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 5, 9000);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;

  scene.add(new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 0.85));
  const dir1 = new THREE.DirectionalLight(0xffffff, 1.35);
  dir1.position.set(700, 1200, 900);
  scene.add(dir1);
  const dir2 = new THREE.DirectionalLight(0x93c5fd, 0.55);
  dir2.position.set(-800, 450, -700);
  scene.add(dir2);

  const clipPlaneX = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 68);
  const clipPlaneY = new THREE.Plane(new THREE.Vector3(0, -1, 0), 63);
  const clipPlaneZ = new THREE.Plane(new THREE.Vector3(0, 0, -1), 5);

  const geoCache = {};
  for (const [k, p] of Object.entries(window.CAD_DATA.prototypes)) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(p.positions, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(p.normals, 3));
    g.setIndex(new THREE.BufferAttribute(p.indices, 1));
    g.computeBoundingSphere();
    geoCache[k] = g;
  }

  const meshRecords = [];
  for (const inst of window.CAD_DATA.instances) {
    const mat = new THREE.MeshStandardMaterial({
      color: new THREE.Color(inst.color),
      metalness: inst.metal,
      roughness: inst.rough,
      side: THREE.DoubleSide,
      transparent: inst.group === 'collector',
      opacity: 1.0
    });
    const mesh = new THREE.Mesh(geoCache[inst.proto], mat);
    mesh.userData = inst;
    scene.add(mesh);
    meshRecords.push({ inst, mesh, mat });
  }

  window.viewerAPI.syncScene = function() {
    const sgn = st.clipFlip ? 1 : -1;
    clipPlaneX.normal.set(sgn, 0, 0); clipPlaneX.constant = -sgn * st.clipX;
    clipPlaneY.normal.set(0, sgn, 0); clipPlaneY.constant = -sgn * st.clipY;
    clipPlaneZ.normal.set(0, 0, sgn); clipPlaneZ.constant = -sgn * st.clipZ;
    const activePlanes = [];
    if (st.clipXOn) activePlanes.push(clipPlaneX);
    if (st.clipYOn) activePlanes.push(clipPlaneY);
    if (st.clipZOn) activePlanes.push(clipPlaneZ);

    for (const rec of meshRecords) {
      rec.mesh.visible = window.isInstanceVisible(rec.inst);
      rec.mesh.position.set(
        rec.inst.pos[0] + rec.inst.explode[0] * st.explode,
        rec.inst.pos[1] + rec.inst.explode[1] * st.explode,
        rec.inst.pos[2] + rec.inst.explode[2] * st.explode
      );
      rec.mat.clippingPlanes = activePlanes;
      if (rec.inst.group === 'collector') {
        rec.mat.opacity = st.collectorOpacity;
        rec.mat.depthWrite = st.collectorOpacity >= 0.98;
      }
    }
  };

  window.viewerAPI.applyPreset = function(pr) {
    camera.position.set(pr.pos[0], pr.pos[1], pr.pos[2]);
    controls.target.set(pr.target[0], pr.target[1], pr.target[2]);
    controls.update();
  };

  window.viewerAPI.setCamera('full_train');
  window.viewerAPI.syncScene();

  // Hover part inspector via Raycaster
  const raycaster = new THREE.Raycaster();
  const pointer = new THREE.Vector2();
  canvas.addEventListener('pointermove', e => {
    pointer.x = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.y = -(e.clientY / window.innerHeight) * 2 + 1;
    raycaster.setFromCamera(pointer, camera);
    const vis = meshRecords.filter(r => r.mesh.visible).map(r => r.mesh);
    const hits = raycaster.intersectObjects(vis, false);
    if (hits.length > 0) {
      const p = hits[0].point;
      document.getElementById('hover-label').textContent =
        `${hits[0].object.userData.label}  [X=${p.x.toFixed(1)}, Y=${p.y.toFixed(1)}, Z=${p.z.toFixed(1)} mm]`;
    }
  });

  window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  document.getElementById('engine-badge').textContent = 'Three.js r160 WebGL PBR';
  function animate() {
    requestAnimationFrame(animate);
    controls.update();
    renderer.render(scene, camera);
  }
  animate();
} catch (err) {
  console.warn('Three.js module unavailable (offline mode); starting built-in WebGL2 engine:', err);
  window.startNativeWebGL2Fallback();
}
</script>
</body>
</html>
"""


def main() -> int:
    VIEWER_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_scene_payload()
    json_str = json.dumps(payload, separators=(",", ":"))
    html_out = HTML_TEMPLATE.replace("__SCENE_JSON_PLACEHOLDER__", json_str)
    out_path = VIEWER_DIR / "index.html"
    out_path.write_text(html_out, encoding="utf-8")
    print(f"[PASS] Self-contained WebGL viewer written to {out_path} ({out_path.stat().st_size / 1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
