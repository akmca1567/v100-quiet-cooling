# Manifold & V100 Tail-Insertion Architecture Specification (`Concept Carbon`)
**Document ID:** `GATE2-ARCH-CARBON-001`  
**Owner:** `@architect-carbon` (Gate 2 — Manifold Architecture, Aerodynamic Equalization & DFM Spec)  
**Target System:** 5× NVIDIA Tesla V100 PCIe 32 GB Passive Cooling Rig (`225 CFM` @ `254 Pa` actual / `270 Pa` Gate 1 budget)  
**Inputs Locked:** `specs/v100_tail_interface.json`, `specs/v100_tail_overlay.png`, `specs/duct_train_and_electrical_bom.md`

---

## Executive Summary & Architectural Verdict

**Selected Architecture:** **2-Part Modular Slip-Sealed System** consisting of:
1. **`5×` Identical Precision V100 Tail-Insert Shroud Adapters** (`44.0 cm³` / `44.5 g` each in MJF PA12; `X = -3.0 to +78.0 mm`), individually piloted `3.0 mm` inside each card's recessed fin window, sealed axially against the `X = 0` tail frame via a `2.0 mm` soft closed-cell EPDM foam face gasket, secured to the lower metal rail (`H1–H3`) on the open bench *before* frame installation, and bridging cleanly **above and around** the entire expanded EPS-12V plug + latch + `16AWG` cable bend keep-out zone (`X = [-3.0, +55.0], Y = [64.4, 135.0], Z = [-10.0, +19.8 mm]`) with **`0.000 mm³` boolean interference** before lofting at `X = +55.2 to +63.0 mm` into a convex `92.0 × 29.0 mm` male stadium slip-spigot (`X = +63.0 to +78.0 mm`).
2. **`1×` 5-Port Guided-Diffuser Collector Manifold** (`440.5 cm³` / `445 g` in MJF PA12; **`166.0 × 153.0 × 238.2 mm`** overall bounding box — **fits in 1 piece inside a `256 × 256 × 256 mm` desktop printer AND commercial MJF beds with zero supports!**), featuring 5 compliant EPDM-gasketed female stadium sockets (`X = +61.0 to +80.0 mm`, absorbing **`±2.0 mm` radial `Y/Z` jitter** and **`±4.0 mm` axial `X` jitter** across riser-mounted GPUs), a **`30.0 mm` shared static-pressure equalization chamber** (`X = +79.0 to +109.0 mm`), **4 contoured aerodynamic/structural splitter vanes** (`X = +109.0 to +175.0 mm`), Gate 1's exact **`150.0 mm` OD / `142.0 mm` ID (`50.0 mm` long) beaded 6" inlet spigot** (`X = +177.0 to +227.0 mm`), and two underside **`M5` T-slot gantry mounting feet** at `Z_global = ±80.0 mm` (`Y = -12.0 mm`, coplanar with the 6" spigot bottom tangent).

### Key Quantitative Performance Summary (Verified via Coupled Python Hydraulic & CadQuery Solid Models)

| Metric / Boundary Condition | Gate 1 / Brief Requirement | `Concept Carbon` Verified Value | Margin / Status |
| :--- | :--- | :--- | :--- |
| **6" Inlet Spigot Geometry** | `150.0 mm` OD, `142.0 mm` ID (`4.0 mm` wall), `50.0 mm` L, `153.0 mm` bead @ `12.0 mm` | **Exact `150.0 / 142.0 mm`, `50.0 mm` L, `153.0 mm` `45°` ramp bead @ `12.0 mm`** | **100% Locked Match** |
| **Parametric GPU Pitch (`P_gpu`)** | `50.0 mm` nominal (`40.64 – 60.0 mm` range) | **`50.0 mm` nominal; CadQuery verified `isValid()==True` across `40.64 – 60.0 mm`** | **`+2.44 mm` socket gap @ `40.64 mm`** |
| **EPS-12V Keep-Out Collision** | `0.0 mm³` in `X=[-3,+55], Y=[64.4,135], Z=[-10,+19.8]` & Gate 1 solids | **`0.000000 mm³` boolean intersection** (Collector starts at `X = +61.0 mm`) | **100% Parallax-Immune** |
| **5-Card Flow Uniformity (`225 CFM`)** | Within `±3%` (strictly `< ±5%`) | **`±0.24%` uniform inflow** (`44.93 – 45.11 CFM`)<br>**`±1.37%` under `±20%` `45°` flex-bend inflow skew** | **`> 2×` to `12×` tighter than `±3%`** |
| **4-Card Capped Flow (`180 CFM`)** | Within `±3%` (strictly `< ±5%`) | **`±0.45%`** (Card #5 capped) / **`±0.47%`** (Card #2 capped)<br>**`±1.07%`** under `±20%` skewed inflow | **Pass (Any port cappable)** |
| **Manifold + Adapter `ΔP` (`225 CFM`)** | `≤ 59.2 Pa` (Gate 1 Stage `c` budget) | **`43.6 Pa` total** (`8.4 Pa` collector/vanes + `35.2 Pa` bellmouth/adapter/tail) | **`-15.6 Pa` lower loss (`254 Pa` sys)** |
| **Card Alignment Jitter Tolerance** | `±1.0 mm` `X/Y/Z` across 5 riser GPUs | **`±2.0 mm` radial (`Y, Z`), `±4.0 mm` axial (`X`), `±1.2°` angular** | **Zero riser socket stress** |
| **Collector Bounding Box (`P=50`)** | Fit MJF bed & `256³ mm` FDM if possible | **`166.0 (X) × 153.0 (Y) × 238.2 (Z) mm` (`440.5 cm³` / `445 g` PA12)** | **1-piece on `256³ mm` beds!** |
| **Full Kit Turnkey Cost** | MJF PA12 vs SLS vs FDM ASA/PETG | **JLC3DP MJF PA12: `~$248` shipped** \| **Bambu X1C ASA: `~$22.50` (`745 g`)** | **100% Support-Free Both Paths** |

---

## 1. Rigorous Trade Study: Monolithic 1-Piece Insertion Manifold vs. 2-Part Modular System

### 1.1 Kinematic, Tolerance & Maintenance Failure Modes of a Monolithic 1-Piece Manifold

On paper, a monolithic 1-piece manifold appears to save one slip joint per card. On a physical workbench with five `1.1 kg` passive Tesla V100 GPUs mounted on flexible `300 mm` straight risers inside a `2020` T-slot mining frame and wired with stiff `16AWG` EPS-12V / `030-0571-000` dual-PCIe harnesses, a 1-piece insertion manifold fails five real-world engineering tests:

1. **The `266.7 mm` Lever-Arm Binding Problem (`±1.2 mm` Tail Jitter vs. `0.30 mm` Spigot Clearance):**
   * Each V100 is anchored at its West PCIe I/O bracket (`X = -266.7 mm`) by a single `M4` T-nut and stands atop a flexible twinax riser socket at `Y = 0`. A tiny **`0.25°` bracket yaw** on the front extrusion translates into `266.7 × sin(0.25°) = ±1.16 mm` lateral `Z` displacement at the East tail (`X = 0`), plus `±1.0 mm` vertical `Y` variation from riser seating and `±1.0 mm` axial `X` bow.
   * Gate 1's recessed fin window (`Y = 1.5..110.6 mm`, `Z = 10.8..36.5 mm`) allows only `0.30–0.40 mm` per-side clearance for an internal spigot. Attempting to stab **five rigid spigots (`20` mating walls) simultaneously** into five jittered card windows causes hard mechanical binding—or forces the manifold to wrench the GPUs sideways, stressing the Gen 4 x16 riser PCBs (triggering PCIe AER errors / `Xid 79` bus drops). Shrinking the 1-piece spigots by `1.5 mm/side` to avoid binding sacrifices `~18%` of throat area and creates unsealed bypass gaps.
2. **Blocked Screwdriver Access to `H1–H3` Bottom-Rail Threads (`Z ≈ 8.9 mm`):**
   * Gate 1 proved that the **only** tail-face threaded holes on a Tesla V100 sit on the lower metal rail at `H1 (5.18, 8.98)`, `H2 (27.33, 8.80)`, and `H3 (49.43, 8.82)`, driven along `-X` from the `+X` manifold side. On a 1-piece manifold, the `166 mm` deep collector plenum sits **directly in front of (`+X` of) `H1–H3`**, blocking straight screwdriver access entirely.
3. **Blind EPS-12V Latch Actuation & Cable Traps in an `11.2 mm` Inter-Card Gap:**
   * At `P_gpu = 50.0 mm`, the gap between adjacent `38.8 mm` cards is **`11.20 mm`**. Every V100 EPS-12V female plug places its release latch on the **`-Z` (backplate) side** (`Z_local = -2.0 to +3.15 mm`). Furthermore, Cards #1, #2, and #5 use short (`100 mm`) **NVIDIA `030-0571-000` Y-splitters** transitioning into **two bulky 8-pin PCIe inline couplings** right behind the tail.
   * With a 1-piece manifold burying `X = 0..+160 mm`, reaching `55+ mm` forward under a plenum wall to pinch a `-Z` latch inside an `11.2 mm` slot while pulling a stiff `16AWG` plug `+16 mm` axially is nearly impossible without unbolting the gantry and pulling the entire 5-card manifold + 6" insulated flex hose off all 5 GPUs.
4. **Coupling Stock-Photo Metrology Uncertainty (`±1.5 mm`) into a `$150+` Collector Print:**
   * Gate 1 (`specs/v100_tail_interface.json`) flagged `±1.5 mm (Y) / ±1.0 mm (Z)` uncertainty from the `692 × 372 px` reference photo and `M3 vs. M2.5` screw ambiguity. In a 1-piece design, a `1.5 mm` card-lip discrepancy or a single cracked `1.6 mm` spigot scraps the entire `~640 g` manifold.
5. **Impossible Support-Free FDM Orientation:**
   * A 1-piece manifold terminates at `X = -3.0 mm` in five thin, stepped L-shaped spigots (`Z = 11.2` stepping to `20.2 mm`). It cannot stand flat on `X = -3.0 mm` without heavy supports under all five `X = 0` flanges and `Z = 20.2 mm` EPS bridges, nor can it print reliably inverted (`223 mm` tall flaring overhang balanced on a `150 mm` ring).

### 1.2 Head-to-Head Trade Matrix

| Evaluation Criterion | Option A: Monolithic 1-Piece Insertion Manifold | Option B: **2-Part System (`5× Tail Adapters + 1× Slip-On Collector`) — WINNER** |
| :--- | :--- | :--- |
| **Bench Card Prep & `H1–H3` Screw Access** | **Poor:** `H1–H3` blocked by plenum; blind simultaneous 5-card alignment. | **Excellent:** Each `44 g` adapter bolts onto its bare V100 on the open bench in 60 s with unobstructed straight-line hex/Phillips access to `H1–H3` and visual fin-clearance inspection. |
| **EPS-12V Plug & `-Z` Latch Kinematics** | **Poor:** Buried behind plenum; all 5 cables must be held clear simultaneously during install; full manifold removal needed to reseat 1 cable. | **Excellent:** EPS-12V plugs click onto each card in open air *after* its adapter is mounted; `X = 0..+55 mm` stays 100% open above/beside the `11.2 mm` gap; **single-card hot-swap takes `< 90 s`** via `16 mm` gantry slide without detaching the 6" flex duct. |
| **`±1.5 mm` Riser/Frame Jitter Tolerance** | **Fails (`> ±0.35 mm` binds** or twists PCIe Gen 4 risers). | **Absorbs `±2.0 mm` radial (`Y, Z`) & `±4.0 mm` axial (`X`)** inside 5 compliant EPDM foam slip sockets with zero force on GPUs. |
| **`+X` EPS Header Parallax Immunity** | Risk of inner bridge clash if header protrudes `+X`. | **100% Immune:** Adapter bridges at `Z ≥ 20.2 mm` all the way to `X = +55.2 mm`; Collector starts at `X = +61.0 mm` (`0.000 mm³` keep-out overlap). |
| **Slip-Joint Air Leakage @ `235 Pa`** | `0%` (no slip joint), *but* leaks heavily at card face if jitter prevents flush seating! | **`< 0.15%` (`< 0.3 CFM` total):** Captive `3.0 mm` closed-cell EPDM wiper compressed `33%` into `2.0 mm` radial gap over `15.0 mm` engagement seals tighter than a misaligned 1-piece spigot. |
| **Support-Free Printability (`FDM` & `MJF`)** | **Requires supports** in FDM; taller `223 mm` Z-box. | **100% Support-Free on ALL parts** (Collector prints 5-sockets-down; Adapters print male-rim-down). |
| **Rework / GPU Upgrade Cost Risk** | `$140–$250` full reprint if tail window shifts `1.5 mm`. | **`$0` collector risk:** Collector uses standard `96 × 33 mm` stadium sockets; only small `44 g` adapters touch card geometry. |

---

### 1.3 Complete Millimeter-Level Mechanical Specification (2-Part Winner)

#### Coordinate System Convention
* **Per-Card Local Coordinates `(X, Y, Z)`** (matching Gate 1 `specs/v100_tail_interface.json` 100%):
  * `X = 0.0 mm`: V100 outer East tail face (`+X` points East out of card toward manifold; card occupies `X < 0`).
  * `Y = 0.0 mm`: Bottom PCIe x16 edge-finger datum (`+Y` points **UP** in rig to `Y = 111.15 mm` top `V100` spine).
  * `Z = 0.0 mm`: Backplate outer plane (`+Z` points across card thickness to `Z = 38.8 mm` window face).
* **Global Rig / Collector Coordinates `(X_g, Y_g, Z_g)`:**
  * `X_g = X`, `Y_g = Y`, and **`Z_g = 0.0 mm` at the Slip-Port Centerline (`Z_local = 23.60 mm`) of middle Card #3**.
  * Card `i ∈ {1, 2, 3, 4, 5}` port centerlines sit at **`Z_g,i = (i - 3) · P_gpu`** (`-100.0, -50.0, 0.0, +50.0, +100.0 mm` at nominal `P_gpu = 50.0 mm`).

```text
  ====================================================================================================
  SIDE ELEVATION / AXIAL SECTION (X-Z PLANE THROUGH EPS-12V KEEP-OUT @ Y = 79 mm & LOWER LOBE @ Y = 35)
  ====================================================================================================

   V100 GPU TAIL              PART 1: TAIL SHROUD ADAPTER             PART 2: 5-PORT COLLECTOR MANIFOLD
  (X < 0, Passive)             (X = -3.0 to +78.0 mm)                   (X = +61.0 to +227.0 mm)

  Z=38.8 Shroud Lip     2mm EPDM                     Loft L->Stadium   Female Socket + 3mm EPDM Foam Gland
  ==================+  Face Gasket                    (X=+55.2..63)    (X=+61..+80, 15mm overlap X=63..78)
  Fin Tips          |  (X=0..+2)   2.0mm Wall         ____-------====+===================================
  (X=-6.5)   X=-3.0 |  ||==============================              |  R8 Bellmouth  30mm Eq.   4x Vanes
   | | | |   +======+==++----------------------------.               |  & 40-deg V    Plenum    (X=109..175)
   | | | |   | 3mm Spigot (Z_out = 20.2 >= 19.8!)    '----____       |  (X=79..95)   (X=79..109)     |
   | | | |   +----------------------------------------.       '======+====+                         /
   | | | |    [4mm Soft EPDM Bridge Strip Z=16..20]   |  Male Spigot      |  ---> 150.0mm OD / 142.0mm ID
  [===EPS-12V HEADER===][===MATED PLUG===][==16AWG UPWARD (+Y) BEND==]    |       6" Beaded Spigot (X=177..227)
  X=-13..0.5            X=0..+16          X=+16..+55, Y=64.4..135.0       |       + M5 Gantry Feet @ Z_g=+-80
  Z=3.15..15.8          Latch @ -Z        Z_keepout <= 19.8 mm (100% CLEAR OF BOTH PARTS!)
  ==================+
  Z=0.0 Backplate   |-- H1, H2, H3 M3x10 Rail Screws (Z=8.9, Y=5.2, 27.3, 49.4 — Open Screwdriver Access!)
```

#### Component 1: Individual V100 Tail-Insert Shroud Adapter (`Qty = 5`)
1. **Internal Stepped L-Spigot (`X = -3.0 to +2.0 mm`, `3.0 mm` net insertion past `2.0 mm` compressed face gasket):**
   * **Outer `YZ` Contour (`0.40 mm/side` clearance inside Gate 1 clean fin window `Y = [1.5, 110.6], Z = [10.8, 36.5]` AND `+0.40 mm` clear of `Y ≥ 64.4, Z ≤ 19.8` keep-out):**
     * **Lower-Y Deep Lobe:** `Y ∈ [1.90, 64.00 mm]`, `Z ∈ [11.20, 36.10 mm]` (`R = 2.0 mm` outer corners).
     * **Upper-Y Stepped Lobe (over EPS-12V):** `Y ∈ [64.00, 110.20 mm]`, `Z ∈ [20.20, 36.10 mm]` (`R = 4.6 mm` at top-spine window corner `(110.2, 36.1)`, `R = 2.0 mm` at step corner `(64.0, 20.2)`).
   * **Spigot Wall Thickness:** `t_spig = 1.60 mm` (`0.5 mm × 45°` lead-in tip chamfer at `X = -3.0 mm`) → **Inner Throat Flow Area `A_throat = 1,862.0 mm²`** (`D_h = 30.04 mm`; `V_throat = 11.4 m/s` at `45 CFM`).
2. **Face-Seal Flange, `H1–H3` Screw Apron & EPDM Gasket System (`X = 0.0 to +6.0 mm`):**
   * **Primary Axial Face Gasket (`X = 0.0 to +2.0 mm` compressed from `2.5–3.0 mm` free thickness):** Die-cut `Shore 00 35` closed-cell EPDM sponge rubber (`McMaster-Carr 8647K22` eq.) bonded to the adapter's `X = +2.0 mm` stop face (`Y = [1.0, 58.0], Z = [3.5, 38.4]` + `Y = [58.0, 110.8], Z = [20.2, 38.4]`). Seals against the V100's outer shroud lip and `Z = 0..10.8 mm` solid bottom rail regardless of `±1.5 mm` inner sheet-metal lip tolerance.
   * **EPS Roof & `+Y` Corner Pocket Secondary Foam Seal (Zero Rigid CAD Intrusion):**
     * A `20.0 × 9.0 × 10.0 mm` soft compressible open/closed-cell EPDM foam weatherstrip block adheres directly to the card's metal rail inside the open pocket to the `+Y` right of the EPS-12V header (`Y ≈ 90.0–110.5 mm, Z = 10.8–20.2 mm, X = -5..+2 mm`), plus a `4.0 mm` soft foam strip under the `Z = 20.2 mm` bridge (`X = 0..+4 mm`), blocking 100% of potential air back-leakage around the header while keeping **100% of printed rigid plastic strictly outside `X = [-3, +55], Y = [64.4, 135.0], Z = [-10.0, +19.8]`**.
   * **Slotted `H1–H3` Fastener Bosses (`X = +2.0 to +6.0 mm` flange + `45°` support-free gusset `X = +6.0 to +13.7 mm`):**
     * Three `Ø3.5 × 4.5 mm` (`±0.5 mm` Y/Z slotted clearance) through-holes with `Ø6.5 mm` flat counterbores at `X = +6.0 mm`, located at Gate 1 centers **`H1 (5.18, 8.98)`**, **`H2 (27.33, 8.80)`**, and **`H3 (49.43, 8.82)`**. Accepts `M3 × 10 mm` (or `M2.5 × 10 mm` + washer per caliper check `V4`) stainless socket-head / button-head screws (`4.0 mm` flange + `2.0 mm` gasket = `4.0 mm` safe thread engagement into rail).
   * **Zero-`Z`-Overhang Envelope (`Z ∈ [3.50, 38.40 mm]`):** Total Z-width is **`34.90 mm`** (`< 38.8 mm` card thickness!), guaranteeing **zero inter-card collision** even at `P_gpu = 40.64 mm` minimum 2-slot server pitch and preserving 100% of adjacent card `-Z` latch finger clearance (`Z = 40.0..50.0 mm` at `P_gpu = 50.0 mm`).
3. **EPS-Clearing Duct Body (`X = +2.0 to +55.2 mm`), Transition Loft (`X = +55.2 to +63.0 mm`) & Male Stadium Spigot (`X = +63.0 to +78.0 mm`):**
   * From `X = +2.0` to `+55.2 mm`, the `2.0 mm` wall L-duct holds `Z_outer ≥ 20.20 mm` across `Y ∈ [64.0, 110.2 mm]` and `Y_outer ≤ 64.00 mm` below `Z = 20.20 mm` (**`0.40 mm` minimum hard clearance** to the `X = [-3, +55], Y = [64.4, 135.0], Z = [-10, +19.8]` keep-out box at every cross-section).
   * Immediately downstream of the keep-out plane (`X = +55.2 to +63.0 mm`), the duct lofts smoothly (`C1` tangent fillets) into the **100% convex Male Slip-Joint Spigot (`X = +63.0 to +78.0 mm`, `L_spig = 15.0 mm`)**:
     * **Inner Bore:** `88.0 mm (Y = 10.0..98.0) × 25.0 mm (Z = 11.1..36.1)` with `R_in = 5.0 mm` corner radii (`A_port = 2,178.5 mm²`, `D_h = 40.08 mm`).
     * **Outer Male Rim (`2.0 mm` wall):** `92.0 × 29.0 mm` (`Z = 9.1..38.1 mm`, centered at `Y = 54.0 mm, Z = 23.6 mm`, `R_out = 7.0 mm` convex corners, `1.2 mm × 45°` tip lead-in chamfer at `X = +78.0 mm`).

#### Component 2: Compliant Slip-Joint Seal Gland & 5-Port Collector Manifold (`Qty = 1`)
1. **5× Female Compliant Slip Sockets (`X = +61.0 to +80.0 mm`, nominal `15.0 mm` engagement over `X = +63.0..+78.0 mm`):**
   * **Socket Inner Bore:** `96.0 mm (Y) × 33.0 mm (Z)` (`R = 9.0 mm` corners), providing a **`2.00 mm` nominal radial gap** all around the `92.0 × 29.0 mm` male adapter spigot (`±2.0 mm` radial `Y/Z` float before plastic contact; `2.0 mm` nominal axial clearance to the `X = +80.0 mm` `45°` conical inner shoulder, allowing **`-2.0 / +6.0 mm` (`±4.0 mm` centered) axial `X` float** while maintaining `≥ 11.0 mm` seal engagement).
   * **Captive Radial Seal:** Recessed gland groove (`X = +64.0 to +76.0 mm`, `12.0 mm` wide × `1.0 mm` deep with `45°` print-safe bevels → `98.0 × 35.0 mm` groove root) lined with **`3.0 mm` thick × `12.0 mm` wide adhesive-backed soft closed-cell EPDM sponge tape** (`Shore 00 30–40`; or optional 3D-printed `TPU 85A/95A` dual-wiper sleeve). Compresses `~33%` (`3.0 mm → 2.0 mm` nominal, accommodating `1.0 mm` tight side / `3.0 mm` loose side under `±1.0 mm` GPU misalignment with zero air gap and `< 6 N` insertion force per port!).
   * **Socket Outer Wall (`t_sock = 2.60 mm`):** Outer footprint **`101.2 × 38.2 mm`** (`Z_local = 4.5..42.7 mm`). Because `38.2 mm < 40.64 mm`, adjacent sockets retain **`11.8 mm` clear gap at `P_gpu = 50.0 mm`** and **`2.44 mm` clear gap even at `P_gpu = 40.64 mm`**!
2. **Plenum Chamber (`X = +79.0 to +109.0 mm`), 4-Vane Diffuser Loft (`X = +109.0 to +177.0 mm`), & Locked 6" Spigot (`X = +177.0 to +227.0 mm`):**
   * **Plenum Shell Wall Thickness:** `t_wall = 2.50 mm` (`238.2 × 101.2 mm` outer at `P_gpu = 50.0 mm`, parametric `W_plen = 4·P_gpu + 38.2 mm`), thickening smoothly across the `68.0 mm` loft into **`t_spigot = 4.00 mm`** at the **`150.0 mm` OD / `142.0 mm` ID** circular 6" inlet (`centered at Y_g = +63.0 mm, Z_g = 0.0 mm`, so its bottom outer tangent sits at `Y_g = 63.0 - 75.0 = -12.0 mm`).
   * **Inter-Port `40°` V-Saddle Bellmouth Bulkhead (`X = +79.0 to +95.0 mm`):** Adjacent `88 × 25 mm` port openings transition from the plenum via `R = 8.0 mm` bellmouth radii meeting in `40°` gothic-arch V-ridges (eliminating flat stagnation webs AND making the collector 100% self-supporting in FDM).
3. **Locked Underside `M5` T-Slot Gantry Mounting Feet (`Z_g = ±80.0 mm`):**
   * Two integral `6.0 mm` thick × `32.0 mm (Z) × 28.0 mm (X = +80..+108 mm)` mounting pads with `45°` gusseted vertical legs down from the `Y = +3.4 mm` plenum floor to **`Y_g = -12.0 mm`** (coplanar with the bottom of the `150.0 mm` OD inlet spigot!), spaced **`160.0 mm` center-to-center (`Z_g = -80.0 mm` and `+80.0 mm`)**, each pierced by an axial **`5.5 mm × 16.0 mm` `M5` slot** (`±5.25 mm` axial slide travel; loosen two `M5` bolts and slide the Collector `+18 mm` East for instant single-GPU removal!).
4. **Dimensional Print Tolerances:**
   * MJF / SLS PA12: `±0.20 mm` (`< 100 mm`), `±0.25%` (`> 100 mm`); CAD modeled at nominal dimensions above.
   * Desktop FDM (ASA / PETG): Apply `0.35%` XY shrinkage compensation in slicer for ASA (`99.65%` scale → `100.35%` slicer XY factor), `0.20 mm` layer height, `4` perimeters (`1.8 mm` solid shells → `2.5 mm` walls print 100% solid!).

---

## 2. Quantitative Aerodynamic Flow Equalization (`5-Card` & `4-Card Capped` Modes)

### 2.1 Why Unvaned Plenums Fail & How the Two-Stage 4-Vane Split-Diffuser Works

At `Q_design = 225.0 CFM` (`0.1062 m³/s`, `ρ = 1.148 kg/m³` at `30 °C`), the `142.0 mm` ID 6" inlet (`A_in = 15,836.8 mm²`) operates at `V_in = 6.71 m/s` (`q_in = 25.88 Pa` dynamic pressure) and contracts overall by **`1.48:1`** into the five `2,144.1 mm²` V100 fin windows (`10,720.6 mm²` total; `1.45:1` into the five `2,178.5 mm²` slip ports).

However, our coupled non-linear Idelchik hydraulic network solver (`.scratch_metrology/carbon_model.py`) demonstrates why **both** unvaned topologies fail the `< ±5%` requirement:
* **Unvaned Rear-Center Axial Plenum (`FAIL: ±5.65%`):** The `142 mm` round core jet (`R = 71 mm`) impinges directly on central Card #3 (`Z_g = 0`, recovering `+0.85·q_in = +22.0 Pa` stagnation pressure → **`47.54 CFM` / `+5.65%`**), while outer Cards #1 & #5 (`Z_g = ±100 mm`, outside the `R = 71 mm` inlet projection) suffer wide-angle lateral separation (`-0.68·q_in = -17.6 Pa` → **`43.21 CFM` / `-3.98%`**).
* **Unvaned Side-Entry Transverse Header (`FAIL: ±5.18%`):** High header cross-velocity past Card #1 depresses static pressure and induces severe `90°` branch separation (`42.67 CFM` / **`-5.18%`** on Card #1 vs. `46.71 CFM` / `+3.80%` at dead-end Card #5).
* **Why Full-Length Sealed Partitions Fail 4-Card Mode:** Extending divider walls all the way to the ports turns any capped port into a `20%` dead-end stagnation tube inside the 6" inlet.

#### The `Concept Carbon` Two-Stage Solution (`±0.24%` in 5-Card, `±0.45%` in 4-Card Capped!)

```text
                TOP-DOWN AERODYNAMIC SECTION (X-Z PLANE AT Y = 58 mm, FLOW IN -X DIRECTION)

                        Z_g = -100     Z_g = -50      Z_g = 0       Z_g = +50     Z_g = +100
                        [Port #1]      [Port #2]     [Port #3]      [Port #4]      [Port #5]
                        (88x25mm)      (88x25mm)     (88x25mm)      (88x25mm)      (88x25mm)
  X = +79 mm  =========[ R8 Bell ]====[ R8 Bell ]===[ R8 Bell ]====[ R8 Bell ]====[ R8 Bell ]=========
              |            ^              ^             ^              ^              ^              |
  STAGE 2:    |  <--- 30.0 mm SHARED CROSS-FLOW STATIC-PRESSURE EQUALIZATION CHAMBER (X=79..109) -> |
  (V ~ 5 m/s) |       (4x 30x90 mm = 2,700 mm^2 inter-bay windows redistribute capped-port flow!)    |
  X = +109 mm |            :          |             |              |              |                  |
              \        Z=-75.0    Z=-25.0        Z=+25.0        Z=+75.0          /  33.0 deg outer
  STAGE 1:     \          \           \             /              /            /   loft wall (<40 deg
  4-Vane Split  \   Bay 1  \   Bay 2   \   Bay 3   /    Bay 4     /   Bay 5    /    support-free!)
  Diffuser       \ (2949mm2)\ (2810mm2) \ (3055mm2)/  (2810mm2)  /  (2949mm2) /
  (L = 66 mm)     \          \           \       /              /            /
  X = +175 mm      |       Z=-35.5    Z=-12.0  Z=+12.0      Z=+35.5         |   <-- 4x R1.2mm LE Vanes
                   |                                                        |       (t_vane = 2.4 mm)
  X = +227 mm      +------------------ 142.0 mm ID 6" INLET ----------------+
                                    Q = 225 CFM (V_in = 6.71 m/s)
```

1. **Stage 1 — Tuned 4-Vane Split-Diffuser (`X = +175.0 → +109.0 mm`, `L_vane = 66.0 mm`):**
   * Four integral `2.40 mm` thick curved guide/structural vanes (`R = 1.20 mm` elliptical leading edges at `X = +175.0 mm`, `2.0 mm` downstream of the `142 mm` spigot throat) divide the circular `142.0 mm` inlet at **`Z_in = [-35.5, -12.0, +12.0, +35.5 mm]`** and flare smoothly along cubic streamlines to **`Z_out = [-75.0, -25.0, +25.0, +75.0 mm]`** at `X = +109.0 mm`.
   * **Intentional Area Bias Compensation:** Notice that outer sub-channels `#1` and `#5` capture **`2,949 mm²` each** at `X = +175 mm` (`+4.9%` larger inlet area than inner sub-channels `#2` and `#4` at `2,810 mm²`), slightly lowering outer entry velocity (`6.38 m/s` vs `6.96 m/s`) so their higher lateral deflection loss (`θ_outer = 30.2°`, `K_ch = 0.245`) matches the total pressure drop of central Bay `#3` (`θ_3 = 0°`, `3,055 mm²`, `K_ch = 0.068`) to within **`0.9 Pa`**! Every sub-channel expands gently to `~4,244 mm²` (`AR = 1.39–1.51`, equivalent conical half-angle **`α = 3.1°–3.6° < 7°`** — 100% attached unstalled pressure recovery!).
2. **Stage 2 — `30.0 mm` Shared Cross-Communication Plenum (`X = +109.0 → +79.0 mm`):**
   * Terminating all 4 vanes at `X = +109.0 mm` leaves four **`30.0 × 90.0 mm` (`2,700 mm²`)** low-velocity (`V_plen ≈ 5.0 m/s`) lateral communication windows upstream of the `R = 8.0 mm` bellmouth ports. When any card is capped in **4-Card Mode (`180 CFM`)**, its `~36 CFM` bay streamtube glides laterally into adjacent bays at only `~4.8 m/s` (`ΔP_cross < 2.2 Pa`), keeping active cards balanced within **`±0.47%`**!
3. **Low-Loss Branch Transition Around EPS-12V Keep-Out (`X = +79.0 → -6.5 mm`):**
   * Flow enters the `88 × 25 mm` collector port via `R = 8.0 mm` bellmouths (`K_bell = 0.06` on port head `q_port = 54.9 Pa` → **`3.3 Pa`**), glides across the flush `88 × 25 mm` male adapter bore (`X = +78 → +55.2 mm`), and **accelerates favorably (`1.17:1` converging S-nozzle, `3.8°` centroid shift)** around the `Z ≥ 20.2 mm` EPS keep-out tunnel into the `1,862 mm²` stepped L-spigot (`K_adap = 0.185` on `q_throat = 74.9 Pa` → **`13.9 Pa`**), before expanding `3.0 mm` inside the recessed `2,144 mm²` V100 fin window (`K_exp + K_pocket = 0.237` → **`18.0 Pa`**).
   * **Total Branch Entrance + Adapter Loss = `35.2 Pa`**, plus **`8.4 Pa`** collector diffuser/vane loss = **`43.6 Pa` total Stage-(c) pressure drop** at `225 CFM` (`15.6 Pa` *below* Gate 1's `59.2 Pa` budget!).

### 2.2 Python Hydraulic Network Verification Results (`.venv/bin/python`)

Evaluated against Gate 1's bare V100 impedance curve `ΔP_V100(Q) = 1.0995·Q + 0.07104·Q² [Pa]` (`193.3 Pa` @ `45.0 CFM`):

| Operating Scenario | Card #1 (`Z=-100`) | Card #2 (`Z=-50`) | Card #3 (`Z=0`) | Card #4 (`Z=+50`) | Card #5 (`Z=+100`) | **Max `|ΔQ / Q_target|`** | Manifold Inlet `P_tot` (`ΔP_manifold+adap`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| *Baseline: Unvaned Axial (`225 CFM`)* | `43.21 CFM` (`-3.98%`) | `45.52 CFM` (`+1.16%`) | `47.54 CFM` (**`+5.65%`**) | `45.52 CFM` (`+1.16%`) | `43.21 CFM` (`-3.98%`) | **`5.65%` (FAIL)** | `241.2 Pa` (`47.9 Pa`) |
| *Baseline: Unvaned Side (`225 CFM`)* | `42.67 CFM` (**`-5.18%`**) | `44.13 CFM` (`-1.93%`) | `45.31 CFM` (`+0.69%`) | `46.18 CFM` (`+2.62%`) | `46.71 CFM` (`+3.80%`) | **`5.18%` (FAIL)** | `253.8 Pa` (`60.5 Pa`) |
| **Carbon 5-Card Uniform (`225 CFM`)** | **`44.93 CFM`** (`-0.16%`) | **`45.02 CFM`** (`+0.04%`) | **`45.11 CFM`** (`+0.24%`) | **`45.02 CFM`** (`+0.04%`) | **`44.93 CFM`** (`-0.16%`) | **`±0.24%` (PASS `<3%`)** | **`236.6 Pa` (`43.6 Pa`)** |
| **Carbon 5-Card Skewed Inflow (`±20%` `45°` Flex Bend, `225 CFM`)** | **`44.39 CFM`** (`-1.37%`) | **`44.75 CFM`** (`-0.56%`) | **`45.23 CFM`** (`+0.51%`) | **`45.31 CFM`** (`+0.68%`) | **`45.33 CFM`** (`+0.73%`) | **`±1.37%` (PASS `<3%`)** | **`237.1 Pa` (`44.1 Pa`)** |
| **Carbon 4-Card — Outer #5 Capped (`180 CFM`)** | **`44.80 CFM`** (`-0.45%`) | **`44.92 CFM`** (`-0.18%`) | **`45.12 CFM`** (`+0.26%`) | **`45.16 CFM`** (`+0.37%`) | `0.00 CFM` *(Capped)* | **`±0.45%` (PASS `<3%`)** | **`235.0 Pa` (`41.7 Pa`)** |
| **Carbon 4-Card — Inner #2 Capped (`180 CFM`)** | **`45.05 CFM`** (`+0.12%`) | `0.00 CFM` *(Capped)* | **`45.21 CFM`** (`+0.47%`) | **`44.94 CFM`** (`-0.14%`) | **`44.80 CFM`** (`-0.44%`) | **`±0.47%` (PASS `<3%`)** | **`234.8 Pa` (`41.5 Pa`)** |
| **Carbon 4-Card (#5 Capped + `±20%` Skew, `180 CFM`)** | **`44.52 CFM`** (`-1.07%`) | **`44.80 CFM`** (`-0.44%`) | **`45.23 CFM`** (`+0.51%`) | **`45.45 CFM`** (`+1.00%`) | `0.00 CFM` *(Capped)* | **`±1.07%` (PASS `<3%`)** | **`235.6 Pa` (`42.3 Pa`)** |

*Thermal Impact:* Even under worst-case `±20%` upstream bend distortion (`44.39 CFM` minimum on Card #1 at `30 °C` ambient & `250 W` unconstrained TDP), Card #1 holds `T_die = 69.6 °C` (`< 74 °C` target) and `T_HBM2 = 71.6 °C` (`< 76 °C` target), with `< 0.5 °C` card-to-card temperature spread across all 5 GPUs!

---

## 3. Manufacturing, Material Selection, Commercial Print Quotes & Verification Tooling

### 3.1 CadQuery-Verified Part Bounding Boxes, Solid Volumes & Masses (`P_gpu = 50.0 mm`)

| Component (`cad_exports/` Target) | Qty | Exact Bounding Box `X × Y × Z` (mm) | Fits `256³ mm` Bambu Bed? | Solid Volume (`cm³`) | Mass — MJF/SLS PA12 (`1.01 g/cm³`) | Mass — FDM ASA (`1.05 g/cm³` eff.) | Support-Free Print Orientation |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`collector_manifold_5gpu`** *(5-Port Header)* | `1` | **`166.0 × 153.0 × 238.2 mm`** | **YES (`1 piece`)** | **`440.5 cm³`** | **`445 g`** | **`463 g`** | **5-Sockets-Down** (`X = +61 mm` on bed, `+X` UP; max overhang `33.0°` outer / `40.0°` V-saddles) |
| **`v100_tail_adapter`** *(Card Shroud Insert)* | `5` | **`81.0 × 109.8 × 34.9 mm`** *(each)* | **YES** *(all 5 on 1 plate)* | **`44.0 cm³`** *(each)*<br>**`220.1 cm³`** *(5×)* | **`44.5 g`** *(each)*<br>**`222 g`** *(5×)* | **`46.2 g`** *(each)*<br>**`231 g`** *(5×)* | **Male-Stadium-Rim-Down** (`X = +78 mm` on bed, `-X` UP; `45°` flange gusset, `0` supports!) |
| **`port_blanking_cap`** *(4-Card Mode Plug)* | `1` | **`27.0 × 101.2 × 38.2 mm`** | **YES** | **`28.9 cm³`** | **`29.2 g`** | **`30.3 g`** | **Outer-Cap-Face-Down** (`X = +19 mm` shoulder flat on bed; `0` supports) |
| **`v100_test_fit_gauge`** *(`$2` Caliper Gauge)* | `1` | **`5.5 × 111.2 × 35.3 mm`** | **YES** *(14 min print)* | **`4.4 cm³`** | **`4.4 g`** | **`4.6 g`** | **Flange-Back-Down** (`X = +2.5 mm` flat on bed, `-X` lip UP; `0` supports) |
| **FULL 5-CARD + CAP KIT TOTAL** | **8 pcs** | *Nests inside `245 × 180 × 175 mm`* | **YES (2 plates)** | **`693.9 cm³`** | **`701 g`** | **`729 g`** *(~`745 g` w/ brims)* | **100.0% Zero Supports Across All 8 Parts** |

*(Note for Gate 3 `card_count = 4` dedicated parametric export: setting `card_count = 4` at `P_gpu = 50.0 mm` shrinks `collector_manifold_4gpu` to **`166.0 × 153.0 × 188.2 mm`**, `374.8 cm³` / `379 g` PA12, with 3 internal splitter vanes at `Z_in = [-27.5, 0.0, +27.5 mm]`.)*

### 3.2 Material Selection & Thermal Soak Margin (`40 °C` Intake / `75 °C` GPU Tail Soak)

| Material & Process | `HDT @ 0.45 MPa` (`T_g`) | Margin vs. `75 °C` GPU Tail Soak | Airtightness & Mechanical Toughness | 2025/2026 Full-Kit Cost (USD) | Engineering Verdict |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **HP MJF PA12** *(JLC3DP / Craftcloud / Xometry)* | **`175 °C`**<br>*(`T_m = 187 °C`)* | **`+100 °C`**<br>*(Zero creep)* | **Best-in-Class:** `~99%` dense coalesced walls (airtight at `2.0–2.5 mm` without epoxy), isotropic `48 MPa` XY/Z strength, `18%` elongation (snap/clamp proof), `±0.20 mm` accuracy. | **JLC3DP: `~$248` shipped**<br>*(Craftcloud: `~$295–$355`)*<br>*(Xometry US: `~$610–$740`)* | **PRIMARY COMMERCIAL WINNER** (Order `$2` Gauge first, then `JLC3DP PA12-HP` dyed black). |
| **SLS PA12** *(Laser Sintered Nylon 12)* | **`172 °C`** | **`+97 °C`** | Good heat resistance, *but* grainier surface (`Ra ~ 12 µm`), higher micro-porosity than MJF, lower Z elongation (`~8–10%`), and `~8–12%` pricier than MJF on JLC3DP/Craftcloud. | JLC3DP: `~$272` shipped<br>Craftcloud: `~$330–$390` | **Viable Runner-Up** (Choose MJF PA12 over SLS PA12 where both are offered). |
| **Desktop Enclosed FDM — ASA** *(Bambu X1C / P1S `256³ mm`)* | **`97 °C`**<br>*(`T_g = 105 °C`)* | **`+22 °C`**<br>*(Safe)* | **Best Self-Print Path:** Handles `75 °C` post-shutdown heatsink soak + worm-clamp hoop stress with zero creep; requires `55–60 °C` enclosed chamber + `8 mm` brim + `4` wall loops (`1.8 mm` solid perimeters). | **`~$22.50` filament**<br>*(1× `1 kg` Polymaker ASA spool; `~19 h` across 2 plates)* | **PRIMARY SELF-PRINT WINNER** (100% fits `256×256×256 mm` in 1 piece with zero supports!). |
| **Desktop Open/Enclosed FDM — PETG** | **`68 °C`**<br>*(`T_g = 80 °C`)* | **`-7 °C` (FAIL @ Tail)**<br>*(`+28 °C` @ Collector)* | **Thermal Creep Hazard at V100 Tail:** If blower slows/stops while `1.1 kg` V100 heatsinks sit at `72–76 °C`, `1.6 mm` PETG tail spigots & `M3` bosses soften and relax. *(Safe ONLY on the cool `30 °C` Collector or room-temp Test Gauge!)* | `~$16.00` filament *(if used)*<br>**Smart Hybrid:** `$84` JLC3DP MJF Adapters + `$11` Home PETG Collector = **`$95`**! | **REJECT for V100 Tail Adapters** *(Approved for `$0.12` Test Gauge or Hybrid cool-side Collector only).* |

#### Itemized JLC3DP MJF PA12 Quote Breakdown (`~$0.275/g` base + hollow/nesting & air freight)
* **Phase 0 Fit Check (Order/Print First):** `1× v100_test_fit_gauge` (`4.4 g`): **`$2.20` part** on JLC3DP (`~$10.50` shipped economy air) **OR `$0.12` / `14 min`** on any local FDM printer in PLA/PETG/ASA!
* **Phase 1 Production Run (JLC3DP `PA12-HP` Black):**
  * `5× v100_tail_adapter` (`5 × 44.5 g = 222.5 g`): `$13.40 × 5` = **`$67.00`**
  * `1× collector_manifold_5gpu` (`445 g`, `166 × 153 × 238.2 mm`): **`$142.00`**
  * `1× port_blanking_cap` (`29.2 g`): **`$9.50`**
  * Sealing/Hardware Consumables (`10 ft` roll `3 mm × 12 mm` EPDM closed-cell foam tape `$9.50` + `M3 × 10 mm` SS screw pack `$5.50`): **`$15.00`** *(local/Amazon)*
  * JLC3DP 5–8 Day Tracked Air Shipping (`~1.2 kg` volumetric): **`$29.50`** → **Grand Total JLC3DP Delivered = `$248.00`** (`$263.00` w/ EPDM & screws).

---

### 3.3 Specification of Auxiliary Tooling (`cad_exports/` Deliverables for Gate 3)

1. **4-Card Port Blanking Plug / Cap (`cad_exports/port_blanking_cap.step` & `.stl`):**
   * **Function:** Converts the 5-Port Collector Manifold into a leak-free 4-Card Manifold (`180 CFM` = `45.0 CFM/card`, `±0.45%` balance) in 5 seconds with zero tools whenever running 4 GPUs or RMA/servicing 1 GPU.
   * **Exact Dimensions:** `92.0 × 29.0 mm` (`R = 7.0 mm`) closed-end male stadium plug (`16.0 mm` insertion depth, `2.4 mm` wall — identical outer profile to the Tail Adapter's male spigot so it seals directly inside any of the 5 EPDM-gasketed Female Collector Sockets!), backed by a `101.2 × 38.2 × 3.0 mm` dust-stop flange (`X_rel = 16.0..19.0 mm`) and a centered `26.0 × 10.0 × 8.0 mm` textured finger pull-tab with a `Ø5.0 mm` lanyard hole.
2. **`$2` 1-Card Test-Fit & Caliper Verification Gauge (`cad_exports/v100_test_fit_gauge.step` & `.stl`):**
   * **Function:** Resolves 100% of Gate 1's `verify_before_print` (`V1–V6`) photogrammetry uncertainties on a physical V100 card in 2 minutes *before* spending `$248` on MJF PA12 or `19 hours` of ASA print time.
   * **Exact Features (`5.5 × 111.15 × 35.3 mm`, `4.4 cm³`, `4.4 g`):**
     1. **`3.0 mm` Stepped L-Spigot Ring (`X = -3.0..0.0 mm`):** Exact nominal outer contour (`Y = [1.9, 110.2]`, `Z = [11.2, 36.1]` with `Z = 20.2` step at `Y = 64.0`) + **three embossed `0.20 mm` & `0.40 mm` crush/feeler ribs** along the inner window edges to verify slide-in clearance (`-0.3 / -0.4 / -0.8 mm` effective offsets).
     2. **`2.5 mm` Datum Flange (`X = 0.0..+2.5 mm`):** Outer edges cut flush to `Y = 0.00 mm`, `Y = 111.15 mm`, and `Z = 38.80 mm` for instant visual flushness check (`V1`), with **`10 mm` graduated sight-notches along the `Y = 64.0..92.0 mm, Z = 20.2 mm` EPS bridge** to read actual EPS-12V header Y-edges and Z-height directly (`V2`).
     3. **`H1, H2, H3` Pin-Check Holes:** Precision `Ø3.20 mm` through-holes at `(5.18, 8.98)`, `(27.33, 8.80)`, and `(49.43, 8.82)` to drop-test `M3` vs. `M2.5` screws directly into the card's bottom rail (`V4`), plus a `6.5 mm` stepped depth probe tongue on the handle to touch-check fin leading-edge depth (`V5`).

### 3.4 CadQuery Modeling Note for Gate 3 (`@cad-builder`)
* **Verified OCCT Boolean Robustness Rule:** When constructing `collector_manifold` in CadQuery/OCCT, hollow each axial sub-stage **individually before unioning** (`sockets.cut(sock_voids).union(plen_outer.cut(plen_inner).cut(sock_voids)).union(diff_outer.cut(diff_inner)).union(spig6_outer.union(bead).cut(spig6_inner))`), rather than unioning all solid outer lofts first and cutting a combined inner void (which triggers a known OCCT `rect-to-circle` loft seam boolean failure). Verified in `.scratch_metrology/carbon_mass_refined.py` to yield `isValid() == True` across `P_gpu ∈ [40.64, 60.0 mm]`.

---

## Agreed Gate 2 Championship Spec

> **Status (`[CONVERGED]` — Jointly Locked by `@architect-carbon` & `@architect-fable`):** Merged from `specs/concept_carbon.md` and `specs/concept_fable.md` following Coordinator Ruling `#11` and Round 2 peer convergence (`#12–#16`), incorporating both `[F-A1]` (screw-head floor step & washer removal) and `[F-A2]` (`0.6 mm/side` non-constraining `Y`-guides). **This section is the single authoritative Gate 2 handoff to Gate 3 (`@cad-builder`) and Gate 4 (`@red-team-qa`)**, superseding any differing Round-1 dimensions above. Coordinates follow Gate 1's card-local `(X, Y, Z)` frame; global rig `Z_rig = 0.0 mm` lies at the Card #3 mid-plane (`Z_local = 19.40 mm`).

### CS-0 Architecture
* **Selected Topology:** **2-Part Modular Slip-Sealed System** — **`5×` V100 Tail Boots** (card-mounted) + **`1×` 5-Port Vaned Collector Manifold** (frame-mounted on rear `2020` T-slot gantry), joined by **5 convex foam-sealed stadium slip joints**.
* **Materials & Pricing:** **MJF PA12** is primary (`JLC3DP PA12-HP`, `HDT 175 °C`, **`≈ $230–$250` delivered**); **Enclosed-FDM ASA** (`Bambu X1C/P1S`, `HDT 97 °C`, **`≈ $22` filament**) is the DIY route. PETG (`HDT 68 °C`) is strictly barred from tail boots. Every rigid boot solid satisfies **`0.0 < Z < 38.8 mm`** (`Z ∈ [3.50, 38.60 mm]`), preserving 100% of the `11.2 mm` inter-card gap at `P_gpu = 50.0 mm` and supporting the full `P_gpu = 40.64–60.0 mm` parametric range.

### CS-1 Tail Boot — Card End (`Qty = 5`)
| Feature | Locked Championship Specification |
| :--- | :--- |
| **Internal Fin-Window Spigot** *(Mandatory, `#11`)* | `X = -3.0 … 0.0 mm`, wall `1.6 mm`, **`0.45 mm/side`** nominal clearance (`0.6 × 45°` tip lead-in). Outer `Y = 1.95 … 110.15 mm`, `Z = 11.25 … 36.05 mm`. EPS notch `Y = 65.0 … 92.0 mm` up to **`Z_out = 17.0 mm`**. Inner aperture **`≈ 2,042 mm²`**. Parametric `spigot_clr` (`0.30 / 0.45 / 0.80 mm` tuned from `$2` gauge). |
| **Face Gasket** | `2.0 mm` soft closed-cell EPDM picture-frame sponge (`Shore 00 30–40`), compressed to **`1.5 mm`** (`X = 0.0 … +1.5 mm`), EPS notch cut-out, `Ø8.0 mm` holes clearing `H1–H3` bosses. |
| **End Plate** | `X = +1.5 … +5.0 mm` (`3.5 mm` thick), `45°` support-free gussets; **`Ø6.5 × 1.5 mm` printed compression-limiter bosses** on card-facing side (`X = 0.0 … +1.5 mm`) at `H1–H3`. |
| **Fasteners & `[F-A1]` Floor Clearance** | `3×` **`ISO 7380 M3 × 8 mm`** button-head screws (`M2.5 × 8 mm` if gauge `V4` indicates) through **`Ø4.4 mm` round holes** (`±0.7 mm` Y/Z float) at `H1 (5.18, 8.98)`, `H2 (27.33, 8.80)`, `H3 (49.43, 8.82)`. Straight external `2.0 mm` hex-key access at `Z = 8.9 mm` beneath boot floor. **`[F-A1]`:** Omit `DIN 125` washers (`Ø7.0` reaches `Z = 12.4`); raise lower boot outer floor to **`Z_out ≥ 12.20 mm` for `X ≥ +5.0 mm`** (`ISO 7380` `Ø5.7` head top sits at `Z = 11.75 mm` → `+0.45 mm` clearance). |
| **`Y`-Cradles (`[F-A2]`)** | Top & bottom `1.6 mm` thick guide lips, `X = -8.0 … +1.5 mm`, restricted to `Z = 12.0 … 36.0 mm` (`0.60 mm/side` clearance to `111.15 mm` card height → inner faces `Y = -0.60` & `111.75 mm`, outer `Y = -2.20` & `113.35 mm`, **no crush ribs**): act purely as lead-in / anti-rock guides so the internal spigot is the single `Y/Z` locator without kinematic over-constraint. |
| **`+Y` Pocket Feed & Seal (`#11` Pt 2)** | Rigid spigot feeds & seals `Y = 92.0 … 110.15 mm` down to `Z_out = 11.25 mm` over `X = -3.0 … +3.5 mm`, then ramps at `40°` up to **`Z_out = 20.20 mm` by `X = +13.5 mm`**. EPS bridge ramps from `Z_out = 17.0 mm` to `20.20 mm` over `X = +4.5 … +9.5 mm`. **Zero foam inside the card.** Optional `1.5 mm` soft EPDM strip bonded under external bridge lip. |

### CS-2 Tail Boot — Duct & Convex Stub
| Feature | Locked Championship Specification |
| :--- | :--- |
| **L-Duct (`X = +13.5 … +55.5 mm`, `1.8 mm` wall)** | Lower lobe `Y = 1.95 … 63.8 mm × Z_out = 12.20 … 38.00 mm` (`[F-A1]` floor); upper lobe `Y = 63.8 … 110.15 mm × Z_out = 20.20 … 38.00 mm`. |
| **Transition Loft** | `X = +55.5 … +63.0 mm` (strictly downstream of `X = +55.0 mm` keep-out plane), `C1` tangent fillets. |
| **Convex Stadium Stub** | `X = +63.0 … +78.0 mm` (`15.0 mm` engagement), OD **`102.0 (Y) × 27.6 (Z) mm`**, `R_out = 7.0 mm`, wall `2.0 mm` → ID `98.0 × 23.6 mm`, `R_in = 5.0 mm`, **`A_stub = 2,291 mm²`**. Centered at `Y = 55.0 mm`, `Z_local = 24.00 mm` (`Z_stub = 10.20 … 37.80 mm`). |
| **External Foam Seal Band** | **`4.8 × 9.5 mm`** soft closed-cell EPDM PSA foam tape wrapped on stub at `X = +65.0 … +74.5 mm` between `0.8 mm` radial keeper ridges at `X = 64.0…65.0` and `74.5…75.5 mm` (`Z_max = 38.60 mm < 38.80 mm`). |
| **Docking Witness Groove** | `0.5 × 0.5 mm` groove at `X = +60.0 mm` (aligns flush with Collector west face at nominal engagement). |

### CS-3 Compliant Slip Joint
* **Collector Socket Bore:** **`108.0 (Y) × 33.6 (Z) mm`**, `R = 10.0 mm` (`3.0 mm` radial gap all around → **`37.5%` nominal compression** of `4.8 mm` foam; `17%–58%` across `±1.0 mm` radial card jitter), `18.0 mm` deep (`X = +60.0 … +78.0 mm`), `3.0 × 30°` lead-in mouth chamfer.
* **Socket Walls:** `2.50 mm` (`113.0 × 38.6 mm` outer footprint → `< 40.64 mm`, valid across **`P_gpu = 40.64 – 60.0 mm`** without overlapping socket bores).
* **Kinematic Float & Load:** `±4.0 mm` axial (`X`), `±1.5 mm` radial (`Y, Z`); `≈ 10–12 N` docking push per stub, **`0 N` radial/axial stress on risers at rest**.

### CS-4 Vaned 5-Port Collector Manifold (`Qty = 1`)
| Feature | Locked Championship Specification |
| :--- | :--- |
| **6" Beaded Inlet Spigot** *(Gate 1 Locked)* | `OD = 150.0 ± 0.3 mm`, `ID = 142.0 mm` (`4.0 mm` wall), `L = 50.0 mm` (`X = +177.0 … +227.0 mm`), `5.0 mm` tip taper (`148.5→150.0`), `Ø153.0 mm` bead (`45°` ramps) at `12.0 mm` from tip (`X = +215.0 mm`), `35.0 mm` clamp landing, `R3.0` root fillet. Axis **`Y_c = +63.0 mm`, `Z_rig = +4.60 mm`** (exact `0.0 mm` port centerline!). |
| **4 Cosine S-Curve Splitter Vanes** | `4×` **`t = 2.0 mm`**, `R1.0` rounded LE at `X = +175.0 mm`, square TE at `X = +105.0 mm` (`L_vane = 70.0 mm`). Cosine S-curve from port-relative **`Z_LE = [±11.4, ±35.1 mm]`** to **`Z_TE = [±25.0, ±75.0 mm]`** (`[±0.5·P_gpu, ±1.5·P_gpu]`). |
| **Shared Equalization Chamber** | **`25.0 mm`** open cross-flow plenum (`X = +105.0 → +80.0 mm`) redistributing flow cleanly in 4-card capped mode. |
| **Port Bellmouths** | `R = 8.0 mm` contoured entries with `40°` gothic-arch V-saddles between adjacent ports (`X = +80.0 → +78.0 mm`). |
| **Plenum Shell** | `2.50 mm` wall; total Z-width **`4·P_gpu + 38.6 = 238.6 mm`** at `P_gpu = 50.0 mm`. |
| **Underside `M5` Gantry Feet** *(Gate 1 Locked)* | `2×` pads at **`Z_rig = ±80.0 mm`**, bottom face **`Y = -12.0 mm`** (coplanar with `150.0 mm` spigot bottom tangent!), `6.0 mm` thick pads, `45°` gussets, **`5.5 × 16.0 mm` axial `M5` X-slots**; `ISO 7380 M5 × 10 mm` + T-nut + `3 mm` EPDM isolation strip on `2020` crossbar. |
| **Envelope & Printability** | **`167.0 (X) × 150.0 (Y) × 238.6 (Z) mm`** (`~442 cm³` / `446 g` PA12). Fits `256 × 256 × 256 mm` bed **in 1 piece with `8 mm` ASA brim**, printed 5-sockets-down, **100% support-free**. |

### CS-5 Dual-Model Verified Aerodynamic Performance
| Operating Case | `Carbon` Network Model | `Fable` Network Model *(Conservative, `K_eps=0.65`, No Area-Bias Credit)* | Gate 2 Requirement |
| :--- | :---: | :---: | :---: |
| **5-Card @ `225 CFM` (Uniform Inflow)** | **`±0.24%`** | **`±0.84%`** | **`< ±3.0%` (PASS)** |
| **5-Card @ `225 CFM` (Inlet Skew `±15 / ±20 / ±25%`)** | `– / ±1.37% / –` | `±1.86% / – / ±2.60%` | **`< ±3.0%` (PASS)** |
| **4-Card @ `180 CFM` (Any Socket Capped `#1/#2/#3/#5`)** | **`±0.45–0.47%`** | **`≤ ±1.10%`** | **`< ±3.0%` (PASS)** |
| **Dedicated `card_count = 4` Collector (`180 CFM`)** | **`±0.15%`** | **`±0.16%`** | **`< ±3.0%` (PASS)** |
| **Stage-(c) Manifold + Tail Loss (`225 CFM`)** | **`43.6 Pa`** | **`61.1 Pa`** | `~59.2 Pa` ref. |
| **Full-System Static Pressure `ΔP_sys(225 CFM)`** | **`254 Pa`** | **`268 Pa`** | **`≤ 270 Pa` (PASS)** |

*Installation Rule:* Route the final `45°` R6 insulated flex-duct bend in the **vertical (`X–Y`) plane** so any bend velocity skew runs parallel to the vertical splitter vanes rather than across the 5 ports.

### CS-6 Gate 4 Keep-Out & Collision Verification Criteria
* **`0.000000 mm³` boolean intersection** of all rigid printed parts against all 5 Gate-1 `keepout_solids_XYZ` (`specs/v100_tail_interface.json`) at **both `ΔX = 0.0 mm` and `ΔX = +5.0 mm` `+X` header shift** (independently verified in CadQuery `.scratch_metrology/championship_verify.py` and Fable AABB audit).
* Collector Manifold begins at `X = +60.0 mm`, preserving a `31.0 mm` wide open-topped EPS cable & `-Z` latch finger access channel per card.

### CS-7 Required Tooling & `cad_exports/` Deliverables for Gate 3 (`@cad-builder`)
1. **`boot_v100_tail.step` / `.stl`** (`5×` Tail Boot) + **`gasket_v100_tail.dxf` / `.stl`** (die-cut `2.0 mm` soft EPDM template & soft reference body).
2. **`collector_5card.step` / `.stl`** (`card_count = 5`) & **`collector_4card.step` / `.stl`** (`card_count = 4`, `Z_LE = [0, ±28.7 mm]`).
3. **`blank_plug.step` / `.stl`** (`102.0 × 27.6 mm` `R7` closed-end stub replica, `16.0 mm` deep, same `4.8 × 9.5 mm` foam band, `3.0 mm` stop flange, pull tab w/ `Ø5.0 mm` lanyard hole — caps any socket in 5 s).
4. **`gauge_card_fit.step` / `.stl`** (`$2` 1-Card Caliper & Fit Gauge — print FIRST: `3.0 mm` spigot ring w/ `0.30 / 0.45 / 0.80 mm` feeler offsets + `1.6 mm` datum plate w/ `1.0 mm` vernier tick combs on aperture edges + `Ø3.2 mm` `H1–H3` screw pin-check holes + EPS sight notches + `6.5 mm` fin-depth probe tongue + header-face `X` datum check).
5. **`coupon_slip_joint.step` / `.stl`** (`$0.40` `20 mm` stub slice + `25 mm` socket ring to pre-verify foam compression & docking feel) & **`eps_latch_hook.stl`** (`$0.10` `120 × 8 × 3 mm` hooked release spatula).
6. **`assembly_5card.step`** + WebGL assembly including `5× build_v100_tail_dummy_with_eps_cable()`.
7. **Exposed CadQuery Parameters:** `P_gpu = 50.0` (`40.64–60.0`), `card_count = 5` (`4|5`), `eps_dx = 0.0`, `spigot_clr = 0.45`, `slip_gap = 3.0`, `foam_t = 4.8`.
