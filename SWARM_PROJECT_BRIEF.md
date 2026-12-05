# Multi-Model Swarm Charter & Engineering Brief: 5× NVIDIA Tesla V100 Quiet Cooling System

> **IMPORTANT FOR ALL AGENTS:** Do **NOT** copy or reuse anything from `archive_v1/` (an archived flawed prototype that mislocated the V100 EPS-12V plug). Start 100% fresh from the physical hardware photos in `reference_images/` and verified online V100 shroud models.

---

## 1. Mission & Non-Negotiable Build Goals

Design a **100% physically buildable, quiet, cost-effective forced-air cooling system**—from the inline blower intake all the way into the recessed tail openings of **five passive NVIDIA Tesla V100 PCIe 32 GB GPUs**—with parametric **CadQuery** CAD source, verified **STEP + STL** files, commercial **Bill of Materials (BOM)** with exact part numbers/sizes, **PSU & PWM wiring diagrams**, and an **interactive 3D assembly viewer**.

**Core Priorities:**
1. **Adequate Cooling in Warm Indoor Ambient (25–30 °C):** Keep GPU die (<83 °C limit) and HBM2 memory (<85 °C limit) comfortably cool (~65–74 °C under load) across all 5 cards.
2. **QUIET Operation:** Inline EC blower + dedicated inline acoustic silencer/muffler + insulated flex duct + smooth low-loss transitions + automated GPU/HBM2 temperature PWM control.
3. **Simple, Cheap, & Ready-to-Build:** Every physical joint from blower → coupler → silencer → reducer(s) → duct → manifold → V100 tail insertion must have verified real-world inner/outer diameters, clamps/seals, mounting support, and clear assembly kinematics.

---

## 2. Locked Hardware Stack & Reference Photos (Inspect First!)

Every agent **MUST** inspect the three reference images in `reference_images/` via `read_file` before proposing geometry or wiring:

1. **GPUs (`5× NVIDIA Tesla V100 PCIe 32 GB`, bare tail ends — no OEM server extender brackets):**
   * **Photo:** `reference_images/v100_tail_plug_and_recess.jpg`
   * **Dimensions (Official NVIDIA `PB-08744-001` & PCI-SIG CEM):** `111.15 mm` height (PCIe edge `Y = 0` to gold `NVIDIA`/`V100` top spine `Y = 111.15 mm`), `266.7 mm` length, dual-slot bare passive body (`~38.8 mm` thick; nominal 2-slot pitch `40.64 mm`).
   * **Critical Tail-End Geometry (Visible in `v100_tail_plug_and_recess.jpg`):**
     * The black aluminum heatsink fin stack is **recessed inside** the outer black shroud lip, forming an L-shaped/stepped internal pocket.
     * The rear-facing **CPU 8-pin (EPS-12V) power receptacle** (standard Molex Mini-Fit Jr. 2×4, `4.2 mm` pitch) sits **inboard ~20–42 mm down from the top (`V100` / gold `NVIDIA`) spine**, flush along the **PCB/backplate side** (~12–13 mm wide), and **protrudes ~12 mm straight out the East tail face**!
     * Factory **M3 threaded mounting holes** are visible on the rear metal frame around the fin opening.
   * **Required Card Connection:** Outlets must **insert INTO the recessed tail end of each V100** around the protruding EPS-12V socket (copying the proven card-interface contour & M3/clip geometry from existing openly licensed online V100 / P100 / P40 3D-printable shrouds on Printables, Thingiverse, or GrabCAD—never invent coordinates without cross-checking!).
2. **Motherboard, CPU, & RAM (Bottom Level):**
   * **TYAN Tomcat HX S8030GM2NE** ATX Server Motherboard: **5 native PCIe Gen 4.0 x16 slots** (`PCIE#1`–`PCIE#5`), **6× 4-pin PWM fan headers**, AST2500 IPMI / Linux `hwmon`.
   * **CPU / RAM:** AMD EPYC 7513 (200 W TDP) + 256 GB DDR4-2666 ECC.
3. **PCIe Risers (Owned):**
   * **Photo:** `reference_images/ezdiy_fab_30cm_straight_gen4_riser.jpg`
   * **5× EZDIY-FAB PCIe Gen 4 x16 Riser Cables, Straight (180°), 30 cm (300 mm):** Exit **straight downward** from the bottom of each GPU (~40 mm cable bend loop required beneath the PCIe goldfingers) and require keeping the 5 GPUs clustered reasonably close to center over the ATX slot bank so 30 cm cables reach without strain.
4. **Chassis / Frame:**
   * Recommend a specific open-air GPU frame (such as a **Veddha V3C/V4C 6-GPU 2020 T-slot aluminum frame**, used or new) that gives open underside clearance for the 180° straight risers, continuous T-slot card spacing adjustment, and a rock-solid way to support the manifold/duct weight so it never pulls on the GPUs.
5. **Power Supply (Owned):**
   * **Photo:** `reference_images/bequiet_straight_power_12_1500w_ports.jpg`
   * **be quiet! Straight Power 12 1500W ATX 3.1 PCIe 5.0 80+ Platinum:** Modular panel has `1× MB`, `2× P8` (needed by TYAN motherboard), `2× PCIe` (4× 6+2-pin PCIe plugs total), and `2× PCIe 5.0 12V-2x6 (600W each)`.
   * **Critical Electrical Rule:** V100 uses **CPU 8-pin EPS-12V** polarity (opposite of GPU PCIe 8-pin!). Provide an exact, overload-free cable & adapter BOM mapping all 5 V100s + TYAN dual-EPS safely across the `PCIe` and `12V-2x6` ports.

---

## 3. End-to-End Air Path Requirements (No Gaps Allowed)

Design and verify every single stage of the physical air path:
1. **Inline Blower:** Quiet, high-static-pressure EC inline blower (evaluate **6-inch** e.g. AC Infinity CLOUDLINE PRO S6 / TerraBloom ECMF-150 vs. **8-inch** e.g. CLOUDLINE PRO S8 running at lower RPM through an 8"→6" reducer for maximum quietness vs. cost).
2. **Inline Silencer / Muffler:** Real off-the-shelf acoustic duct silencer (e.g., AC Infinity `AC-SLN6` / `AC-SLN8`, TerraBloom, Vivosun, or Phresh inline muffler)—document exact length, OD/ID collar type (male vs. female crimped), pressure loss, and dBA reduction.
3. **Couplers, Reducers & Acoustic Flex Duct:** Specify exact rubber couplers, worm-gear clamps, sheet-metal or 3D-printed tapered reducers (if stepping 8"→6" or 6"→manifold throat), and short insulated acoustic flex duct section so male-to-male spigots never clash and blower vibration is isolated from the GPU frame.
4. **Manifold + V100 Tail Insertion Interface:**
   * Evaluate **Monolithic 1-Piece Insertion Manifold** vs. **2-Part System (5 individual precision V100 tail-insert shroud adapters bolted/clipped into each card around its EPS-12V plug + 1 slip-on gasketed 5-port collector manifold)**. Pick whichever gives the cleanest, easiest, leak-free real-world assembly around 5 plugged-in EPS-12V power cables!
   * Equalize flow across all 5 GPUs (within ±3–5%), with smooth bends, no sharp steps, and an optional cap/plug for running 4 cards (plus `card_count = 4` and `card_count = 5` STEP/STL exports).

---

## 4. Multi-Model `/swarm` Team Structure & 4-Gate Workflow

**Coordinator Instructions:**
1. Immediately run `swarm{action:"models", all:true}` to inspect all available models on this account.
2. Staff the team below by pinning workers across **Gemini Carbon** and **Fable 5.2** (or the newest available Fable / non-Gemini frontier model listed by `models`) so two distinct frontier model families cross-check every geometric and physical assumption.
3. Enforce **strict file ownership** (no two workers editing the same file) and the **4 sequential verification gates** below:

### Gate 1: Metrology & Upstream Duct-Train Lock (Parallel)
* **`shroud-metrology` (Pin to Fable 5.2 / newest available second model):**
  * *Owns:* `specs/v100_tail_interface.json`, `specs/v100_tail_overlay.png`
  * *Task:* Research open-source Tesla V100 / P100 / P40 fan shroud CAD/STL models online (via `browser` / web search) AND perform calibrated pixel-to-mm photogrammetry on `reference_images/v100_tail_plug_and_recess.jpg` (anchored to `111.15 × 38.8 mm` PCI-SIG tail frame + `18.6 × 10.2 mm` Molex Mini-Fit Jr. 2×4 EPS-12V receptacle). Output exact 2D coordinates of the recessed fin-insertion spigot contour, shroud wall thickness, M3 screw hole centers, and EPS-12V plug + latch + 16AWG cable bend keep-out zone, overlaid directly on the photo to prove alignment.
* **`duct-systems` (Pin to Gemini Carbon):**
  * *Owns:* `specs/duct_train_and_electrical_bom.md`
  * *Task:* Design the complete physical air train (**Blower → Coupler → Silencer/Muffler → Reducers/Flex → Manifold Spigot**), compare 6" vs. 8"→6" acoustics/cost/static-pressure curves, specify frame mounting, map the `be quiet! Straight Power 12 1500W` cables, and specify TYAN S8030GM2NE Linux GPU/HBM2 PWM fan control.

### Gate 2: Cross-Model Manifold Architecture Duel & Convergence (Parallel → Debate)
* **`architect-carbon` (Gemini Carbon)** vs. **`architect-fable` (Fable 5.2):**
  * *Owns:* `specs/concept_carbon.md` and `specs/concept_fable.md`
  * *Task:* Using Gate 1's locked tail-insertion coordinates and upstream collar OD, independently engineer the complete manifold + card-insertion assembly (explicitly comparing monolithic 5-spigot insertion vs. 5 individual V100 tail-insert adapters + 1 collector header for real-world cable/screw accessibility, flow equalization, print volume/cost on JLC3DP/Craftcloud/Xometry, and MJF PA12 vs. SLS/ASA/PETG material selection). Both architects review each other's proposal on the board and agree on the single best-to-build Championship Spec.

### Gate 3: Parametric CadQuery CAD, Full-Train Renders & Interactive 3D Viewer
* **`cad-builder` (Gemini Carbon, `workspace:"share"`):**
  * *Owns:* `cad/v100_cooling_system.py`, `cad_exports/*` (`STEP` + `STL` for `card_count = 5`, `card_count = 4`, individual tail adapter if 2-part, blanking cap, and $2 1-card test-fit gauge), `renders/*`, `fan_control/*`, and an interactive **3D WebGL Viewer** showing the V100 cards (with accurate tail recess + protruding EPS-12V plugs + cables) mated to the manifold and upstream reducer/silencer/blower train.
  * *Mandatory Reference Solid:* Must also build an accurate `build_v100_tail_dummy_with_eps_cable()` solid in CadQuery from Gate 1's coordinates for automated interference testing!

### Gate 4: Adversarial Red-Team Interference & Buildability Audit
* **`red-team-qa` (Pin to Fable 5.2):**
  * *Owns:* `specs/qa_audit_report.md` (edits zero CAD files; sends any bugs back to `@cad-builder`)
  * *Task:*
    1. Run automated **3D Boolean Collision Checks** in Python: `assembly.intersect(v100_dummy_with_plugged_eps_cable).Volume() == 0.0`, plus verify all STEP solids `isValid() == True` and all STL meshes `is_watertight == True`.
    2. Visually inspect all orthographic cross-section PNGs against `reference_images/v100_tail_plug_and_recess.jpg` via `read_file`.
    3. Verify every commercial duct/silencer/reducer/coupler OD/ID interface so nothing fails on build day, and compile the final Master Build Guide & Pre-Order Caliper Checklist.
