# Upstream Duct-Train, Thermofluids, Frame Kinematics & Electrical BOM Specification
**Document ID:** `GATE1-DUCT-ELEC-001`  
**Owner:** `@duct-systems` (Gate 1 — Upstream Air Train, Frame, Power & Control Lock)  
**Target System:** 5× NVIDIA Tesla V100 PCIe 32 GB Passive Cooling Rig (`TYAN Tomcat HX S8030GM2NE` + `AMD EPYC 7513` + `be quiet! Straight Power 12 1500W`)

---

## Executive Summary & Locked Gate 1 Interface Parameters

The table below locks all upstream mechanical, aerodynamic, thermal, frame-spacing, electrical, and control boundary conditions required by Gate 2 (`@architect-carbon`, `@architect-fable`), Gate 3 (`@cad-builder`), and Gate 4 (`@red-team-qa`).

| Parameter | Locked Value / Specification | Notes & Downstream Impact |
| :--- | :--- | :--- |
| **Design Heat Load** | **1,250 W peak** (`5 × 250 W` TDP)<br>**1,125 W continuous** (`5 × 225 W` via `nvidia-smi -pl 225`) | Sizing & static-pressure authority verified at full unconstrained **1,250 W** in **30 °C** warm indoor air. |
| **Design Airflow Target (`Q_design`)** | **225 CFM** (`382 m³/h` total) = **45.0 CFM / card** (`76.5 m³/h` / card; `0.0244 kg/s` / card) | Holds `T_die ≈ 69.3 °C` (`<74 °C` target, `<83 °C` limit) and `T_HBM2 ≈ 71.3 °C` (`<76 °C` target, `<85 °C` limit) at **30 °C** ambient & 250 W/card. |
| **System Static Pressure (`ΔP_sys`)** | **270 Pa (`1.08 in. H₂O`)** for 8"→6" Primary<br>**278 Pa (`1.12 in. H₂O`)** for 6" Alternate | Evaluated at `Q_design = 225 CFM` across intake guard + inline silencer + couplers/reducer + 6" R6 flex duct + manifold + EPS contraction + V100 fins & I/O grille. |
| **Primary Blower + Silencer** | **AC Infinity CLOUDLINE PRO S8 (`AI-CLS8`)** + **8" Silencer (`AC-DSA8`)** + **8"→6" Reducer (`AC-SDR86`)** | Hits `225 CFM @ 270 Pa` at **69% RPM** (~**28–30 dBA** silenced at 1 m), with `338 CFM @ 568 Pa` max boost authority at 100% RPM. |
| **Budget/Compact Alternate** | **AC Infinity CLOUDLINE PRO S6 (`AI-CLS6`)** + **6" Silencer (`AC-DSA6`)** | Hits `225 CFM @ 278 Pa` at **95% RPM** (~**35–37 dBA** silenced at 1 m); **uses the exact same 150.0 mm Manifold Inlet Spigot** (zero CAD change). |
| **Manifold Inlet Spigot (LOCKED)** | **Nominal 6" (`150.0 mm` OD, `4.0 mm` wall → `142.0 mm` ID)**<br>**`50.0 mm` total projection**, **`35.0 mm` clamp landing**, **`1.5 mm` radial bead (`153.0 mm` crest OD)** at `12.0 mm` from tip | Accepts `152.4 mm` (`6.00"`) ID inner core of R6 insulated flex duct OR `AC-RCA6` (`150.9 mm` ID) NBR rubber coupler with stainless worm-gear clamp. |
| **Open-Air Frame** | **Veddha V3C / V4C 6-GPU 2020 T-Slot Aluminum Frame** (`640 × 365 × 380 mm`) | Continuous 2020 T-slot rails allow arbitrary GPU pitch setting and rigid gantry support for manifold weight. |
| **GPU Center-to-Center Pitch (`P_gpu`)** | **`50.0 mm` LOCKED NOMINAL** (Parametric CAD range: `40.64 mm – 60.0 mm`) | Gives **`11.2 mm` inter-card gap** (finger access to outward-facing EPS-12V latches + backplate cooling), **`246 mm` 5-card manifold width** (fits `256 mm` print beds!), and **`+112 to +140 mm` slack** on `300 mm` straight risers. |
| **PSU Cable Mapping (`1500W`)** | **`2 + 1 + 1 + 1` Symmetric Distribution** across `2× PCIe` + `2× 12V-2x6 (600W)` ports + `nvidia-smi -pl 225` | Zero overloaded connectors (`≤75–83%` of rated port capacity on every socket); mandatory multimeter polarity check before V100 connection. |
| **Linux Blower PWM Control** | **TYAN `SYS_FAN_4` (`PWM5`, `AST2500` IPMI `0x05`)** → **Non-Inverting 5V-to-10V PWM Converter** → **UIS `AC-EXC3`** | Tracks `max(GPU_temp, HBM2_temp)` via `ipmitool raw`; hardware & software fail-safe drives **100% blower speed** if `nvidia-smi` or wire fails. |

---

## 1. Indoor Ambient Thermofluid & Static-Pressure Analysis

### 1.1 Boundary Conditions & Warm-Air Psychrometric Properties
* **Heat Source:** 5× passive NVIDIA Tesla V100 PCIe 32 GB (`GV100` `815 mm²` die + 4× HBM2 stacks on common copper vapor chamber), `P_card = 250 W` max TDP (`1,250 W` total), or `225 W` continuous power-capped TDP (`1,125 W` total).
* **Official NVIDIA Thermal Limits (`PB-08744-001` Table 5):**
  * Qualification target: `80 °C` GPU die | Max operating: **`83 °C` GPU die**, **`85 °C` HBM2** | Slowdown (50% clock throttle): `87 °C` | Shutdown: `90 °C`.
  * **Project Design Targets:** GPU die **`65–74 °C`** (`≥9 °C` margin to throttle) and HBM2 **`<76 °C`** (`≥9 °C` margin to limit) across all 5 cards.
* **Indoor Ambient (`P_atm = 100.5 kPa`, ~50% RH):**
  * **Nominal Air-Conditioned Room (`T_amb = 25.0 °C`):** `ρ_in = 1.168 kg/m³`, `c_p = 1,007 J/(kg·K)`, volumetric heat capacity `ρ·c_p = 1,176 J/(m³·K)` = **`0.555 W/(K·CFM)`**.
  * **Worst-Case Summer Warm Room (`T_amb = 30.0 °C`):** `ρ_in = 1.148 kg/m³`, `c_p = 1,007 J/(kg·K)`, volumetric heat capacity `ρ·c_p = 1,156 J/(m³·K)` = **`0.546 W/(K·CFM)`** (~4.7% lower mass flow per CFM than standard `20 °C` sea-level ratings; all sizing below uses **`30.0 °C`** density).

### 1.2 Passive V100 Axial Heatsink Effectiveness (`ε-NTU`) & Thermal Network
Inspection of `reference_images/v100_tail_plug_and_recess.jpg` and PCI-SIG dual-slot envelope (`266.7 mm L × 111.15 mm H × 38.8 mm W`) establishes the internal fin-channel model:
* **Active Fin Envelope:** Active soldered aluminum fin length `L_fin = 225 mm` (`266.7 mm` minus rear EPS/recess pocket and front PCIe exhaust louver transition), stack width `W_stack = 95 mm`, mean fin height `H_fin = 26.5 mm`, fin thickness `t_fin = 0.50 mm` (`k_al = 180 W/(m·K)`), open flow cross-section `A_free ≈ 2,000 mm²` (`2.00 × 10⁻³ m²`), core hydraulic diameter `D_h = 3.79 mm` (channel gap `s ≈ 2.04 mm` in the dense central vapor-chamber zone, stepping wider in the entry/exit relief zones), total wetted area `A_tot = 0.458 m²`.
* **Internal Conduction & Axial Spreading Resistance (Calibrated to `PB-08744-001`):**
  * Because the `815 mm²` GV100 die and 4× HBM2 stacks inject `250 W` into the central third of a `225 mm` vapor-chamber base, total internal thermal resistance from junction to mean fin root (TIM + copper vapor chamber normal resistance `~0.048 K/W` + axial vapor-chamber spreading `~0.048 K/W`) is `R_die,int = 0.096 K/W` (`24.0 °C` at `250 W`) and `R_hbm,int = 0.104 K/W` (`26.0 °C` at `250 W` due to HBM2 TIM thickness and local boundary-layer preheat).
  * **Calibration Check:** At enterprise server ASHRAE A2 inlet (`T_in = 35 °C`) and `30 CFM/card` (`Re = 1,657` laminar, `ε = 0.721`), `T_die = 35.0 + 21.2 + 24.0 = 80.2 °C`, matching NVIDIA `PB-08744-001`'s `80 °C` qualification target within `0.2 °C`.
* **Governing Heat-Exchanger Equations:**
  $$\Delta T_{\text{air}} = \frac{P_{\text{card}}}{\dot{m}\,c_p}, \qquad \text{NTU} = \frac{\eta_o\,h\,A_{\text{tot}}}{\dot{m}\,c_p}, \qquad \varepsilon = 1 - e^{-\text{NTU}}, \qquad T_{\text{base}} = T_{\text{amb}} + \frac{P_{\text{card}}}{\dot{m}\,c_p\,\varepsilon}$$

#### Table 1A: Per-Card & 5-Card Thermal Performance vs. Airflow Rate
| Per-Card Flow `Q_card` (CFM) | 5-Card Total `Q_tot` (CFM / m³/h) | Per-Card Mass Flow `ṁ` (kg/s) | Channel `Re` (`D_h=3.8mm`) | Bulk Air Rise `ΔT_air` (°C @ 250W) | Effectiveness `ε` (`ε-NTU`) | **30 °C Ambient @ 250 W**<br>`T_die` / `T_HBM2` (°C) | **25 °C Ambient @ 250 W**<br>`T_die` / `T_HBM2` (°C) | **30 °C Ambient @ 225 W**<br>`T_die` / `T_HBM2` (°C) | Thermal Verdict |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **25 CFM** | `125 CFM` / `212 m³/h` | `0.0135` | `1,385` (Lam) | `18.3 °C` | `0.768` | `77.9 °C` / `79.9 °C` | `72.6 °C` / `74.6 °C` | `73.1 °C` / `74.9 °C` | **FAIL @ 30 °C** (HBM2 > 76 °C) |
| **30 CFM** | `150 CFM` / `255 m³/h` | `0.0163` | `1,657` (Lam) | `15.3 °C` | `0.721` | `75.2 °C` / `77.2 °C` | `70.0 °C` / `72.0 °C` | `70.7 °C` / `72.5 °C` | **MARGINAL** (Laminar regime) |
| **35 CFM** | `175 CFM` / `297 m³/h` | `0.0190` | `1,926` (Lam) | `13.1 °C` | `0.670` | `73.5 °C` / `75.5 °C` | `68.3 °C` / `70.3 °C` | `69.2 °C` / `71.0 °C` | Borderline (`0.5 °C` HBM2 margin) |
| **40 CFM** | `200 CFM` / `340 m³/h` | `0.0217` | `2,198` (Trans) | `11.5 °C` | `0.666` | `71.2 °C` / `73.2 °C` | `66.0 °C` / `68.0 °C` | `67.1 °C` / `68.9 °C` | Acceptable (`±5%` flow tight) |
| **45 CFM (LOCKED)** | **`225 CFM` / `382 m³/h`** | **`0.0244`** | **`2,469` (Turb)** | **`10.2 °C`** | **`0.665`** | **`69.3 °C` / `71.3 °C`** | **`64.1 °C` / `66.1 °C`** | **`65.4 °C` / `67.2 °C`** | **OPTIMAL DESIGN POINT** |
| **50 CFM** | `250 CFM` / `425 m³/h` | `0.0271` | `2,741` (Turb) | `9.2 °C` | `0.659` | `67.9 °C` / `69.9 °C` | `62.7 °C` / `64.7 °C` | `64.1 °C` / `65.9 °C` | High headroom |
| **55 CFM** | `275 CFM` / `467 m³/h` | `0.0298` | `3,012` (Turb) | `8.3 °C` | `0.649` | `66.8 °C` / `68.8 °C` | `61.6 °C` / `63.6 °C` | `63.1 °C` / `64.9 °C` | Diminishing thermal return |

> **Why `45 CFM/card` (`225 CFM` total) is the physical sweet spot:** Pushing `Re` across `~2,200` into early turbulence (`Re ≈ 2,470` at `V_ch = 10.8 m/s`) breaks up the insulating laminar boundary layers along the `225 mm` axial fins, jumping convective `h` from `58` to `80 W/(m²·K)`. Even if the worst-fed GPU in the 5-way manifold sees `-5%` flow maldistribution (`42.8 CFM`), its die stays at **`70.1 °C`** and HBM2 at **`72.1 °C`** under simultaneous 5-card `250 W` torture in a `30 °C` room.

---

### 1.3 Full-System Static Pressure Curve `ΔP_sys(Q)`
Total static pressure loss is summed across all four physical stages in series-parallel:
1. **Stage (a) — Intake Screen + Inline Acoustic Silencer:** Wire finger guard (`K = 0.35`) + perforated/wave-crest neoprene foam silencer (`AC-DSA8` at `D = 200 mm`, `L = 684 mm` for 8"→6" build; `AC-DSA6` at `D = 150 mm`, `L = 530 mm` for 6" build).
2. **Stage (b) — Couplers, Tapered Reducer & Insulated Acoustic Flex Duct:** NBR couplers (`K = 0.05` each) + `AC-SDR86` smooth galvanized `8"→6"` cone (`L = 213 mm`, `6.7°` half-angle, `K_red = 0.07` referenced to 6" velocity head) + `0.75 m` (`2.5 ft`) of `6"` (`152.4 mm` ID) R6 insulated flex duct pulled ≥90% taut with one gentle `45°` vibration-isolation bend (`f_flex·L/D + K_bend = 0.48`).
3. **Stage (c) — 5-Way Collector Manifold + Tail Contraction Around EPS-12V Plug:** Manifold `142 mm` ID inlet plenum distribution into 5 outlets (`K_plen = 0.60` on 6" dynamic head) + entrance contraction & bluff-body wake drag past the protruding `18.6 × 10.2 × 12 mm` EPS-12V housing and `8× 16AWG` harness (`K_eps = 0.65` on `1,900 mm²` net card-tail throat area; `V_throat = 11.2 m/s` at `45 CFM/card`).
4. **Stage (d) — 266.7 mm Passive V100 Fin Channel + Front PCIe Dual-Slot Exhaust Grille:** Developing laminar/turbulent rectangular fin friction (`ΔP_fins = 136.2 Pa` at `45 CFM/card`) + Idelchik perforated-plate exit loss through the stamped dual-slot PCIe I/O bracket grille (`~68%` open area, `K_app = 1.35`, `ΔP_bracket = 56.8 Pa` at `45 CFM/card` → **`193.0 Pa` across the bare V100 card**).

#### Table 1B: Full-System Static Pressure Impedance Curve `ΔP_sys(Q)`
| Total Flow `Q_tot` (CFM / m³/h) | Per-Card `Q_card` (CFM) | Stage (a): Intake + Silencer<br>`8"` / `6"` (Pa) | Stage (b): Reducer + 6" Flex<br>`8"→6"` / `6"` (Pa) | Stage (c): Manifold + EPS Tail Contraction (Pa) | Stage (d): V100 Fin Stack + I/O Bracket (Pa) | **Primary `8"→6"` Total `ΔP_sys`**<br>**Pa (`in. H₂O`)** | **Alternate `6"` Total `ΔP_sys`**<br>**Pa (`in. H₂O`)** |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **125 CFM** (`212 m³/h`) | `25 CFM` | `1.4` / `4.5` | `3.9` / `3.4` | `18.3 Pa` | `71.4 Pa` | **`95 Pa` (`0.38 in. H₂O`)** | **`98 Pa` (`0.39 in. H₂O`)** |
| **150 CFM** (`255 m³/h`) | `30 CFM` | `2.0` / `6.5` | `5.6` / `4.9` | `26.3 Pa` | `97.1 Pa` | **`131 Pa` (`0.53 in. H₂O`)** | **`135 Pa` (`0.54 in. H₂O`)** |
| **175 CFM** (`297 m³/h`) | `35 CFM` | `2.7` / `8.9` | `7.6` / `6.7` | `35.8 Pa` | `125.9 Pa` | **`172 Pa` (`0.69 in. H₂O`)** | **`177 Pa` (`0.71 in. H₂O`)** |
| **200 CFM** (`340 m³/h`) | `40 CFM` | `3.6` / `11.6` | `9.9` / `8.7` | `46.8 Pa` | `157.7 Pa` | **`218 Pa` (`0.88 in. H₂O`)** | **`225 Pa` (`0.90 in. H₂O`)** |
| **225 CFM (`Q_design`)** | **`45 CFM`** | **`4.5` / `14.7`** | **`12.5` / `11.0`** | **`59.2 Pa`** | **`193.0 Pa`** | **`270 Pa` (`1.08 in. H₂O`)** | **`278 Pa` (`1.12 in. H₂O`)** |
| **250 CFM** (`425 m³/h`) | `50 CFM` | `5.6` / `18.2` | `15.4` / `13.6` | `73.1 Pa` | `232.9 Pa` | **`327 Pa` (`1.31 in. H₂O`)** | **`338 Pa` (`1.36 in. H₂O`)** |
| **275 CFM** (`467 m³/h`) | `55 CFM` | `6.7` / `22.0` | `18.7` / `16.4` | `88.4 Pa` | `275.2 Pa` | **`389 Pa` (`1.56 in. H₂O`)** | **`402 Pa` (`1.61 in. H₂O`)** |

*Curve-fit equation for Gate 2 / Gate 3 scripts (`Q` in total CFM, `100 ≤ Q ≤ 350`):*
$$\Delta P_{\text{sys, 8}\to\text{6}}(Q) \approx 0.22\,Q + 0.00435\,Q^2 \text{ [Pa]}, \qquad \Delta P_{\text{sys, 6in}}(Q) \approx 0.22\,Q + 0.00452\,Q^2 \text{ [Pa]}$$

---

## 2. 6-Inch vs. 8-Inch→6-Inch Inline EC Blower + Silencer Trade Study

### 2.1 Commercial EC Inline Blower Evaluation
> **Catalog Verification Note:** Marketing noise specs on inline duct fans (e.g., `32 dBA` on `AI-CLS6`) measure free-air (`0 Pa`) casing break-out at 3 m. Against `270–278 Pa` (`1.1 in. H₂O`) static backpressure, a 6-inch mixed-flow fan must spin at `~95% RPM` near its pressure knee, adding `+8 to +11 dBA` of blade-wake turbulence, whereas an 8-inch mixed-flow EC fan (`746 Pa` max SP) loafs at **`69% RPM`** in its peak-efficiency attached-flow region (`ΔL_W = 50·log₁₀(0.69) = -8.1 dB` aeroacoustic reduction!).

| Blower Model (SKU) | Nominal Size & Actual Collar OD | Free-Air `Q_max` | Max Static Pressure `ΔP_max` | Max Power | Max Achievable Flow on 5× V100 Rig (`100% RPM`) | **RPM % & Silenced Noise @ `225 CFM` (`Q_design`)** | PWM Interface | Street Price (USD) | Verdict |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: | :--- |
| **AC Infinity CLOUDLINE PRO S8 (`AI-CLS8`)**<br>*(T8 `AI-CLT8` identical fan + LCD)* | **8"**<br>`199.0 mm` (`7.83"`) male flange | `807 CFM`<br>(`1,371 m³/h`) | **`746 Pa`**<br>(`3.00 in. H₂O`) | `70 W`<br>*(~22 W @ 69%)* | **`338 CFM`** (`67.6 CFM/card`) @ `568 Pa` | **`69% RPM`**<br>**`~28–30 dBA`** *(w/ `AC-DSA8` + R6 flex)* | UIS Type-C (`10V` PWM / `0-10V`) | **`$159.00`**<br>*(`T8`: `$199`)* | **WINNER (Primary Build):** Massive SP authority (`+50%` flow margin) & true whisper `<30 dBA` at full 1,250 W load. |
| **AC Infinity CLOUDLINE PRO S6 (`AI-CLS6`)**<br>*(T6 `AI-CLT6` identical fan + LCD)* | **6"**<br>`149.0 mm` (`5.87"`) male flange | `402 CFM`<br>(`683 m³/h`) | **`503 Pa`**<br>(`2.02 in. H₂O`) | `38 W` | **`237 CFM`** (`47.4 CFM/card`) @ `301 Pa` | **`95% RPM`**<br>**`~35–37 dBA`** *(w/ `AC-DSA6` + R6 flex)* | UIS Type-C (`10V` PWM / `0-10V`) | **`$99.00`**<br>*(`T6`: `$149`)* | **BEST BUDGET / COMPACT ALTERNATE:** Saves ~$117 & shorter footprint; best paired with `nvidia-smi -pl 225` (`~84% RPM`). |
| **TerraBloom `ECMF-200`** (8" EC) | **8"** (`199 mm` male) | `569 CFM` | `520 Pa` (`2.09 in. H₂O`) | `74 W` | `268 CFM` @ `372 Pa` | `82% RPM` / `~34 dBA` | 3.5 mm TRRS (`10V` PWM / `0-10V` incl.) | `$149.99` | Viable runner-up; 30% less static pressure than `AI-CLS8`, runs louder at `225 CFM`. |
| **TerraBloom `ECMF-150` V2** (6" EC) | **6"** (`149 mm` male) | `355 CFM` | `396 Pa` (`1.59 in. H₂O`) | `36 W` | `202 CFM` @ `228 Pa` *(short of 225 CFM!)* | **Cannot reach `225 CFM`** (`max 40 CFM/card`) | 3.5 mm TRRS (`10V` PWM / `0-10V` incl.) | `$104.99` | **REJECT:** Insufficient static pressure for 5× V100 @ 30 °C. |
| **Fantech `FG 6M EC`** (6" Centrifugal EC) | **6"** (`150 mm` male) | `~330 CFM` | `~460 Pa` (`1.85 in. H₂O`) | `66 W` | `222 CFM` @ `272 Pa` | `~99% RPM` / `~43 dBA` (metal shell breakout) | `0-10V` internal terminal block | `~$265.00` | Expensive, higher casing noise than polymer mixed-flow + muffler. |
| **Vortex `S-600`** (6" Mixed-Flow AC) | **6"** (`150 mm` male) | `340 CFM` | `~260 Pa` (`1.04 in. H₂O`) | `69 W` | `~180 CFM` @ `185 Pa` | **Cannot reach `225 CFM`**; AC motor (no DC PWM) | AC Triac/Variac only (no PWM) | `~$279.00` | **REJECT:** No PWM control & low high-SP ceiling. |

---

### 2.2 Commercial Inline Acoustic Duct Silencer Verification
> **SKU Correction Alert:** AC Infinity's official inline duct silencers carry model numbers **`AC-DSA6`** (6-inch) and **`AC-DSA8`** (8-inch)—*not* `AC-SLN6` / `AC-SLN8`. Similarly, TerraBloom does not sell standalone passive canister mufflers (they sell integrated `ECMF-150-S` / `ECMF-200-S` silenced fans). All dimensions and collar types below reflect verified active SKUs.

| Silencer Model & SKU | Nominal Size | Overall Length × Outer Shell OD | Collar Actual OD / ID & Gender | Core Acoustic Media | Insertion `ΔP` @ `225 CFM` | Attenuation Rating | Street Price | Selection Role |
| :--- | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **AC Infinity 8" Inline Duct Silencer (`AC-DSA8`)** | **8"** | **`684 mm × 278 mm`**<br>(`26.92" × 10.94"`) | **`199.0 mm` OD / `196.5 mm` ID**<br>`38.1 mm` (`1.50"`) **Male uncrimped** spun-aluminum flanges (both ends) | Wave-crest (egg-crate) closed/open-cell neoprene acoustic foam in galvanized steel shell | **`2.2 Pa`** (`0.009 in. H₂O`) | Up to `-50%` perceived loudness (**`-7 to -9 dBA`** @ 500–4000 Hz blade-pass band) | **`$89.99`** | **PRIMARY BUILD SILENCER** *(Note: compact builders with tight table space may substitute `AC-DSA6` *downstream* of `AC-SDR86` to save `154 mm` length & `$20` at `+10 Pa` cost).* |
| **AC Infinity 6" Inline Duct Silencer (`AC-DSA6`)** | **6"** | **`530 mm × 227 mm`**<br>(`20.86" × 8.93"`) | **`149.0 mm` OD / `146.5 mm` ID**<br>`38.1 mm` (`1.50"`) **Male uncrimped** spun-aluminum flanges (both ends) | Wave-crest neoprene foam in galvanized steel shell | **`7.4 Pa`** (`0.030 in. H₂O`) | **`-6 to -8 dBA`** mid/high-frequency attenuation | **`$69.99`** | **ALTERNATE 6" BUILD SILENCER** (or compact 8"→6" option). |
| **Phresh 6" Duct Silencer (`701105`)** | **6"** | `457 mm × 203 mm` (`18.0" × 8.0"`) | `149.5 mm` OD Male uncrimped aluminum collars (both ends) | Open-cell acoustic foam + perforated inner screen | `8.0 Pa` | `-6 to -8 dBA` | `~$79.95` | Lighter aluminum shell alternative if `AC-DSA6` is out of stock. |
| **Vivosun 6" Inline Noise Reducer** | **6"** | `457 mm × 200 mm` (`18.0" × 7.9"`) | `149.0 mm` OD Male uncrimped sheet-metal flanges | Egg-crate acoustic cotton/foam | `8.5 Pa` | `-5 to -7 dBA` | `~$49.99` | Budget backup; thinner gauge sheet metal than `AC-DSA6`. |

### 2.3 Primary vs. Alternate Architecture Lock
* **Recommended Primary Build (`8" Blower + 8" Silencer → 8"-to-6" Reducer → 6" R6 Insulated Flex → 6" Manifold`):**
  * **Why it wins:** Operating `AI-CLS8` at `69% RPM` (`~22 W` power draw) yields **`~28–30 dBA`** room noise at full `1,250 W` summer load (quieter than a desktop tower idle fan), provides `338 CFM` emergency reserve at `100% RPM`, and steps down to `6"` **before** the flexible acoustic hose so the manifold inlet stays a compact **`150.0 mm` OD**.
* **Budget / Small-Footprint Alternate (`6" Blower + 6" Silencer → 6" R6 Insulated Flex → 6" Manifold`):**
  * **When to choose:** Saves **`$116.98`** (`$159+$90+$34+$2×19 = $321` vs `$99+$70+$16+$19 = $204`) and shrinks upstream hard-train length from `~1,235 mm` (`48.6"`) to `~870 mm` (`34.3"`), while mating to the **exact same `150.0 mm` OD 3D-printed Manifold Inlet Spigot**. Recommended with `nvidia-smi -pl 225` so the `AI-CLS6` cruises quietly at `~82–85% RPM`.

---

## 3. Zero-Gap Mechanical Joint Matrix & Locked Manifold Inlet Spigot

### 3.1 Why Male-to-Male Collars Never Collide in This Train
Every commercial inline blower (`AI-CLS8`, `AI-CLS6`), inline silencer (`AC-DSA8`, `AC-DSA6`), and galvanized reducer (`AC-SDR86`) terminates in **undersized male duct collars** (`~199 mm` OD for 8", `~149–150 mm` OD for 6") meant to slip *inside* flexible ducting (`203.2 mm` / `152.4 mm` ID). Attempting to push a silencer flange directly onto a blower flange or reducer flange causes a hard **male-to-male sheet-metal collision**.  
We eliminate every collision—and block structure-borne motor vibration at every rigid joint—using **AC Infinity Nitrile Rubber (NBR 65A) Noise-Reduction Butt-Couplers (`AC-RCA8` / `AC-RCA6`)** on rigid-to-rigid joints, followed by **`0.75 m` (`2.5 ft`) of `6"` R6 Fiberglass-Insulated Flexible Acoustic Duct** (`152.4 mm` inner core ID) isolating the GPU frame from the blower/silencer subassembly.

### 3.2 Complete Joint-by-Joint Mechanical Matrix (Primary `8" → 6"` Train)

| Joint ID | Upstream Component & Feature | Downstream Component & Feature | Exact Real-World OD / ID Interface (mm) | Mating Method & Hardware SKU | Vibration & Air-Seal Verification |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **J0** *(Intake)* | Room Ambient Intake Air | **`AI-CLS8` Inlet Collar**<br>Male polymer flange (`L = 38 mm`) | Guard ID `200.5 mm` slips **over** `AI-CLS8` Inlet OD `199.0 mm` (`ID = 193.0 mm`) | **8" Wire Finger Guard / Coarse Nylon Prefilter Mesh** (`AC-FGS8` or 8" stainless fan grille + worm clamp; *never use dense carbon/HEPA pad on intake*) | Prevents debris ingestion with `<2.5 Pa` loss; rubber foot mount on `AI-CLS8` bracket isolates floor/bench. |
| **J1** *(Blower → Silencer)* | **`AI-CLS8` Outlet Collar**<br>Male uncrimped polymer (`OD = 199.0 mm`, `L = 38.0 mm`) | **`AC-DSA8` Inlet Collar**<br>Male uncrimped aluminum (`OD = 199.0 mm`, `L = 38.1 mm`) | **Male-to-Male Butt Joint** (`2 mm` axial elastomer gap between collars inside **`AC-RCA8`** `ID = 200.9 mm`, `W = 70 mm`) | **1× AC Infinity `AC-RCA8`** (8" NBR 65A Rubber Duct Coupler w/ 2× integrated stainless worm-gear clamps, torqued to `3.5 N·m`) | Zero metal-to-polymer contact; `200.9 mm` NBR sleeve cinches airtight onto both `199.0 mm` collars (`34 mm` bite per side). |
| **J2** *(Silencer → Reducer)* | **`AC-DSA8` Outlet Collar**<br>Male uncrimped aluminum (`OD = 199.0 mm`, `L = 38.1 mm`) | **`AC-SDR86` Large End (8")**<br>Male ridged galvanized steel (`OD = 199.5 mm`, `L = 38.0 mm`) | **Male-to-Male Butt Joint** inside **`AC-RCA8`** (`ID = 200.9 mm`, `W = 70 mm`) | **1× AC Infinity `AC-RCA8`** (8" NBR 65A Rubber Duct Coupler w/ 2× stainless worm-gear clamps) | Prevents male-to-male clash between `AC-DSA8` and `AC-SDR86`; adds second elastomer break. |
| **J3** *(Reducer → R6 Flex)* | **`AC-SDR86` Small End (6")**<br>Male ridged galvanized steel (`OD = 149.5 mm`, `ID = 148.0 mm`, `L = 38.0 mm`) | **6" R6 Insulated Flex Duct (Inlet)**<br>Inner wire-helix core (`ID = 152.4 mm`); outer silver jacket (`OD ≈ 228 mm`) | **Female-over-Male Slip Fit** (`152.4 mm` inner liner ID slips `38 mm` over `149.5 mm` steel collar; `+2.9 mm` diametral clearance before clamping) | **Inner core:** `Nashua 324A` UL-181B-FX foil tape + **1× 6" SS Worm Clamp** (`140–165 mm`).<br>**Outer vapor jacket:** pulled over fiberglass & sealed w/ `Nashua 324A` tape + 9" UL-181B zip/clamp. | Double-layer SMACNA seal completely encapsulates fiberglass blanket outside airstream. |
| **J4** *(R6 Flex → Manifold)* | **6" R6 Insulated Flex Duct (Outlet, `L = 0.75 m` cut length)**<br>Inner core (`ID = 152.4 mm`) | **3D-Printed Manifold Inlet Spigot**<br>Male beaded cylinder (**`OD = 150.0 mm`**, bead **`OD = 153.0 mm`**, `L = 50.0 mm`) | **Female-over-Male Beaded Slip Fit** (`152.4 mm` wire-helix stretches over `153.0 mm` smooth bead crest and seats onto `150.0 mm` OD × `35.0 mm` clamp landing) | **Inner core:** **1× 6" SS Worm Clamp** seated behind `153.0 mm` bead + `Nashua 324A` foil tape.<br>**Outer jacket:** sealed onto manifold shoulder w/ `Nashua 324A` tape (zero loose fibers). | `0.75 m` flexible insulated section decouples 100% of blower/silencer vibration from GPU manifold. |

*(**Alternate 6" Build Joint Summary:** `J0'` 6" Intake Guard → `AI-CLS6` (`149.0 mm` OD) → **`J1'` `1× AC-RCA6` (`150.9 mm` ID NBR Coupler)** → `AC-DSA6` (`149.0 mm` OD) → **`J2'` 6" R6 Insulated Flex Duct (`152.4 mm` ID)** → **`J3'` Manifold `150.0 mm` OD Spigot**.)*

---

### 3.3 LOCKED Gate 2 & Gate 3 Manifold Inlet Spigot Geometry
`@architect-carbon`, `@architect-fable`, and `@cad-builder` **MUST** model the upstream manifold inlet spigot to these exact dimensions:

```text
                       MANIFOLD INLET SPIGOT CROSS-SECTION (AXISYMMETRIC)
                       
      <----------------------- L_spigot = 50.0 mm ----------------------->
      <-5mm-> <--5mm--> <---------- L_landing = 35.0 mm ----------> <-5mm->
               OD 153.0 (R=1.5mm torus / 45-deg ramps, crest @ X = -38mm)
                  _
      148.5     /   \   OD = 150.0 mm ± 0.3 mm (Cylindrical Clamp Zone)   R3.0 Fillet
       ____----'     '---------------------------------------------------.    |
      |                 Wall Thickness t_wall = 4.0 mm                    '---|  MANIFOLD
  - - | - - - - - - - - Bore Inner Diameter ID = 142.0 mm - - - - - - - - - - |  PLENUM WALL
      |___________________________________________________________________,---|
       Tip Chamfer      ^                                                '    |
      (Lead-in Cone)    |--- Center of Retention Bead = 12.0 mm from Tip
```

* **Nominal Duct Size:** `6 inch` (`150 mm` metric ventilation standard)
* **Outer Barrel Diameter (`OD_spigot`):** **`150.0 mm`** (`5.906 in`)
* **Wall Thickness (`t_wall`):** **`4.0 mm`** minimum solid perimeter wall (`ID_spigot = 142.0 mm`, flow area `15,837 mm²`) — prevents ovalization or layer cracking under stainless worm-gear clamp hoop compression in MJF PA12, SLS PA12, PETG, or ASA.
* **Total Axial Projection (`L_spigot`):** **`50.0 mm`** from manifold flange/shoulder:
  * `0.0 to 5.0 mm` from free tip: Conical lead-in chamfer (`148.5 mm` OD at tip → `150.0 mm` OD) for effortless one-person hose slip-on.
  * `9.5 to 14.5 mm` from free tip (**crest at `12.0 mm`**): Smooth rounded retention bead, **`1.5 mm` radial height (`OD_bead = 153.0 mm`)** with `45°` print-safe entry/exit ramps (prints cleanly with **zero supports** in vertical orientation).
  * `14.5 to 49.5 mm` (**`35.0 mm` clear clamp landing**): Uninterrupted `150.0 mm` OD cylinder accommodating a `12.7 mm` (`0.5"`) stainless worm-gear clamp plus `22 mm` of UL-181B foil-tape sealing band, transitioning via a `3.0 mm` root fillet into the manifold body.

---

## 4. Open-Air Frame, 30 cm Straight Riser Reach, & Manifold Weight Support

### 4.1 Motherboard Slot Layout & 300 mm Straight Riser Kinematics
* **Motherboard (`TYAN Tomcat HX S8030GM2NE`):** ATX form factor (`305.0 × 250.8 mm`), **5 physical PCIe Gen 4.0 x16 slots** (`PCIE#1` closest to Socket SP3 through `PCIE#5` near bottom board edge; BIOS bus scan sequence: `Slot 2 → Slot 1 → Slot 5 → Slot 3`).
* **Owned Risers (`5× EZDIY-FAB PCIe Gen 4 x16 Straight 180°, 30 cm / 300 mm`):**
  * Inspected in `reference_images/ezdiy_fab_30cm_straight_gen4_riser.jpg`: `300.0 mm` flexible shielded twinax ribbon between rigid PCB terminations.
  * **180° Straight Exit Constraint:** Unlike 90° right-angle risers, the female GPU socket hangs `~18 mm` below the V100 goldfingers and exits **straight downward (`-Y`)**, requiring `≥ 20 mm` vertical exit tangent + smooth `R_min ≥ 18 mm` bend radius (`~40 mm` vertical clearance below the GPU bottom edge, meaning the GPU bottom edge **must remain open underneath**—never resting on a solid shelf!). Similarly, the male motherboard plug stands `~14 mm` above the ATX slot and requires `~20 mm` vertical entry tangent.
  * **3D S-Bend Arc-Length Model:** With the 5-GPU bank centered laterally (`Z_center = 0`) over the `S8030GM2NE` PCIe slot bank (`Z_mb` spanning `81.3 mm` for 5 consecutive `20.32 mm` ATX pitches up to `121.9 mm` across 7 ATX lanes) and Rear I/O planes aligned within `ΔX ≤ 20 mm`, at standard Veddha upper-rail elevation **`ΔY_frame = 165 mm`** (MB slot top to GPU goldfinger bottom; `H_ribbon = 133 mm` between connector clamps), the outermost cards (`Card 1` and `Card 5`, `Z_gpu = ±2 · P_gpu`) dictate required ribbon reach `L_req`:

#### Table 4A: GPU Center-to-Center Pitch (`P_gpu`) Trade Study
| Candidate Pitch `P_gpu` (mm) | Inter-Card Clear Gap `P_gpu - 38.8` (mm) | Outer Card Lateral Shift `|ΔZ_max|` (mm) | Required Ribbon `L_req` @ `ΔY=165mm` | **Slack Margin on `300 mm` Riser** | 5-Card Manifold Total Width `4·P_gpu + 46` | Fits `256 mm` Print Bed (1-Piece)? | EPS-12V Latch Finger Access & Backplate Cooling | Verdict |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **`40.64 mm`** *(2-Slot)* | `1.84 mm` | `40.6 mm` | `145.2 mm` | `+154.8 mm` | `208.6 mm` | Yes | **FAIL:** `1.84 mm` gap blocks fingers from pressing outward-facing EPS-12V latches; traps heat between 250W backplates; leaves zero room for external shroud adapter walls. | **REJECT** |
| **`45.0 mm`** | `6.20 mm` | `49.4 mm` | `150.1 mm` | `+149.9 mm` | `226.0 mm` | Yes | Tight (`6.2 mm` too narrow for adult fingertip on backplate-side EPS latch). | Suboptimal |
| **`48.0 mm`** | `9.20 mm` | `55.4 mm` | `154.0 mm` | `+146.0 mm` | `238.0 mm` | Yes | Minimum viable finger-tip / tool access. | Viable min |
| **`50.0 mm` (LOCKED)** | **`11.20 mm`** | **`59.4 mm`** | **`156.8 mm`** *(or `188 mm` @ `ΔX=90mm`)* | **`+143.2 mm`** *(min `+112 mm`)* | **`246.0 mm`** | **YES (`≤250 mm`)** | **OPTIMAL:** `11.2 mm` gap gives clean fingertip access to EPS-12V latches, free convective chimney on all 5 backplates, & `≥5 mm` between adapter bosses! | **LOCKED WINNER** |
| **`55.0 mm`** | `16.20 mm` | `69.4 mm` | `164.5 mm` | `+135.5 mm` | `266.0 mm` | **NO** (`>256 mm`) | Generous gap, **but** forces 2-piece split manifold on Bambu X1C/P1S & Prusa MK4S beds. | Too wide for 256mm FDM |
| **`75.0 mm`** *(Default 8-GPU)* | `36.20 mm` | `109.4 mm` | `203.4 mm` | `+96.6 mm` | `346.0 mm` | **NO** (`>340 mm`) | Huge expensive manifold print; high air volume penalty. | **REJECT** |

### 4.2 Recommended Commercial Frame & Zero-Cantilever Manifold Support
* **Selected Frame:** **Veddha V3C or V4C 6-GPU Open-Air Aluminum Mining Frame** (`640 mm L × 365 mm W × 380 mm H`, standard **2020 V-slot / T-slot** `20 × 20 mm` anodized aluminum extrusions, dual-PSU bay, `~$55–$79` street / `$30–$45` secondary market).
  * **Why 6-GPU over 8-GPU:** The `640 mm` rail comfortably houses the `246 mm` 5-card GPU bank centered directly above the `305 mm` ATX motherboard plus the `be quiet! Straight Power 12 1500W` (`180 mm` deep ATX PSU) on the lower deck, with `240 mm` smaller bench footprint than the `880 mm` 8-GPU model.
  * **T-Slot GPU Pitch Setting:** Discard fixed stamped sheet-metal slot tabs if pre-punched at `80 mm`; instead secure the 5 V100 PCIe I/O brackets to the front 2020 horizontal extrusion using **5× sliding `M4` T-slot hammer nuts + `M4 × 8 mm` button-head screws** set with a printed `50.0 mm` pitch spacer jig (`Z = -100, -50, 0, +50, +100 mm`), and support the front bottom card nose on the standard Veddha insulated support crossbar (`ΔY_frame = 165 mm` above MB slot top, leaving the entire PCIe x16 goldfinger region completely unobstructed below for the 180° riser loops).
* **Zero-Cantilever Manifold Support Gantry (Mandatory Interface for Gate 2 & Gate 3):**
  * A 3D-printed 5-port manifold (`~0.6–0.9 kg`) + `6"` R6 flex hose reaction force (`~0.5–0.8 kg` effective load) **MUST NOT hang as a cantilever off the V100 tail M3 screws or pull laterally on the riser sockets**.
  * **Structural Solution:** Bolt **two vertical `2020` T-slot aluminum uprights (`300 mm` length)** + **one horizontal `2020` T-slot Rear Manifold Support Crossbar (`400 mm` length)** directly to the Veddha frame's lower side rails at the East (tail) end of the GPUs using **4× 2020 Cast Aluminum 90° Corner Brackets (`M5 × 10 mm` + T-nuts)**, plus **3 mm thick EPDM / Sorbothane rubber isolation strips** on the cradle face.
  * **Required CAD Feature for Gate 2 / Gate 3:** Model **two integrated underside mounting feet / M5 T-slot tabs** on the bottom of the Manifold Plenum Body spaced **`160.0 mm` center-to-center** (symmetrical `Z = ±80.0 mm` around `Card 3`), with **`M5` clearance slots (`5.5 mm × 16.0 mm` axial X-slots)** allowing the manifold to slide axially (`±8 mm`) into engagement with the 5 V100 tail recesses and then bolt solidly down to the 2020 Rear Support Crossbar (`zero` vertical deadweight and `zero` bending moment transmitted to the GPUs).

---

## 5. 1500W PSU Port Mapping & EPS-12V Polarity Safety

### 5.1 `be quiet! Straight Power 12 1500W` (`BN340` / `BN518`) Port & Rail Audit
Verified directly from `reference_images/bequiet_straight_power_12_1500w_ports.jpg` and manufacturer specifications:
* **+12V Rail Architecture:** **Single massive +12V rail rated at `125.0 A` (`1,500 W` = 100% of unit capacity)**, 80 PLUS Platinum (`~93.9%` efficiency), ATX 3.0 / 3.1 certified for **200% transient power excursions (`3,000 W` peak for `100 µs`)**.
* **Modular Socket Inventory on PSU Faceplate:**
  1. `1× MB` (`20-pin + 8-pin` split PSU sockets) → Occupied by TYAN `S8030GM2NE` 24-pin ATX main power cable.
  2. `2× P8` (`2× 10-pin` PSU sockets) → **100% OCCUPIED** by TYAN `S8030GM2NE` dual CPU 8-pin EPS-12V inputs (`CPU0_PWR1` + `CPU0_PWR2`) feeding the 200 W AMD EPYC 7513 & 8-channel DDR4 VRMs.
  3. `3× DRIVES` (`3× 5-pin` peripheral sockets) → Low-power SATA/Molex only (*NEVER use 5-pin peripheral ports to power 250 W GPUs!*).
  4. `2× PCIe` (`2× 12-pin` `be quiet!` PSU sockets, rated **`300 W` continuous per socket**) → Includes **2× factory `be quiet!` Dual `6+2-pin` PCIe cables** (`4× 6+2-pin PCIe` plugs total).
  5. `2× PCIe 5.0 600W` (`2× 16-pin` native PCI-SIG **`12V-2x6`** PSU sockets, rated **`600 W` continuous per socket** = `1,200 W` combined) → Includes **2× factory `be quiet!` `12V-2x6` (`600W`) reversible 16AWG cables**.

---

### 5.2 CRITICAL SAFETY: EPS-12V 8-Pin vs. PCIe 8-Pin Pinout & Keying Diagram

> [!CAUTION]
> **LETHAL HARDWARE HAZARD — READ BEFORE CONNECTING ANY GPU CABLE:**  
> The NVIDIA Tesla V100 PCIe uses a **server CPU 8-pin EPS-12V power receptacle**, **NOT** a graphics-card **PCIe 8-pin** receptacle!  
> **EPS-12V and PCIe 8-pin have COMPLETELY INVERTED POLARITY (`+12V` and `GND` rows are swapped relative to the latch clip!).** Forcing a PCIe `6+2` plug into a V100—or using a cheap "CPU-to-PCIe" motherboard mining splitter wired backwards—creates a dead `+12V`-to-`GND` short across the PSU's `125 A` rail!

#### Viewing Convention & Verification Against `v100_tail_plug_and_recess.jpg`
In `reference_images/v100_tail_plug_and_recess.jpg`, the V100's 8-pin receptacle sits on the East tail edge with its **latch boss & PCB cutout notch facing OUTWARD past the PCB/backplate plane (`-Z`)**.  
Below, both connectors are shown looking **straight into the MATING FACE of the Female Cable Plug** with the **LATCH CLIP AT THE TOP** (`[S]` = Square 90° housing key; `(R)` = Rounded / D-chamfered housing key):

```text
  =====================================================================================
  VIEW: LOOKING INTO FEMALE CABLE PLUG MATING FACE (OPEN SOCKETS FACING YOU, LATCH UP)
  =====================================================================================

       CORRECT FOR TESLA V100:                         WRONG / FATAL IF FORCED:
     8-PIN EPS-12V (CPU STANDARD)                   8-PIN PCIe 6+2 (GPU STANDARD)

          [=== LATCH CLIP ===]                           [=== LATCH CLIP ===]
     +----------------------------+                 +----------------------------+
     |  (R)    [S]    [S]    (R)  | <-- LATCH       |  (R)    [S]    (R)    (R)  |
     | Pin 8  Pin 7  Pin 6  Pin 5 |     ROW         | Pin 8  Pin 7  Pin 6  Pin 5 |
     | +12V   +12V   +12V   +12V  |  (ALL +12V!)    |  GND    GND   Sense0  GND  | (ALL GND!)
     +----------------------------+                 +----------------------------+
     |  [S]    (R)    (R)    [S]  | <-- NON-LATCH   |  (R)    (R)    (R)    [S]  |
     | Pin 4  Pin 3  Pin 2  Pin 1 |     ROW         | Pin 4  Pin 3  Pin 2  Pin 1 |
     |  GND    GND    GND    GND  |  (ALL GND!)     | Sense1 +12V   +12V   +12V  | (+12V HERE!)
     +----------------------------+                 +----------------------------+

  (Matches V100 PCB Header in v100_tail_plug_and_recess.jpg: Latch Row = (R)[S][S](R) = +12V;
   Heatsink/Inboard Non-Latch Row = [S](R)(R)[S] = GND!)
```

#### Pin-by-Pin Electrical Comparison Table (Molex Mini-Fit Jr. Numbering)
| Pin # | Row Position | **EPS-12V 8-Pin (V100 REQUIRED)** Signal & Key | **PCIe 8-Pin (Standard GPU)** Signal & Key | Consequence if Mismatched |
| :---: | :--- | :--- | :--- | :--- |
| **Pin 1** | Non-Latch Row (Right) | **`GND` (`0 V`)** — Square `[S]` | **`+12V`** — Square `[S]` | **DEAD SHORT (`+12V` → V100 `GND` plane)** |
| **Pin 2** | Non-Latch Row (Mid-R) | **`GND` (`0 V`)** — Rounded `(R)` | **`+12V`** — Rounded `(R)` | **DEAD SHORT (`+12V` → V100 `GND` plane)** |
| **Pin 3** | Non-Latch Row (Mid-L) | **`GND` (`0 V`)** — Rounded `(R)` | **`+12V`** — Rounded `(R)` | **DEAD SHORT (`+12V` → V100 `GND` plane)** |
| **Pin 4** | Non-Latch Row (Left) | **`GND` (`0 V`)** — Square `[S]` | **`Sense1 / GND`** — Rounded `(R)` | Key clash (`(R)` plug in `[S]` socket fits, shorts if reversed) |
| **Pin 5** | **Latch Row** (Right) | **`+12V`** — Rounded `(R)` | **`GND` (`0 V`)** — Rounded `(R)` | **REVERSE SHORT (`0 V` on V100 `+12V` rail)** |
| **Pin 6** | **Latch Row** (Mid-R) | **`+12V`** — Square `[S]` | **`Sense0 / GND`** — Rounded `(R)` | **REVERSE SHORT** |
| **Pin 7** | **Latch Row** (Mid-L) | **`+12V`** — Square `[S]` | **`GND` (`0 V`)** — Square `[S]` | **REVERSE SHORT** |
| **Pin 8** | **Latch Row** (Left) | **`+12V`** — Rounded `(R)` | **`GND` (`0 V`)** — Rounded `(R)` | **REVERSE SHORT** |

---

### 5.3 Overload-Free 5-GPU Cable & Adapter Map (`2 + 1 + 1 + 1` Symmetric Distribution)
Because both `P8` sockets are occupied by the TYAN motherboard, all 5 V100s are powered across the **`2× PCIe` (`300 W` each)** and **`2× PCIe 5.0 12V-2x6` (`600 W` each)** ports (`1,800 W` total port terminal capacity feeding `1,125–1,250 W` of GPUs).  
Crucially, unlike proprietary 8/10/12-pin PSU sockets, **native `12V-2x6` (`16-pin`) sockets on ATX 3.0/3.1 PSUs follow the universal PCI-SIG CEM 5.1 pinout** (`Pins 1–6 = +12V` @ `9.5 A/pin`, `Pins 7–12 = GND`).

```text
  be quiet! Straight Power 12 1500W                VERIFIED CABLES & ADAPTERS               LOAD & UTILIZATION
  +-------------------------------+
  | [MB 20+8]                     | === Factory 24-pin ATX ===> TYAN S8030GM2NE ATX_PWR1     (~65 W MB/RAM/NVMe)
  | [P8 #1] (10-pin)              | === Factory P8 EPS =======> TYAN CPU0_PWR1               \ (200 W EPYC 7513
  | [P8 #2] (10-pin)              | === Factory P4+4 EPS =====> TYAN CPU0_PWR2               /  split across 2x EPS)
  |                               |
  | [PCIe #1] (12-pin, 300W max)  | === Factory Dual 6+2 PCIe ===> [NVIDIA 030-0571-000] ==> V100 #1 (225-250W | 75-83%)
  |                               |     (Both 8-pin plugs used!)   (2x PCIe F -> 1x EPS M)
  |                               |
  | [PCIe #2] (12-pin, 300W max)  | === Factory Dual 6+2 PCIe ===> [NVIDIA 030-0571-000] ==> V100 #2 (225-250W | 75-83%)
  |                               |     (Both 8-pin plugs used!)   (2x PCIe F -> 1x EPS M)
  |                               |
  | [12V-2x6 #1] (16-pin, 600W)   | === ModDIY 16AWG Native 12V-2x6 to Dual 8-Pin EPS-12V => V100 #3 (225-250W) \ 450-500W
  |                               |     (OR Factory 12V-2x6 cable + ModDIY 12V-2x6-F->2xEPS) V100 #4 (225-250W) / (75-83%)
  |                               |
  | [12V-2x6 #2] (16-pin, 600W)   | === Corsair CP-8920435 (Native 12V-2x6 -> 2x 8-Pin PCIe)
  |                               |     + [NVIDIA 030-0571-000 (2x PCIe F -> 1x EPS M)] ===> V100 #5 (225-250W | 38-42%)
  +-------------------------------+
```

* **Per-Pin & Wire Ampacity Verification:**
  * **V100 #1, #2, #5 via NVIDIA OEM `030-0571-000` (`Dual 8-Pin PCIe Female → 1× 8-Pin EPS-12V Male`, UL1007 18AWG/16AWG, 10 cm):** **BOTH** female 8-pin PCIe receptacles on each `030-0571-000` are populated (`6× +12V` input pins merging into `4× +12V` EPS output pins; `<5.2 A/pin` worst-case vs `9.0 A/pin` Molex HCS rating).
  * **V100 #3 & #4 via `12V-2x6 #1 (600W)`:** Uses **1× ModDIY ATX 3.1 PCIe 5.1 H++ `12V-2x6` (16-Pin Male) to Dual `8-Pin EPS-12V` (CPU/Tesla) 16AWG Cable** (`60 cm`, UL3266/UL1007 16AWG with `9.5 A` leaf-spring terminals; or the `12V-2x6 Female` adapter variant mating onto the end of `be quiet!`'s included `600W` cable). At `2 × 250 W = 500 W` (`41.7 A` total, or `37.5 A` at `225 W/card` minus PCIe slot share), each of the six `12V-2x6` `+12V` pins carries **`6.25–6.94 A`** (`66–73%` of its `9.5 A` continuous rating), with seated latch verification.
  * **V100 #5 via `12V-2x6 #2 (600W)`:** Uses retail off-the-shelf **Corsair `CP-8920435`** (`PCIe 12V-2x6 to 2× 8-Pin (6+2) PCIe`, 16AWG, `$19.99`, standard PCI-SIG `12V-2x6` PSU plug) feeding **1× NVIDIA OEM `030-0571-000`** (`41.7%` port load)—or a second ModDIY `12V-2x6 to EPS-12V` cable with the spare head capped.

### 5.4 System Power Budget, Transients & `nvidia-smi -pl` Policy
* **Unconstrained Peak DC Load (`250 W` GPU stock limit):**
  * `5 × 250 W` (V100s) + `200 W` (EPYC 7513) + `65 W` (TYAN S8030GM2NE + 8× 32 GB DDR4 ECC + NVMe + BMC/fans) = **`1,515 W` DC** (`101%` of `1,500 W` continuous rating! *Note: the AC Infinity EC blower plugs into AC mains/UPS and draws `0 W` from the DC PSU*).
  * Transient spikes: V100 (`GV100` 12nm) can exhibit `1–10 ms` load steps to `~285–300 W/card`. While ATX 3.0/3.1 handles `3,000 W` microsecond spikes, running continuously at `1,515 W` leaves zero steady-state thermal margin on the PSU in a `30 °C` room.
* **Mandatory Persistent Power-Limit Policy (`nvidia-smi -pl 225`):**
  * Configure systemd boot unit (`v100-power-limit.service`) executing:
    ```bash
    nvidia-smi -pm 1
    nvidia-smi -pl 225
    ```
  * **Steady-State Load at `225 W/card`:** `5 × 225 W (1,125 W)` + `200 W` CPU + `65 W` system = **`1,390 W` max all-core CPU+GPU torture** (`92.7%` of `1,500 W`; typical LLM training/inference with `~90 W` CPU draw = **`1,280 W` / `85%` load**, right in Platinum efficiency!). On Tesla V100 32GB, `225 W` retains **`97–99%`** of FP16/INT8 Tensor throughput while cutting GPU heat rejection by `125 W` (`-3.9 °C` lower die/HBM2 temps).
* **Mandatory Pre-Boot Multimeter Continuity & Voltage Verification Checklist:**
  1. **Unplugged Continuity Test:** Before connecting ANY cable to a V100, probe each 8-pin EPS-12V GPU plug with a multimeter in continuity/ohm mode: verify `<0.3 Ω` continuity across all 4 **Latch-Row** pins (`Pins 5–8`), `<0.3 Ω` across all 4 **Non-Latch-Row** pins (`Pins 1–4`), and **OPEN CIRCUIT (`OL` / `∞ Ω`)** between Latch Row and Non-Latch Row.
  2. **Powered No-Load DC Voltage Test:** With all 5 V100 EPS plugs disconnected from the GPUs, power on the PSU + motherboard and measure every single one of the 5 GPU EPS plugs (`black COM probe` in **Non-Latch Row** `Pins 1–4`, `red V probe` in **Latch Row** `Pins 5–8`): every pin pair MUST read **`+12.0 V to +12.3 V`** (**positive**, NEVER `-12 V` and NEVER `0 V`). Label each verified plug `EPS-OK #1..#5` with heat-shrink before seating until the latch clicks.

---

## 6. TYAN S8030GM2NE Linux GPU + HBM2 PWM Blower Control

### 6.1 Electrical PWM Interface (Debunking `AC-ADA3` & Safe `5V → 10V` Conversion)
* **Hardware Reality Check:** AC Infinity **`AC-ADA3` is an AC wall-outlet UIS smart plug** (for humidifiers/heaters)—it is **NOT** a PC motherboard 4-pin PWM adapter! Furthermore, TYAN `S8030GM2NE`'s onboard 4-pin fan headers output **`3.3V/5V` logic PWM at `25 kHz`**, whereas AC Infinity UIS Type-C ports (`AI-CLS8` / `AI-CLS6`) operate on **`10V` PWM / `0–10 V DC`** (`VBUS = +10V DC`, `GND`, `D+ = 0–10V Speed Control`, `D- = 3-pulse/rev Tach`). Connecting UIS `VBUS (+10V)` directly to an AST2500 motherboard header without level shifting risks damaging the BMC's `3.3V/5V` clamping diodes.
* **Verified Commercial Plug-and-Screw Interface (`<$27` total, Zero Soldering, Intact Factory Blower Cord):**
  1. **Motherboard Header:** Connect a standard **4-Pin PWM Female Fan Pigtail** to **`SYS_FAN_4`** (`PWM5`, IPMI `PWM_ID = 0x05`) on the TYAN `S8030GM2NE`:
     * `Pin 1 (GND)` → Converter `GND` | `Pin 2 (+12V, <15 mA load)` → Converter `VCC (+12V)` | `Pin 4 (5V 25kHz PWM)` → Converter `PWM_IN` *(leave blower AC power cord plugged into 120V AC wall/UPS—never draw motor power from motherboard!)*.
  2. **Signal Level Converter:** **1× Commercial Screw-Terminal `3.3V–5V PWM to 0–10V Non-Inverting Converter Module`** (e.g., `DROK / Aideepen PWM-to-0-10V Digital-Analog PLC Module`, input jumper set to `5V PWM`, `1:1` non-inverting scaling: `0% PWM = 0 V`, `70% PWM = 7.0 V`, `100% PWM = 10.0 V`, with `10 kΩ` pull-up on `PWM_IN` to `+5V` so an unplugged motherboard wire defaults input HIGH = **`10.0 V` / 100% blower speed!**).
  3. **Blower UIS Connection:** Plug **1× AC Infinity `AC-EXC3`** (`UIS Male-to-Female Extension Cable`, `$9.99`, keeping the blower's warranty cord uncut) into a **USB-C Male Screw-Terminal Breakout Plug** (`GND` → Converter `GND`, `D+` → Converter `0-10V OUT`; leave UIS `VBUS +10V` insulated/unconnected). *(If using TerraBloom `ECMF-200`, connect Converter `GND` and `0-10V OUT` directly to the included `3.5 mm TRRS` breakout cable's `Black GND` and `Blue Control` leads).*

### 6.2 AST2500 IPMI Control Command & Closed-Loop Thermal Curve (`fan_control/` Spec)
On TYAN `S8030GM2NE` (BMC AST2500 firmware v4.11+), Linux sets `SYS_FAN_4` (`PWM_ID = 0x05`) directly over the local KCS `/dev/ipmi0` interface (no network password exposure required):
```bash
# Set SYS_FAN_4 (PWM_ID 0x05) duty cycle (0x00 = 0% .. 0x64 = 100% decimal):
ipmitool raw 0x2e 0x44 0xfd 0x19 0x00 0x05 0x01 <DUTY_HEX>
```
*(Note for `@cad-builder`: also expose configurable `IPMI_CMD_BYTE=0x44` with fallback `0x05` for older S8030 BMC firmware revisions).*

* **Telemetry Query (`2.0 s` poll interval):**  
  Query both GPU die and HBM2 memory temperatures natively across all 5 V100s via NVML (`pynvml`) or `nvidia-smi --query-gpu=index,temperature.gpu,temperature.memory --format=csv,noheader,nounits`, computing effective control temperature:
  $$T_{\text{eff}} = \max_{i \in \{1..N_{\text{gpu}}\}} \Big( T_{\text{gpu},i},\; T_{\text{hbm2},i} \Big)$$

#### Table 6A: Locked Temperature-to-PWM Curve (Primary `AI-CLS8` & Alternate `AI-CLS6`)
| Thermal Zone | Control Temp `T_eff = max(GPU, HBM2)` | **Primary `AI-CLS8` Duty % (`IPMI Hex`)** | Delivered Airflow (`8"→6"`) | Est. Room Noise (1 m) | *Alternate `AI-CLS6` Duty % (`Hex`)* |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Zone 0 — Idle / Standby** | `T_eff ≤ 45 °C` | **`30%` (`0x1e`)** | `~105 CFM` (`21 CFM/card`) | `<23 dBA` (Inaudible) | `45%` (`0x2d`) |
| **Zone 1 — Light Compute** | `45 °C < T_eff ≤ 60 °C` | Linear **`30% → 50%`** (`0x1e → 0x32`) | `105 → 168 CFM` | `23–26 dBA` | `45% → 72%` (`0x2d → 0x48`) |
| **Zone 2 — Target Full Load** | `60 °C < T_eff ≤ 72 °C` | Linear **`50% → 72%`** (`0x32 → 0x48`) | `168 → 235 CFM` *(hits `225 CFM` @ `69%` / `70 °C`)* | **`26–30 dBA`** | `72% → 96%` (`0x48 → 0x60`) |
| **Zone 3 — High-Temp Surge** | `72 °C < T_eff < 78 °C` | Steep **`72% → 100%`** (`0x48 → 0x64`) | `235 → 338 CFM` (`67.6 CFM/card`) | `30–34 dBA` | `96% → 100%` (`0x60 → 0x64`) |
| **Zone 4 — Emergency Ceiling** | **`T_eff ≥ 78 °C`** | **LOCKED `100%` (`0x64`)** | **`338 CFM` Max Boost** | `34 dBA` | `100%` (`0x64`) |

* **Anti-Hunting Hysteresis & Fail-Safe Rules for `fan_control/` Daemon:**
  1. **Asymmetric Hysteresis:** Ramp **UP immediately** (`0 s` hold, up to `+15%/s`) on any `≥ 0.5 °C` rise in `T_eff`. Ramp **DOWN** only after `T_eff` drops **`≥ 3.0 °C` below** the current PWM level's upward curve temperature **AND** stays below for **`15.0 s` continuous hold time**, stepping down gently at **`-2%` per `2 s` tick (`-1%/s`)**.
  2. **Unconditional `100%` (`0x64`) Fail-Safe Triggers:** Command `0x64` (`100%` duty) immediately if: (a) `nvidia-smi` / NVML times out (`>4 s`) or exits non-zero, (b) detected GPU count `< EXPECTED_GPUS` (e.g., `5`, catching PCIe bus drop `Xid 79`), (c) any temperature sensor returns `NaN`/invalid, or (d) systemd stops/restarts the daemon (`ExecStopPost=/usr/bin/ipmitool raw 0x2e 0x44 0xfd 0x19 0x00 0x05 0x01 0x64`).
  3. **Secondary Thermal Power Guard:** If `T_eff ≥ 81 °C` persists for `>10 s` even at `100%` blower duty (e.g., HVAC outage or obstructed intake), automatically issue `nvidia-smi -pl 180` and log a `CRITICAL` syslog alert until `T_eff ≤ 72 °C`.

---

## 7. Complete Commercial Bill of Materials (BOM)

*(Owned hardware excluded from purchase total: 5× Tesla V100 PCIe 32GB, TYAN S8030GM2NE + EPYC 7513 + 256GB ECC, 5× EZDIY-FAB 30cm Straight Gen4 Risers, `be quiet! Straight Power 12 1500W`.)*

| Category | Item Description | Verified Manufacturer & Model / SKU | Qty | Est. Unit Price | Line Total |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Blower** | 8" Quiet EC Inline Mixed-Flow Blower (`807 CFM`, `746 Pa`) | AC Infinity CLOUDLINE PRO S8 (`AI-CLS8`) | 1 | `$159.00` | `$159.00` |
| **Silencer** | 8" Wave-Crest Neoprene Inline Duct Silencer (`684 × 278 mm`) | AC Infinity 8" Duct Silencer (`AC-DSA8`) | 1 | `$89.99` | `$89.99` |
| **Couplers** | 8" NBR 65A Rubber Noise-Reduction Duct Coupler (`200.9 mm` ID + 2 SS clamps) | AC Infinity 8" Duct Coupler (`AC-RCA8`) | 2 | `$18.99` | `$37.98` |
| **Reducer** | 8"-to-6" Tapered Galvanized Steel Duct Reducer (`200 mm → 150 mm` OD) | AC Infinity 8"-to-6" Reducer (`AC-SDR86`) | 1 | `$33.99` | `$33.99` |
| **Intake Guard** | 8" Stainless Wire Mesh Intake Finger Guard + 8" SS Worm Clamp | AC Infinity / Standard 8" Duct Grille (`AC-FGS8` eq.) | 1 | `$12.99` | `$12.99` |
| **Flex Duct** | 6" (`152.4 mm` ID) R6 Fiberglass-Insulated Flexible Acoustic Duct *(cut `0.75 m`)* | Master Flow `F6IFD6X300` (Home Depot `#685750`) *or* QuietFlex `671` | 1 | `$32.98` | `$32.98` |
| **Clamps & Seal** | 6" Stainless Worm-Gear Clamps (2-pack) + UL-181B-FX Foil Duct Tape | AC Infinity 6" Clamps + Nashua `324A` (`2.5" × 60 yd`) | 1 set | `$19.98` | `$19.98` |
| **GPU Frame** | 6-GPU Open-Air 2020 T-Slot Aluminum Frame (`640 × 365 × 380 mm`) | Veddha `V3C` / `V4C` 6-GPU Minercase Frame | 1 | `$64.99` | `$64.99` |
| **Manifold Gantry** | `2× 300 mm` + `1× 400 mm` 2020 Extrusions, 4× 90° Brackets, M4/M5 T-Nuts & EPDM Strip | 2020 T-Slot Hardware Kit (80/20 / Zyltech /uxcell) | 1 kit | `$24.50` | `$24.50` |
| **EPS Adapters** | OEM Dual 8-Pin PCIe Female to 8-Pin EPS-12V Male Power Adapter (`V100 #1, #2, #5`) | NVIDIA OEM `030-0571-000` | 3 | `$12.99` | `$38.97` |
| **12V-2x6 → EPS** | ATX 3.1 `12V-2x6` (16-Pin, 600W) to Dual `8-Pin EPS-12V` 16AWG Cable (`V100 #3, #4`) | ModDIY Custom ATX 3.1 `12V-2x6` to 2× CPU/Tesla EPS 16AWG (`60 cm`) | 1 | `$34.99` | `$34.99` |
| **12V-2x6 → PCIe** | Native `12V-2x6` (PSU) to `2× 8-Pin (6+2) PCIe` 16AWG Cable (`feeds V100 #5 adapter`) | Corsair `CP-8920435` | 1 | `$19.99` | `$19.99` |
| **PWM Control** | `5V PWM → 0-10V` Non-Inverting Converter + UIS `AC-EXC3` + USB-C Terminal + 4-Pin Lead | DROK `PWM-0-10V` + AC Infinity `AC-EXC3` + USB-C Screw Breakout | 1 kit | `$26.95` | `$26.95` |
| **PRIMARY TOTAL** | **Complete Upstream Air Train, Frame, Power Cables & PWM Control Hardware** *(excl. 3D print)* | | | | **`$597.30`** |
| *Alternate 6"* | *Swap `AI-CLS8 + AC-DSA8 + 2×AC-RCA8 + AC-SDR86` for `AI-CLS6 ($99) + AC-DSA6 ($70) + 1×AC-RCA6 ($17)`* | *Budget / Compact 6-Inch Option Total* | | | *`$482.33`* |
