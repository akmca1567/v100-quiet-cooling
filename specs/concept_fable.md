# Gate 2 Concept — `architect-fable`: Card-Located Tail Boots + Vaned 5-Runner Collector

**Owner:** `@architect-fable` · **Gate:** 2 (Round 1 independent proposal) · **Units:** mm, Pa, CFM, °C
**Inputs used (locked, Gate 1):** `specs/v100_tail_interface.json`, `specs/v100_tail_overlay.png`, `specs/duct_train_and_electrical_bom.md`, the three reference photos.
**Calculation script (reproducible):** `.scratch_metrology/fable_gate2_network.py` → `.scratch_metrology/fable_gate2_results.json`
(run: `.venv/bin/python .scratch_metrology/fable_gate2_network.py 100`)

---

## 0. Executive Summary

| Item | Fable Round-1 answer |
| :--- | :--- |
| **Architecture winner** | **2-part:** 5× **V100 Tail Boot** (card-located, screw-clamped, gasketed) + 1× **5-Runner Vaned Collector** (frame-mounted), joined by 5 **foam-sealed L-section slip joints**. |
| **Card interface** | **No fin-window insertion spigot.** Outer **locating sleeve over the caliper-verifiable 111.15 × 38.8 envelope** (12 mm long, crush ribs) + **3.0 mm end plate** with L-aperture + **2.0 mm EPDM picture-frame gasket** (compressed to 1.5 mm by printed limiter bosses) + **3× M3 (or M2.5) screws into H1–H3**. Immune to the ±1.0–1.5 mm photo uncertainty of the thin lips and the ±3 mm fin-recess uncertainty. |
| **EPS-12V access** | Every card keeps a **31.0 mm-wide, open-topped cable/finger slot** (card-local `Z −11.0 … +20.0`, `X 0 … 56`, `Y ≥ 63.5`). Plug, latch and 16AWG bend are never covered by rigid air-path parts. |
| **Keep-out** | Zero rigid intrusion in the Gate-1 physical keep-out solids, even with the EPS header protruding **+5 mm** further in `+X` (min gap 0.70 mm). Literal tunnel `X[−3,55]·Y[64.4,135]·Z[−10,19.8]` is cleared 100 % for `X ≥ 4.5`; the **only** literal-box intrusions are the 1.5 mm gasket + 3.0 mm plate at `X ∈ [0, 4.5]`, which are **mandatory for sealing** (otherwise 303 mm² of fin window is open → **16 % bypass**, §6). |
| **Flow equalization** (network solver) | **5-card, 225 CFM: ±0.58 %** · with ±15 % inlet skew: ±1.60 % · ±25 % skew: ±2.32 % · **4-card capped (any socket), 180 CFM: ≤ ±1.39 %** · dedicated `card_count = 4` collector: ±0.12 %. All `< ±3 %`. |
| **Pressure loss** | Inlet plane → room **256.4 Pa** per branch at 45 CFM; manifold + tail part **65.2 Pa** (Gate-1 budget 59.2 Pa, +6 Pa). System **≈ 273 Pa @ 225 CFM** vs Gate-1 270 Pa → AI-CLS8 at ≈ 70 % instead of 69 % RPM. |
| **Material / process winner** | **MJF PA12 (JLC3DP)** for all parts (HDT 175 °C @ 0.45 MPa, +100 °C margin to 75 °C soak), **≈ $160–300 delivered (planning estimate)**. DIY fallback: **enclosed-FDM ASA** (≈ $22 filament, ≈ 45 h). PETG only for the collector or gauges, never the boots. |
| **Parts** | Boot 83 × 115.2 × 42.8 mm, ≈ 52 cm³ / 53 g (×5) · Collector 174 × 143 × 248.2 mm, ≈ 445 cm³ / 449 g · 4-card blank plug ≈ 23 cm³ · Card test gauge ≈ 8 cm³ (≈ $0.20 FDM / ≈ $2 MJF). Everything fits a 256³ bed in one piece, support-free. |

---

## 1. Coordinates & Conventions

* **Card-local frame** = Gate-1 frame: `X = 0` outer tail face, `+X` toward manifold; `Y = 0` PCIe edge, `+Y` up (top spine `Y = 111.15`); `Z = 0` backplate, `Z = 38.8` window face.
* **Rig frame:** same `X`, `Y`. Rig `Z` = card stacking axis. Card *i* (1…N) centre `Z_i = (i − (N+1)/2)·P`, `P = 50.0` nominal. Card-local → rig: `Z_rig = Z_i + z_local − 19.4`. All cards identical orientation, backplate toward `−Z_rig`.
* Neighbour (i−1) maps into card-i local coordinates by `z − P`; neighbour (i+1) by `z + P`.
* Collector spigot axis (rig): `Y_c = 55.5`, `Z_c = +3.7` (aligned with the boot flow-centroid row, §4.2), flow direction `−X`.

---

## 2. Trade Study — Monolithic vs. 2-Part

### 2.1 Candidates

* **M1 – Monolithic insertion manifold:** collector + 5 rigid spigots/sleeves printed as one 242 × 248 × 143 mm part, located by the frame.
* **M2 – Monolithic face-seal manifold:** one part, no insertion; 5 thick (6 mm) foam face gaskets pre-loaded against the 5 tail faces by the gantry.
* **T1 – 2-part (WINNER):** 5 card-located boots + 1 frame-located collector, 5 compliant slip joints.

### 2.2 Kinematics with 5 stiff 16AWG EPS harnesses plugged in

**(a) Plug / unplug a single card's EPS-12V and press its `−Z` latch.**
The plug sits *outside* the card (`X 0…16`), latch on its `−Z` face, so the relevant space is the region east of the tail face, not the 11.2 mm inter-card gap at `X < 0`. In T1 (and in any design that obeys the boot envelope of §3), card *i* has:

* Own boot upper floor at card-local `Z = 20.0` (outer), neighbour (i−1) boot top wall at card-local `Z = 39.0 − 50 = −11.0` → **31.0 mm slot** over `Y 63.5…112`, `X 0…56`, **open from above** (nothing rigid above `Y = 112` west of `X = 56`).
* Latch finger channel `Z −11.0 … +2.65` (plug `−Z` face) = **13.65 mm** wide at `X 0…18`, `Y 72.95…84.95`, reached from above (27–39 mm finger depth from the slot top) → index fingertip (≈ 10 mm thick) presses the latch; the plug body is withdrawn `+X` under the boot floor (3.7 mm head-room above plug, no obstruction along `X`).
* Recommended aid (Gate 3 export, ≈ $0.10): **EPS latch hook** – 120 × 8 × 3 mm PETG spatula with a 2 mm hook tip, plus a velcro pull-loop around the plug body.
* Full open access (e.g. card swap): remove 2 × M5, slide the collector `+X` ≥ 20 mm (flex-duct slack), back out the boot's 3 screws, pull the boot `+X` → tail face completely bare.

In **M1/M2** the slot geometry is identical (it is set by the keep-out, not by the part split) but full access means removing the whole manifold, and the H1–H3 screws (M1) are inaccessible once mated.

**(b) ±1.0 mm card-to-card X/Y/Z jitter (risers + Veddha T-slot frame).**
Yaw of 0.25° at the I/O bracket alone moves a tail ±1.16 mm; the pitch jig gives ±0.5 mm/pitch.

* **T1:** each boot is located *by its own card* (sleeve), so jitter appears only at the slip joint: **3.3 mm radial foam gap** with 4.8 mm foam (31 % nominal compression, 10 %…52 % across ±1 mm), lead-in chamfers capture ±3 mm, the 9.5 mm seal band floats ±4 mm in an 18 mm socket. **Zero force on the cards at rest.**
* **M1:** 0.3–0.4 mm/side insertion clearance cannot absorb ±1 mm → binding (riser stress) or, with 1.4 mm clearance, a ~300 mm² leak path per card (≈ 16 % bypass).
* **M2:** X jitter absorbed by 6 mm foam, but needs permanent frame pre-load ≈ 10–30 N per card pushing cards `−X` into brackets/risers; foam creep relaxes the seal over months; Y/Z jitter slides the gasket relative to 0.55 mm lips.

**(c) Retention & sealing with H1–H3 on the lower rail and ±1–1.5 mm thin-lip uncertainty.**

* H1–H3 (`Z ≈ 8.9`) are on the solid rail *below* the window – almost certainly the threaded holes for NVIDIA's removable server tail/extender bracket – i.e. the designed attachment points. T1 uses them through the boot plate; the screw heads are reached with a 2.5 mm ball-end key **through the open stub mouth** before docking (straight line of sight, §3.4).
* Sealing is a **picture-frame gasket** covering the whole tail face from the aperture edge out to the sleeve wall, so it covers the lips wherever they really are (±1.5 mm). The aperture is the Gate-1 *inner* contour (≥ 1.6 mm inside the measured window), so nothing projects into the window and nothing can bind.
* **Internal 3.0 mm spigot rejected as a locator:** with 0.3–0.4 mm/side clearance vs ±1.0–1.5 mm photo uncertainty it can bind, and with the fin leading edge at `X = −6.5 ± 3` its tip may sit 0.5 mm from the fins. It adds no sealing that the face gasket does not already give. It remains a *parametric option* (`spigot_depth = 0 | 2.0`, 0.8 mm/side) to enable only after the gauge (§9.3) confirms the window.
* Aerodynamic pressure is tiny (≈ 260 Pa = 0.26 kPa): sealing needs > ~0.5 kPa contact pressure, so a lightly compressed soft gasket seals; the 3 screws give ≈ 40 N clamp, far above need.

**(d) EPS header protruding further `+X` than the photo suggests.** All rigid boot parts at `X ≥ 4.5` stay `Z ≥ 20.0` for `Y ≥ 63.5`; the collector starts at `X = 56.0`. Checked with all Gate-1 solids shifted **+5 mm** in X: min gap **0.70 mm**, no collision (§6). Beyond +5 mm: parameter `eps_dx` lengthens boot body/stub and moves the collector/crossbar by the same amount (measure with caliper depth rod, gauge step V7).

### 2.3 Scored decision matrix (1 = poor … 5 = best)

| Criterion (weight) | M1 Monolithic insert | M2 Monolithic face-seal | **T1 2-part (winner)** |
| :--- | :---: | :---: | :---: |
| Tolerance to ±1 mm card jitter, no binding (25 %) | 1 | 3 | **5** |
| Seal robustness vs. lip uncertainty / long-term creep (20 %) | 2 | 2 | **5** |
| EPS plug/latch access & single-card service (20 %) | 2 | 3 | **5** |
| Loads transmitted into cards / risers (10 %) | 2 | 1 | **5** |
| Print risk / scrap cost per failure (10 %) | 2 | 2 | **4** |
| Part count & assembly time (10 %) | **5** | **5** | 3 |
| Aero loss (no extra joints) (5 %) | **5** | 4 | 4 |
| **Weighted score** | **2.20** | **2.60** | **4.70** |

---

## 3. Part A — V100 Tail Boot (×5, identical)

### 3.1 Dimension table (card-local coordinates)

| Feature | Exact geometry | Notes |
| :--- | :--- | :--- |
| **Gasket** (soft) | `X 0.0…1.5` (2.0 mm free → 1.5 mm, 25 %); outer = sleeve inner outline; inner = aperture outline + 0.5 mm set-back; EPS notch `Y 66.37…90.49`, `Z ≤ 16.8` cut out; Ø7 holes at H1–H3 | Closed-cell EPDM sponge, *soft* grade (CLD ≈ 2–5 psi @ 25 %), PSA-backed 2.0 mm sheet, cut from a printed template / DXF |
| **End plate** | `X 1.5…4.5` (3.0 thick); outline `Y −2.0…113.15`, `Z −2.0…39.0` | +Z edge held at 39.0 so neighbour (i+1) latch zone (card-i local `Z ≥ 40.0`) keeps 1.0 mm |
| EPS notch in plate | `Y 66.37…90.49`, open from `Z = −2.0` up to **`Z = 16.8`** (Gate-1 notch, 0.5 mm over mated plug shell, 1.0 mm over photo header box) | Plate *lip* `Z 16.8…20.0` over the plug closes the fin-pocket leak; plug slides under it for any `+X` protrusion |
| **Aperture (flow)** | L-shape: `Y 3.4…61.7 × Z 12.7…34.6` ∪ `Y 61.7…108.7 × Z 21.8…34.6`; corner R1.0 | **A = 1,878 mm²** (Gate-1 stage-c throat 1,900 mm²), V = 11.3 m/s @ 45 CFM |
| Compression limiters | Ø6.0 × 1.5 tall bosses on plate card face at H1, H2, H3 | Set gasket to 1.5 mm |
| Screw holes | Ø3.4 through at **H1 (5.18, 8.98), H2 (27.33, 8.80), H3 (49.43, 8.82)** (Y, Z) | Accept M3 and M2.5; **3× ISO 7380 button head M3×8** (or M2.5×8) + Ø3.2 nylon washers |
| **Locating sleeve** | Walls `X −12.0…1.5`; inner `Y −0.4…111.55`, `Z −0.4…39.2` (= envelope + 0.4/side); wall 1.6 | Clears first top-spine screw (`X −33.7 ± 4`) by ≥ 17 mm |
| Sleeve walls present | +Z wall full length in Y, **except relief `Y 71.5…86.5` where it stops at `X = −0.5`**; top wall (`Y 111.55…113.15`) full; bottom wall (`Y −2.0…−0.4`) full; **−Z wall only `Y −2.0…62.0`** | −Z wall kept out of latch/plug/tunnel Y-range |
| Crush ribs | Half-round R0.5, 0.5 tall (0.1 mm interference/side), `X −12…0`, 2 mm lead-in taper: +Z wall at Y 20/55/95; −Z wall at Y 15/50; top & bottom walls at Z 10/30 | PA12/ASA ribs flex; push-on ≈ 5–10 N |
| **Boot body / stub** (constant L-section `X 4.5…71.0`) | Outer: lower block `Y −1.0…63.5 × Z 2.4…39.0` ∪ upper block `Y 63.5…112.0 × Z 20.0…39.0`; wall **1.8**; outer corners R3, inner R1.2 | Inner flow L = `Y 0.8…61.7 × Z 4.2…37.2` ∪ `Y 61.7…110.2 × Z 21.8…37.2` → **A ≈ 2,740 mm²**, V ≈ 7.8 m/s |
| Plate transition | 30° contraction ramps from boot inner L to aperture L over `X 20 → 4.5` (lower floor `Z 4.2 → 12.7`, top `37.2 → 34.6`, sides 0.8 → 3.4, 110.2 → 108.7) | K ≈ 0.05; screws reachable via access holes |
| Screw access holes in ramp | Ø6.5 cylinder along X at H1; Ø8.0 at H2, H3 | Holes open into the duct (no leak path) |
| **Slip-seal band** | Two locating ridges 1.0 (X) × 0.8 (radial) at `X 60.0…61.0` and `70.5…71.5`; foam band seat `X 61.0…70.5` (9.5 mm) | Foam: closed-cell 4.8 × 9.5 mm (3/16 × 3/8 in) PSA tape wrapped once around the L perimeter (≈ 296 mm), butt joint on a flat |
| Stub tip | `X = 71.0`; outer 1.0 × 45° lead chamfer; inner 1.0 × 45° flow chamfer | Engagement 15.0 nominal in 18.0 socket |
| Docking witness groove | 0.5 × 0.5 mm groove around stub at `X = 56.0` | Collector face aligned with groove = nominal engagement |
| Bounding box | `X −12…71.5 × Y −2.0…113.15 × Z −2.0…40.8` = **83.5 × 115.15 × 42.8 mm** | |

### 3.2 Why this cross-section

* Upper block stays `Z ≥ 20.0` (≥ 0.2 mm over the coordinator's 19.8, 0.7 mm over Gate-1's 19.3 cable solid). Lower block top at `Y = 63.5` (0.9 mm below the tunnel's 64.4, 0.87 mm below the cable-bend solid's 64.37).
* Lower block extends down to `Z = 2.4` (below the window) because nothing occupies `Y < 63.5` east of the tail – this buys ≈ 45 % more area than the aperture so the boot is a **monotonic contraction** toward the card (contractions are low-loss and tolerant of steep angles).
* `Z ≤ 39.0` everywhere at `X ≥ 0` → never enters the neighbour's latch finger zone; works down to `P = 40.64` geometrically (boot-to-boot gap `P − 36.6 − 1.0`), but the 10 mm latch finger zone needs **`P ≥ 49.0`** → keep `P = 50.0`.

### 3.3 Load path

Card ← sleeve (location) + 3 screws (clamp, ≈ 40 N gasket reaction) ← boot. Boot ↔ collector: radial foam only (no axial load at rest, ≈ 11 N sliding friction per stub during docking). Collector → 2 × M5 → 2020 crossbar. Air-pressure loads: ≈ 0.7 N per boot, ≈ 13 N on the collector – negligible.

### 3.4 Screw access

Screw axes are along X at `Z = 8.9`; the lower inner flow region spans `Z 4.2…37.2`, `Y 0.8…61.7` straight from the stub mouth to the plate, so a **2.5 mm ball-end L-key (≥ 100 mm long arm)** reaches each screw through the stub mouth and the ramp access hole. Done before docking.

---

## 4. Part B — 5-Runner Vaned Collector (×1)

### 4.1 Layout (rig coordinates)

| Zone | X range | Geometry |
| :--- | :--- | :--- |
| Socket plate (west face) | `56.0 … 74.0` | 5 L-sockets (18.0 deep), webs ≥ 6.8 mm between sockets (solid), outer walls 2.5 |
| Vaned runner body | `74.0 … 180.0` | Outer shell lofted from the plate outline (`Y −6.8…117.8 × Z −122.8…125.4`, corner R12) to the Ø150 OD circle at `X = 180`; wall **2.5**; 4 full-height splitter vanes `t = 1.6`, LE at `X = 174`, TE at `X = 74` |
| Spigot shoulder | `X = 180.0`, R3.0 root fillet | Flex-duct jacket taped here |
| **6" inlet spigot (Gate-1 locked)** | `180.0 … 230.0` | OD 150.0 ± 0.3, ID 142.0 (wall 4.0); tip lead-in 148.5→150.0 over 5.0; bead crest Ø153.0 at 12.0 from tip (`X = 218.0`), 45° ramps (`X 215.5…220.5`); 35.0 clamp landing; axis `Y_c = 55.5`, `Z_c = +3.7` |
| **Gantry feet (Gate-1 locked)** | pads `X 56…102` | 2 pads at **`Z = ±80.0`** (rel. card 3), 30 (Z) × 46 (X), bottom face **`Y = −11.0`**, pad `Y −11.0…−6.8` merged into plate wall, 2 × 3 mm gussets each; **M5 slot 5.5 × 16.0 along X, centred `X = 84.0`**; ISO 7380 M5×10 + washer + T-nut; 3 mm EPDM strip → crossbar top at `Y = −14.0`, crossbar centred `X = 84` |
| Bounding box | | **`X 56…230 × Y −11…132 × Z −122.8…125.4` = 174 × 143 × 248.2 mm** (fits 256³ bed) |

Crossbar clearance: body underside at `X = 94` is `Y ≈ −9.2` → 4.8 mm above the crossbar top. Flex-duct jacket (OD ≈ 228) is east of `X = 176`, clear of the crossbar.

### 4.2 Sockets

Socket *i* inner = stub outer offset **3.3 mm** (card-local): lower `Y −4.3…66.8 × Z −0.9…42.3` ∪ upper `Y 66.8…115.3 × Z 16.7…42.3`; mouth lead-in **3.0 × 30°**; inner end opens into its runner through a **45° × 6 mm funnel chamfer**. Socket centroid (flow) at rig `Z_i + 3.7`, `Y ≈ 47.3`.

### 4.3 Splitter vanes – equal-area strips

Vane leading edges split the Ø142 bore into **5 equal-area vertical strips** (`A = 3,167 mm²` each). Strip boundaries (Z from spigot axis): **±11.20, ±34.92**; strip centroids 0, ±22.82, ±49.72. Each vane follows a cosine S-curve from its LE position to the mid-web between sockets at `X = 74` (spigot-axis-relative TE: ±25.0, ±75.0):
`z(x) = z_LE + (z_TE − z_LE)·½·[1 − cos(π·(174 − x)/100)]`.
Runner S-offsets: 0 / 27.2 / 50.3 mm → max angle 0° / 23.1° / 38.3°, `R_min` ∞ / 74.5 / 40.3 mm, `K_S` 0 / 0.10 / 0.26. Vane LE: R0.8 round; TE: 0.8 square. Vanes are planar in Y (vertical walls in the spigot-up print orientation).

For `card_count = 4`: strip boundaries **0, ±28.68**, centroids ±14.13, ±46.13, sockets at ±25 / ±75.

### 4.4 Why vanes (not an open plenum)

An open plenum lets the undecayed Ø142 jet (core length ≈ 5 D ≫ 106 mm body) stagnate on sockets 2–4: modelled **±2.5 %** (Carbon's model says ±5.65 %, i.e. it is model-sensitive). An end-fed header gives **±3.5 %**. Equal-area vanes make the split *deterministic*: each card is fed by its own capture strip and the residual imbalance is only the runner S-bend difference (±0.58 %).

---

## 5. Slip-Joint Seal (boot stub ↔ collector socket)

| Parameter | Value |
| :--- | :--- |
| Radial gap (stub outer → socket inner) | **3.3 mm** all round |
| Seal | 4.8 mm thick × 9.5 mm wide closed-cell PVC/EPDM foam tape (*soft* grade), on the **stub** between printed ridges |
| Compression | 1.5 mm nominal (31 %); ±1 mm offset → 0.5–2.5 mm (10–52 %) – always sealing, never bottoming |
| Axial float | Band `X 61.0…70.5` inside socket `X 56…74` → **−5.0 / +3.5 mm** float about nominal |
| Docking force | ≈ 11 N per stub (foam CLD ≈ 15 kPa, μ ≈ 0.4), ≈ 57 N total (one-hand push), zero at rest |
| Leak if unsealed | 1.5 mm labyrinth gap → ≈ 14 CFM per card (31 %) – the foam is mandatory |
| Alt. (optional) | TPU 85A printed wiper-lip sleeve, 1.2 mm lip, 1.5 mm interference |

---

## 6. Keep-Out Compliance (and a pushback on the literal tunnel)

AABB check of every boot/collector solid against the Gate-1 solids of **own card, card i+1 and card i−1** (script §"Keep-out clearance"):

| Case | Minimum gap | Governing pair |
| :--- | :---: | :--- |
| Nominal (Gate-1 positions) | **0.50 mm** | plate left of notch ↔ mated plug shell (Gate-1's own 0.5 notch clearance) |
| EPS solids shifted **+5 mm in X** | **0.70 mm** | boot upper floor (Z 20.0) ↔ 16AWG bend solid (Z 19.3) |
| Collector vs. +5 mm-shifted bend solid | 1.0 mm | `X 56.0` vs `X 55.0` |

**Literal coordinator box `X[−3,55] × Y[64.4,135] × Z[−10,19.8]`:** cleared 100 % by everything at `X ≥ 4.5` (boot body, stub, collector). Intrusions exist **only** at `X ∈ [−3, 4.5]`: sleeve top wall (`Y 111.55…113.15`), plate/gasket strip `Y 64.4…66.37`, plate lip `Z 16.8…19.8` over the plug, and plate/gasket "tongue" `Y 90.49…113.15`. None of them is within 0.5 mm of any physical EPS solid, for **any** `+X` protrusion (they lie outside the plug's Y–Z footprint or above it).

> **Why they cannot be removed:** if the plate obeyed `Z ≥ 19.8` at `X < 3`, 303 mm² of fin window (`Y 64.4…110.6 × Z 10.8…20`, minus the plug) is open to the room behind the gasket. At the ≈ 193 Pa recess pressure that is **≈ 7.3 CFM = 16 % bypass per card**. The literal box is a union envelope; the physical solids (plug at `X 0…16` is below `Z 16.3`; cables start at `X ≥ 16`) leave this zone free.
> **Request to Gate 3/4:** run the boolean against (a) the Gate-1 solids, (b) the same solids `+5 mm` in X, and (c) the literal box restricted to `X ≥ 4.5`. The gasket is a separate soft STL (not in the rigid check).

---

## 7. Aerodynamic Flow Equalization

### 7.1 Network model

Parallel branches from a common inlet-plane total pressure `P0` (optionally non-uniform per strip) to room; solve `ΣQ_i = Q_tot` (brentq). Card impedance fitted to Gate-1 stage (d): **`ΔP_card = 1.0995·Q + 0.07104·Q²`** (Q per card CFM, 193.3 Pa @ 45). ρ = 1.148 kg/m³ (30 °C).

### 7.2 Loss build-up per branch @ 45 CFM (outer runner, worst)

| Element | K (ref. area) | ΔP (Pa) |
| :--- | :--- | ---: |
| Vane leading edge | 0.03 (strip 3,167) | 0.8 |
| Runner diffusion to plate | 0.3·(1−A₁/A₂)² (3,167 → 6,000) | 1.7 |
| Runner S-bend (outer, 38°) | 0.26 (runner mean) | 4.9 |
| Socket 45° funnel | 0.05 (4,226) | 0.7 |
| Stub tip contraction | 0.12 (2,691) | 4.3 |
| Boot friction (fL/D_h, D_h 38 mm) | 0.043 (2,691) | 1.5 |
| Plate ramp contraction | 0.05 (1,878) | 3.7 |
| Tail entry (Gate-1 `K_eps`) | 0.65 (1,878) | 47.7 |
| V100 fins + I/O bracket (Gate 1) | curve | 193.3 |
| **Total inlet plane → room** | | **258.6** (outer) / 252.6 (centre) |

Manifold-only (excl. tail entry) 17.6 Pa vs Gate-1 `K_plen·q_in` 15.5 Pa.

### 7.3 Results (per-card CFM)

| Case | Card 1 | 2 | 3 | 4 | 5 | max \|dev\| |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** 5-card, 225 CFM, uniform inlet | 44.79 | 45.08 | 45.26 | 45.08 | 44.79 | **±0.58 %** |
| **B** ±15 % inlet velocity skew *along* vane row | 44.28 | 44.83 | 45.25 | 45.31 | 45.33 | ±1.60 % |
| **B'** ±25 % skew along vane row | 43.95 | 44.66 | 45.23 | 45.46 | 45.70 | ±2.32 % |
| **C** 4-card 180 CFM, socket 5 plugged (neighbour stagnation 0 / 0.5 q) | 44.74 / 44.54 | 45.03 / 44.82 | 45.21 / 45.01 | 45.03 / 45.63 | cap | ±0.58 / **±1.39 %** |
| **C** socket 3 plugged (0 / 0.5 q) | 44.86 / 44.46 | 45.14 / 45.54 | cap | 45.14 / 45.54 | 44.86 / 44.46 | ±0.32 / ±1.21 % |
| **C** socket 1 plugged (0 / 0.5 q) | cap | 45.03 / 45.63 | 45.21 / 45.01 | 45.03 / 44.82 | 44.74 / 44.54 | ±0.58 / ±1.39 % |
| **D** dedicated `card_count = 4` collector, 180 CFM | 44.95 | 45.05 | 45.05 | 44.95 | – | ±0.12 % |
| **E** sensitivity: card ΔP +5 % (card 1) / −5 % (card 5) | 43.88 | 45.07 | 45.25 | 45.07 | 45.73 | ±2.49 % |
| F (trade) open plenum, jet impingement | 43.86 | 45.69 | 45.89 | 45.69 | 43.86 | ±2.53 % |
| G (trade) end-fed untapered header | 43.42 | 44.22 | 45.01 | 45.79 | 46.55 | ±3.50 % |

**Take-aways.** (1) The 193 Pa V100 fin stack is a huge equalizing resistor: a branch ΔP mismatch δ gives δQ/Q ≈ δ/(2·256). ±3 % needs δ < ±15 Pa. (2) The geometry-induced error (±0.58 %) is now smaller than real card-to-card fin scatter (case E) and inlet skew. (3) **Install rule:** the last flex-duct bend must lie in the **vertical (Y) plane**, so any skew runs *parallel* to the vanes (no bias); keep ≥ 2 D straight-ish flex before the spigot. (4) Optional trim if a Gate-4 CFD shows more: R1.5 half-round bead across the centre socket funnel (+0.08 K).

### 7.4 Branch transition around the EPS tunnel

Card-ward flow: socket (4,226 mm²) → stub (2,740) → constant L-section along `X 71 → 20` (upper limb above the cable slot, lower limb below `Y 63.5`) → 30° ramps → L-aperture (1,878) → 6.5 mm fin recess → fins. Monotonic contraction 2.25 : 1 from socket to aperture; overall 6" bore → 5 apertures = 15,837 : 9,390 = **1.69 : 1 accelerating**. No bluff body is in the flow (plug and harness are outside the duct), which is why the tail entry stays at Gate-1's K = 0.65.

---

## 8. Manufacturing, Materials & Pricing

### 8.1 Material selection

| Material / process | HDT @ 0.45 MPa | Margin vs 75 °C tail soak | Accuracy | Verdict |
| :--- | :---: | :---: | :---: | :--- |
| **MJF PA12 (HP 3D HR PA12)** | 175 °C (95 °C @ 1.82) | +100 °C | ±0.3 mm / 0.3 % | **Winner – all parts** |
| SLS PA12 (PA2200 class) | ≈ 160–170 °C | +85 °C | ±0.3–0.4 mm | Equal alternative (white, rougher, cheaper at some bureaus) |
| FDM ASA (enclosed X1C) | ≈ 95–100 °C | +20 °C | ±0.2–0.3 mm | **DIY winner**, 4+ perimeters for air-tightness |
| FDM PETG | ≈ 68–70 °C | **−5 °C** | ±0.2–0.3 mm | Collector or gauges only (collector sees ≤ 40 °C intake air); **never boots** |
| PLA | ≈ 55 °C | −20 °C | – | Gauge only |

### 8.2 Parts, volumes, masses (analytic shell estimate ±15 %)

| Part | Qty | Bounding box (mm) | Volume (cm³) | MJF PA12 (g) | ASA (g) | PETG (g) | Print orientation (support-free) |
| :--- | :---: | :--- | ---: | ---: | ---: | ---: | :--- |
| Tail boot | 5 | 83.5 × 115.15 × 42.8 | 52 | 53 | 56 | 66 | Stub end down; plate flange underside 45° chamfered; sleeve walls rise from plate |
| Collector | 1 | 174 × 143 × 248.2 | 445 | 449 | 476 | 565 | Socket plate on bed, spigot up (Gate-1 bead prints clean); vanes vertical; shell lean ≤ 28°; funnels 45° |
| 4-card blank plug | 1 | 24 × 112 × 37 | 23 | 23 | 25 | 29 | Handle face down |
| Card test gauge | 1 | 9.6 × 115.15 × 42.8 | 8 | 8 | 9 | 10 | Plate down |
| **Set (5 boots + collector + plug)** | | | **728** | **737** | **781** | **924** | |

### 8.3 Price (planning estimates – confirm by uploading STEP at Gate 3)

| Route | Basis | Collector | 5 boots | Plug + gauge | Shipping | **Total** |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **JLC3DP MJF PA12** | ≈ $0.20–0.40 / cm³ | $90–180 | $52–105 | $6–12 | $20–35 | **≈ $170–330 (expect ≈ $230)** |
| JLC3DP SLS PA12 | ≈ $0.15–0.30 / cm³ | $70–135 | $40–80 | $5–10 | $20–35 | ≈ $135–260 |
| Craftcloud MJF (best bid) | ≈ $0.6–1.2 / cm³ | $270–535 | $155–310 | $15–30 | incl./≈ $15 | ≈ $450–890 |
| Xometry MJF | ≈ $1.0–2.0 / cm³ + minimums | $445–890 | $260–520 | $30–60 | incl. | ≈ $740–1,470 |
| **DIY FDM ASA (X1C/P1S enclosed)** | ≈ $25 / kg, +10 % purge | 0.52 kg | 0.31 kg | – | – | **≈ $22 filament, ≈ 45 h** |

Recommended sequence: print gauge in PETG/PLA (≈ $0.20) → fix parameters → one JLC3DP MJF order of 5 boots + collector + plug + spare boot.

### 8.4 Print tolerances

Sleeve inner +0.4/side with 0.5 ribs (−0.1 interference) · Ø3.4 screw holes · stub outer ±0.2 · socket inner +0.3/−0 · spigot OD 150.0 ± 0.3 (MJF shrink comp. per bureau) · min wall 1.6 (vanes), 1.8 (boots), 2.5 (collector), 4.0 (spigot) · MJF powder escape: sockets and spigot are fully open, no trapped cavities.

---

## 9. 4-Card Blanking Plug, Test Gauges & `cad_exports/`

### 9.1 4-card blanking plug
Stub replica: L-outer identical to the boot stub, length 18 (seated `X 53…71`), 3.0 mm closed end at `X = 71` (inside socket), same ridges/foam band, T-handle 60 × 15 × 3 on the outer face. Fits **any** socket. Held by foam friction (≈ 11 N) against 1.1 N internal pressure. With socket 1, 3 or 5 plugged the four live cards stay within **±1.4 %** at 180 CFM (§7.3).

### 9.2 Dedicated 4-card variant
`card_count = 4` regenerates collector width (`4·P + 48.2` → 198.2 mm), sockets at ±25 / ±75, 4 equal-area strips (boundaries 0, ±28.68). ±0.12 %.

### 9.3 $2 1-card test-fit gauge (print before anything else)
Boot card interface only: sleeve 8 mm long (same ribs) + 1.6 mm plate with the exact L-aperture, EPS notch (lip at Z 16.8), H1–H3 Ø3.4 holes, limiter bosses, plus **vernier tick combs** (0.4 mm ribs every 1.0 mm, every 5th long) along all four aperture edges on the `+X` face so the real lip/window position can be read through the aperture. Checks:
* V1 sleeve slides on with light force, no rock (envelope 111.15 × 38.8);
* V2/V3 window edges vs aperture via vernier (record offsets → CAD params);
* V4 M3 vs M2.5 thread in H1–H3, screw draws plate flat;
* V5 plug inserts, latch presses with fingertip, plug withdraws with gauge in place;
* V6 notch lip (Z 16.8) clears plug top; **V7** EPS header face X vs tail face with caliper depth rod (`eps_dx`).
Volume ≈ 8 cm³ ≈ $0.20 PETG / ≈ $2 MJF.

**Slip-joint coupon (≈ $0.40):** 20 mm stub ring + 25 mm socket ring → verify foam compression and docking force before the full collector.

### 9.4 `cad_exports/` requirements (Gate 3)
`boot_v100_tail.step/.stl` · `gasket_v100_tail.dxf/.stl` (soft) · `collector_5card.step/.stl` · `collector_4card.step/.stl` · `blank_plug.step/.stl` · `gauge_card_fit.step/.stl` · `coupon_slip_joint.step/.stl` · `eps_latch_hook.stl` · `assembly_5card.step` (with `build_v100_tail_dummy_with_eps_cable()` ×5). Parameters: `P_gpu, card_count, eps_dx, slip_gap=3.3, foam_t=4.8, boot_wall=1.8, collector_wall=2.5, vane_t=1.6, L_runner=100, spigot_depth=0`.

---

## 10. Assembly & Service Procedure

1. Frame: set cards at `P = 50.0` with the printed pitch jig; crossbar top (with 3 mm EPDM) at rig `Y = −14.0`, centred `X = 84`.
2. Stick gaskets on boots; wrap foam bands on stubs.
3. Push each boot onto its card tail (sleeve), insert 3 × M3×8 through the stub mouth with a 2.5 mm ball-end key, snug until limiters touch (≈ 0.5 N·m).
4. Plug the 5 EPS cables (multimeter-verified per Gate 1), route each up its slot; comb-clip above `Y = 135`.
5. Clamp the flex-duct core onto the spigot landing; tape the jacket to the shoulder.
6. Slide the collector `−X` along the crossbar until the face meets the stub witness grooves (`X = 56.0`); tighten 2 × M5.
7. **Service, single EPS:** in place via the slot. **Service, card swap:** loosen/remove 2 × M5, slide collector back ≥ 20 mm, remove boot screws, pull boot; reverse.

---

## 11. Open Items for Round 2 / Gate 3

1. Literal tunnel exception at `X ∈ [0, 4.5]` (§6) – needs coordinator acceptance.
2. Foam CLD grade: confirm a *soft* 4.8 mm closed-cell tape (docking force).
3. Pricing: replace estimates with instant quotes from STEP.
4. Optional Gate-4 CFD of the vaned collector to confirm S-bend K values.

---

## Agreed Gate 2 Championship Spec

> **Status:** Merged from `concept_carbon.md` and this document, after board posts #11 (coordinator ruling), #12–#15, plus the two Fable amendments marked **[F-A1]/[F-A2]**. **This section supersedes §3–§5 above** wherever they differ. The Round-1 sections above are kept as the trade record. Coordinates are the Gate-1 card-local frame; rig `Z_rig = 0` at the card-3 mid-plane (`z_local = 19.4`).

### CS-0 Architecture
2-part: **5× V100 Tail Boot** (card-mounted) + **1× 5-port vaned collector** (frame-mounted on 2020 gantry). They are joined by 5 convex foam-sealed slip joints. MJF PA12 is primary (JLC3DP, ≈ $230–250 delivered); enclosed-FDM ASA is the DIY route (≈ $22). PETG is barred from boots. Every boot solid satisfies **0 < Z < 38.8**.

### CS-1 Tail Boot – card end (×5)
| Feature | Locked value |
| :--- | :--- |
| Internal fin-window spigot (mandatory, #11) | `X −3.0…0.0`, wall 1.6, **0.45 mm/side** clearance, 0.6 × 45° lead-in. Outer `Y 1.95…110.15`, `Z 11.25…36.05`. EPS notch `Y 65.0…92.0` up to **`Z_out 17.0`**. Aperture ≈ **2,042 mm²**. CAD param `spigot_clr` (gauge-tuned 0.3/0.45/0.8). |
| Face gasket | 2.0 mm soft closed-cell EPDM picture frame, compressed to **1.5 mm** (`X 0…1.5`), cut-out for EPS notch, Ø8 holes at H1–H3 |
| End plate | `X 1.5…5.0` (3.5 thick), 45° gussets; **Ø6.5 × 1.5 compression-limiter bosses** at H1–H3 |
| Screws | 3× **ISO 7380 M3×8** (M2.5×8 if gauge V4 says so) through **Ø4.4** holes (±0.7 float) at H1 (5.18, 8.98), H2 (27.33, 8.80), H3 (49.43, 8.82). Straight external 2.0 mm hex-key line at `Z 8.9` under the boot floor. **[F-A1]** No DIN 125 washers (a Ø7.0 washer reaches Z 12.4 and would hit the floor). Lower boot floor outer **`Z ≥ 12.2`** for `X ≥ 5.0` (head top at Z 11.75, +0.45 margin). |
| Y-cradles | Top & bottom lips 1.6 thick, `X −8.0…+1.5`, at `Y −2.0…−0.4` and `111.55…113.15`, restricted to `Z 12.0…36.0`. **[F-A2]** **0.6 mm/side clearance, no crush ribs**: they act as lead-in/anti-rock guides, and the spigot is the single locator, so the two can't over-constrain when window and envelope differ. |
| `+Y` pocket feed & seal (#11 pt 2) | Rigid spigot feeds/seals `Y 92.0…110.15` down to `Z 11.25` for `X −3…+3.5`, then a 40° ramp reaches floor **`Z_out 20.2` by `X = 13.5`**. EPS bridge ramps from `Z_out 17.0` to `20.2` over `X 4.5…9.5`. **No foam inside the card.** Optional 1.5 mm soft EPDM strip under the bridge lip. |

### CS-2 Tail Boot – duct & stub
| Feature | Locked value |
| :--- | :--- |
| L-duct `X 13.5…55.5`, wall 1.8 | Lower lobe `Y 1.95…63.8 × Z_out 12.2…38.0` **[F-A1 floor]**; upper lobe `Y 63.8…110.15 × Z_out 20.2…38.0` |
| Loft | `X 55.5…63.0` (entirely past the X = 55 keep-out plane), C1 tangent |
| Convex stub | `X 63.0…78.0`, OD **102.0 (Y) × 27.6 (Z)**, R7, wall 2.0 → ID 98.0 × 23.6 R5, **A = 2,291 mm²**. Centre `Y 55.0`, `Z_local 24.0` (stub `Z 10.2…37.8`) |
| Foam band | **4.8 × 9.5 mm** soft closed-cell EPDM PSA tape on stub, `X 65.0…74.5`, between 0.8 mm ridges at `X 64…65` and `74.5…75.5` (boot `Z_max 38.6`) |
| Witness groove | 0.5 × 0.5 at `X 60.0` (= collector face at nominal engagement) |

### CS-3 Slip joint
Socket bore **108.0 × 33.6 R10** (3.0 mm radial gap → **37.5 %** nominal foam compression, 17–58 % at ±1 mm), 18.0 deep (`X 60…78`), 3 × 30° lead-in. Socket walls 2.5 (outer Z 38.6, valid at P = 40.64…60). Float: ±4 axial, ±1.5 radial. Docking ≈ 10–12 N per stub, zero load at rest.

### CS-4 Collector (×1)
| Feature | Locked value |
| :--- | :--- |
| 6" spigot (Gate 1) | OD 150.0 ± 0.3, ID 142.0, L 50.0 (`X 177…227`), 5.0 lead-in, Ø153.0 bead (45° ramps) at 12.0 from tip, 35.0 landing, R3 root. Axis **`Y_c 63.0`, `Z_rig +4.6`** (port centre-line) |
| Vanes | 4 × **t 2.0**, R1.0 LE, cosine S-curve `X 175 → 105`. LE at ±11.4 / ±35.1, TE at ±25.0 / ±75.0 (port-relative) |
| Equalization chamber | **25.0 mm** shared, `X 105 → 80` |
| Port bellmouths | R8 with 40° V-saddles between ports, `X 80 → 78` |
| Shell | wall 2.5. Width **4·P + 38.6 = 238.6 mm** at P = 50 |
| Gantry feet | 2 at **`Z_rig ±80.0`**, bottom face **`Y −12.0`** (coplanar with spigot bottom), 6 mm pads, 45° gussets, **M5 slot 5.5 × 16.0** along X; ISO 7380 M5×10 + T-nut; 3 mm EPDM strip on crossbar |
| Envelope | ≈ 166 (X) × 153 (Y) × 238.6 (Z) mm. Fits 256³ bed with 8 mm brim. Printed sockets-down, support-free |

### CS-5 Performance (two independent network models)
| Case | Carbon model | Fable model (conservative, no area-bias credit) |
| :--- | :---: | :---: |
| 5-card 225 CFM, uniform | ±0.24 % | ±0.84 % |
| 5-card, inlet skew ±15 / ±20 / ±25 % | – / ±1.37 % / – | ±1.86 % / – / ±2.60 % |
| 4-card 180 CFM, any socket capped | ±0.45–0.47 % | ≤ ±1.10 % |
| Dedicated `card_count = 4` | – | ±0.16 % |
| Stage (c) manifold + tail loss | 43.6 Pa | 61.1 Pa (keeps Gate-1 K_eps 0.65) |
| System ΔP @ 225 CFM | 254 Pa | 268 Pa (Gate-1 budget 270) |

Install rule: the last flex bend lies in the vertical plane, so skew runs parallel to the vanes.

### CS-6 Keep-out verification (for Gate 4)
Zero boolean volume against all 5 Gate-1 `keepout_solids_XYZ`, at both `ΔX = 0` and `ΔX = +5 mm` (Carbon CadQuery check, `.scratch_metrology/championship_verify.py`; Fable AABB check). The collector starts at `X 60.0`. A 31 mm open-topped EPS finger/cable slot is kept per card.

### CS-7 Accessories & exports
* **4-card blank plug:** stub replica (102 × 27.6 R7, 16 deep, same foam band). Closed end, 3.0 flange stop, pull tab with Ø5 lanyard hole. Fits any socket.
* **`card_count = 4` collector** export.
* **$2 test-fit gauge** (print first): spigot ring at 0.3/0.45/0.8 offsets, plus a 1.6 plate with vernier combs on the aperture edges. Also Ø3.2 H1–H3 pin holes, EPS sight notches, a 6.5 mm fin-depth probe tongue and a header-face X check.
* **$0.40 slip-joint coupon**; **$0.10 EPS latch hook**.
* `cad_exports/`: boot, gasket (DXF + soft STL), collector ×2 (5/4), blank plug, gauge, coupon, latch hook, full assembly with 5× `build_v100_tail_dummy_with_eps_cable()`.
* Parameters: `P_gpu 40.64–60`, `card_count`, `eps_dx`, `spigot_clr`, `slip_gap 3.0`, `foam_t 4.8`.
