#!/usr/bin/env python3
"""
Gate 3 CAD Export & Self-Verification Pipeline (`cad_exports/*` + `export_manifest.json`).

Exports verified STEP, STL, and DXF files for:
  - `boot_v100_tail` (.step, .stl)
  - `gasket_v100_tail` (.step, .stl, .dxf)
  - `collector_5card` (.step, .stl)
  - `collector_4card` (.step, .stl)
  - `blank_plug` (.step, .stl)
  - `gauge_card_fit` (.step, .stl)
  - `coupon_slip_joint` (.step, .stl)
  - `eps_latch_hook` (.step, .stl)
  - `v100_dummy_with_eps_cable` (.step, .stl)
  - `assembly_5card.step`

And runs comprehensive automated checks logged to `cad_exports/export_manifest.json`:
  1. `isValid() == True` on every generated CadQuery solid AND re-imported STEP file.
  2. `trimesh.is_watertight == True` on every exported STL mesh.
  3. Exact bounding boxes, `cm^3` volumes, MJF PA12 (`1.01 g/cm^3`) & FDM ASA (`1.05 g/cm^3`) masses.
  4. `0.000000 mm^3` boolean collision checks against `v100_dummy_with_eps_cable` at both
     `eps_dx = 0.0 mm` and `eps_dx = +5.0 mm` (single card AND full 5-card rig assembly!),
     plus boot-to-collector slip-joint clearance and ISO 7380 M3x8 screw-head clearance (`[F-A1]`).
  5. Parametric build verification across `P_gpu = 40.64, 50.0, 60.0 mm`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict

import cadquery as cq
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
EXPORTS_DIR = PROJECT_ROOT / "cad_exports"
sys.path.insert(0, str(SCRIPT_DIR))

import v100_cooling_system as vcs  # noqa: E402


PA12_DENSITY_G_CM3 = 1.01
ASA_DENSITY_G_CM3 = 1.05
EPDM_DENSITY_G_CM3 = 0.14


def bbox_dict(val: cq.Shape) -> Dict[str, float]:
    bb = val.BoundingBox()
    return {
        "xmin_mm": round(bb.xmin, 3),
        "xmax_mm": round(bb.xmax, 3),
        "ymin_mm": round(bb.ymin, 3),
        "ymax_mm": round(bb.ymax, 3),
        "zmin_mm": round(bb.zmin, 3),
        "zmax_mm": round(bb.zmax, 3),
        "xlen_mm": round(bb.xlen, 3),
        "ylen_mm": round(bb.ylen, 3),
        "zlen_mm": round(bb.zlen, 3),
    }


def export_and_audit_part(
    name: str,
    wp: cq.Workplane,
    material_kind: str = "rigid",
    stl_tolerance: float = 0.05,
    stl_angular_tolerance: float = 0.12,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    step_path = EXPORTS_DIR / f"{name}.step"
    stl_path = EXPORTS_DIR / f"{name}.stl"

    cq.exporters.export(wp, str(step_path), exportType="STEP")
    cq.exporters.export(
        wp,
        str(stl_path),
        exportType="STL",
        tolerance=stl_tolerance,
        angularTolerance=stl_angular_tolerance,
    )

    val = wp.val()
    cq_valid = bool(val.isValid())
    n_solids = len(wp.solids().vals())
    vol_mm3 = float(val.Volume())
    vol_cm3 = vol_mm3 / 1000.0

    # Re-import STEP to confirm round-trip validity
    step_reimported = cq.importers.importStep(str(step_path))
    step_valid = bool(step_reimported.val().isValid())

    # Load STL in trimesh to confirm watertightness and compute exact tight geometric bounds
    tm = trimesh.load_mesh(str(stl_path), process=True)
    is_watertight = bool(tm.is_watertight)
    stl_vol_cm3 = float(tm.volume) / 1000.0
    mn, mx = tm.bounds
    tight_bb = {
        "xmin_mm": round(float(mn[0]), 3),
        "xmax_mm": round(float(mx[0]), 3),
        "ymin_mm": round(float(mn[1]), 3),
        "ymax_mm": round(float(mx[1]), 3),
        "zmin_mm": round(float(mn[2]), 3),
        "ymax_z_tmp": 0.0,
    }
    del tight_bb["ymax_z_tmp"]
    tight_bb["zmax_mm"] = round(float(mx[2]), 3)
    tight_bb["xlen_mm"] = round(float(mx[0] - mn[0]), 3)
    tight_bb["ylen_mm"] = round(float(mx[1] - mn[1]), 3)
    tight_bb["zlen_mm"] = round(float(mx[2] - mn[2]), 3)

    rec: Dict[str, Any] = {
        "part_name": name,
        "step_file": f"cad_exports/{step_path.name}",
        "stl_file": f"cad_exports/{stl_path.name}",
        "cq_is_valid": cq_valid,
        "step_reimport_is_valid": step_valid,
        "solid_count": n_solids,
        "trimesh_is_watertight": is_watertight,
        "stl_faces": int(len(tm.faces)),
        "stl_vertices": int(len(tm.vertices)),
        "bounding_box": tight_bb,
        "volume_mm3": round(vol_mm3, 2),
        "volume_cm3": round(vol_cm3, 3),
        "stl_volume_cm3": round(stl_vol_cm3, 3),
        "material_kind": material_kind,
        "export_elapsed_s": round(time.perf_counter() - t0, 2),
    }
    if material_kind == "rigid":
        rec["mass_mjf_pa12_g"] = round(vol_cm3 * PA12_DENSITY_G_CM3, 2)
        rec["mass_fdm_asa_g"] = round(vol_cm3 * ASA_DENSITY_G_CM3, 2)
    elif material_kind == "epdm_foam":
        rec["mass_epdm_sponge_g"] = round(vol_cm3 * EPDM_DENSITY_G_CM3, 2)

    status = "PASS" if (cq_valid and step_valid and is_watertight) else "FAIL"
    print(
        f"[{status}] {name:26s} | Valid={cq_valid}/{step_valid} | Watertight={is_watertight} "
        f"| Vol={vol_cm3:7.2f} cm3 | BBox={rec['bounding_box']['xlen_mm']:.1f}x"
        f"{rec['bounding_box']['ylen_mm']:.1f}x{rec['bounding_box']['zlen_mm']:.1f} mm"
    )
    if status != "PASS":
        raise RuntimeError(f"Part {name} failed CAD/STL verification: {rec}")
    return rec


def intersect_vol_mm3(a: cq.Workplane, b: cq.Workplane) -> float:
    return vcs.boolean_intersection_volume_mm3(a, b)


def main() -> int:
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Gate 3 CAD Export & Automated Verification Pipeline ===")

    parts_manifest: Dict[str, Any] = {}

    boot = vcs.build_tail_boot(spigot_clr=0.45, eps_dx=0.0)
    parts_manifest["boot_v100_tail"] = export_and_audit_part("boot_v100_tail", boot, "rigid")

    gasket = vcs.build_face_gasket(spigot_clr=0.45, thickness=2.0)
    parts_manifest["gasket_v100_tail"] = export_and_audit_part("gasket_v100_tail", gasket, "epdm_foam")
    dxf_path = EXPORTS_DIR / "gasket_v100_tail.dxf"
    gasket_2d = vcs.build_face_gasket_2d_section(spigot_clr=0.45)
    cq.exporters.export(gasket_2d, str(dxf_path), exportType="DXF")
    parts_manifest["gasket_v100_tail"]["dxf_file"] = f"cad_exports/{dxf_path.name}"
    print(f"[PASS] Exported 2D die-cut template: {dxf_path.name} ({dxf_path.stat().st_size} bytes)")

    coll5 = vcs.build_collector_manifold(card_count=5, P_gpu=50.0, slip_gap=3.0, eps_dx=0.0)
    parts_manifest["collector_5card"] = export_and_audit_part("collector_5card", coll5, "rigid")

    coll4 = vcs.build_collector_manifold(card_count=4, P_gpu=50.0, slip_gap=3.0, eps_dx=0.0)
    parts_manifest["collector_4card"] = export_and_audit_part("collector_4card", coll4, "rigid")

    plug = vcs.build_blank_plug(slip_gap=3.0)
    parts_manifest["blank_plug"] = export_and_audit_part("blank_plug", plug, "rigid")

    gauge = vcs.build_card_fit_gauge(spigot_clr=0.45)
    parts_manifest["gauge_card_fit"] = export_and_audit_part("gauge_card_fit", gauge, "rigid", stl_tolerance=0.03)

    coupon = vcs.build_slip_joint_coupon(slip_gap=3.0)
    parts_manifest["coupon_slip_joint"] = export_and_audit_part("coupon_slip_joint", coupon, "rigid")

    hook = vcs.build_eps_latch_hook()
    parts_manifest["eps_latch_hook"] = export_and_audit_part("eps_latch_hook", hook, "rigid", stl_tolerance=0.03)

    dummy0 = vcs.build_v100_tail_dummy_with_eps_cable(eps_dx=0.0)
    parts_manifest["v100_dummy_with_eps_cable"] = export_and_audit_part(
        "v100_dummy_with_eps_cable", dummy0, "reference"
    )

    # Export 5-Card STEP Assembly
    print("Building and exporting 5-card assembly (assembly_5card.step)...")
    assy5 = vcs.build_5card_assembly(P_gpu=50.0, eps_dx=0.0, spigot_clr=0.45, slip_gap=3.0, foam_t=4.8)
    assy_step_path = EXPORTS_DIR / "assembly_5card.step"
    assy5.save(str(assy_step_path), exportType="STEP")
    assy_compound = assy5.toCompound()
    assy_bb = bbox_dict(assy_compound)
    print(
        f"[PASS] assembly_5card.step exported ({assy_step_path.stat().st_size / 1e6:.2f} MB) | "
        f"BBox={assy_bb['xlen_mm']:.1f}x{assy_bb['ylen_mm']:.1f}x{assy_bb['zlen_mm']:.1f} mm"
    )

    # --- Automated 3D Boolean Collision Checks ---
    print("\n=== Running Automated 3D Boolean Interference Suite ===")
    dummy5 = vcs.build_v100_tail_dummy_with_eps_cable(eps_dx=5.0)
    metro = vcs.load_metrology()

    # 1. Single boot vs V100 dummy + EPS keepout solids at eps_dx = 0.0 and +5.0 mm
    c_boot_dx0 = intersect_vol_mm3(boot, dummy0)
    c_boot_dx5 = intersect_vol_mm3(boot, dummy5)

    # 2. Boot vs 3x ISO 7380 M3x8 button-head fasteners ([F-A1] floor clearance proof)
    screws_union = None
    for h in metro["m3_holes"]["tail_bottom_rail"]:
        sc = vcs.build_iso7380_m3x8_screw(float(h["Y"]), float(h["Z"]), head_seat_x=5.0)
        screws_union = sc if screws_union is None else screws_union.union(sc)
    c_boot_screws = intersect_vol_mm3(boot, screws_union)

    # 3. Full 5-card rigid assembly (5x boots + collector_5card at P_gpu=50.0) vs all 5x dummies (dx=0 & dx=+5.0)
    boots_5_rig = [vcs.translate_card_to_rig(boot, i, 5, 50.0) for i in range(5)]
    dummies0_5_rig = [vcs.translate_card_to_rig(dummy0, i, 5, 50.0) for i in range(5)]
    dummies5_5_rig = [vcs.translate_card_to_rig(dummy5, i, 5, 50.0) for i in range(5)]

    c_5card_dx0_total = 0.0
    c_5card_dx5_total = 0.0
    c_boots_vs_collector = 0.0
    c_boot_to_boot = 0.0

    for i in range(5):
        c_boots_vs_collector += intersect_vol_mm3(boots_5_rig[i], coll5)
        c_5card_dx0_total += intersect_vol_mm3(coll5, dummies0_5_rig[i])
        c_5card_dx5_total += intersect_vol_mm3(coll5, dummies5_5_rig[i])
        for j in range(5):
            if j > i:
                c_boot_to_boot += intersect_vol_mm3(boots_5_rig[i], boots_5_rig[j])
            # Check card i boot against own dummy (j==i) AND adjacent card dummies (|j-i|==1)
            if abs(j - i) <= 1:
                c_5card_dx0_total += intersect_vol_mm3(boots_5_rig[i], dummies0_5_rig[j])
                c_5card_dx5_total += intersect_vol_mm3(boots_5_rig[i], dummies5_5_rig[j])

    # 4. CS-3 Kinematic Float Envelope: dx in [-4.0, 0.0, +4.0] x dy,dz in [-1.5, 0.0, +1.5]
    c_cs3_float_max = 0.0
    boot_c3 = boots_5_rig[2]
    for fdx in (-4.0, 0.0, 4.0):
        for fdy, fdz in ((0.0, 0.0), (1.5, 0.0), (-1.5, 0.0), (0.0, 1.5), (0.0, -1.5), (1.5, 1.5), (-1.5, -1.5), (1.5, -1.5), (-1.5, 1.5)):
            c_cs3_float_max = max(c_cs3_float_max, intersect_vol_mm3(boot_c3.translate((fdx, fdy, fdz)), coll5))

    collision_checks = {
        "boot_vs_v100_dummy_eps_dx_0.0_mm3": round(c_boot_dx0, 6),
        "boot_vs_v100_dummy_eps_dx_5.0_mm3": round(c_boot_dx5, 6),
        "full_5card_rigid_vs_5x_v100_dummy_eps_dx_0.0_mm3": round(c_5card_dx0_total, 6),
        "full_5card_rigid_vs_5x_v100_dummy_eps_dx_5.0_mm3": round(c_5card_dx5_total, 6),
        "5x_boots_vs_collector_5card_slip_joint_mm3": round(c_boots_vs_collector, 6),
        "cs3_float_dx4_dydz1.5_max_collision_mm3": round(c_cs3_float_max, 6),
        "adjacent_boots_inter_card_P50_mm3": round(c_boot_to_boot, 6),
        "boot_vs_iso7380_m3x8_screws_mm3": round(c_boot_screws, 6),
    }

    for k, v in collision_checks.items():
        print(f"  {k:52s} = {v:.6f} mm3")
        if v > 1e-6:
            raise RuntimeError(f"Non-zero boolean collision detected in {k}: {v:.6f} mm3")

    # --- Parametric Pitch Sweep Check (P_gpu = 40.64, 50.0, 60.0 mm) ---
    print("\n=== Running Parametric Pitch Build Check (P_gpu = 40.64, 50.0, 60.0 mm) ===")
    parametric_sweep: Dict[str, Any] = {}
    for p_test in [40.64, 50.0, 60.0]:
        c_test = coll5 if abs(p_test - 50.0) < 1e-6 else vcs.build_collector_manifold(5, p_test, 3.0, 0.0)
        val_c = c_test.val()
        valid_c = bool(val_c.isValid())
        n_sol_c = len(c_test.solids().vals())
        bb_c = bbox_dict(val_c)
        vol_cm3_c = float(val_c.Volume()) / 1000.0
        # Also verify adjacent boots do not collide even at P_gpu = 40.64 mm!
        b0 = vcs.translate_card_to_rig(boot, 0, 5, p_test)
        b1 = vcs.translate_card_to_rig(boot, 1, 5, p_test)
        adj_boot_inter = intersect_vol_mm3(b0, b1)
        boot_coll_inter = intersect_vol_mm3(b0, c_test)

        key = f"P_gpu_{p_test:.2f}mm"
        parametric_sweep[key] = {
            "P_gpu_mm": p_test,
            "collector_is_valid": valid_c,
            "collector_solid_count": n_sol_c,
            "collector_volume_cm3": round(vol_cm3_c, 3),
            "collector_mass_pa12_g": round(vol_cm3_c * PA12_DENSITY_G_CM3, 2),
            "collector_bbox": bb_c,
            "adjacent_boot_collision_mm3": round(adj_boot_inter, 6),
            "boot_collector_collision_mm3": round(boot_coll_inter, 6),
        }
        print(
            f"  [PASS] P_gpu={p_test:5.2f} mm | Valid={valid_c} (nSol={n_sol_c}) | "
            f"BBox={bb_c['xlen_mm']:.1f}x{bb_c['ylen_mm']:.1f}x{bb_c['zlen_mm']:.1f} mm | "
            f"Vol={vol_cm3_c:.1f} cm3 | Boot-Boot={adj_boot_inter:.6f} mm3 | Boot-Coll={boot_coll_inter:.6f} mm3"
        )
        if not valid_c or n_sol_c != 1 or adj_boot_inter > 1e-6 or boot_coll_inter > 1e-6:
            raise RuntimeError(f"Parametric sweep failed at P_gpu={p_test}: {parametric_sweep[key]}")

    # Compute kit totals
    kit_vol_cm3 = (
        5.0 * parts_manifest["boot_v100_tail"]["volume_cm3"]
        + parts_manifest["collector_5card"]["volume_cm3"]
        + parts_manifest["blank_plug"]["volume_cm3"]
        + parts_manifest["gauge_card_fit"]["volume_cm3"]
    )
    manifest = {
        "spec_compliance": "Agreed Gate 2 Championship Spec (CS-0 .. CS-7)",
        "generated_by": "cad-builder (Gate 3)",
        "densities_g_cm3": {
            "mjf_pa12": PA12_DENSITY_G_CM3,
            "fdm_asa": ASA_DENSITY_G_CM3,
            "epdm_sponge": EPDM_DENSITY_G_CM3,
        },
        "parts": parts_manifest,
        "assembly_5card": {
            "step_file": "cad_exports/assembly_5card.step",
            "file_size_bytes": assy_step_path.stat().st_size,
            "bounding_box": assy_bb,
        },
        "kit_5card_summary": {
            "included_rigid_parts": "5x boot_v100_tail + 1x collector_5card + 1x blank_plug + 1x gauge_card_fit",
            "total_rigid_volume_cm3": round(kit_vol_cm3, 2),
            "total_mass_mjf_pa12_g": round(kit_vol_cm3 * PA12_DENSITY_G_CM3, 1),
            "total_mass_fdm_asa_g": round(kit_vol_cm3 * ASA_DENSITY_G_CM3, 1),
        },
        "boolean_collision_checks": collision_checks,
        "parametric_pitch_sweep": parametric_sweep,
    }

    manifest_path = EXPORTS_DIR / "export_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"\n=== ALL EXPORTS & CHECKS PASSED -> {manifest_path} ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
