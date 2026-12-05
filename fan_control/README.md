# TYAN S8030GM2NE Linux GPU + HBM2 PWM Control & Power-Limit Suite

Closed-loop acoustic/thermal control suite for the **5× NVIDIA Tesla V100 PCIe 32 GB** cooling system on the **TYAN Tomcat HX S8030GM2NE** (`AST2500` BMC) driving an **AC Infinity CLOUDLINE PRO S8 (`AI-CLS8`)** (or `AI-CLS6` alternate) EC inline blower.

---

## 1. Zero-Solder Hardware PWM Interface (`SYS_FAN_4` → `UIS Type-C`)

> **WARNING:** Never connect the AC Infinity UIS `VBUS (+10V)` wire directly to a motherboard 4-pin fan header (`3.3V/5V` logic), and never draw blower motor power from the motherboard (keep the blower plugged into 120V AC mains/UPS).

1. **Motherboard 4-Pin Fan Header (`SYS_FAN_4` / `PWM5` / IPMI `0x05`):**
   - `Pin 1 (GND)` → Converter `GND`
   - `Pin 2 (+12V, <15 mA)` → Converter `VCC (+12V)`
   - `Pin 4 (5V 25kHz PWM)` → Converter `PWM_IN` *(10 kΩ internal pull-up to +5V guarantees an unplugged header wire defaults to **10.0 V = 100% fail-safe blower speed**)*
2. **Non-Inverting Level Converter (`DROK / Aideepen 5V PWM to 0–10V PLC Module`):**
   - Input jumper set to **`5V PWM`**, `1:1` non-inverting (`0% = 0.0 V`, `69% = 6.9 V`, `100% = 10.0 V`).
3. **Blower UIS Connection (`AC Infinity AC-EXC3` Extension + USB-C Screw Breakout):**
   - `Converter GND` → UIS `GND`
   - `Converter 0–10V OUT` → UIS `D+` (`0–10V` EC speed control)
   - Leave UIS `VBUS (+10V)` insulated and unconnected.

---

## 2. Locked Thermal Control Curves (`T_eff = max(GPU_die, HBM2)`)

Polled every **`2.0 s`** across all GPUs via `nvidia-smi --query-gpu=index,temperature.gpu,temperature.memory`:

| Thermal Zone | Control Temp `T_eff` | Primary `AI-CLS8` (`8"→6"`) | Alternate `AI-CLS6` (`6"`) | Acoustic / Flow Target (`AI-CLS8`) |
| :--- | :---: | :---: | :---: | :--- |
| **Zone 0 — Idle** | `≤ 45 °C` | **`30%` (`0x1e`)** | `45%` (`0x2d`) | `~105 CFM` (`< 23 dBA` inaudible) |
| **Zone 1 — Light** | `45 – 60 °C` | **`30% → 50%`** (`0x1e → 0x32`) | `45% → 72%` (`0x2d → 0x48`) | `105 → 168 CFM` (`23–26 dBA`) |
| **Zone 2 — Full Load** | `60 – 72 °C` | **`50% → 72%`** (`0x32 → 0x48`) | `72% → 96%` (`0x48 → 0x60`) | Hits **`225 CFM` @ `69%` / `70 °C`** (`~28–30 dBA`) |
| **Zone 3 — Surge** | `72 – 78 °C` | **`72% → 100%`** (`0x48 → 0x64`) | `96% → 100%` (`0x60 → 0x64`) | `235 → 338 CFM` (`30–34 dBA`) |
| **Zone 4 — Ceiling** | **`≥ 78 °C`** | **LOCKED `100%` (`0x64`)** | **LOCKED `100%` (`0x64`)** | **`338 CFM` Max Boost** |

### Anti-Hunting Hysteresis & Multi-Layer Fail-Safes
* **Asymmetric Hysteresis:** Ramps **UP immediately** (`0 s` hold, capped at `+15%/s`, instant `100%` at `≥ 78 °C`) on any `≥ 0.5 °C` rise past the current duty's curve temperature. Ramps **DOWN** only after `T_eff` stays **`≥ 3.0 °C` below** the upward curve for **`15.0 s` continuously**, stepping gently at **`-2%` per `2 s` tick (`-1%/s`)**.
* **Unconditional `100%` (`0x64`) Fail-Safe:** Triggered immediately if `nvidia-smi` times out (`> 4 s`) or errors, detected GPU count drops below `EXPECTED_GPUS` (catches `Xid 79` PCIe bus drop), any sensor reads `NaN`/`N/A`, or the service receives `SIGINT`/`SIGTERM` (`ExecStopPost` also forces `0x64`).
* **Emergency `81 °C` Power Guard:** If `T_eff ≥ 81 °C` persists `> 10 s` at `100%` blower duty, clamps GPUs to `180 W` (`nvidia-smi -pl 180`) + logs `CRITICAL` syslog alert until `T_eff ≤ 72 °C` (restores `225 W`).

---

## 3. Installation & Self-Test Verification

```bash
# 1. Run deterministic self-test suite:
python3 fan_control/v100_cooling_daemon.py --self-test

# 2. Install daemon and systemd units on the TYAN S8030GM2NE host:
sudo install -d /opt/v100-cooling
sudo install -m 0755 fan_control/v100_cooling_daemon.py /opt/v100-cooling/v100_cooling_daemon.py
sudo install -m 0644 fan_control/v100-power-limit.service /etc/systemd/system/
sudo install -m 0644 fan_control/v100-cooling.service /etc/systemd/system/

# (Optional for 4-card blanked operation: edit EXPECTED_GPUS=4 in v100-cooling.service)
sudo systemctl daemon-reload
sudo systemctl enable --now v100-power-limit.service v100-cooling.service
```
