# Gate 4 Independent Red-Team QA Audit Report & Master Build Guide
**Document ID:** `GATE4-QA-MASTER-001`  
**Owner:** `@red-team-qa` (Gate 4 — Independent Adversarial Interference, Geometry, Electrical & Buildability Auditor)  
**Audited System:** 5× NVIDIA Tesla V100 PCIe 32 GB Quiet Forced-Air Cooling System  
**Primary Sources Audited:** [SWARM_PROJECT_BRIEF.md](../SWARM_PROJECT_BRIEF.md), [v100_tail_interface.json](v100_tail_interface.json), [duct_train_and_electrical_bom.md](duct_train_and_electrical_bom.md), [concept_carbon.md](concept_carbon.md), [concept_fable.md](concept_fable.md), [v100_cooling_system.py](../cad/v100_cooling_system.py), `cad_exports/*`, `renders/*`, [viewer/index.html](../viewer/index.html), and `fan_control/*`  
**Independent Verification Harness:** [red_team_audit.py](../.scratch_metrology/red_team_audit.py) → [red_team_results.json](../.scratch_metrology/red_team_results.json)  
**Final Gate 4 Verdict:** **`[GATE 4 PASS]` — 103 / 103 Independent Automated Checks Passed (`0` Failures)**

---

## Executive Summary & Red-Team Audit Trail

An independent, clean-room adversarial verification suite ([red_team_audit.py](../.scratch_metrology/red_team_audit.py)) was written from scratch using OpenCascade (`OCP` / `CadQuery 2.8.0`), `trimesh 5.2.2`, `ezdxf 1.4.5`, and Python HTML/JS/subprocess parsers—without relying on `cad/export_and_verify.py` or `cad_exports/export_manifest.json`. All 3 hardware reference photographs in `reference_images/`, Gate 1 photogrammetry ([v100_tail_overlay.png](v100_tail_overlay.png)), Gate 2 Championship Specs (`CS-0 … CS-7`), and all 5 CAD cross-section/assembly renders in `renders/` were visually cross-checked alongside full 3D boolean interference sweeps.

### Two-Round Adversarial Defect Resolution Log
During **Round 1** auditing (`#22`), `@red-team-qa` uncovered **4 real geometric, kinematic, and manufacturability defects** that had escaped axis-aligned bounding-box and nominal-position checks, returned them to `@cad-builder`, and re-verified **100% resolution in Round 2 (`#23`)**:

| Defect ID | Severity | Round 1 Adversarial Finding (`red_team_audit.py`) | Round 2 Fix & Independent Re-Verification (`#23`) | Status |
| :--- | :---: | :--- | :--- | :---: |
| **`DEFECT-1`** | **CRITICAL** | **6" Collector Spigot Out-of-Round ("Squircle" Bulge):** `rounded_polygon_wire` clamped corner radii to `0.48·side` (`72.0 mm`), leaving `6 mm` flats on `0°/90°` (`150.04 mm` bbox) while bulging `±45°` diagonal OD to **`152.53 mm`** (`+2.53 mm` over `CS-4`'s `150.0 ± 0.3 mm`; slice vol `18,740 mm³` vs `18,347 mm³`), blocking `AC-RCA6` (`150.9 mm` ID) fit. | Raised fillet clamp to `0.4998·side` in [v100_cooling_system.py](../cad/v100_cooling_system.py#L133-L185). Re-verified `360°` OD = **`150.04–150.17 mm`** (within `150.0 ± 0.3 mm`), `10 mm` slice vol = **`18,366.9 mm³` (`+0.11%`)**. | **RESOLVED (`PASS`)** |
| **`DEFECT-2`** | **CRITICAL** | **`CS-3` `+4.0 mm` Axial Slip-Joint Collision:** An inward `98.5 × 25.2 mm` choke step at `X = 77.9–79.4 mm` in `collector_5card` reduced `+X` axial float to **`+1.12 mm`** (vs locked `±4.0 mm`), causing **`720.73–869.59 mm³`** rigid collision at `dx = +4.0 mm`. | Removed inward choke; extended straight `108.0 × 33.6 mm` (`R10`) bore to `X = 82.8 mm` flaring strictly outward via `R8` bellmouths. Re-verified **`0.000000 mm³` across all 27 `(±4 mm X, ±1.5 mm Y/Z)` float points** (`+7.98 mm` `+X` margin). | **RESOLVED (`PASS`)** |
| **`DEFECT-3`** | **MODERATE** | **`gasket_v100_tail` `0.30 mm` Tear Strips & `Z = +0.25` DXF:** Coincident `Y = 65/92` steps severed the bridge and left uncuttable `0.30 mm` foam threads on `+Y` rail/spine; DXF entities sat at `Z = +0.25 mm`. | Replaced with backed single-loop C-profile (`plate_pts` down to `Z = 7.80` on `+Y`) and `Z = 0.0` DXF translation. Re-verified **`2.15–3.00 mm` land width** everywhere and planar **`Z = 0.000 mm`** DXF. | **RESOLVED (`PASS`)** |
| **`DEFECT-4`** | **MINOR** | **Disjoint Dummy Fins (`25` Solids) & Systemd BMC Fallback:** Floating fin plates gave `solid_count = 25` in `v100_dummy_with_eps_cable.step`; `ExecStopPost` lacked `0x05` older-BMC fallback and `StartLimitIntervalSec=0`. | Anchored fin roots (`fin_x0 = -recess_pocket_depth - 0.5`) → **`solid_count == 1`** (`X_tip = -6.5 mm` preserved); chained `0x44 \|\| 0x05` + `StartLimitIntervalSec=0` in [v100-cooling.service](../fan_control/v100-cooling.service). | **RESOLVED (`PASS`)** |

---

## 1. Complete Quantitative QA Audit Matrix

### 1.1 Independent STEP, STL & DXF Integrity Matrix
Every exported file in `cad_exports/` was independently re-imported via `OCP.BRepCheck_Analyzer`, `trimesh`, and `ezdxf` in [red_team_audit.py](../.scratch_metrology/red_team_audit.py):

| Exported Part (`cad_exports/`) | STEP `IsValid` & Solids | OCCT STEP Vol (`cm³`) | STL Mesh Vol (`cm³` / `ΔV%`) | `trimesh` Watertight / Winding / Volume | Bounding Box `X × Y × Z` (`mm`) | MJF PA12 / FDM ASA Mass (`g`) | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| [boot_v100_tail.step](../cad_exports/boot_v100_tail.step) / `.stl` *(×5)* | `True` (`1`) | `41.645` | `41.642` (`-0.007%`) | `True / True / True` (`59,278` tris) | `86.00 × 115.55 × 35.10` | `42.06 g` / `43.73 g` *(×5 = `210.3 / 218.7 g`)* | **PASS** |
| [collector_5card.step](../cad_exports/collector_5card.step) / `.stl` *(×1)* | `True` (`1`) | `472.312` | `472.258` (`-0.011%`) | `True / True / True` (`19,830` tris) | `167.00 × 153.00 × 238.60` | `477.04 g` / `495.93 g` | **PASS** |
| [collector_4card.step](../cad_exports/collector_4card.step) / `.stl` *(Alt)* | `True` (`1`) | `408.536` | `408.832` (`+0.072%`) | `True / True / True` (`15,760` tris) | `167.00 × 153.00 × 188.60` | `412.62 g` / `428.96 g` | **PASS** |
| [blank_plug.step](../cad_exports/blank_plug.step) / `.stl` *(×1)* | `True` (`1`) | `31.967` | `31.963` (`-0.013%`) | `True / True / True` (`6,578` tris) | `30.00 × 113.00 × 38.60` | `32.29 g` / `33.56 g` | **PASS** |
| [gauge_card_fit.step](../cad_exports/gauge_card_fit.step) / `.stl` *(Print 1st!)* | `True` (`1`) | `3.692` | `3.692` (`0.000%`) | `True / True / True` (`5,720` tris) | `4.95 × 117.65 × 35.30` | `3.73 g` / `3.88 g` | **PASS** |
| [coupon_slip_joint.step](../cad_exports/coupon_slip_joint.step) / `.stl` | `True` (`1`) | `35.140` | `35.137` (`-0.009%`) | `True / True / True` (`4,900` tris) | `113.00 × 75.90 × 25.00` | `35.49 g` / `36.90 g` | **PASS** |
| [eps_latch_hook.step](../cad_exports/eps_latch_hook.step) / `.stl` | `True` (`1`) | `2.648` | `2.648` (`0.000%`) | `True / True / True` (`1,168` tris) | `120.00 × 8.00 × 3.00` | `2.67 g` / `2.78 g` | **PASS** |
| [gasket_v100_tail.step](../cad_exports/gasket_v100_tail.step) / `.stl` / [`.dxf`](../cad_exports/gasket_v100_tail.dxf) | `True` (`1`) | `1.655` | `1.655` (`0.000%`) | `True / True / True` + `Z=0.0` closed DXF (`15 ARC, 14 LINE`, `0` open ends) | `2.00 × 113.35 × 35.45` (`2.15–3.00 mm` lands) | `0.23 g` EPDM sponge (`0.14 g/cm³`) | **PASS** |
| [v100_dummy_with_eps_cable.step](../cad_exports/v100_dummy_with_eps_cable.step) / `.stl` | `True` (`1`) | `162.411` | `162.412` (`+0.001%`) | `True / True / True` (`2,720` tris) | `98.00 × 135.00 × 48.80` (`X ∈ [-48, +50]`) | Reference solid (`100%` keep-out coverage) | **PASS** |
| [assembly_5card.step](../cad_exports/assembly_5card.step) | `True` (`26` all valid) | `1,536.669` | — | All `26` constituent solids `BRepCheck` valid | `275.00 × 153.00 × 253.30` | Complete 5-GPU docked assembly (`6.92 MB`) | **PASS** |

*5-Card Production Rigid Print Kit Total (`5× boot` + `1× collector_5card` + `1× blank_plug` + `1× gauge_card_fit`):* **`716.2 cm³`** = **`723.4 g` MJF PA12** (`~$230–$250` shipped via JLC3DP) or **`752.0 g` Enclosed ASA** (`~$22` filament across 2 support-free `256 × 256 × 256 mm` plates).

---

### 1.2 Independent 3D Boolean Interference, Slip-Joint Float & Parametric Sweep Matrix
Constructed directly from [v100_tail_interface.json](v100_tail_interface.json) against the fixed exported STEP solids:

| Independent Adversarial Test Case | Measured Result (`OCP.BRepAlgoAPI_Common` / `BRepExtrema`) | Specification Requirement (`CS-0 … CS-7`) | Verdict |
| :--- | :--- | :--- | :---: |
| **`boot_v100_tail` vs V100 Tail Body + Fins (`X ≤ -6.5 mm`)** | **`0.000000 mm³`** (`3.50 mm` axial clearance from `X = -3.0` spigot tip to `X = -6.5` fins) | `0.000000 mm³` | **PASS** |
| **`boot_v100_tail` vs All 5 Gate-1 `keepout_solids_XYZ` @ `eps_dx = 0.0 mm`** | **`0.000000 mm³`** on all 5 boxes (`min_dist`: header `1.20 mm`, plug `0.70 mm`, latch `8.03 mm`, straight 16AWG `1.40 mm`, `+Y` bend `0.57 mm`) | `0.000000 mm³` (`CS-6`) | **PASS** |
| **`boot_v100_tail` vs All 5 Gate-1 `keepout_solids_XYZ` @ `eps_dx = +5.0 mm`** | **`0.000000 mm³`** across all 5 shifted keep-out solids | `0.000000 mm³` (`CS-6` parallax stress test) | **PASS** |
| **Max `+X` EPS Protrusion Sweep (`eps_dx` Bisection to Contact)** | **`+6.09 mm`** before first grazing contact (`0.0001 mm³` on `eps_16awg_bundle_bend_to_+Y`) | `≥ +5.00 mm` (`+1.09 mm` extra safety margin) | **PASS** |
| **Full 5-Card Rigid Assembly (`5× boots + collector_5card`) vs `5× V100 + EPS`** | **`0.000000 mm³`** at both `eps_dx = 0.0 mm` and `eps_dx = +5.0 mm` (including cross-card `-Z` latch finger zones!) | `0.000000 mm³` across all 5 cards | **PASS** |
| **`boot_v100_tail` vs `3× ISO 7380 M3×8` Button Heads & Shanks (`H1–H3`)** | **`0.000000 mm³`** (`Z_head_max = 11.83 mm < Z_floor = 12.20 mm`; `0.70 mm` radial shank float in `Ø4.4 mm` holes) | `0.000000 mm³` (`[F-A1]`, no `DIN 125` washers) | **PASS** |
| **Straight `2.0 mm` Hex-Key Cylinder (`Ø2.31 mm` A/C) & `ISO 2936` L-Key Swing** | **`0.000000 mm³`** along straight driver axis (`120.0 mm` at `H1`, `57.2 mm` at `H2/H3`); **`240° / 210° / 210°`** free radial L-key swing at `X = 35 mm` | Unobstructed external `M3` fastening (`≥ 60°` hex re-index) | **PASS** |
| **`CS-3` 27-Point Slip-Joint Float Matrix (`dx ∈ {-4, 0, +4} × dy,dz ∈ [-1.5, +1.5]`)** | **`0.000000 mm³` at all 27 corner/axis combinations**; max `+X` travel before contact = **`+7.98 mm`**; ridge-to-bore radial clearance = **`2.20 mm`** | `0.000000 mm³` over `±4.0 mm` axial & `±1.5 mm` radial float | **PASS** |
| **`4.8 × 9.5 mm` Closed-Cell EPDM Stub Band Compression** | Nominal `3.00 mm` gland gap → **`37.5%` crush**; `±1.0 mm` jitter → **`16.7% – 58.3%`**; `±1.5 mm` extreme → **`6.2% – 68.8%`** (never solid-packs `< 75%`) | `37.5%` nominal (`17%–58%` @ `±1.0 mm`, `CS-3`) | **PASS** |
| **`blank_plug` Seated in Sockets `#1 … #5` & `collector_4card` (`4× boots`)** | **`0.000000 mm³`** in every socket vs collector, adjacent boots, and `+5 mm` neighbor EPS keep-outs; `4× boots` vs `collector_4card` = **`0.000000 mm³`** | Tool-free 5-second 4-card blanking + dedicated 4-card export (`CS-7`) | **PASS** |
| **Parametric Pitch Regeneration (`P_gpu = 40.64, 50.0, 60.0 mm`)** | All `isValid() == True`, `1` solid, `0.000000 mm³` boot-boot & boot-collector collisions (`5.69 mm` boot gap @ `40.64 mm`; `15.05 mm` @ `50.0 mm`) | Clean regeneration across `P_gpu = 40.64 – 60.0 mm` (`CS-0`, `CS-7`) | **PASS** |

> [!NOTE]
> **Raw Uncleaned Photo-Polygon Sensitivity (`25.4 mm³`):** When [red_team_audit.py](../.scratch_metrology/red_team_audit.py) substitutes the jagged raw pixel homography polygon (`fin_window_measured_polygon_YZ`, which carries `±1.0–1.5 mm` stock-photo perspective noise at `Y ≈ 0.7 mm`) in place of `fin_window_clean`, interference is `25.4 mm³` on the `-Y` corner fillet. This independently validates Gate 1 & Gate 2's mandate to print the **`$2` 1-Card Fit Gauge (`gauge_card_fit.stl`)** first to verify `spigot_clr` (`0.30 / 0.45 / 0.80 mm`) on the physical GPU before ordering all 5 boots.

---

### 1.3 Championship Spec (`CS-0 … CS-7`) & Visual Render Audit Matrix
All 5 CAD renders ([full_system_air_train_iso.png](../renders/full_system_air_train_iso.png), [tail_insertion_cross_section_XZ.png](../renders/tail_insertion_cross_section_XZ.png), [tail_insertion_cross_section_YZ.png](../renders/tail_insertion_cross_section_YZ.png), [collector_internal_vanes_cutaway.png](../renders/collector_internal_vanes_cutaway.png), [printable_kit_build_plate_layout.png](../renders/printable_kit_build_plate_layout.png)) were visually inspected against `reference_images/v100_tail_plug_and_recess.jpg`:

| Spec Item | Locked `CS-0 … CS-7` Target | Audited CAD / Render Value | Verdict |
| :--- | :--- | :--- | :---: |
| **`CS-0` Boot `Z`-Envelope** | Strictly `0.0 < Z < 38.80 mm` | `Z ∈ [3.50, 38.60 mm]` (`100%` inside `38.80 mm` dual-slot thickness; preserves full `11.20 mm` inter-card chimney) | **PASS** |
| **`CS-1` Fin-Window Spigot & `[F-A2]` Cradles** | `X = -3.0..0.0`, `1.6` wall, `0.45/side` clr, EPS notch `Y=65..92, Z_out=17.0`; `0.60/side` rib-free `Y`-cradles | `Y_spig = [1.95, 110.15]`, `Z_spig = [11.25, 36.05]`, `Z_notch = 17.00`; cradles `Y = [-2.20, -0.60]` & `[111.75, 113.35]`, `Z = [12, 36]` | **PASS** |
| **`CS-1` `+Y` Pocket Seal & `[F-A1]` Floor** | Seal `Y = 92..110.15` to `Z = 11.25` (`X ≤ 3.5`), `40°` ramp to `Z_out ≥ 20.2` by `X = 13.5`; floor `Z_out ≥ 12.20` (`X ≥ 5.0`) | Verified in `XZ`/`YZ` slices & OCCT slabs: `Z_floor = 12.20 mm`, `Z_bridge = 20.20 mm` (`X ≥ 9.5`), `Z_pocket = 20.20 mm` (`X ≥ 13.5`) | **PASS** |
| **`CS-2` Convex Stub & Witness Groove** | `102.0 × 27.6 mm` `R7`, `2.0` wall (`ID 98.0 × 23.6 R5`), `X = 63..78`, `0.8 mm` keeper ridges, `X = 60` witness | `Y = [4.0, 106.0]`, `Z = [10.2, 37.8]`, wall annulus `481.8 mm²` (`exact`), `Z_ridge_max = 38.60 mm`, witness at `X = 60.0` | **PASS** |
| **`CS-4` 6" Beaded Inlet Spigot** | `OD = 150.0 ± 0.3 mm`, `ID = 142.0 mm`, `L = 50` (`X = 177..227`), `Ø153.0` bead @ `X = 215`, axis `(63.0, +4.60)` | `OD = 150.04–150.17 mm` (`0°–360°`), `ID = 141.97–142.12 mm`, `Ø153.00` `45°` bead @ `X = 215.0`, `Ø148.53` tip, `35 mm` landing | **PASS** |
| **`CS-4` Cosine Splitter Vanes & Plenum** | `4× t = 2.0 mm` vanes (`X = 175 → 105`), `Z_rel: [±11.4, ±35.1] → [±25, ±75]`; `25 mm` chamber (`X = 105 → 80`) | `4` vanes @ `Z_rig = [-30.5, -6.8, +16.0, +39.7]` (`LE`) → `[-70.4, -20.4, +29.6, +79.6]` (`TE`); `collector_4card`: `3` vanes `[-45.4, +4.6, +54.6]` | **PASS** |
| **`CS-4` Gantry Feet & `256³` Bed Fit** | `2×` pads @ `Z_rig = ±80.0`, `Y = -12.0`, `5.5 × 16.0` `M5` X-slots; 1-piece `256³` bed fit w/ `8 mm` brim | Feet at `Y = -12.00 mm`, `Z_rig = ±80.00 mm` (`±5.50 mm` `M5` bolt travel); sockets-down w/ `8 mm` brim = **`254.6 × 169.0 × 167.0 mm < 256³`** | **PASS** |

---

### 1.4 Commercial Upstream Air-Train, Frame/Riser, 1500W Electrical, Viewer & Daemon Audit Matrix

#### A. End-to-End Commercial Duct-Train Joint Verification (Primary `8"→6"` & Alternate `6"`)
| Joint | Upstream Feature (Actual OD/ID) | Downstream Feature (Actual OD/ID) | Coupling & Seal Hardware | Fit / Interference Verification | Verdict |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **`J0`** | Room Intake Air | `AI-CLS8` Inlet (`199.0 mm` OD male polymer, `L = 38 mm`) | `AC-FGS8` (`200.5 mm` ID wire guard + SS worm clamp) | `+1.5 mm` slip-over clearance; `< 2.5 Pa` loss (no HEPA/carbon choke) | **PASS** |
| **`J1`** | `AI-CLS8` Outlet (`199.0 mm` OD male) | `AC-DSA8` Silencer Inlet (`199.0 mm` OD male) | `AC-RCA8` NBR 65A Coupler (`200.9 mm` ID × `70 mm` W, 2 clamps) | `2 mm` axial rubber gap prevents male-to-male clash; `34 mm` bite/side | **PASS** |
| **`J2`** | `AC-DSA8` Outlet (`199.0 mm` OD male) | `AC-SDR86` Reducer 8" End (`199.5 mm` OD male steel) | `AC-RCA8` NBR 65A Coupler (`200.9 mm` ID × `70 mm` W, 2 clamps) | `+1.4 / +1.9 mm` pre-clamp slip; dual elastomer vibration isolation | **PASS** |
| **`J3`** | `AC-SDR86` Reducer 6" End (`149.5 mm` OD male, `L = 38 mm`) | `6"` R6 Insulated Flex Duct (`152.4 mm` inner helix ID, `0.75 m`) | `Nashua 324A` UL-181B foil tape + `6"` SS worm clamp + outer jacket seal | `+2.9 mm` slip over `149.5 mm` collar; fiberglass 100% sealed outside airstream | **PASS** |
| **`J4`** | `6"` R6 Insulated Flex Duct (`152.4 mm` ID, vertical `45°` bend) | `collector_5card` 6" Spigot (`150.04–150.17 mm` OD, `Ø153.0 mm` bead) | `6"` SS worm clamp behind `Ø153.0` bead + `Nashua 324A` tape | Helix stretches `+0.6 mm` over `Ø153` bead, locks onto `35 mm × Ø150.1` landing | **PASS** |
| *`Alt 6"`* | *`AI-CLS6` (`149.0` OD) → `AC-RCA6` (`150.9` ID) → `AC-DSA6` (`149.0` OD)* | *`6"` R6 Flex (`152.4` ID) → `collector_5card` (`150.1` OD)* | *`1× AC-RCA6` + `2× 6"` SS clamps + `Nashua 324A` (saves `$115`)* | *Zero CAD change (`150.1 mm` round spigot also fits `AC-RCA6` `150.9 mm` ID!)* | **PASS** |

#### B. Frame, Riser, 1500W Electrical, Viewer & Linux PWM Daemon Verification
| Subsystem | Audited Configuration & Quantitative Verification | Safety / Margin Check | Verdict |
| :--- | :--- | :--- | :---: |
| **300 mm Straight Risers & Veddha Frame** | `reference_images/ezdiy_fab_30cm_straight_gen4_riser.jpg` (`180°` bottom exit) on Veddha `V3C/V4C` 6-GPU `2020` frame (`ΔY = 165 mm` open beneath goldfingers, `P_gpu = 50.0 mm`, outer card `|ΔZ| = 59.4 mm`): `L_req = 156.8 mm` (`188 mm` @ `ΔX = 90 mm`). | **`+112 to +143 mm` ribbon slack** (`R_bend ≥ 25 mm`), zero bottom-shelf obstruction, `0 N` manifold weight on risers via `2020` rear gantry. | **PASS** |
| **1500W PSU `2+1+1+1` Port & Ampacity Map** | `reference_images/bequiet_straight_power_12_1500w_ports.jpg` (`125 A` single `+12V` rail): `2× P8` → TYAN dual CPU EPS; `PCIe #1` (`300W`) → `030-0571-000` → GPU1; `PCIe #2` (`300W`) → `030-0571-000` → GPU2; `12V-2x6 #1` (`600W`) → ModDIY 16AWG `2×EPS` → GPU3 & GPU4; `12V-2x6 #2` (`600W`) → `CP-8920435` + `030-0571-000` → GPU5. | Every PSU port runs at **`38%–83%`** of continuous rating (`6.25–6.94 A/pin` vs `9.5 A` on `12V-2x6`; `< 5.2 A/pin` on `030-0571-000`). With `-pl 225`, max DC load = **`1,390 W` (`92.7%` of `1,500 W`)**; blower is AC-mains powered (`0 W` DC). | **PASS** |
| **EPS-12V Polarity & Keying Verification** | Cross-checked against `reference_images/v100_tail_plug_and_recess.jpg` & Molex Mini-Fit Jr. (`39-01-2080`): V100 header `-Z` **Latch Row (`Pins 5–8`, `(R)[S][S](R)`) = `+12V`**, Inboard **Non-Latch Row (`Pins 1–4`, `[S](R)(R)[S]`) = `GND`** (exact inverse of PCIe 8-pin!). | Mandatory unplugged continuity + powered no-load multimeter verification in §3 Phase C prevents `+12V`-to-`GND` dead short. | **PASS** |
| **Interactive 3D WebGL Viewer** | [viewer/index.html](../viewer/index.html) (`4.06 MB`): balanced HTML5 & JS AST brackets, `22` intact Base64 mesh prototypes (`50` instances, `97,502` crease-split triangles, `0` NaN/OOB indices), all `10` part groups present. | Explode slider, X/Y/Z clipping planes, collector opacity & `Y = +63 mm` vane cutaway, 4-card blank-plug toggle, Three.js r160 + offline native WebGL2 fallback. | **PASS** |
| **TYAN `S8030GM2NE` PWM Daemon & Thermal Budget** | `SYS_FAN_4` (`PWM5`, IPMI `0x05`) → non-inverting `5V-to-10V` PLC module (`10 kΩ` pull-up = `10V` unplugged fail-safe) → UIS `AC-EXC3` `D+` (`VBUS +10V` isolated). `v100_cooling_daemon.py --self-test` **`100% PASS`**. | Tracks `max(GPU, HBM2)` (`225 CFM @ 69% RPM`, `~28–30 dBA`, `T_die ≈ 65.4–69.3 °C`, `T_HBM2 ≈ 67.2–71.3 °C` @ `30 °C` indoor ambient); `0x64` (`100%`) fail-safe on timeout/missing GPU/NaN/`SIGTERM`/`ExecStopPost` (`0x44 \|\| 0x05`); `81 °C > 10 s` → `nvidia-smi -pl 180`. | **PASS** |

*(Optional Low-Priority Operational Note for Future Firmware Updates: `v100_cooling_daemon.py` currently sends IPMI raw writes on duty changes; adding a 60-second periodic re-assert of `current_duty` and triggering `nvidia-smi -pl 180` if both `0x44` and `0x05` IPMI writes return non-zero would add defense-in-depth against live BMC resets.)*

---

## 2. Pre-Order Physical Caliper & `$2` 1-Card Fit Gauge Verification Checklist

> [!IMPORTANT]
> **DO NOT ORDER THE `$230–$250` MJF PA12 KIT OR PRINT ALL 5 ASA BOOTS UNTIL STEPS `V1–V8` BELOW ARE COMPLETED!**  
> Gate 1's dimensions were extracted via projective homography from a `692 × 372 px` stock photo (`±1.0–1.5 mm` lip uncertainty; `±3.0 mm` axial recess uncertainty). Printing **`cad_exports/gauge_card_fit.stl`** (`3.7 g`, `~15 min`, `~$0.15` in PLA/PETG on any desktop printer or `~$2` at a local hub) and checking **one physical V100** with digital calipers guarantees a 100% bolt-on fit on Day 1.

| Check ID | Physical Measurement on 1× Bare Tesla V100 + `$2` `gauge_card_fit.stl` | Expected Nominal Value | Pass Criterion (No CAD Change Needed) | Exact Parametric Adjustment in [v100_cooling_system.py](../cad/v100_cooling_system.py) if Outside Criterion |
| :---: | :--- | :---: | :--- | :--- |
| **`V1`** | **Outer Tail Envelope (`Y × Z`):** Measure bare tail frame height (`PCIe` edge `Y=0` to `V100` spine `Y_max`) and dual-slot thickness (`backplate Z=0` to `window shroud Z_max`), then seat `gauge_card_fit` datum plate flush on `X = 0`. | `111.15 × 38.80 mm` | `Y ∈ [110.7, 111.5] mm`<br>`Z ∈ [38.4, 39.1] mm` | If `Y_max > 111.55 mm` (cradles bind), adjust cradle `Y` bounds `[-2.20, -0.60]` & `[111.75, 113.35]` in `build_tail_boot()` (`L623–L630`) to maintain `0.60 mm/side` clearance. |
| **`V2`** | **Recessed Fin-Window Inner Aperture (`Y_win`, `Z_win`) & Gauge Feeler Fit:** Insert `gauge_card_fit` `3.0 mm` spigot into tail window (`0.45 mm` nominal ring + `0.30 mm` proud pads @ `Y=18..32` + `0.80 mm` relief @ `Y=38..52`); read `1.0 mm` vernier comb ticks. | `Y = 1.50 … 110.60 mm`<br>`Z = 10.80 … 36.50 mm` | `0.45 mm` zone slides in smoothly with `< 0.5 mm` play (`0.30` snug, `0.80` loose) | Re-run `export_and_verify.py` with updated `spigot_clr` (`0.30` if loose, `0.65–0.80` if `0.45` rubs) or edit `1.50 / 110.60 / 10.80 / 36.50` in `_spigot_outer_pts()` & `_spigot_inner_pts()` (`L531–L556`). |
| **`V3`** | **EPS-12V Receptacle Window (`Y_eps`, `Z_eps`):** Seat `gauge_card_fit` on tail face and inspect the black Molex 2×4 housing through the `2.0 mm` graduated sight notches along `Y = 66..90` (`Z = 17.0` bridge). | Housing within `Y = 67.4..89.5`, `Z_top ≤ 15.8 mm` | `≥ 1.0 mm` daylight all around housing (`Y ∈ [66.0, 91.0]`, `Z_top ≤ 16.0 mm`) | Shift `yn0 = 65.00`, `yn1 = 92.00`, or `zn = 17.00` in `_spigot_outer_pts()` / `_spigot_inner_pts()` / `plate_pts` (`L535–L560`, `L638–L640`) so bridge clears housing by `≥ 1.2 mm`. |
| **`V4`** | **EPS-12V Axial Protrusion & Plug Bend (`X_eps`):** Caliper-measure header mating face relative to `X = 0` outer tail plane; plug in one `030-0571-000` / ModDIY EPS connector and measure `X` from tail face to back of `+Y` cable bend (`Z < 19.3 mm`). | Header `X = 0.0 ± 1.0 mm`; cable bend clears `Z = 20.2` by `X ≤ 50 mm` | Header `X ≤ +5.0 mm` (`boot` verified clear to **`+6.09 mm`**!) & bend `X ≤ 55 mm` | Pass `eps_dx = <measured_protrusion_mm>` to `build_tail_boot(eps_dx=...)` and `build_collector_manifold(eps_dx=...)` in `export_and_verify.py` (`L159–L175`). |
| **`V5`** | **Fin Leading-Edge Recess Depth (`X_fins`):** Flip `gauge_card_fit` sideways and insert the stepped `+Y` probe tongue (`3.0 / 5.0 / 6.5 mm` steps) into the window (both main zone & stepped pocket above EPS header) until touching aluminum fins. | `6.5 ± 3.0 mm` (`fins at X ≤ -6.5 mm`) | `3.0 mm` step does **NOT** bottom out on fins (`recess ≥ 3.8 mm`) | If `recess < 3.5 mm` on any board revision, shorten spigot depth from `-3.0` to `-(recess - 0.8)` at `w_sp_tip` (`L609` of `v100_cooling_system.py`). |
| **`V6`** | **Bottom-Rail Screw Thread & Hole Centers (`H1–H3`):** Thread a real `M3 × 8 mm` screw gently by hand (`2` turns, **never force!**) into `H1, H2, H3`; drop `Ø3.0 mm` pins through `gauge_card_fit`'s `Ø3.20 mm` check holes. | `M3 × 0.5` @ `Y = 5.18, 27.33, 49.43`, `Z ≈ 8.85 mm` | `M3` threads smoothly & all 3 holes align within `±0.6 mm` (`Ø4.4` boot holes have `±0.7 mm` float) | **If `M2.5 × 0.45`:** buy `15× ISO 7380 M2.5 × 8 mm` button-head screws (`Ø4.5` head clears `[F-A1]` `Z=12.2` by `+2.1 mm`, zero CAD edit!). If hole `Y/Z` shifts `> 0.7 mm`, update `m3_holes` in `specs/v100_tail_interface.json`. |
| **`V7`** | **Slip-Joint Foam Compression Coupon (`coupon_slip_joint.stl`):** Optional `$0.40` print: snap apart the sprue, wrap `4.8 × 9.5 mm` soft closed-cell EPDM PSA foam tape between the stub ridges, and push into the socket ring. | `~10–12 N` smooth push (`37.5%` crush), airtight seal | Slides in by hand (`8–18 N`) without rolling tape over `0.8 mm` keeper ridge | If purchased foam tape is stiffer/thicker (`> 20 N` push), set `slip_gap = 3.3` or `3.5` in `build_collector_manifold()` & `build_blank_plug()`; if looser, set `slip_gap = 2.7`. |
| **`V8`** | **6" R6 Flex Inner Liner Fit:** Measure inner wire-helix ID of your purchased `6"` R6 insulated flex duct before printing `collector_5card`. | `152.4 mm` (`6.00"`) ID | `ID ∈ [151.0, 155.0] mm` (slips over `Ø153.0` bead onto `Ø150.1` landing) | None required for any standard UL-181 `6"` flex duct or `AC-RCA6` (`150.9 mm` ID) coupler. |

---

## 3. Master Step-by-Step Build, Wiring, Multimeter Safety & Linux Commissioning Guide

### Phase A: Print / Order Parts & Prepare EPDM Seals
1. **Complete Pre-Order Gauge Check (§2 `V1–V8`):** Print `cad_exports/gauge_card_fit.stl` first (`0.20 mm` layer height, PLA/PETG/ASA), verify `V1–V6` on one V100, and regenerate `cad_exports/*` via `.venv/bin/python cad/export_and_verify.py` only if any parameter required tuning.
2. **Fabricate the Production Rigid Kit (`0` Supports Required):**
   * **Route 1 — Commercial MJF PA12 (Recommended Primary):** Upload `5× boot_v100_tail.step`, `1× collector_5card.step`, `1× blank_plug.step`, and `1× eps_latch_hook.step` to **JLC3DP / Craftcloud** in **HP MJF PA12 (`PA12-HP` Dyed Black, `HDT 175 °C`)** (`723 g` total, `~$230–$250` delivered).
   * **Route 2 — Enclosed Desktop FDM ASA (`~$22` Filament, 2 Build Plates on `256³ mm` Bambu X1C/P1S):**
     * **STRICT MATERIAL RULE:** **NEVER print `boot_v100_tail` in PLA or PETG (`HDT 68 °C` softens and creeps under `70–75 °C` GPU tail soak!).** Use **ASA (`HDT 97 °C`)**, **ABS**, or **PA-CF/PC-ABS** in a `55–60 °C` heated chamber (`4` wall loops, `25%` gyroid infill, `100.35%` XY shrinkage compensation, **supports OFF**).
     * **Plate 1:** `collector_5card.stl` oriented **5-sockets-down** (`X = 60 mm` on bed, `6"` spigot pointing straight up) with an **`8 mm` outer brim** (`254.6 × 169.0 mm < 256 mm`).
     * **Plate 2:** `5× boot_v100_tail.stl` oriented **stadium-stub-down** (`X = 78 mm` on bed — note that you will slice off just the `X = 78` brim or print `X = 63..78` cleanly; `45°` gussets require zero supports) + `blank_plug.stl` (pull-tab down) + `eps_latch_hook.stl` (flat).
3. **Cut & Apply Soft Closed-Cell EPDM Seals:**
   * **5× Card-Face Gaskets:** Laser-cut, Cricut/drag-knife cut, or trace & scissor-cut **5× C-gaskets** from **`2.0 mm` thick ultra-soft closed-cell EPDM sponge sheet (`Shore 00 30–40`, e.g. McMaster-Carr `8647K22`)** using `cad_exports/gasket_v100_tail.dxf` (`1:1` mm units).
   * **6× Slip-Joint Seal Bands (`5×` Boots + `1×` Blank Plug):** Wrap **`4.8 mm (3/16") thick × 9.5 mm (3/8") wide` PSA-backed soft closed-cell EPDM foam weatherstrip tape** (`~260 mm` per stub) snugly inside the groove between the two `0.8 mm` keeper ridges (`X = 65.0..74.5 mm`), butt-joining the seam cleanly on the flat side (`Y ≈ 35 mm`, never on a `R7` corner) with a tiny dab of cyanoacrylate/contact cement on the butt seam.

---

### Phase B: Veddha 6-GPU `2020` Frame, `P_gpu = 50.0 mm` Spacing & Rear Gantry Assembly
1. **Lower Deck Installation:** Mount the **TYAN Tomcat HX S8030GM2NE** (`AMD EPYC 7513` + `256 GB DDR4 ECC`) on ATX standoffs centered on the lower deck of the **Veddha V3C/V4C 6-GPU `2020` T-Slot Frame**, and mount the **`be quiet! Straight Power 12 1500W`** PSU in the lower corner PSU bay (fan facing unobstructed air).
2. **Set Exact `P_gpu = 50.0 mm` Card Pitch:** Remove any fixed `80 mm` mining-slot sheet-metal tabs on the front horizontal `2020` rail. Insert **`5×` sliding `M4` T-slot hammer nuts** centered over the motherboard's `PCIE#1–PCIE#5` slot bank at **`Z_rig = -100.0, -50.0, 0.0, +50.0, +100.0 mm`** (`50.0 mm` center-to-center pitch → **`11.20 mm` clear cooling/finger gap** between adjacent `38.8 mm` V100s). Verify the front card-nose support bar sits at **`ΔY ≈ 165 mm`** above the motherboard PCIe slot tops, leaving the entire goldfinger region **100% open underneath**.
3. **Build the Zero-Cantilever Rear `2020` Manifold Support Gantry:**
   * Bolt **`2× 300 mm` vertical `2020` T-slot uprights** to the Veddha lower side rails behind the East (tail) end of the GPU bay using `90°` cast aluminum corner brackets (`M5 × 10 mm` + T-nuts).
   * Span **`1× 400 mm` horizontal `2020` Rear Support Crossbar** across the uprights so its top face (+ **`3.0 mm` EPDM rubber isolation strip**) sits at card-local **`Y = -12.0 mm`** (`12.0 mm` below the V100 PCIe bottom edge datum) and **`X ≈ +93.0 mm`** East of the V100 tail faces. Pre-load **`2× M5` T-nuts** into the top slot at **`Z_rig = -80.0 mm` and `+80.0 mm`**.
4. **Pre-Seat the `5×` 30 cm Straight (`180°`) Gen 4 Risers on Motherboard:** Plug the male ends of all **5× EZDIY-FAB 30 cm Straight PCIe Gen 4 x16 risers** into `PCIE#1` through `PCIE#5` on the `S8030GM2NE`, routing smooth `R ≥ 25 mm` upward S-curves (`+112 to +143 mm` slack—never crease or fold the twinax ribbon).

---

### Phase C: 1500W Wiring & MANDATORY Multimeter EPS-12V Polarity Safety Protocol

> [!CAUTION]
> **STOP — LETHAL HARDWARE HAZARD (`125 A` SINGLE `+12V` RAIL):**  
> NVIDIA Tesla V100 PCIe cards use **CPU 8-pin EPS-12V** pinouts—**OPPOSITE** to GPU **PCIe 8-pin** pinouts! Forcing a PCIe `6+2` plug or a miswired generic splitter into a V100 shorts `+12V` directly to `GND`. **Every single 8-pin GPU plug (`#1 … #5`) MUST pass Steps 2 and 3 below with a digital multimeter BEFORE touching a V100!**

1. **Connect Modular Cables to `be quiet! Straight Power 12 1500W` (`2 + 1 + 1 + 1` Overload-Free Map):**
   * `MB (20+8)` → TYAN `ATX_PWR1` (`24-pin`).
   * `P8 #1` & `P8 #2` → TYAN `CPU0_PWR1` & `CPU0_PWR2` (`2×` factory CPU 8-pin EPS cables — **100% dedicated to motherboard**).
   * `PCIe #1` (`12-pin, 300W`) → Factory Dual `6+2` PCIe cable (**plug BOTH 8-pin heads**) → **NVIDIA OEM `030-0571-000` #1** → **V100 #1 lead** (`75–83%` port load).
   * `PCIe #2` (`12-pin, 300W`) → Factory Dual `6+2` PCIe cable (**plug BOTH 8-pin heads**) → **NVIDIA OEM `030-0571-000` #2** → **V100 #2 lead** (`75–83%` port load).
   * `PCIe 5.0 12V-2x6 #1` (`16-pin, 600W`) → **ModDIY ATX 3.1 `12V-2x6` to Dual `8-Pin EPS-12V` 16AWG cable** (seat `12V-2x6` 100% flush until latch clicks with zero gap!) → **V100 #3 & V100 #4 leads** (`75–83%` port load).
   * `PCIe 5.0 12V-2x6 #2` (`16-pin, 600W`) → **Corsair `CP-8920435` (`12V-2x6 → 2× PCIe 8-pin`)** (**plug BOTH 8-pin heads**) → **NVIDIA OEM `030-0571-000` #3** → **V100 #5 lead** (`38–42%` port load).
   * *(Leave `3× DRIVES` peripheral ports empty or for low-power SSDs only—never GPU power!)*
2. **Multimeter Test #1 — Unpowered Continuity & Short Check (GPUs Unplugged & Off Frame):**
   * Hold each of the 5 female GPU 8-pin EPS plugs looking **straight into the open socket cavities with the LATCH CLIP AT THE TOP**:
     * **TOP ROW (LATCH SIDE, Pins `8, 7, 6, 5`, keys `(R)[S][S](R)`):** Verify `< 0.3 Ω` continuity across all 4 Latch-Row pins.
     * **BOTTOM ROW (NON-LATCH SIDE, Pins `4, 3, 2, 1`, keys `[S](R)(R)[S]`):** Verify `< 0.3 Ω` continuity across all 4 Non-Latch-Row pins.
     * **ROW-TO-ROW ISOLATION:** Verify **`OL` / `∞ Ω` (no short)** between Latch Row and Non-Latch Row (PSU AC switch OFF; high-capacitance rail resistance `> 1 kΩ` steady).
3. **Multimeter Test #2 — Live No-Load DC Polarity Check (ALL 5 V100s Disconnected!):**
   * With **zero GPUs installed**, switch on the PSU & boot the TYAN motherboard to BIOS.
   * Set multimeter to **`20V DC`**. On **each** of the 5 GPU EPS plugs:
     * Insert **BLACK (`COM`) probe** into **Bottom / Non-Latch Row (`Pins 1–4`)**.
     * Probe **RED (`V`) probe** into every **Top / Latch Row (`Pins 5, 6, 7, 8`)** socket one by one.
     * **MANDATORY PASS READING:** Every single pin `5, 6, 7, 8` **MUST read `+12.00 V` to `+12.35 V` (POSITIVE `+` sign!)**. If any plug reads `-12 V` or `0 V`, **STOP IMMEDIATELY** and discard the defective adapter!
   * Power down PSU, switch off AC mains, and wrap a permanent **`EPS-OK #1 … #5`** label on all 5 verified plugs.

---

### Phase D: V100 Tail Boot Mounting (`×5`) & Collector Gantry Docking
1. **Bench-Mount One Tail Boot + Face Gasket onto Each V100 (Before Installing Cards on Frame!):**
   * Place `gasket_v100_tail` (`2.0 mm` soft EPDM C-gasket) over the `3.0 mm` stepped spigot on the card-facing side of `boot_v100_tail`, clearing the `3× Ø6.5 × 1.5 mm` printed compression-limiter bosses.
   * Slide the boot straight `-X` onto the V100 East tail: the `[F-A2]` top/bottom `Y`-cradles guide the `3.0 mm` stepped L-spigot cleanly into the recessed fin window (`3.5 mm` clear of the `X = -6.5 mm` fins) while the `Z = 17.0 mm` notch clears the EPS-12V receptacle.
   * Insert **`3× ISO 7380 M3 × 8 mm` button-head socket screws** (**NO `DIN 125` washers** — washers would collide with the `Z = 12.20 mm` `[F-A1]` boot floor!) through `H1, H2, H3` using a straight `2.0 mm` hex driver underneath the boot floor. Snug gently (`~0.45 N·m`) until the `1.5 mm` printed limiter bosses contact the metal rail (`2.0 → 1.5 mm` controlled `25%` gasket crush).
2. **Install All 5 Booted V100s & Plug EPS-12V Harnesses:**
   * Seat each V100's PCIe goldfingers into its straight riser socket (`20+ mm` straight downward vertical loop below card edge—zero side-pull) and secure its West PCIe I/O bracket to the `P_gpu = 50.0 mm` `M4` T-nut on the front rail (`#1` to `#5`).
   * Plug verified **`EPS-OK #1 … #5`** connectors straight `-X` into each V100's exposed East EPS receptacle until the `-Z` latch **clicks** audibly (`11.2 mm` inter-card gap + `31 mm` open-topped boot channel gives full visual & `eps_latch_hook` access). Dress all 5 `16AWG` harnesses smoothly **upward (`+Y`)** over the `V100` spines and velcro-tie loosely to an overhead cable bar so zero cable weight pulls on the plugs.
3. **Slide-Dock `collector_5card` on the `2020` Rear Gantry:**
   * Set `collector_5card` onto the `3 mm` EPDM-lined `2020` Rear Support Crossbar (`X > +85 mm`) and loosely thread **`2× ISO 7380 M5 × 10 mm`** screws + washers into the `Z_rig = ±80.0 mm` T-nuts through the `5.5 × 16.0 mm` axial X-slots.
   * Slide the collector smoothly `-X` (`~50–60 N` total gentle two-hand push) as the `3 × 30°` chamfered `108.0 × 33.6 mm` sockets capture all 5 `4.8 mm` EPDM-wrapped stubs simultaneously, stopping when the **`X = +60.0 mm` witness grooves** on the boots align flush with the collector's West face (`±4.0 mm` axial & `±1.5 mm` radial float absorbs all frame tolerances with **`0 N` load on GPUs/risers**).
   * Tighten both `M5 × 10 mm` gantry bolts (`4 N·m`) to lock the collector solidly to the frame.
   * *(For 4-Card Operation: leave Slot #5 empty and push `blank_plug` + its `4.8 × 9.5 mm` EPDM band into Socket #5 until its `3 mm` flange seats; set `EXPECTED_GPUS=4` in `v100-cooling.service`.)*

---

### Phase E: Upstream Silenced Air Train & Zero-Solder PWM Interface Wiring
1. **Assemble Rigid Blower + Silencer Subassembly on Floor/Bench Isolation Pad:**
   * `J0`: Clamp `AC-FGS8` `8"` wire mesh finger guard over **`AI-CLS8` Inlet** (`199.0 mm` OD; airflow arrow pointing toward GPUs; **never put a dense HEPA/carbon pad on intake**).
   * `J1`: Join **`AI-CLS8` Outlet** (`199.0 mm` OD) to **`AC-DSA8` 8" Silencer Inlet** (`199.0 mm` OD) inside **`AC-RCA8` #1** (`200.9 mm` ID NBR coupler, leaving a `2 mm` vibration-break gap between collars; torque worm clamps to `3.5 N·m`).
   * `J2`: Join **`AC-DSA8` Outlet** to **`AC-SDR86` 8"→6" Reducer (`8"` end)** inside **`AC-RCA8` #2**.
2. **Connect `6"` R6 Insulated Flex Duct (`J3` & `J4` — SMACNA Zero-Fiber Seal):**
   * Cut **`0.75 m` (`2.5 ft`)** of `6"` (`152.4 mm` ID) R6 fiberglass-insulated acoustic flex duct (`Master Flow F6IFD6X300` / `QuietFlex 671`), pulling the inner wire core `≥ 90%` taut.
   * **CRITICAL ORIENTATION RULE (`CS-5`):** Route the gentle `≤ 45°` vibration-isolation bend in the **vertical (`X–Y`) plane** (never sharp horizontal `X–Z` S-bends right at the spigot) so any bend velocity skew runs parallel to the 4 vertical splitter vanes (`< ±1.5%` card-to-card flow balance).
   * At both `J3` (`AC-SDR86` `149.5 mm` 6" end) and `J4` (`collector_5card` `Ø150.1 mm` spigot past the `Ø153.0 mm` retention bead): slip the inner black polymer/wire core over the landing, secure with a `6"` stainless worm clamp + `Nashua 324A` UL-181B foil tape, then pull the fiberglass blanket and outer silver vapor jacket completely over the joint and seal airtight with a second wrap of `Nashua 324A` foil tape (**zero exposed fiberglass fibers**).
3. **Wire the Zero-Solder `SYS_FAN_4` → `5V-to-10V` → `UIS` Control Interface:**
   * Plug a 4-pin PWM female fan pigtail onto TYAN **`SYS_FAN_4`** (`PWM5` / IPMI `0x05`): connect `Pin 1 (GND)` → Converter `GND`, `Pin 2 (+12V)` → Converter `VCC`, and `Pin 4 (5V 25kHz PWM)` → Converter `PWM_IN` (set converter jumper to **`5V PWM`, non-inverting `0–10V`**; internal `10 kΩ` pull-up ensures an unplugged wire outputs **`10.0 V = 100%` fail-safe speed**).
   * Plug **AC Infinity `AC-EXC3`** UIS extension cable into `AI-CLS8` and a USB-C male screw-terminal adapter: wire `Converter GND` → UIS `GND` and `Converter 0–10V OUT` → UIS `D+`. **Leave UIS `VBUS (+10V)` taped/unconnected** (never connect `+10V` to motherboard!). Plug `AI-CLS8` AC power cord into `120V AC` mains/UPS.

---

### Phase F: Linux Systemd Commissioning, Fail-Safe Drill & Thermal Acceptance Test
1. **Verify Local AST2500 IPMI & NVIDIA Telemetry Before Enabling Daemon:**
   ```bash
   sudo modprobe ipmi_devintf ipmi_si
   nvidia-smi --query-gpu=index,name,power.limit,temperature.gpu,temperature.memory --format=csv
   # Command 100% (0x64) then 30% (0x1e) on SYS_FAN_4 (0x05) and verify blower audibly ramps:
   sudo ipmitool raw 0x2e 0x44 0xfd 0x19 0x00 0x05 0x01 0x64
   sudo ipmitool raw 0x2e 0x44 0xfd 0x19 0x00 0x05 0x01 0x1e
   ```
   *(If older S8030 BMC firmware rejects `0x44`, confirm `0x05` works; `v100_cooling_daemon.py` auto-detects and falls back to `0x05` automatically.)*
2. **Install & Enable Persistent `225 W` Power-Limit & Closed-Loop PWM Units:**
   ```bash
   python3 fan_control/v100_cooling_daemon.py --self-test
   sudo install -d /opt/v100-cooling
   sudo install -m 0755 fan_control/v100_cooling_daemon.py /opt/v100-cooling/v100_cooling_daemon.py
   sudo install -m 0644 fan_control/v100-power-limit.service /etc/systemd/system/
   sudo install -m 0644 fan_control/v100-cooling.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now nvidia-persistenced v100-power-limit.service v100-cooling.service
   ```
   Verify `nvidia-smi -q -d POWER | grep "Enforced Power Limit"` shows **`225.00 W`** across all 5 V100s (`1,125 W` GPU cap → `1,280–1,390 W` system DC load on `1500 W` PSU).
3. **Mandatory Hardware & Software Fail-Safe Drill (Verify Before Unattended Compute!):**
   * **Stop-Service Drill:** Run `sudo systemctl stop v100-cooling.service` → verify blower **immediately jumps to `100%` (`338 CFM`)** via `SIGTERM` + `ExecStopPost` (`0x64`). Restart with `sudo systemctl start v100-cooling.service` → verify blower holds `100%` for `15 s` (`3 °C` anti-hunting hold) and ramps gently down at `-1%/s` to `30%` idle (`< 23 dBA`).
   * **Wire-Pull Drill:** Briefly unplug the 4-pin `SYS_FAN_4` header → verify converter pull-up drives `10.0 V` (`100%` blower speed). Reconnect.
4. **30-Minute Simultaneous 5-GPU Burn-In & Acoustic Sign-Off:**
   * Launch a 5-GPU FP16 Tensor burn (`gpu-burn` / PyTorch DDP GEMM across `GPU 0..4`) while tailing `journalctl -u v100-cooling.service -f` and `watch -n 2 nvidia-smi`.
   * **Acceptance Criteria:**
     * Blower settles smoothly around **`65%–72%` PWM (`~28–30 dBA` at 1 m)** with zero oscillation/hunting.
     * All 5 GPUs satisfy **`T_die ≤ 74.0 °C`** (`< 83 °C` throttle) and **`T_HBM2 ≤ 76.0 °C`** (`< 85 °C` limit), with **card-to-card `ΔT_die ≤ 3.0 °C`** confirming balanced 5-port vane distribution and leak-free tail seals.
     * Inspect all 5 `12V-2x6` and `030-0571-000` connector housings by touch/IR thermometer after 20 minutes at full load: housings must remain cool/warm (`< 50 °C` — never hot).
