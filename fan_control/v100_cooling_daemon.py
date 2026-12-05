#!/usr/bin/env python3
"""
TYAN Tomcat HX S8030GM2NE Closed-Loop GPU + HBM2 Blower PWM & Power-Guard Daemon.

Implements `specs/duct_train_and_electrical_bom.md` §5.4 and §6.2:
  - Polls all NVIDIA Tesla V100 PCIe 32GB GPUs every `2.0 s` (GPU die + HBM2 memory
    temperatures via NVML or `nvidia-smi`), computing `T_eff = max_i(T_gpu_i, T_hbm2_i)`.
  - Drives TYAN `SYS_FAN_4` (`PWM5`, AST2500 IPMI `0x05`) via local KCS `/dev/ipmi0`:
      `ipmitool raw 0x2e 0x44 0xfd 0x19 0x00 0x05 0x01 <DUTY_HEX>`
    (with configurable `IPMI_CMD_BYTE=0x44` and automatic fallback to `0x05` for older BMC fw).
  - Supports both locked blower curves (`AI-CLS8` 8"->6" Primary and `AI-CLS6` 6" Alternate).
  - Enforces asymmetric anti-hunting hysteresis:
      * Immediate ramp UP (`0 s` hold, max `+15%/s` = `+30%` per `2 s` tick; instant `100%` in Zone 4).
      * Ramp DOWN only after `T_eff` drops `>= 3.0 C` below the current duty's upward curve
        temperature AND stays below continuously for `>= 15.0 s`, stepping at `-2%` per `2 s` tick (`-1%/s`).
  - Unconditional `100%` (`0x64`) fail-safe on telemetry timeout/error, GPU count drop (`< EXPECTED_GPUS`),
    `NaN`/invalid sensor reading, or daemon `SIGINT`/`SIGTERM` stop.
  - Secondary thermal power clamp: if `T_eff >= 81.0 C` persists for `> 10.0 s` at `100%` duty,
    executes `nvidia-smi -pl 180` and logs a `CRITICAL` syslog alert until `T_eff <= 72.0 C`.
"""

from __future__ import annotations

import argparse
import logging
import logging.handlers
import math
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple


# ==============================================================================
# Locked Thermal Curves (Table 6A of `specs/duct_train_and_electrical_bom.md`)
# ==============================================================================

# Breakpoints (Temp_C, Duty_Percent) for piecewise-linear interpolation
CURVE_POINTS = {
    "AI-CLS8": [
        (45.0, 30.0),  # Zone 0: <= 45 C -> 30% (0x1e)
        (60.0, 50.0),  # Zone 1: 45..60 C -> 30%..50% (0x1e..0x32)
        (72.0, 72.0),  # Zone 2: 60..72 C -> 50%..72% (0x32..0x48; ~69% @ 70 C = 225 CFM)
        (78.0, 100.0), # Zone 3: 72..78 C -> 72%..100% (0x48..0x64); Zone 4: >=78 C -> 100%
    ],
    "AI-CLS6": [
        (45.0, 45.0),  # Zone 0: <= 45 C -> 45% (0x2d)
        (60.0, 72.0),  # Zone 1: 45..60 C -> 45%..72% (0x2d..0x48)
        (72.0, 96.0),  # Zone 2: 60..72 C -> 72%..96% (0x48..0x60)
        (78.0, 100.0), # Zone 3: 72..78 C -> 96%..100% (0x60..0x64); Zone 4: >=78 C -> 100%
    ],
}


def target_duty_from_temp(t_eff: float, model: str = "AI-CLS8") -> int:
    """Compute upward curve integer PWM duty [0..100] from `T_eff` (`max(GPU, HBM2)`)."""
    pts = CURVE_POINTS[model]
    if t_eff <= pts[0][0]:
        return int(round(pts[0][1]))
    if t_eff >= pts[-1][0]:
        return 100
    for i in range(len(pts) - 1):
        t0, d0 = pts[i]
        t1, d1 = pts[i + 1]
        if t0 <= t_eff <= t1:
            frac = (t_eff - t0) / (t1 - t0)
            return int(round(d0 + frac * (d1 - d0)))
    return 100


def upward_curve_temp_for_duty(duty: int, model: str = "AI-CLS8") -> float:
    """Inverse of `target_duty_from_temp`: return temperature (C) corresponding to `duty`%."""
    pts = CURVE_POINTS[model]
    if duty <= pts[0][1]:
        return pts[0][0]
    if duty >= pts[-1][1]:
        return pts[-1][0]
    for i in range(len(pts) - 1):
        t0, d0 = pts[i]
        t1, d1 = pts[i + 1]
        if d0 <= duty <= d1:
            frac = (duty - d0) / (d1 - d0)
            return t0 + frac * (t1 - t0)
    return pts[-1][0]


def thermal_zone_name(t_eff: float) -> str:
    """Return human-readable Zone 0..4 label per Table 6A."""
    if t_eff <= 45.0:
        return "Zone 0 (Idle/Standby)"
    if t_eff <= 60.0:
        return "Zone 1 (Light Compute)"
    if t_eff <= 72.0:
        return "Zone 2 (Target Full Load)"
    if t_eff < 78.0:
        return "Zone 3 (High-Temp Surge)"
    return "Zone 4 (Emergency Ceiling)"


# ==============================================================================
# Telemetry & Hardware Actuation Interfaces
# ==============================================================================

@dataclass
class GpuSample:
    index: int
    t_gpu: float
    t_hbm2: float


class TelemetryError(RuntimeError):
    """Raised whenever GPU/HBM2 telemetry fails validation or count checks."""


def query_nvidia_smi_temperatures(
    expected_gpus: int = 5,
    timeout_s: float = 4.0,
    runner: Optional[Callable[..., subprocess.CompletedProcess]] = None,
) -> List[GpuSample]:
    """
    Query GPU die and HBM2 memory temperatures via `nvidia-smi` with strict `4.0 s` timeout
    and validation of GPU count (`expected_gpus`) and numeric range.
    """
    run_fn = runner or subprocess.run
    cmd = [
        "nvidia-smi",
        "--query-gpu=index,temperature.gpu,temperature.memory",
        "--format=csv,noheader,nounits",
    ]
    try:
        proc = run_fn(cmd, capture_output=True, text=True, timeout=timeout_s, check=False)
    except subprocess.TimeoutExpired as exc:
        raise TelemetryError(f"nvidia-smi timed out after {timeout_s:.1f}s") from exc
    except OSError as exc:
        raise TelemetryError(f"Failed to execute nvidia-smi: {exc}") from exc

    if proc.returncode != 0:
        raise TelemetryError(f"nvidia-smi exited with code {proc.returncode}: {proc.stderr.strip()}")

    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    if len(lines) < expected_gpus:
        raise TelemetryError(
            f"GPU count fault: detected {len(lines)} GPUs, expected {expected_gpus} (possible PCIe Xid 79 drop!)"
        )

    samples: List[GpuSample] = []
    for ln in lines:
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) < 3:
            raise TelemetryError(f"Malformed nvidia-smi output line: {ln!r}")
        try:
            idx = int(parts[0])
            t_gpu = float(parts[1])
            t_hbm = float(parts[2])
        except ValueError as exc:
            raise TelemetryError(f"Invalid/NaN temperature field in line {ln!r}") from exc

        for label, val in (("GPU", t_gpu), ("HBM2", t_hbm)):
            if not math.isfinite(val) or val <= -20.0 or val >= 130.0:
                raise TelemetryError(f"GPU {idx} {label} sensor out-of-range/NaN: {val}")
        samples.append(GpuSample(index=idx, t_gpu=t_gpu, t_hbm2=t_hbm))

    return samples


def build_tyan_ipmi_pwm_cmd(
    duty_percent: int,
    pwm_id: int = 0x05,
    cmd_byte: int = 0x44,
    ipmitool_bin: str = "ipmitool",
) -> List[str]:
    """
    Build exact TYAN S8030GM2NE AST2500 raw IPMI fan PWM command:
      `ipmitool raw 0x2e <cmd_byte> 0xfd 0x19 0x00 <pwm_id> 0x01 <duty_hex>`
    """
    clamped = max(0, min(100, int(duty_percent)))
    return [
        ipmitool_bin,
        "raw",
        "0x2e",
        f"0x{cmd_byte:02x}",
        "0xfd",
        "0x19",
        "0x00",
        f"0x{pwm_id:02x}",
        "0x01",
        f"0x{clamped:02x}",
    ]


class HardwareActuator:
    """Executes (or logs in `--dry-run`) TYAN IPMI PWM commands and `nvidia-smi -pl` clamps."""

    def __init__(
        self,
        pwm_id: int = 0x05,
        ipmi_cmd_byte: int = 0x44,
        fallback_cmd_byte: int = 0x05,
        dry_run: bool = False,
        logger: Optional[logging.Logger] = None,
        runner: Optional[Callable[..., subprocess.CompletedProcess]] = None,
    ) -> None:
        self.pwm_id = pwm_id
        self.active_cmd_byte = ipmi_cmd_byte
        self.fallback_cmd_byte = fallback_cmd_byte
        self.dry_run = dry_run
        self.log = logger or logging.getLogger("v100_cooling")
        self.run_fn = runner or subprocess.run
        self.command_history: List[List[str]] = []

    def set_pwm_duty(self, duty_percent: int, reason: str = "") -> bool:
        clamped = max(0, min(100, int(duty_percent)))
        cmd = build_tyan_ipmi_pwm_cmd(clamped, pwm_id=self.pwm_id, cmd_byte=self.active_cmd_byte)
        self.command_history.append(cmd)
        if self.dry_run:
            self.log.info("[DRY-RUN] PWM=%3d%% (0x%02x) %s | %s", clamped, clamped, reason, " ".join(cmd))
            return True

        try:
            res = self.run_fn(cmd, capture_output=True, text=True, timeout=3.0, check=False)
            if res.returncode == 0:
                return True
            # Try older S8030 BMC firmware fallback command byte (0x05)
            if self.active_cmd_byte != self.fallback_cmd_byte:
                self.log.warning(
                    "IPMI cmd byte 0x%02x returned %d (%s); falling back to 0x%02x",
                    self.active_cmd_byte,
                    res.returncode,
                    res.stderr.strip(),
                    self.fallback_cmd_byte,
                )
                fb_cmd = build_tyan_ipmi_pwm_cmd(
                    clamped, pwm_id=self.pwm_id, cmd_byte=self.fallback_cmd_byte
                )
                self.command_history.append(fb_cmd)
                fb_res = self.run_fn(fb_cmd, capture_output=True, text=True, timeout=3.0, check=False)
                if fb_res.returncode == 0:
                    self.active_cmd_byte = self.fallback_cmd_byte
                    return True
            self.log.error("IPMI PWM command failed: %s", res.stderr.strip())
            return False
        except Exception as exc:  # noqa: BLE001
            self.log.error("Exception running ipmitool: %s", exc)
            return False

    def set_gpu_power_limit(self, watts: int) -> bool:
        cmd = ["nvidia-smi", "-pl", str(int(watts))]
        self.command_history.append(cmd)
        if self.dry_run:
            self.log.warning("[DRY-RUN] Power limit -> %d W | %s", watts, " ".join(cmd))
            return True
        try:
            res = self.run_fn(cmd, capture_output=True, text=True, timeout=5.0, check=False)
            if res.returncode != 0:
                self.log.error("nvidia-smi -pl %d failed: %s", watts, res.stderr.strip())
                return False
            return True
        except Exception as exc:  # noqa: BLE001
            self.log.error("Exception setting power limit %d W: %s", watts, exc)
            return False


# ==============================================================================
# Closed-Loop Thermal Controller State Machine
# ==============================================================================

class V100CoolingController:
    """
    Stateful closed-loop blower PWM & thermal power-guard state machine implementing
    Table 6A + §6.2 Rules 1, 2, and 3 of `specs/duct_train_and_electrical_bom.md`.
    """

    def __init__(
        self,
        actuator: HardwareActuator,
        blower_model: str = "AI-CLS8",
        poll_interval_s: float = 2.0,
        normal_pl_watts: int = 225,
        emergency_pl_watts: int = 180,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        if blower_model not in CURVE_POINTS:
            raise ValueError(f"Unsupported blower_model={blower_model!r}")
        self.actuator = actuator
        self.model = blower_model
        self.dt_nom = poll_interval_s
        self.normal_pl_watts = normal_pl_watts
        self.emergency_pl_watts = emergency_pl_watts
        self.log = logger or logging.getLogger("v100_cooling")

        self.current_duty: Optional[int] = None
        self.below_deadband_since: Optional[float] = None
        self.over_81c_since: Optional[float] = None
        self.power_clamped_180w: bool = False
        self.in_failsafe: bool = False

    def step_fault(self, now_s: float, error_msg: str) -> int:
        """Unconditional 100% (0x64) fail-safe on telemetry or GPU count fault."""
        self.in_failsafe = True
        self.below_deadband_since = None
        self.current_duty = 100
        self.log.critical("FAIL-SAFE 100%% (0x64) TRIGGERED: %s", error_msg)
        self.actuator.set_pwm_duty(100, reason=f"FAILSAFE ({error_msg})")
        return 100

    def step_samples(self, now_s: float, samples: Sequence[GpuSample], dt_s: Optional[float] = None) -> int:
        """Process one valid telemetry poll and command updated PWM / emergency power clamp."""
        dt = self.dt_nom if dt_s is None else max(0.1, dt_s)
        t_eff = max(max(s.t_gpu, s.t_hbm2) for s in samples)
        raw_target = target_duty_from_temp(t_eff, self.model)
        min_duty = int(round(CURVE_POINTS[self.model][0][1]))

        if self.current_duty is None:
            # Initial boot step: set directly to target curve duty
            new_duty = raw_target
            self.below_deadband_since = None
        elif self.in_failsafe:
            # Recovering from transient telemetry fault: hold 100% and let normal ramp-down verify cool temps
            self.in_failsafe = False
            new_duty = 100
            if t_eff <= upward_curve_temp_for_duty(100, self.model) - 3.0:
                self.below_deadband_since = now_s
        else:
            curve_temp_at_current = upward_curve_temp_for_duty(self.current_duty, self.model)
            # Rule 1a: Immediate upward ramp (0 s hold, max +15%/s) on >= 0.5 C rise past current duty's curve temp
            # or unconditional 100% in Zone 4 (T_eff >= 78.0 C)
            if t_eff >= 78.0:
                new_duty = 100
                self.below_deadband_since = None
            elif raw_target > self.current_duty and (t_eff >= curve_temp_at_current + 0.5):
                max_up_step = max(1, int(round(15.0 * dt)))  # +30% per 2.0s tick (+15%/s)
                new_duty = min(raw_target, self.current_duty + max_up_step)
                self.below_deadband_since = None
            elif t_eff <= curve_temp_at_current - 3.0 and raw_target < self.current_duty:
                # Rule 1b: Asymmetric downward hysteresis (>= 3.0 C below upward curve temp for >= 15.0 s)
                if self.below_deadband_since is None:
                    self.below_deadband_since = now_s
                held_s = now_s - self.below_deadband_since
                if held_s >= 15.0 - 1e-6:
                    down_step = max(1, int(round(1.0 * dt)))  # -2% per 2.0s tick (-1%/s)
                    new_duty = max(min_duty, max(raw_target, self.current_duty - down_step))
                else:
                    new_duty = self.current_duty
            else:
                # Inside [-3.0 C, +0.5 C] anti-hunting deadband: hold steady!
                self.below_deadband_since = None
                new_duty = self.current_duty

        # Rule 3: Secondary Thermal Power Guard (T_eff >= 81.0 C for > 10.0 s @ 100% duty -> -pl 180)
        if t_eff >= 81.0 and new_duty >= 100:
            if self.over_81c_since is None:
                self.over_81c_since = now_s
            elif (now_s - self.over_81c_since) > 10.0 and not self.power_clamped_180w:
                self.log.critical(
                    "CRITICAL THERMAL GUARD: T_eff=%.1f C >= 81.0 C for %.1fs at 100%% blower! "
                    "Clamping GPUs to %d W (nvidia-smi -pl %d).",
                    t_eff,
                    now_s - self.over_81c_since,
                    self.emergency_pl_watts,
                    self.emergency_pl_watts,
                )
                if self.actuator.set_gpu_power_limit(self.emergency_pl_watts):
                    self.power_clamped_180w = True
        else:
            self.over_81c_since = None
            if self.power_clamped_180w and t_eff <= 72.0:
                self.log.warning(
                    "Thermal guard recovery: T_eff=%.1f C <= 72.0 C; restoring GPU power limit to %d W.",
                    t_eff,
                    self.normal_pl_watts,
                )
                if self.actuator.set_gpu_power_limit(self.normal_pl_watts):
                    self.power_clamped_180w = False

        if new_duty != self.current_duty:
            self.log.info(
                "T_eff=%.1f C [%s] -> PWM %d%% (0x%02x)",
                t_eff,
                thermal_zone_name(t_eff),
                new_duty,
                new_duty,
            )
            self.current_duty = new_duty
            self.actuator.set_pwm_duty(new_duty, reason=f"T_eff={t_eff:.1f}C")

        return new_duty

    def shutdown_failsafe(self, signame: str = "SIGTERM") -> None:
        """Force 100% (0x64) blower speed before daemon exit."""
        self.log.warning("Received %s — setting fail-safe 100%% (0x64) blower speed before exit.", signame)
        self.current_duty = 100
        self.actuator.set_pwm_duty(100, reason=f"SHUTDOWN_{signame}")


# ==============================================================================
# Built-In Verification Suite (`--self-test`)
# ==============================================================================

def run_self_test() -> int:
    """Comprehensive deterministic verification of curves, hysteresis, IPMI bytes, and fail-safes."""
    print("=== Running V100 Cooling Daemon Self-Test Suite ===")

    # 1. Verify Table 6A AI-CLS8 & AI-CLS6 Zone 0-4 Breakpoints
    assert target_duty_from_temp(30.0, "AI-CLS8") == 30   # 0x1e
    assert target_duty_from_temp(45.0, "AI-CLS8") == 30   # 0x1e
    assert target_duty_from_temp(60.0, "AI-CLS8") == 50   # 0x32
    assert target_duty_from_temp(70.0, "AI-CLS8") in (68, 69)  # ~69% design point (225 CFM)
    assert target_duty_from_temp(72.0, "AI-CLS8") == 72   # 0x48
    assert target_duty_from_temp(78.0, "AI-CLS8") == 100  # 0x64
    assert target_duty_from_temp(85.0, "AI-CLS8") == 100  # 0x64

    assert target_duty_from_temp(45.0, "AI-CLS6") == 45   # 0x2d
    assert target_duty_from_temp(60.0, "AI-CLS6") == 72   # 0x48
    assert target_duty_from_temp(72.0, "AI-CLS6") == 96   # 0x60
    assert target_duty_from_temp(78.0, "AI-CLS6") == 100  # 0x64
    print("[PASS] 1. Zone 0-4 PWM curves verified for both AI-CLS8 and AI-CLS6.")

    # 2. Verify TYAN S8030GM2NE IPMI Raw Command Bytes + Fallback 0x05
    cmd_100 = build_tyan_ipmi_pwm_cmd(100, pwm_id=0x05, cmd_byte=0x44)
    assert cmd_100 == ["ipmitool", "raw", "0x2e", "0x44", "0xfd", "0x19", "0x00", "0x05", "0x01", "0x64"]
    cmd_30 = build_tyan_ipmi_pwm_cmd(30, pwm_id=0x05, cmd_byte=0x44)
    assert cmd_30[-1] == "0x1e"

    calls = []
    def mock_fb_runner(cmd, **kwargs):
        calls.append(cmd)
        if cmd[3] == "0x44":
            return subprocess.CompletedProcess(cmd, returncode=1, stdout="", stderr="Invalid command")
        return subprocess.CompletedProcess(cmd, returncode=0, stdout="", stderr="")

    fb_act = HardwareActuator(ipmi_cmd_byte=0x44, fallback_cmd_byte=0x05, dry_run=False, runner=mock_fb_runner)
    assert fb_act.set_pwm_duty(50) is True
    assert fb_act.active_cmd_byte == 0x05
    assert calls[-1][3] == "0x05" and calls[-1][-1] == "0x32"
    print("[PASS] 2. TYAN SYS_FAN_4 IPMI raw command & 0x44->0x05 BMC fallback verified.")

    # 3. Verify Asymmetric Hysteresis (Immediate Upward Ramp, 3C + 15s Hold, -2%/2s Step Down)
    act = HardwareActuator(dry_run=True)
    ctrl = V100CoolingController(act, blower_model="AI-CLS8", poll_interval_s=2.0)

    def mk5(t_die: float, t_hbm: float) -> List[GpuSample]:
        return [GpuSample(i, t_die, t_hbm) for i in range(5)]

    t = 0.0
    assert ctrl.step_samples(t, mk5(38.0, 40.0)) == 30
    # Immediate ramp up when HBM2 jumps to 70.0 C (GPU die only 66 C -> proves max(GPU, HBM2) tracking!)
    t += 2.0
    d_up1 = ctrl.step_samples(t, mk5(66.0, 70.4))
    assert d_up1 == 60  # Capped by +15%/s (+30% in one 2s tick: 30% -> 60%)
    t += 2.0
    d_up2 = ctrl.step_samples(t, mk5(66.0, 70.4))
    assert d_up2 == 69  # Reaches 69% target on next 2s tick!

    # Small drop to 68.5 C (< 3.0 C drop from ~70.4 C): MUST hold 69% with zero hunting!
    for _ in range(10):
        t += 2.0
        assert ctrl.step_samples(t, mk5(66.0, 68.5)) == 69

    # Large drop to 40.0 C (> 3.0 C drop): must hold 69% for 15.0 s, then step down by -2% per 2s tick!
    t_drop_start = t + 2.0
    for step_idx in range(7):  # t_elapsed = 0, 2, 4, 6, 8, 10, 12, 14 s (< 15 s)
        t = t_drop_start + 2.0 * step_idx
        d_hold = ctrl.step_samples(t, mk5(38.0, 40.0))
        assert d_hold == 69, f"Dropped early at elapsed={2.0*step_idx}s: {d_hold}"

    # At elapsed = 16.0 s (>= 15.0 s): steps down -2% (69% -> 67% -> 65%)
    t = t_drop_start + 16.0
    assert ctrl.step_samples(t, mk5(38.0, 40.0)) == 67
    t += 2.0
    assert ctrl.step_samples(t, mk5(38.0, 40.0)) == 65
    print("[PASS] 3. Asymmetric hysteresis (0s up w/ +15%/s cap; 3C + 15s hold & -2%/2s down) verified.")

    # 4. Verify All 4 Fail-Safe Triggers -> Immediate 100% (0x64)
    # 4a: GPU count drop (4 GPUs < 5 expected)
    def mock_4gpu(cmd, **kwargs):
        out = "\n".join(f"{i}, 52, 54" for i in range(4))
        return subprocess.CompletedProcess(cmd, 0, out, "")

    try:
        query_nvidia_smi_temperatures(expected_gpus=5, runner=mock_4gpu)
        raise AssertionError("Expected TelemetryError on 4/5 GPUs")
    except TelemetryError as err:
        assert ctrl.step_fault(t + 2.0, str(err)) == 100
        assert act.command_history[-1][-1] == "0x64"

    # 4b: Sensor NaN / N/A
    def mock_nan(cmd, **kwargs):
        out = "0, 55, N/A\n1, 55, 57\n2, 54, 56\n3, 55, 57\n4, 53, 55\n"
        return subprocess.CompletedProcess(cmd, 0, out, "")

    try:
        query_nvidia_smi_temperatures(expected_gpus=5, runner=mock_nan)
        raise AssertionError("Expected TelemetryError on N/A HBM2 temp")
    except TelemetryError as err:
        assert ctrl.step_fault(t + 4.0, str(err)) == 100

    # 4c: TimeoutExpired
    def mock_timeout(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, timeout=4.0)

    try:
        query_nvidia_smi_temperatures(expected_gpus=5, runner=mock_timeout)
        raise AssertionError("Expected TelemetryError on timeout")
    except TelemetryError as err:
        assert ctrl.step_fault(t + 6.0, str(err)) == 100

    # 4d: SIGTERM clean shutdown fail-safe
    ctrl.shutdown_failsafe("SIGTERM")
    assert act.command_history[-1][-1] == "0x64"
    print("[PASS] 4. All 4 fail-safe triggers (missing GPU, NaN/N/A, timeout, SIGTERM) -> 0x64 verified.")

    # 5. Verify 81 C > 10 s Secondary Thermal Power Guard (nvidia-smi -pl 180 -> recovery at <= 72 C)
    t = 200.0
    ctrl.step_samples(t, mk5(79.0, 81.5))  # t_over_81 = 0s, duty = 100%
    assert not ctrl.power_clamped_180w
    for dt_step in [4.0, 8.0, 10.0]:
        ctrl.step_samples(t + dt_step, mk5(79.5, 82.0))
        assert not ctrl.power_clamped_180w
    # At +12.0s (> 10.0s): must clamp to 180W!
    ctrl.step_samples(t + 12.0, mk5(80.0, 82.2))
    assert ctrl.power_clamped_180w
    assert act.command_history[-2] == ["nvidia-smi", "-pl", "180"] or act.command_history[-1] == ["nvidia-smi", "-pl", "180"]
    # Cool to 74.0 C (> 72.0 C): remains clamped
    ctrl.step_samples(t + 14.0, mk5(72.0, 74.0))
    assert ctrl.power_clamped_180w
    # Cool to 71.5 C (<= 72.0 C): restores 225W!
    ctrl.step_samples(t + 16.0, mk5(69.5, 71.5))
    assert not ctrl.power_clamped_180w
    assert ["nvidia-smi", "-pl", "225"] in act.command_history
    print("[PASS] 5. 81 C (>10s) nvidia-smi -pl 180 emergency clamp & <=72 C 225W recovery verified.")

    print("=== ALL SELF-TESTS PASSED (100% Spec Compliant) ===")
    return 0


# ==============================================================================
# CLI & Main Daemon Loop
# ==============================================================================

def configure_logging(verbose: bool = False) -> logging.Logger:
    logger = logging.getLogger("v100_cooling")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)

    if os.path.exists("/dev/log"):
        try:
             syslog_h = logging.handlers.SysLogHandler(address="/dev/log")
             syslog_h.setFormatter(logging.Formatter("v100-cooling[%(process)d]: [%(levelname)s] %(message)s"))
             logger.addHandler(syslog_h)
        except OSError:
            pass
    return logger


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="TYAN S8030GM2NE 5x Tesla V100 GPU+HBM2 PWM Cooling Daemon")
    p.add_argument(
        "--blower-model",
        choices=["AI-CLS8", "AI-CLS6"],
        default=os.environ.get("BLOWER_MODEL", "AI-CLS8"),
        help="Locked AC Infinity EC blower curve (default: AI-CLS8 primary 8\"->6\" build)",
    )
    p.add_argument(
        "--expected-gpus",
        type=int,
        default=int(os.environ.get("EXPECTED_GPUS", "5")),
        help="Minimum required healthy V100 GPUs before triggering 100%% fail-safe (default: 5)",
    )
    p.add_argument(
        "--poll-interval",
        type=float,
        default=float(os.environ.get("POLL_INTERVAL_S", "2.0")),
        help="Telemetry polling interval in seconds (default: 2.0)",
    )
    p.add_argument(
        "--pwm-id",
        type=lambda x: int(x, 0),
        default=int(os.environ.get("IPMI_PWM_ID", "0x05"), 0),
        help="TYAN AST2500 PWM channel ID (default: 0x05 = SYS_FAN_4)",
    )
    p.add_argument(
        "--ipmi-cmd-byte",
        type=lambda x: int(x, 0),
        default=int(os.environ.get("IPMI_CMD_BYTE", "0x44"), 0),
        help="TYAN AST2500 raw fan command byte (default: 0x44, auto-fallback to 0x05)",
    )
    p.add_argument("--normal-pl", type=int, default=225, help="Normal GPU power limit in Watts (default: 225)")
    p.add_argument("--emergency-pl", type=int, default=180, help="Emergency >81C power limit in Watts (default: 180)")
    p.add_argument("--dry-run", action="store_true", help="Log IPMI and nvidia-smi commands without executing them")
    p.add_argument("--once", action="store_true", help="Execute a single telemetry/control step and exit")
    p.add_argument("--self-test", action="store_true", help="Run deterministic self-test suite and exit")
    p.add_argument("--verbose", action="store_true", help="Enable debug logging")
    return p.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    if args.self_test:
        return run_self_test()

    logger = configure_logging(verbose=args.verbose)
    actuator = HardwareActuator(
        pwm_id=args.pwm_id,
        ipmi_cmd_byte=args.ipmi_cmd_byte,
        dry_run=args.dry_run,
        logger=logger,
    )
    controller = V100CoolingController(
        actuator=actuator,
        blower_model=args.blower_model,
        poll_interval_s=args.poll_interval,
        normal_pl_watts=args.normal_pl,
        emergency_pl_watts=args.emergency_pl,
        logger=logger,
    )

    running = True

    def _handle_sig(signum: int, _frame: object) -> None:
        nonlocal running
        running = False
        sname = signal.Signals(signum).name
        controller.shutdown_failsafe(sname)

    signal.signal(signal.SIGTERM, _handle_sig)
    signal.signal(signal.SIGINT, _handle_sig)

    logger.info(
        "Starting V100 cooling daemon: model=%s expected_gpus=%d poll=%.1fs pwm_id=0x%02x dry_run=%s",
        args.blower_model,
        args.expected_gpus,
        args.poll_interval,
        args.pwm_id,
        args.dry_run,
    )

    last_t = time.monotonic()
    while running:
        now = time.monotonic()
        dt = now - last_t if now > last_t else args.poll_interval
        last_t = now
        try:
            samples = query_nvidia_smi_temperatures(expected_gpus=args.expected_gpus, timeout_s=4.0)
            controller.step_samples(now, samples, dt_s=dt)
        except TelemetryError as err:
            controller.step_fault(now, str(err))
        except Exception as exc:  # noqa: BLE001
            controller.step_fault(now, f"Unexpected daemon exception: {exc}")

        if args.once or not running:
            break
        sleep_rem = max(0.05, args.poll_interval - (time.monotonic() - now))
        time.sleep(sleep_rem)

    return 0


if __name__ == "__main__":
    sys.exit(main())
