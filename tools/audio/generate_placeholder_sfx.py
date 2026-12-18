#!/usr/bin/env python3
"""
Watney Protocol — Procedural Hard-Sci-Fi Audio Generator (Wave 1)
-----------------------------------------------------------------
Synthesizes 14 non-fatiguing, physically grounded 44.1 kHz 16-bit PCM .wav clips
using pure NumPy + Python stdlib `wave` (zero external dependencies, zero AI audio).

Every clip is engineered as a 1:1 drop-in placeholder that Samuel can swap with
real home foley / 5V peristaltic pump recordings using the exact same filename.

Usage:
    py -3 tools/audio/generate_placeholder_sfx.py
"""

from __future__ import annotations

import math
import os
import sys
import wave
from pathlib import Path
from typing import Dict, Tuple

import numpy as np

SR: int = 44100
TWO_PI: float = 2.0 * math.pi
OUT_DIR: Path = Path(__file__).resolve().parents[2] / "game" / "assets" / "audio"


# ---------------------------------------------------------------------------
# PURE NUMPY DSP PRIMITIVES (ZERO SCIPY DEPENDENCY)
# ---------------------------------------------------------------------------

def pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic-friendly 1/f pink noise via exact spectral shaping."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = np.ones_like(freqs)
    scale[1:] = 1.0 / np.sqrt(freqs[1:])
    scale[0] = 0.0
    out = np.fft.irfft(spec * scale, n=n)
    std = float(np.std(out))
    return out / (std + 1e-12)


def brown_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic-friendly 1/f^2 brownian noise via exact spectral shaping."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = np.zeros_like(freqs)
    scale[1:] = 1.0 / (freqs[1:] + 6.0)
    out = np.fft.irfft(spec * scale, n=n)
    std = float(np.std(out))
    return out / (std + 1e-12)


def fft_bandpass(
    x: np.ndarray,
    low_hz: float = 0.0,
    high_hz: float = 20000.0,
    order: float = 4.0,
) -> np.ndarray:
    """Smooth zero-phase Butterworth-like magnitude filter in frequency domain.
    Circularly periodic — ideal for seamless ambient loops with zero edge click!
    """
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    gain = np.ones_like(freqs)
    if low_hz > 0.0:
        hp = 1.0 / np.sqrt(1.0 + (low_hz / np.maximum(freqs, 1e-6)) ** (2.0 * order))
        hp[0] = 0.0
        gain *= hp
    if high_hz < SR * 0.49:
        lp = 1.0 / np.sqrt(1.0 + (freqs / max(high_hz, 1.0)) ** (2.0 * order))
        gain *= lp
    return np.fft.irfft(spec * gain, n=n)


def fft_peaking_formant(
    x: np.ndarray,
    center_hz: float,
    q: float,
    gain_db: float,
) -> np.ndarray:
    """Gentle resonant spectral bell boost/cut in frequency domain."""
    n = len(x)
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    bw = max(center_hz / max(q, 0.2), 1.0)
    bell = np.exp(-0.5 * ((freqs - center_hz) / (0.5 * bw)) ** 2)
    linear_gain = 10.0 ** (gain_db / 20.0)
    mult = 1.0 + (linear_gain - 1.0) * bell
    return np.fft.irfft(spec * mult, n=n)


def svf_sweep_filter(
    x: np.ndarray,
    cutoff_hz: np.ndarray,
    q: float = 0.9,
    mode: str = "band",
) -> np.ndarray:
    """Time-varying Chamberlin state-variable filter (block-smooth, stable < SR/5)."""
    n = len(x)
    out = np.empty(n, dtype=np.float64)
    low = 0.0
    band = 0.0
    damp = 1.0 / max(q, 0.5)
    f_arr = np.clip(2.0 * np.sin(math.pi * np.clip(cutoff_hz, 20.0, 7500.0) / SR), 0.001, 0.85)
    for i in range(n):
        f = float(f_arr[i])
        low = low + f * band
        high = float(x[i]) - low - damp * band
        band = f * high + band
        if mode == "low":
            out[i] = low
        elif mode == "high":
            out[i] = high
        else:
            out[i] = band
    return out


def raised_cosine_env(n: int, attack_s: float, release_s: float) -> np.ndarray:
    """Click-free raised-cosine fade-in / fade-out envelope."""
    env = np.ones(n, dtype=np.float64)
    a = min(int(attack_s * SR), n // 2)
    r = min(int(release_s * SR), n // 2)
    if a > 0:
        env[:a] = 0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, a, endpoint=False)))
    if r > 0:
        env[-r:] = 0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, r, endpoint=False)))
    return env


def make_seamless_loop(sig: np.ndarray, loop_samples: int, xfade_s: float = 0.75) -> np.ndarray:
    """Equal-power overlap-add crossfade from a longer buffer into exact `loop_samples`.
    Guarantees continuous amplitude and slope across the loop boundary (delta << 0.02).
    """
    xf = min(int(xfade_s * SR), len(sig) - loop_samples, loop_samples // 3)
    if xf <= 0:
        return sig[:loop_samples].copy()
    if sig.ndim == 1:
        base = sig[:loop_samples].copy()
        tail = sig[loop_samples : loop_samples + xf]
        t = np.linspace(0.0, 0.5 * math.pi, xf, endpoint=False)
        fade_in = np.sin(t)
        fade_out = np.cos(t)
        base[:xf] = base[:xf] * fade_in + tail * fade_out
        return base
    else:
        base = sig[:loop_samples, :].copy()
        tail = sig[loop_samples : loop_samples + xf, :]
        t = np.linspace(0.0, 0.5 * math.pi, xf, endpoint=False)[:, None]
        fade_in = np.sin(t)
        fade_out = np.cos(t)
        base[:xf, :] = base[:xf, :] * fade_in + tail * fade_out
        return base


def normalize_peak_db(sig: np.ndarray, target_db: float = -6.0) -> np.ndarray:
    """Peak-normalize signal to exact dBFS target with DC removal."""
    sig = sig - np.mean(sig, axis=0, keepdims=True)
    peak = float(np.max(np.abs(sig)))
    if peak < 1e-12:
        return sig
    target_lin = 10.0 ** (target_db / 20.0)
    return sig * (target_lin / peak)


def soft_limit(sig: np.ndarray, ceiling: float = 0.90) -> np.ndarray:
    """Gentle musical soft-clipper so transients stay warm without hard clipping."""
    return ceiling * np.tanh(sig / ceiling)


def write_wav_pcm16(path: Path, sig: np.ndarray) -> None:
    """Write mono (1D) or stereo (N, 2) float64 [-1, 1] array to 44.1 kHz 16-bit PCM WAV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(sig, -0.99, 0.99)
    pcm = np.round(clipped * 32767.0).astype("<i2")
    channels = 1 if pcm.ndim == 1 else pcm.shape[1]
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# 1-3. SEAMLESS AMBIENT LOOPS (STEREO, NON-FATIGUING, ZERO-CLICK SEAMS)
# ---------------------------------------------------------------------------

def gen_amb_hab_eclss_hum() -> np.ndarray:
    """6.0 s seamless stereo loop: warm pressurized hab ECLSS blower (55/110 Hz) + soft air duct hiss."""
    dur = 6.0
    xf_s = 0.85
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(101)

    # Phase-locked blower harmonics (exact integer cycles over 6.0 s!)
    # 55 Hz -> 330 cycles, 110 Hz -> 660 cycles, 165 Hz -> 990 cycles
    mod = 1.0 + 0.04 * np.sin(TWO_PI * (2.0 / dur) * t)
    hum_l = (
        0.34 * np.sin(TWO_PI * 55.0 * t)
        + 0.22 * np.sin(TWO_PI * 110.0 * t + 0.35)
        + 0.06 * np.sin(TWO_PI * 165.0 * t + 1.1)
        + 0.025 * np.sin(TWO_PI * 220.0 * t + 0.4)
    ) * mod
    hum_r = (
        0.34 * np.sin(TWO_PI * 55.0 * t + 0.14)
        + 0.22 * np.sin(TWO_PI * 110.0 * t + 0.62)
        + 0.06 * np.sin(TWO_PI * 165.0 * t + 1.45)
        + 0.025 * np.sin(TWO_PI * 220.0 * t + 0.85)
    ) * mod

    # Warm stereo duct airflow (decorrelated soft pink/brown blend, rolled off above 1.2 kHz)
    air_l = 0.65 * brown_noise(n_tot, rng) + 0.35 * pink_noise(n_tot, rng)
    air_r = 0.65 * brown_noise(n_tot, rng) + 0.35 * pink_noise(n_tot, rng)
    air_l = fft_bandpass(air_l, low_hz=45.0, high_hz=1150.0, order=3.0)
    air_r = fft_bandpass(air_r, low_hz=45.0, high_hz=1150.0, order=3.0)
    air_l = fft_peaking_formant(air_l, 210.0, q=1.6, gain_db=4.5)
    air_r = fft_peaking_formant(air_r, 235.0, q=1.6, gain_db=4.5)

    # Subtle shared cabin center glue + gentle slow ventilation drift
    drift = 1.0 + 0.06 * np.sin(TWO_PI * (1.0 / dur) * t + 0.5)
    l = hum_l * 0.55 + (0.78 * air_l + 0.22 * air_r) * 0.42 * drift
    r = hum_r * 0.55 + (0.78 * air_r + 0.22 * air_l) * 0.42 * drift
    stereo = np.stack([l, r], axis=1)
    looped = make_seamless_loop(stereo, n_loop, xfade_s=xf_s)
    # Ambient beds sit comfortably at -9.5 dBFS peak (~ -21 dBFS RMS) for zero ear fatigue
    return normalize_peak_db(looped, target_db=-9.5)


def gen_amb_lab_hydro_hum() -> np.ndarray:
    """5.0 s seamless stereo loop: submerged water-circulation burble + soft LED ballast hum."""
    dur = 5.0
    xf_s = 0.75
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(202)

    # Submerged recirculation pump + MeanWell-class LED ballast hum (exact integer cycles over 5.0 s)
    pump = (
        0.24 * np.sin(TWO_PI * 60.0 * t)
        + 0.26 * np.sin(TWO_PI * 120.0 * t + 0.4)
        + 0.07 * np.sin(TWO_PI * 240.0 * t + 0.9)
        + 0.018 * np.sin(TWO_PI * 360.0 * t + 0.2)
    )
    pump_r = (
        0.24 * np.sin(TWO_PI * 60.0 * t + 0.18)
        + 0.26 * np.sin(TWO_PI * 120.0 * t + 0.72)
        + 0.07 * np.sin(TWO_PI * 240.0 * t + 1.15)
        + 0.018 * np.sin(TWO_PI * 360.0 * t + 0.55)
    )

    # Continuous soft water flow bed through NFT pipes & sump (warm low-fatigue roll-off)
    flow_l = fft_bandpass(pink_noise(n_tot, rng), low_hz=160.0, high_hz=1750.0, order=3.0)
    flow_r = fft_bandpass(pink_noise(n_tot, rng), low_hz=160.0, high_hz=1750.0, order=3.0)
    flow_l = fft_peaking_formant(flow_l, 480.0, q=1.5, gain_db=4.0)
    flow_r = fft_peaking_formant(flow_r, 560.0, q=1.5, gain_db=4.0)

    # Organic Minnaert rising-pitch air-stone & sump-return micro-bubbles
    # Wrapped circularly modulo `n_loop` so bubbles crossing the loop boundary have ZERO seam jump!
    bub_l = np.zeros(n_loop, dtype=np.float64)
    bub_r = np.zeros(n_loop, dtype=np.float64)
    n_bubbles = 135
    for _ in range(n_bubbles):
        start = int(rng.uniform(0.0, n_loop))
        b_dur = float(rng.uniform(0.018, 0.055))
        bn = max(64, int(b_dur * SR))
        bt = np.arange(bn, dtype=np.float64) / SR
        f0 = float(rng.uniform(340.0, 1180.0))
        # Real rising-frequency bubble chirp (Minnaert physics)
        f_inst = f0 * (1.0 + 0.42 * (bt / b_dur))
        phase = TWO_PI * np.cumsum(f_inst) / SR
        env = np.sin(math.pi * (bt / b_dur)) ** 1.6 * np.exp(-bt / (b_dur * 0.45))
        amp = float(rng.uniform(0.035, 0.14))
        pan = float(rng.uniform(0.22, 0.78))
        grain = amp * env * np.sin(phase)
        idxs = (start + np.arange(bn)) % n_loop
        bub_l[idxs] += grain * math.cos(pan * 0.5 * math.pi)
        bub_r[idxs] += grain * math.sin(pan * 0.5 * math.pi)

    bub_l = fft_bandpass(bub_l, low_hz=240.0, high_hz=1750.0, order=2.5)
    bub_r = fft_bandpass(bub_r, low_hz=240.0, high_hz=1750.0, order=2.5)

    bed_l = pump * 0.42 + flow_l * 0.24
    bed_r = pump_r * 0.42 + flow_r * 0.24
    bed_loop = make_seamless_loop(np.stack([bed_l, bed_r], axis=1), n_loop, xfade_s=xf_s)
    looped = bed_loop + np.stack([bub_l, bub_r], axis=1) * 0.85
    return normalize_peak_db(looped, target_db=-9.5)


def gen_amb_mars_wind_helmet() -> np.ndarray:
    """6.0 s seamless stereo loop: eerie muffled 8.75 mbar Martian wind + faint xEMU PLSS fan whisper."""
    dur = 6.0
    xf_s = 0.90
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(303)

    # Slow eerie Martian gust modulation (integer-cycle LFOs over 6.0 s)
    gust_l = 0.62 + 0.28 * np.sin(TWO_PI * (1.0 / dur) * t + 0.2) + 0.12 * np.sin(TWO_PI * (2.0 / dur) * t + 1.3)
    gust_r = 0.62 + 0.28 * np.sin(TWO_PI * (1.0 / dur) * t + 0.85) + 0.12 * np.sin(TWO_PI * (2.0 / dur) * t + 2.1)

    # Thin CO2 wind heard muffled through polycarbonate EVA visor & helmet shell (< 520 Hz)
    wind_l = brown_noise(n_tot, rng)
    wind_r = brown_noise(n_tot, rng)
    wind_l = fft_bandpass(wind_l, low_hz=35.0, high_hz=460.0, order=3.5)
    wind_r = fft_bandpass(wind_r, low_hz=35.0, high_hz=460.0, order=3.5)
    # Hollow desolate low-mid resonance (~135 Hz & ~260 Hz)
    wind_l = fft_peaking_formant(wind_l, 132.0, q=2.8, gain_db=7.5)
    wind_r = fft_peaking_formant(wind_r, 146.0, q=2.8, gain_db=7.5)
    wind_l = fft_peaking_formant(wind_l, 265.0, q=3.5, gain_db=4.5)
    wind_r = fft_peaking_formant(wind_r, 282.0, q=3.5, gain_db=4.5)

    # Steady close-in xEMU PLSS helmet CO2-scrubber micro-fan whisper (centered, intimate)
    fan_base = pink_noise(n_tot, rng)
    fan_air = fft_bandpass(fan_base, low_hz=280.0, high_hz=1250.0, order=3.0)
    fan_air = fft_peaking_formant(fan_air, 520.0, q=2.2, gain_db=4.0)
    fan_tone = 0.045 * np.sin(TWO_PI * 180.0 * t) + 0.025 * np.sin(TWO_PI * 360.0 * t + 0.7)
    plss = fan_air * 0.20 + fan_tone

    l = wind_l * gust_l * 0.68 + plss * 0.55
    r = wind_r * gust_r * 0.68 + plss * 0.55
    stereo = np.stack([l, r], axis=1)
    looped = make_seamless_loop(stereo, n_loop, xfade_s=xf_s)
    return normalize_peak_db(looped, target_db=-9.0)


# ---------------------------------------------------------------------------
# 4-14. INTERACTIVE MECHANICAL, LAB FOLEY & UI TELEMETRY (MONO, -6 dBFS)
# ---------------------------------------------------------------------------

def gen_sfx_airlock_depress() -> np.ndarray:
    """2.2 s mono: controlled valve hiss sweeping down in pressure + vacuum silence settle."""
    dur = 2.2
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(404)

    # Opening pneumatic relief valve clunk at t=0.01..0.07 s
    valve_pop = np.exp(-t / 0.022) * (
        0.55 * np.sin(TWO_PI * 135.0 * t) + 0.28 * np.sin(TWO_PI * 410.0 * t)
    )

    # Swept bandpass air-dump hiss (2600 Hz -> 140 Hz as pressure falls 101.3 -> 0.6 kPa)
    src = 0.65 * pink_noise(n, rng) + 0.35 * rng.standard_normal(n)
    frac = np.clip(t / 1.95, 0.0, 1.0)
    cutoff = 2400.0 * ((140.0 / 2400.0) ** (frac ** 0.85))
    hiss = svf_sweep_filter(src, cutoff, q=1.15, mode="band")

    # Secondary high-velocity nozzle hiss that fades faster as pressure drops
    nozzle = fft_bandpass(rng.standard_normal(n), low_hz=1400.0, high_hz=6800.0, order=2.0)
    nozzle_env = np.clip(t / 0.08, 0.0, 1.0) * ((1.0 - frac) ** 2.4)

    # Main pressure-decay envelope settling into near-vacuum quiet by ~1.95 s
    main_env = np.clip(t / 0.09, 0.0, 1.0) * ((1.0 - frac) ** 1.35)

    # Final solenoid valve-closed seat click at t=2.02 s
    click_t = np.maximum(0.0, t - 2.02)
    click_mask = (t >= 2.02).astype(np.float64)
    end_click = click_mask * np.exp(-click_t / 0.014) * (
        0.30 * np.sin(TWO_PI * 320.0 * click_t) + 0.18 * np.sin(TWO_PI * 1180.0 * click_t)
    )

    sig = valve_pop * 0.50 + hiss * main_env * 1.15 + nozzle * nozzle_env * 0.22 + end_click
    sig *= raised_cosine_env(n, 0.008, 0.04)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_airlock_repress() -> np.ndarray:
    """2.2 s mono: pressurization rush rising smoothly to 101.3 kPa + final equalization click."""
    dur = 2.2
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(505)

    # Manifold supply valve crack open at t=0.01 s
    open_pop = np.exp(-t / 0.025) * (
        0.48 * np.sin(TWO_PI * 160.0 * t) + 0.22 * np.sin(TWO_PI * 580.0 * t)
    )

    # Air rush rising in acoustic body as cabin density builds 0.6 -> 101.3 kPa
    src = 0.60 * pink_noise(n, rng) + 0.40 * rng.standard_normal(n)
    frac = np.clip(t / 1.92, 0.0, 1.0)
    cutoff = 190.0 * ((2550.0 / 190.0) ** (frac ** 0.78))
    rush = svf_sweep_filter(src, cutoff, q=1.05, mode="band")

    # Warm pressurized chamber resonance swelling up mid-cycle, then tapering smoothly at 101.3 kPa
    chamber = fft_bandpass(brown_noise(n, rng), low_hz=70.0, high_hz=680.0, order=2.5)
    swell = (np.sin(math.pi * np.clip(frac, 0.0, 1.0)) ** 0.65) * (0.35 + 0.65 * frac)
    taper = np.where(t > 1.72, np.clip((1.98 - t) / 0.26, 0.0, 1.0), 1.0)

    # Crisp 101.3 kPa equalization solenoid click at t=2.00 s
    eq_t = np.maximum(0.0, t - 2.00)
    eq_mask = (t >= 2.00).astype(np.float64)
    eq_click = eq_mask * np.exp(-eq_t / 0.018) * (
        0.44 * np.sin(TWO_PI * 440.0 * eq_t)
        + 0.30 * np.sin(TWO_PI * 1580.0 * eq_t)
        + 0.16 * np.sin(TWO_PI * 2650.0 * eq_t)
    )

    sig = open_pop * 0.42 + (rush * 1.05 + chamber * 0.48) * swell * taper + eq_click
    sig *= raised_cosine_env(n, 0.008, 0.04)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_airlock_hatch_slide() -> np.ndarray:
    """1.1 s mono: heavy titanium pressure-dog unlatch clunk + damped pneumatic slide."""
    dur = 1.1
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(606)

    # 1. Heavy titanium locking-dog unlatch clunk (0.00..0.18 s)
    clunk_env = np.exp(-t / 0.042)
    f_drop = 108.0 - 38.0 * np.clip(t / 0.06, 0.0, 1.0)
    clunk_body = clunk_env * np.sin(TWO_PI * np.cumsum(f_drop) / SR)
    metal_ring = np.exp(-t / 0.055) * (
        0.34 * np.sin(TWO_PI * 425.0 * t)
        + 0.24 * np.sin(TWO_PI * 812.0 * t)
        + 0.14 * np.sin(TWO_PI * 1490.0 * t)
    )
    dog_hit = fft_bandpass(rng.standard_normal(n), 300.0, 3200.0, 2.0) * np.exp(-t / 0.016) * 0.45

    # 2. Damped heavy motorized pneumatic hatch slide (0.12..0.95 s)
    s_start, s_end = 0.11, 0.94
    s_u = np.clip((t - s_start) / (s_end - s_start), 0.0, 1.0)
    slide_env = np.where((t >= s_start) & (t <= s_end), np.sin(math.pi * s_u) ** 0.75, 0.0)
    # Servo actuator motor purr + mechanical track roller rumble + pneumatic bleed
    servo_hz = 135.0 + 38.0 * np.sin(math.pi * s_u)
    servo = 0.22 * np.sin(TWO_PI * np.cumsum(servo_hz) / SR) + 0.10 * np.sin(TWO_PI * 2.0 * np.cumsum(servo_hz) / SR)
    track = fft_bandpass(pink_noise(n, rng), low_hz=95.0, high_hz=920.0, order=2.5) * 0.55
    pneu = fft_bandpass(rng.standard_normal(n), low_hz=1200.0, high_hz=4400.0, order=2.0) * 0.16

    # 3. Soft damped rubber-stop catch at end of travel (0.91..1.07 s)
    stop_t = np.maximum(0.0, t - 0.91)
    stop_mask = (t >= 0.91).astype(np.float64)
    stop_thump = stop_mask * np.exp(-stop_t / 0.032) * (
        0.48 * np.sin(TWO_PI * 92.0 * stop_t) + 0.18 * np.sin(TWO_PI * 310.0 * stop_t)
    )

    sig = (clunk_body * 0.75 + metal_ring * 0.42 + dog_hit) + (servo + track + pneu) * slide_env + stop_thump
    sig *= raised_cosine_env(n, 0.004, 0.03)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_door_slide() -> np.ndarray:
    """0.45 s mono: smooth quiet interior pocket-door glide + soft magnetic catch."""
    dur = 0.45
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(707)

    # Smooth rail glide (0.00..0.37 s)
    u = np.clip(t / 0.37, 0.0, 1.0)
    glide_env = np.where(t <= 0.37, np.sin(math.pi * u) ** 0.85, 0.0)
    rail = fft_bandpass(pink_noise(n, rng), low_hz=220.0, high_hz=1450.0, order=2.5)
    rail = fft_peaking_formant(rail, 520.0, q=2.0, gain_db=4.5)
    brush = fft_bandpass(rng.standard_normal(n), low_hz=1400.0, high_hz=3600.0, order=2.0) * 0.14

    # Soft magnetic catch click at t=0.355 s
    ct = np.maximum(0.0, t - 0.355)
    cmask = (t >= 0.355).astype(np.float64)
    catch = cmask * np.exp(-ct / 0.016) * (
        0.52 * np.sin(TWO_PI * 240.0 * ct)
        + 0.34 * np.sin(TWO_PI * 1050.0 * ct)
        + 0.16 * np.sin(TWO_PI * 2250.0 * ct)
    )

    sig = (rail * 0.55 + brush) * glide_env + catch * 0.72
    sig *= raised_cosine_env(n, 0.006, 0.025)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_switch_click() -> np.ndarray:
    """0.09 s mono: crisp tactile aerospace toggle switch snap."""
    dur = 0.09
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(808)

    # Two-stage micro-switch transient: rocker break at 2 ms, crisp detent snap at 17 ms
    t1 = np.maximum(0.0, t - 0.002)
    m1 = (t >= 0.002).astype(np.float64)
    snap1 = m1 * np.exp(-t1 / 0.0045) * (
        0.38 * np.sin(TWO_PI * 1650.0 * t1)
        + 0.25 * np.sin(TWO_PI * 3400.0 * t1)
        + 0.35 * fft_bandpass(rng.standard_normal(n), 900.0, 5800.0, 2.0)
    )

    t2 = np.maximum(0.0, t - 0.017)
    m2 = (t >= 0.017).astype(np.float64)
    snap2 = m2 * np.exp(-t2 / 0.009) * (
        0.55 * np.sin(TWO_PI * 620.0 * t2)
        + 0.45 * np.sin(TWO_PI * 2180.0 * t2)
        + 0.28 * np.sin(TWO_PI * 4420.0 * t2)
        + 0.45 * fft_bandpass(rng.standard_normal(n), 1100.0, 7200.0, 2.0)
    )

    sig = snap1 * 0.55 + snap2
    sig *= raised_cosine_env(n, 0.001, 0.015)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_peristaltic_dose() -> np.ndarray:
    """0.85 s mono: rhythmic 5V peristaltic roller pulse + soft fluid squirt (Samuel's #1 swap target!)."""
    dur = 0.85
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(909)

    # 5V miniature geared DC motor spin-up -> steady -> spin-down envelope
    run_env = raised_cosine_env(n, 0.045, 0.095)
    rpm_curve = 1.0 - 0.14 * np.exp(-t / 0.06) - 0.28 * np.clip((t - 0.72) / 0.13, 0.0, 1.0)

    # Planetary gear whine + 3-roller silicone tube squeeze modulation (~7.5 Hz roller cadence)
    f_motor = 238.0 * rpm_curve
    phase = TWO_PI * np.cumsum(f_motor) / SR
    roller_mod = 0.68 + 0.32 * np.sin(TWO_PI * 7.6 * t - 0.4) ** 2
    motor = (
        0.42 * np.sin(phase)
        + 0.28 * np.sin(2.0 * phase + 0.5)
        + 0.14 * np.sin(3.0 * phase + 1.1)
        + 0.07 * np.sin(5.0 * phase + 0.3)
    ) * roller_mod

    # Silicone tubing squeeze friction + subtle wet fluid pulse on each roller stroke
    squirt_noise = fft_bandpass(pink_noise(n, rng), low_hz=450.0, high_hz=3100.0, order=2.5)
    squirt_pulses = np.maximum(0.0, np.sin(TWO_PI * 7.6 * t - 0.2)) ** 3.0
    wet_droplets = squirt_noise * squirt_pulses * 0.36

    # Gentle low-end chassis vibration (mounted on sump bracket)
    chassis = 0.18 * np.sin(TWO_PI * 79.0 * t) * roller_mod

    sig = (motor * 0.58 + wet_droplets + chassis) * run_env
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_harvest_snip() -> np.ndarray:
    """0.35 s mono: crisp stainless shears snip + fresh leafy crunch."""
    dur = 0.35
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1010)

    # 1. Stainless shears blade shear (0.005..0.11 s)
    ts = np.maximum(0.0, t - 0.005)
    ms = (t >= 0.005).astype(np.float64)
    blade_noise = fft_bandpass(rng.standard_normal(n), low_hz=2600.0, high_hz=9200.0, order=2.0)
    shears = ms * np.exp(-ts / 0.018) * (
        0.45 * blade_noise
        + 0.35 * np.sin(TWO_PI * 3150.0 * ts)
        + 0.24 * np.sin(TWO_PI * 5840.0 * ts)
    )

    # 2. Fresh crisp lettuce/stem fibrous snap bursts (0.04..0.28 s)
    crunch = np.zeros(n, dtype=np.float64)
    fiber_times = [0.042, 0.068, 0.095, 0.128, 0.162, 0.198, 0.235]
    for idx, ft in enumerate(fiber_times):
        start = int(ft * SR)
        glen = int(rng.uniform(0.014, 0.032) * SR)
        if start + glen >= n:
            continue
        gt = np.arange(glen, dtype=np.float64) / SR
        grain = rng.standard_normal(glen) * np.exp(-gt / 0.0065)
        amp = float(rng.uniform(0.35, 0.85)) * (1.0 - 0.08 * idx)
        crunch[start : start + glen] += amp * grain
    crunch = fft_bandpass(crunch, low_hz=900.0, high_hz=6800.0, order=2.0)
    crunch = fft_peaking_formant(crunch, 2400.0, q=1.8, gain_db=5.0)

    sig = shears * 0.72 + crunch * 0.85
    sig *= raised_cosine_env(n, 0.002, 0.035)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_footstep_tile() -> np.ndarray:
    """0.18 s mono: soft indoor rubber-sole step on basalt-concrete tile."""
    dur = 0.18
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1111)

    # Heel-strike damped floor thump (115 Hz -> 52 Hz)
    f_thump = 52.0 + 68.0 * np.exp(-t / 0.018)
    thump = np.exp(-t / 0.028) * np.sin(TWO_PI * np.cumsum(f_thump) / SR)

    # Subtle concrete-tile slap + rubber sole scuff (0.01..0.09 s)
    scuff = fft_bandpass(pink_noise(n, rng), low_hz=320.0, high_hz=2100.0, order=2.5)
    scuff_env = np.exp(-t / 0.022) * 0.55 + np.exp(-((t - 0.048) ** 2) / (2.0 * 0.016 ** 2)) * 0.25

    sig = thump * 0.78 + scuff * scuff_env * 0.42
    sig *= raised_cosine_env(n, 0.003, 0.035)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_footstep_regolith() -> np.ndarray:
    """0.22 s mono: muffled low-pass crunching EVA boot step on dry Martian gravel."""
    dur = 0.22
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1212)

    # Heavy EVA boot-sole weight transfer thud
    f_boot = 44.0 + 48.0 * np.exp(-t / 0.024)
    thud = np.exp(-t / 0.038) * np.sin(TWO_PI * np.cumsum(f_boot) / SR)

    # Multi-grain basaltic gravel crunch (muffled through EVA boot & helmet < 1.85 kHz)
    gravel = np.zeros(n, dtype=np.float64)
    for _ in range(34):
        st = int(rng.uniform(0.006, 0.145) * SR)
        gl = int(rng.uniform(0.005, 0.016) * SR)
        if st + gl >= n:
            continue
        gt = np.arange(gl, dtype=np.float64) / SR
        amp = float(rng.uniform(0.18, 0.75)) * math.exp(-((st / SR) - 0.045) ** 2 / (2.0 * 0.048 ** 2))
        gravel[st : st + gl] += amp * rng.standard_normal(gl) * np.exp(-gt / 0.004)
    gravel = fft_bandpass(gravel, low_hz=180.0, high_hz=1850.0, order=3.0)

    sig = thud * 0.65 + gravel * 0.95
    sig *= raised_cosine_env(n, 0.004, 0.045)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_ui_beep_ok() -> np.ndarray:
    """0.14 s mono: subtle clean dual-tone NASA telemetry acknowledge chirp."""
    dur = 0.14
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Tone 1: 1320 Hz (0.00..0.058 s) -> Tone 2: 1760 Hz (0.054..0.134 s), soft warm overtone
    m1 = np.where((t >= 0.002) & (t <= 0.058), np.sin(math.pi * np.clip((t - 0.002) / 0.056, 0.0, 1.0)) ** 0.7, 0.0)
    m2 = np.where((t >= 0.052) & (t <= 0.134), np.sin(math.pi * np.clip((t - 0.052) / 0.082, 0.0, 1.0)) ** 0.7, 0.0)

    tone1 = m1 * (0.85 * np.sin(TWO_PI * 1320.0 * t) + 0.12 * np.sin(TWO_PI * 2640.0 * t))
    tone2 = m2 * (0.85 * np.sin(TWO_PI * 1760.0 * t) + 0.10 * np.sin(TWO_PI * 3520.0 * t))

    sig = tone1 * 0.80 + tone2
    sig *= raised_cosine_env(n, 0.003, 0.012)
    return normalize_peak_db(sig, target_db=-6.0)


def gen_sfx_ui_alert_warn() -> np.ndarray:
    """0.42 s mono: measured two-pulse caution alert tone (SPE storm / low O2 / pH drift)."""
    dur = 0.42
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

    # Two calm, unmistakable NASA Master-Caution-style pulses (880 Hz + soft fifth 1320 Hz)
    p1 = np.where((t >= 0.010) & (t <= 0.165), np.sin(math.pi * np.clip((t - 0.010) / 0.155, 0.0, 1.0)) ** 0.55, 0.0)
    p2 = np.where((t >= 0.215) & (t <= 0.395), np.sin(math.pi * np.clip((t - 0.215) / 0.180, 0.0, 1.0)) ** 0.55, 0.0)
    env = p1 + p2

    carrier = (
        0.72 * np.sin(TWO_PI * 880.0 * t)
        + 0.24 * np.sin(TWO_PI * 1318.5 * t)
        + 0.08 * np.sin(TWO_PI * 440.0 * t)
    )
    sig = carrier * env
    sig *= raised_cosine_env(n, 0.004, 0.018)
    return normalize_peak_db(sig, target_db=-6.0)


# ---------------------------------------------------------------------------
# MANIFEST & VERIFICATION
# ---------------------------------------------------------------------------

GENERATORS: Dict[str, Tuple[callable, bool]] = {
    # (generator_fn, is_seamless_loop)
    "amb_hab_eclss_hum.wav": (gen_amb_hab_eclss_hum, True),
    "amb_lab_hydro_hum.wav": (gen_amb_lab_hydro_hum, True),
    "amb_mars_wind_helmet.wav": (gen_amb_mars_wind_helmet, True),
    "sfx_airlock_depress.wav": (gen_sfx_airlock_depress, False),
    "sfx_airlock_repress.wav": (gen_sfx_airlock_repress, False),
    "sfx_airlock_hatch_slide.wav": (gen_sfx_airlock_hatch_slide, False),
    "sfx_door_slide.wav": (gen_sfx_door_slide, False),
    "sfx_switch_click.wav": (gen_sfx_switch_click, False),
    "sfx_peristaltic_dose.wav": (gen_sfx_peristaltic_dose, False),
    "sfx_harvest_snip.wav": (gen_sfx_harvest_snip, False),
    "sfx_footstep_tile.wav": (gen_sfx_footstep_tile, False),
    "sfx_footstep_regolith.wav": (gen_sfx_footstep_regolith, False),
    "sfx_ui_beep_ok.wav": (gen_sfx_ui_beep_ok, False),
    "sfx_ui_alert_warn.wav": (gen_sfx_ui_alert_warn, False),
}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    errors = []

    print(f"Generating {len(GENERATORS)} procedural WAV assets -> {OUT_DIR}")
    print(f"{'Filename':<30} {'Ch':>2} {'Dur(s)':>7} {'Size(KB)':>9} {'Peak':>7} {'RMS':>7} {'SeamΔ':>8}")
    print("-" * 78)

    for fname, (fn, is_loop) in GENERATORS.items():
        sig = fn()
        out_path = OUT_DIR / fname
        write_wav_pcm16(out_path, sig)

        size_bytes = out_path.stat().st_size
        total_bytes += size_bytes
        peak = float(np.max(np.abs(sig)))
        rms = float(np.sqrt(np.mean(sig ** 2)))
        ch = 1 if sig.ndim == 1 else sig.shape[1]
        dur = len(sig) / SR

        seam_str = "   n/a  "
        if is_loop:
            seam_delta = float(np.max(np.abs(sig[-1] - sig[0])))
            seam_str = f"{seam_delta:8.5f}"
            if seam_delta >= 0.02:
                errors.append(f"{fname}: loop seam delta {seam_delta:.5f} >= 0.02")

        if rms <= 1e-4:
            errors.append(f"{fname}: RMS too low ({rms:.6f})")
        if peak > 0.95:
            errors.append(f"{fname}: peak {peak:.4f} > 0.95 (clipping risk)")

        print(f"{fname:<30} {ch:>2} {dur:>7.2f} {size_bytes / 1024.0:>9.1f} {peak:>7.4f} {rms:>7.4f} {seam_str}")

    total_mb = total_bytes / (1024.0 * 1024.0)
    print("-" * 78)
    print(f"Total audio folder size: {total_mb:.2f} MB (budget <= 8.00 MB)")
    if total_mb > 8.0:
        errors.append(f"Total size {total_mb:.2f} MB exceeds 8.00 MB cap")

    if errors:
        print("\nVERIFICATION FAILED:")
        for e in errors:
            print("  ERROR:", e)
        return 1

    print("\nPASS: All 14 WAV clips verified (non-zero RMS, zero clipping, clean loop seams, <= 8 MB).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
