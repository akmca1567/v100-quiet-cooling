# 5x Tesla V100 Quiet Cooling System

![Full air-train isometric](renders/full_system_air_train_iso.png)

This repository is a 3D-printable, parametric forced-air cooling system for passive NVIDIA Tesla V100 PCIe 32 GB cards. One inline EC blower feeds a short acoustic duct into a vaned collector. Each card gets a printed tail boot that slips into that collector on a sealed joint.

This release supports 4 or 5 cards (CadQuery `card_count` is 4 or 5 only). The kit includes STEP and STL files, a 4-card collector, a blank plug, and a small fit gauge. Open `viewer/index.html` for an interactive 3D view.

The thermal and acoustic numbers below are from the design analysis in this package, not from a completed physical build. Status: CAD and print files are published; a physical build has not been finished.

## More renders

- [Tail-boot insertion, X-Z section](renders/tail_insertion_cross_section_XZ.png)
- [Tail-boot insertion, Y-Z section](renders/tail_insertion_cross_section_YZ.png)
- [Collector internal vanes, cutaway](renders/collector_internal_vanes_cutaway.png)
- [Support-free build-plate layout](renders/printable_kit_build_plate_layout.png)
- [V100 tail photogrammetry overlay](specs/v100_tail_overlay.png)

## How it is put together

The system is a two-part printed kit, not a single one-piece manifold:

1. **Tail boots** (`boot_v100_tail`): one boot bolts to each bare V100 tail with three ISO 7380 M3 x 8 mm button-head screws (no washers). A 3.0 mm internal stepped L-spigot inserts into the recessed fin window, with 0.45 mm clearance per side and a 2.0 mm EPDM face gasket crushed to 1.5 mm by printed limiter bosses.
2. **Collector** (`collector_5card`): a 4-vane, 5-port manifold. The boot stubs seat into the collector sockets with a foam slip joint (about 37.5% radial crush, plus or minus 4 mm axial and 1.5 mm radial float). A rear 2020 gantry crossbar carries the collector and hose weight through Z = plus or minus 80 mm M5 slots.
3. **Upstream air train (primary 8 inch to 6 inch):** AC Infinity CLOUDLINE PRO S8 blower, 8 inch silencer, 8-to-6 inch reducer, then 0.75 m of 6 inch R6 insulated flex duct to the collector's 150.1 mm (153 mm beaded) inlet spigot. A compact all-6-inch train using a CLOUDLINE PRO S6 is documented as an alternate.

## Host and frame assumptions

This package is the Gate 4 audited release (103 / 103 checks passed, 0.000000 mm³ reported collisions). Those checks are recorded in `specs/qa_audit_report.md`. The CAD is written for a Veddha V3C/V4C 6-GPU 2020 T-slot frame, 30 cm straight PCIe Gen 4 risers, a be quiet! Straight Power 12 1500W PSU, and a TYAN Tomcat HX S8030GM2NE host. The printed boots and collector can be used on another open-air frame if you keep the 50 mm card pitch and support the collector so its weight does not hang on the cards.

`fan_control/` targets a TYAN S8030GM2NE host (`AST2500` BMC, `SYS_FAN_4`). On any other motherboard it needs a new fan-header and PWM port map.

## Locked design parameters

These values come from the Gate 2 championship spec and the Gate 3 export manifest.

| Parameter | Value |
| :--- | :--- |
| Cards | 5 (4-card exports also included) |
| Card pitch `P_gpu` | 50.0 mm locked (11.20 mm gap between 38.8 mm dual-slot cards) |
| Parametric pitch range in CAD | 40.64, 50.0, and 60.0 mm |
| Design airflow | 225 CFM total, 45.0 CFM per card, at 254 to 268 Pa |
| Predicted 30 °C ambient, 5 x 250 W | 69.3 °C GPU die / 71.3 °C HBM2 |
| Predicted at `nvidia-smi -pl 225` | 65.4 °C die / 67.2 °C HBM2 (limits: 83 °C die / 85 °C HBM2) |
| Primary quiet setpoint | S8 at about 69% RPM, about 22 W, about 28 to 30 dBA at 1 m |
| Collector width at 50 mm pitch | 238.6 mm (fits a 256 mm cube bed, support-free) |
| 5-card rigid print kit mass | 723.4 g MJF PA12, or 752.0 g FDM ASA |

### Printed parts (from `cad_exports/export_manifest.json`)

| Part | Qty in 5-card kit | Size (mm) | MJF PA12 | FDM ASA |
| :--- | :---: | :--- | ---: | ---: |
| `boot_v100_tail` | 5 | 86.0 x 115.55 x 35.1 | 42.06 g | 43.73 g |
| `collector_5card` | 1 | 167.0 x 153.0 x 238.6 | 477.04 g | 495.93 g |
| `blank_plug` | 1 | 30.0 x 113.0 x 38.6 | 32.29 g | 33.56 g |
| `gauge_card_fit` | 1 | 4.95 x 117.65 x 35.3 | 3.73 g | 3.88 g |
| `eps_latch_hook` | optional | 120.0 x 8.0 x 3.0 | 2.67 g | 2.78 g |
| `collector_4card` | alternate | 167.0 x 153.0 x 188.6 | 412.62 g | 428.96 g |
| `gasket_v100_tail` | 5, cut from 2 mm EPDM | DXF + STEP + STL | (foam, not printed rigid) | |
| `coupon_slip_joint` | test coupon | 113.0 x 75.9 x 25.0 | 35.49 g | 36.90 g |

`v100_dummy_with_eps_cable` and `assembly_5card.step` are reference solids, not parts to print.

## How to print

**Print the gauge first.** Do not order the full MJF kit or print all five ASA boots until you have checked one real V100 with `cad_exports/gauge_card_fit.stl` (about 3.7 g, 0.20 mm layer height, PLA, PETG, or ASA is fine for the gauge only). The checklist is in `specs/qa_audit_report.md` (steps V1 through V8).

Then pick one production route. Both are specified as support-free.

**Route 1, recommended: HP MJF PA12 (HDT 175 °C).** Upload five `boot_v100_tail.step`, one `collector_5card.step`, one `blank_plug.step`, and one `eps_latch_hook.step` to a bureau such as JLC3DP or Craftcloud, dyed black. About 723 g, about $230 to $250 delivered.

**Route 2: enclosed FDM ASA (HDT 97 °C), about $22 of filament, two plates on a 256 mm cube bed (Bambu X1C / P1S).**

- Never print the tail boots in PLA or PETG. Those materials soften under a 70 to 75 °C GPU tail. Use ASA, ABS, or PA-CF / PC-ABS in a 55 to 60 °C chamber: 4 wall loops, 25% gyroid infill, 100.35% XY shrinkage compensation, supports off.
- Plate 1: `collector_5card.stl`, five sockets down (`X = 60 mm` on the bed, 6 inch spigot straight up), 8 mm outer brim (254.6 x 169.0 mm).
- Plate 2: five `boot_v100_tail.stl` stadium-stub-down (`X = 78 mm` on the bed) plus `blank_plug.stl` (pull-tab down) and `eps_latch_hook.stl` (flat).

Cut five C-gaskets from 2.0 mm soft closed-cell EPDM using `cad_exports/gasket_v100_tail.dxf`. Wrap 4.8 x 9.5 mm EPDM foam tape in the keeper groove on each boot stub and on the blank plug.

The commercial blower, silencer, couplers, reducer, duct, frame, and cable bill of materials is in `specs/duct_train_and_electrical_bom.md`.

## Electrical safety

Tesla V100 cards use a CPU 8-pin EPS-12V socket. The polarity is the opposite of a GPU PCIe 8-pin plug. A miswired adapter can short +12 V to ground. Before any cable touches a V100, power the PSU with no GPUs connected and confirm every plug with a multimeter: black COM in the non-latch row (pins 1 to 4), red probe in the latch row (pins 5 to 8) must read +12.0 V to +12.3 V. Full steps are in `specs/qa_audit_report.md`.

## Regenerating the CAD

The source of truth is `cad/v100_cooling_system.py` (CadQuery). After any dimension change:

```bash
python cad/export_and_verify.py
```

That rebuilds the STEP, STL, and DXF files in `cad_exports/` and re-runs the solid and collision checks. Render scripts and the WebGL viewer builder live in `cad/` as well.

## Fan control

`fan_control/` is a Linux systemd daemon that drives the AC Infinity blower from `SYS_FAN_4` on a TYAN S8030GM2NE, with an `nvidia-smi -pl 225` power-limit service. See `fan_control/README.md`. This suite is written for that board's AST2500 BMC and needs a new port map on a different motherboard.

## How this package was built

The brief in `SWARM_PROJECT_BRIEF.md` describes a multi-model 4-gate workflow. It says to staff the team "by pinning workers across **Gemini Carbon** and **Fable 5.2**" (or the newest available Fable or non-Gemini frontier model) and names these roles: `shroud-metrology`, `duct-systems`, `architect-carbon`, `architect-fable`, `cad-builder`, and `red-team-qa`. The files do not name Grok as an author or tool, so this README does not claim the package was built with Grok.

## License

- [`LICENSE`](LICENSE) (MIT, Copyright 2026 akmca1567) covers the software in `cad/`, `fan_control/`, and `viewer/`.
- [`LICENSE-HARDWARE`](LICENSE-HARDWARE) (Creative Commons Attribution 4.0 International, Copyright 2026 akmca1567) covers the hardware files and artwork in `cad_exports/`, `renders/`, and `specs/`.

## What's in this repo

- `cad/` - parametric CadQuery source and export / render helpers
- `cad_exports/` - verified STEP, STL, and gasket DXF files
- `renders/` - still images of the assembly and print layout
- `specs/` - metrology, BOM, architecture notes, and the Gate 4 audit
- `viewer/` - standalone WebGL assembly viewer
- `fan_control/` - optional TYAN PWM daemon and systemd units
- `SWARM_PROJECT_BRIEF.md` - original engineering brief

## More of my work

- [grok-bot-team](https://github.com/akmca1567/grok-bot-team): Sanitized public specs for the Grok Bot team I run daily.
- [VibeTipper](https://github.com/akmca1567/vibetipper): A free iOS tip calculator that uses emoji vibes instead of percentages.
- [GitHub profile](https://github.com/akmca1567)

NVIDIA, Tesla, and V100 are trademarks of NVIDIA Corporation. This is an independent cooling accessory, not an NVIDIA product.
