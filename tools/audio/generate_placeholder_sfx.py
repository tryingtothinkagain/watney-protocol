#!/usr/bin/env python3
"""
Watney Protocol — Diegetic Point-Source Audio Generator (NASA-STD-3001 Vol. 2)
------------------------------------------------------------------------------
Synthesizes 27 non-fatiguing, broadband-natural 44.1 kHz 16-bit PCM .wav clips
using pure NumPy + Python stdlib `wave` (zero SciPy, zero AI audio).

Acoustic Philosophy ("Sources produce noise, not vague locations"):
  - ZERO oppressive pure-tone sine stacks (55/110/165/220 Hz, 60/120/240 Hz).
    Real aerospace fans, pumps, and inverter compressors are broadband-dominant
    with any motor fundamental <= -18 dB below the broadband airflow/fluid bed.
  - All continuous 3D point-source loops are MONO (clean 3D spatialization + half
    disk size) and normalized gently to -18.0 dBFS peak (zero ear fatigue!).
  - Only the intimate xEMU helmet PLSS airflow whisper is stereo (-18.0 dBFS).
  - Total audio pack strictly < 7.5 MB.

Usage:
    py -3 tools/audio/generate_placeholder_sfx.py
"""

from __future__ import annotations

import math
import sys
import wave
from pathlib import Path
from typing import Callable, Dict, Tuple

import numpy as np

SR: int = 44100
TWO_PI: float = 2.0 * math.pi
OUT_DIR: Path = Path(__file__).resolve().parents[2] / "game" / "assets" / "audio"

# Legacy global location-drone files replaced by physical 3D point-source architecture
RETIRED_FILES = (
    "amb_hab_eclss_hum.wav",
    "amb_lab_hydro_hum.wav",
    "amb_mars_wind_helmet.wav",
)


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
    return out / (float(np.std(out)) + 1e-12)


def brown_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic-friendly 1/f^2 brownian noise via exact spectral shaping."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = np.zeros_like(freqs)
    scale[1:] = 1.0 / (freqs[1:] + 6.0)
    out = np.fft.irfft(spec * scale, n=n)
    return out / (float(np.std(out)) + 1e-12)


def fft_bandpass(
    x: np.ndarray,
    low_hz: float = 0.0,
    high_hz: float = 20000.0,
    order: float = 4.0,
) -> np.ndarray:
    """Smooth zero-phase Butterworth-like filter in FFT domain (circularly periodic)."""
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


def make_seamless_loop(sig: np.ndarray, loop_samples: int, xfade_s: float = 0.65) -> np.ndarray:
    """Equal-power overlap-add crossfade from a longer buffer into exact `loop_samples`."""
    xf = min(int(xfade_s * SR), len(sig) - loop_samples, loop_samples // 3)
    if xf <= 0:
        return sig[:loop_samples].copy()
    if sig.ndim == 1:
        base = sig[:loop_samples].copy()
        tail = sig[loop_samples : loop_samples + xf]
        t = np.linspace(0.0, 0.5 * math.pi, xf, endpoint=False)
        base[:xf] = base[:xf] * np.sin(t) + tail * np.cos(t)
        return base
    base = sig[:loop_samples, :].copy()
    tail = sig[loop_samples : loop_samples + xf, :]
    t = np.linspace(0.0, 0.5 * math.pi, xf, endpoint=False)[:, None]
    base[:xf, :] = base[:xf, :] * np.sin(t) + tail * np.cos(t)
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
# 1. XEMU HELMET PLSS WHISPER (STEREO, -18 dBFS, ZERO ROAR / ZERO WHINE)
# ---------------------------------------------------------------------------

def gen_amb_xemu_plss_whisper() -> np.ndarray:
    """6.0 s stereo seamless loop: intimate laminar visor-defog airflow whisper + slow 0.167 Hz breath swell.
    Zero roaring Mars wind, zero 180/360 Hz motor whine — true 0.6 kPa acoustic isolation!
    """
    dur = 6.0
    xf_s = 0.85
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1301)

    # Laminar visor-defog air sweep across polycarbonate dome (broadband-only 180..1250 Hz)
    air_l = 0.55 * pink_noise(n_tot, rng) + 0.45 * brown_noise(n_tot, rng)
    air_r = 0.55 * pink_noise(n_tot, rng) + 0.45 * brown_noise(n_tot, rng)
    air_l = fft_bandpass(air_l, low_hz=170.0, high_hz=1280.0, order=3.0)
    air_r = fft_bandpass(air_r, low_hz=170.0, high_hz=1280.0, order=3.0)
    air_l = fft_peaking_formant(air_l, 420.0, q=1.3, gain_db=3.0)
    air_r = fft_peaking_formant(air_r, 455.0, q=1.3, gain_db=3.0)

    # Very subtle 0.167 Hz (1 cycle per 6.0 s = ~10 breaths/min calm EVA cadence) demand-regulator swell
    breath_l = 0.86 + 0.14 * np.sin(TWO_PI * (1.0 / dur) * t)
    breath_r = 0.86 + 0.14 * np.sin(TWO_PI * (1.0 / dur) * t + 0.18)

    # Tight intimate stereo field (80% shared center helmet dome)
    l = (0.80 * air_l + 0.20 * air_r) * breath_l
    r = (0.80 * air_r + 0.20 * air_l) * breath_r
    looped = make_seamless_loop(np.stack([l, r], axis=1), n_loop, xfade_s=xf_s)
    return normalize_peak_db(looped, target_db=-18.0)


# ---------------------------------------------------------------------------
# 2-13. MONO 3D DIEGETIC POINT-SOURCE LOOPS (BROADBAND-DOMINANT, -18 dBFS)
# ---------------------------------------------------------------------------

def gen_loop_cdra_airflow() -> np.ndarray:
    """4.0 s mono loop: soft pleated-HEPA broadband CDRA/AHU air intake (80..950 Hz)."""
    dur = 4.0
    xf_s = 0.65
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1401)

    bed = 0.60 * pink_noise(n_tot, rng) + 0.40 * brown_noise(n_tot, rng)
    bed = fft_bandpass(bed, low_hz=80.0, high_hz=950.0, order=3.0)
    bed = fft_peaking_formant(bed, 240.0, q=1.2, gain_db=3.0)
    # Slow airflow turbulence flutter (non-tonal)
    mod = 0.94 + 0.06 * np.sin(TWO_PI * (1.0 / dur) * t + 0.4)
    # Barely-there blower fundamental <= -20 dB below broadband bed
    sub = 0.06 * np.sin(TWO_PI * 72.0 * t)
    sig = bed * mod + sub
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_pump_glycol() -> np.ndarray:
    """3.5 s mono loop: soft rubber-mounted glycol circulation pump purr (70..320 Hz)."""
    dur = 3.5
    xf_s = 0.60
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1402)

    fluid = fft_bandpass(brown_noise(n_tot, rng), low_hz=68.0, high_hz=320.0, order=3.5)
    fluid = fft_peaking_formant(fluid, 145.0, q=1.5, gain_db=3.5)
    pipe_wash = fft_bandpass(pink_noise(n_tot, rng), low_hz=180.0, high_hz=620.0, order=3.0) * 0.22
    # Damped impeller fundamental <= -19 dB below broadband fluid bed (integer cycles over 3.5 s: 58.0 Hz -> 203 cycles)
    imp = 0.07 * np.sin(TWO_PI * 58.0 * t)
    sig = fluid + pipe_wash + imp
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_eclss_core() -> np.ndarray:
    """4.5 s mono loop: H1 B-02 central RO/UPA/OGA layered rotary circulation + soft membrane hiss."""
    dur = 4.5
    xf_s = 0.65
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1403)

    rotary = fft_bandpass(brown_noise(n_tot, rng), low_hz=85.0, high_hz=440.0, order=3.0)
    rotary = fft_peaking_formant(rotary, 190.0, q=1.4, gain_db=3.5)
    membrane_hiss = fft_bandpass(pink_noise(n_tot, rng), low_hz=420.0, high_hz=1850.0, order=3.0) * 0.34
    # Gentle slow pressure-accumulator pulse (2 cycles over 4.5 s)
    pulse = 0.90 + 0.10 * np.sin(TWO_PI * (2.0 / dur) * t)
    sub = 0.06 * np.sin(TWO_PI * 84.0 * t)
    sig = (rotary + membrane_hiss) * pulse + sub
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_hydro_sump() -> np.ndarray:
    """4.0 s mono loop: soft submerged DC pump + gentle NFT return water trickle (ZERO 60/120 Hz buzz!)."""
    dur = 4.0
    xf_s = 0.65
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    rng = np.random.default_rng(1404)

    # Soft submerged pump fluid shear (pure broadband 90..380 Hz)
    sub_flow = fft_bandpass(brown_noise(n_tot, rng), low_hz=90.0, high_hz=380.0, order=3.0) * 0.65
    # Gentle gravity NFT return trickle
    trickle = fft_bandpass(pink_noise(n_tot, rng), low_hz=340.0, high_hz=1650.0, order=3.0) * 0.42
    bed = make_seamless_loop(sub_flow + trickle, n_loop, xfade_s=xf_s)

    # Sparse soft water-return droplets wrapped circularly modulo n_loop
    drops = np.zeros(n_loop, dtype=np.float64)
    for _ in range(48):
        start = int(rng.uniform(0.0, n_loop))
        d_dur = float(rng.uniform(0.015, 0.038))
        dn = max(64, int(d_dur * SR))
        dt_arr = np.arange(dn, dtype=np.float64) / SR
        f0 = float(rng.uniform(460.0, 1180.0))
        phase = TWO_PI * np.cumsum(f0 * (1.0 + 0.35 * (dt_arr / d_dur))) / SR
        env = np.sin(math.pi * (dt_arr / d_dur)) ** 1.6 * np.exp(-dt_arr / (d_dur * 0.45))
        idxs = (start + np.arange(dn)) % n_loop
        drops[idxs] += float(rng.uniform(0.06, 0.18)) * env * np.sin(phase)
    drops = fft_bandpass(drops, low_hz=320.0, high_hz=1650.0, order=2.5)
    return normalize_peak_db(bed + drops * 0.55, target_db=-18.0)


def gen_loop_hydro_dwc_bubbles() -> np.ndarray:
    """4.0 s mono loop: delicate aquarium air-stone micro-bubbles (ZERO 60/120 Hz buzz!)."""
    dur = 4.0
    xf_s = 0.60
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    rng = np.random.default_rng(1405)

    # Very soft submerged fizz bed
    fizz = fft_bandpass(pink_noise(n_tot, rng), low_hz=260.0, high_hz=1550.0, order=3.0) * 0.28
    bed = make_seamless_loop(fizz, n_loop, xfade_s=xf_s)

    # Circularly wrapped Minnaert rising-pitch micro-bubbles
    bub = np.zeros(n_loop, dtype=np.float64)
    for _ in range(125):
        start = int(rng.uniform(0.0, n_loop))
        b_dur = float(rng.uniform(0.016, 0.048))
        bn = max(64, int(b_dur * SR))
        bt = np.arange(bn, dtype=np.float64) / SR
        f0 = float(rng.uniform(340.0, 1120.0))
        phase = TWO_PI * np.cumsum(f0 * (1.0 + 0.44 * (bt / b_dur))) / SR
        env = np.sin(math.pi * (bt / b_dur)) ** 1.6 * np.exp(-bt / (b_dur * 0.44))
        idxs = (start + np.arange(bn)) % n_loop
        bub[idxs] += float(rng.uniform(0.05, 0.16)) * env * np.sin(phase)
    bub = fft_bandpass(bub, low_hz=260.0, high_hz=1600.0, order=2.5)
    return normalize_peak_db(bed + bub * 0.85, target_db=-18.0)


def gen_loop_fridge_hum() -> np.ndarray:
    """3.5 s mono loop: ultra-soft modern inverter compressor purr (100..380 Hz broadband-dominant)."""
    dur = 3.5
    xf_s = 0.60
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1406)

    purr = fft_bandpass(brown_noise(n_tot, rng), low_hz=95.0, high_hz=380.0, order=3.5)
    purr = fft_peaking_formant(purr, 175.0, q=1.6, gain_db=3.0)
    # Very gentle inverter micro-fundamental (<= -20 dB below broadband body, integer cycles over 3.5 s)
    inv = 0.055 * np.sin(TWO_PI * 100.0 * t)
    sig = purr + inv
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_cnc_shop() -> np.ndarray:
    """4.5 s mono loop: modulated brushless CNC servo/spindle pass + cyclonic dust extraction."""
    dur = 4.5
    xf_s = 0.65
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1407)

    # Cyclonic shop dust-extraction broadband airflow
    cyclone = fft_bandpass(pink_noise(n_tot, rng), low_hz=140.0, high_hz=2100.0, order=3.0) * 0.72
    # Modulated brushless spindle/servo cutting load (smooth broadband band sweep + subtle damped chatter)
    cut_mod = 0.55 + 0.45 * np.sin(TWO_PI * (2.0 / dur) * t) ** 2
    spindle_noise = fft_bandpass(rng.standard_normal(n_tot), low_hz=520.0, high_hz=2600.0, order=2.5)
    spindle_noise = fft_peaking_formant(spindle_noise, 980.0, q=2.5, gain_db=5.0)
    # Subtle modulated stepper/servo undertone (strictly well below broadband cut)
    f_servo = 310.0 + 75.0 * np.sin(TWO_PI * (2.0 / dur) * t)
    servo = 0.08 * np.sin(TWO_PI * np.cumsum(f_servo) / SR) * cut_mod

    sig = cyclone + spindle_noise * cut_mod * 0.48 + servo
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_gym_treadmill() -> np.ndarray:
    """4.0 s mono loop: damped rubber treadmill belt whir + cushioned 2.5 Hz jogging stride rhythm."""
    dur = 4.0
    xf_s = 0.60
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    rng = np.random.default_rng(1408)

    belt = fft_bandpass(pink_noise(n_tot, rng), low_hz=90.0, high_hz=680.0, order=3.0)
    belt = fft_peaking_formant(belt, 240.0, q=1.5, gain_db=3.5)
    bed = make_seamless_loop(belt * 0.52, n_loop, xfade_s=xf_s)

    # 10 evenly spaced cushioned rubber-deck jogging footfalls over 4.0 s (exact 0.40 s cadence -> seamless!)
    steps = np.zeros(n_loop, dtype=np.float64)
    n_steps = 10
    for si in range(n_steps):
        start = int(round((si / float(n_steps)) * n_loop))
        slen = int(0.095 * SR)
        st = np.arange(slen, dtype=np.float64) / SR
        f_drop = 58.0 + 48.0 * np.exp(-st / 0.020)
        thump = np.exp(-st / 0.030) * np.sin(TWO_PI * np.cumsum(f_drop) / SR)
        scuff = fft_bandpass(pink_noise(slen, rng), 260.0, 1200.0, 2.5) * np.exp(-st / 0.024) * 0.30
        amp = 0.88 if (si % 2 == 0) else 0.78
        idxs = (start + np.arange(slen)) % n_loop
        steps[idxs] += amp * (thump * 0.75 + scuff)
    steps = fft_bandpass(steps, low_hz=45.0, high_hz=950.0, order=2.5)
    return normalize_peak_db(bed + steps * 0.65, target_db=-18.0)


def gen_loop_gym_bike() -> np.ndarray:
    """3.5 s mono loop: smooth magnetic-eddy cycle flywheel whir with gentle 1.43 Hz pedal cadence."""
    dur = 3.5
    xf_s = 0.60
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1409)

    flywheel = fft_bandpass(pink_noise(n_tot, rng), low_hz=140.0, high_hz=1120.0, order=3.0)
    flywheel = fft_peaking_formant(flywheel, 410.0, q=1.8, gain_db=4.0)
    # 5 smooth pedal revolutions over 3.5 s (1.428 Hz -> exact integer cycles!)
    cadence = 0.84 + 0.16 * np.sin(TWO_PI * (5.0 / dur) * t) ** 2
    sig = flywheel * cadence
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_shower_mist() -> np.ndarray:
    """4.0 s mono loop: gentle water-rationed Mars fine-mist shower spray + soft stall patter."""
    dur = 4.0
    xf_s = 0.65
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1410)

    mist = fft_bandpass(pink_noise(n_tot, rng), low_hz=480.0, high_hz=3200.0, order=2.5)
    mist = fft_peaking_formant(mist, 1350.0, q=1.2, gain_db=3.0)
    patter = fft_bandpass(rng.standard_normal(n_tot), low_hz=850.0, high_hz=2600.0, order=2.5) * 0.25
    flutter = 0.94 + 0.06 * np.sin(TWO_PI * (2.0 / dur) * t + 0.7)
    sig = (mist + patter) * flutter
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_kiln_thermal() -> np.ndarray:
    """4.0 s mono loop: deep 1,350 C glycol-jacket thermal thrum (55..240 Hz, non-tonal)."""
    dur = 4.0
    xf_s = 0.65
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(1411)

    rumble = fft_bandpass(brown_noise(n_tot, rng), low_hz=50.0, high_hz=240.0, order=3.5)
    rumble = fft_peaking_formant(rumble, 115.0, q=1.4, gain_db=4.0)
    convect = fft_bandpass(pink_noise(n_tot, rng), low_hz=120.0, high_hz=480.0, order=3.0) * 0.25
    swell = 0.90 + 0.10 * np.sin(TWO_PI * (1.0 / dur) * t)
    sig = (rumble + convect) * swell
    return normalize_peak_db(make_seamless_loop(sig, n_loop, xfade_s=xf_s), target_db=-18.0)


def gen_loop_galley_cook() -> np.ndarray:
    """4.0 s mono loop: subtle induction pan simmer / kettle warmth / gentle basin rinse."""
    dur = 4.0
    xf_s = 0.65
    n_loop = int(round(dur * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    rng = np.random.default_rng(1412)

    simmer = fft_bandpass(pink_noise(n_tot, rng), low_hz=260.0, high_hz=2300.0, order=2.5) * 0.55
    bed = make_seamless_loop(simmer, n_loop, xfade_s=xf_s)

    # Gentle circularly wrapped simmer pops
    pops = np.zeros(n_loop, dtype=np.float64)
    for _ in range(70):
        start = int(rng.uniform(0.0, n_loop))
        plen = int(rng.uniform(0.010, 0.026) * SR)
        pt = np.arange(plen, dtype=np.float64) / SR
        grain = rng.standard_normal(plen) * np.exp(-pt / 0.0055)
        idxs = (start + np.arange(plen)) % n_loop
        pops[idxs] += float(rng.uniform(0.08, 0.26)) * grain
    pops = fft_bandpass(pops, low_hz=620.0, high_hz=2800.0, order=2.5)
    return normalize_peak_db(bed + pops * 0.65, target_db=-18.0)


# ---------------------------------------------------------------------------
# 14-27. INTERACTIVE MECHANICAL, LAB FOLEY, HYGIENE & UI 1-SHOTS (MONO)
# ---------------------------------------------------------------------------

def gen_sfx_airlock_depress() -> np.ndarray:
    """2.2 s mono: controlled valve hiss sweeping down in pressure + vacuum silence settle."""
    dur = 2.2
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(404)

    valve_pop = np.exp(-t / 0.022) * (
        0.55 * np.sin(TWO_PI * 135.0 * t) + 0.28 * np.sin(TWO_PI * 410.0 * t)
    )
    src = 0.65 * pink_noise(n, rng) + 0.35 * rng.standard_normal(n)
    frac = np.clip(t / 1.95, 0.0, 1.0)
    cutoff = 2400.0 * ((140.0 / 2400.0) ** (frac ** 0.85))
    hiss = svf_sweep_filter(src, cutoff, q=1.15, mode="band")

    nozzle = fft_bandpass(rng.standard_normal(n), low_hz=1400.0, high_hz=6800.0, order=2.0)
    nozzle_env = np.clip(t / 0.08, 0.0, 1.0) * ((1.0 - frac) ** 2.4)
    main_env = np.clip(t / 0.09, 0.0, 1.0) * ((1.0 - frac) ** 1.35)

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

    open_pop = np.exp(-t / 0.025) * (
        0.48 * np.sin(TWO_PI * 160.0 * t) + 0.22 * np.sin(TWO_PI * 580.0 * t)
    )
    src = 0.60 * pink_noise(n, rng) + 0.40 * rng.standard_normal(n)
    frac = np.clip(t / 1.92, 0.0, 1.0)
    cutoff = 190.0 * ((2550.0 / 190.0) ** (frac ** 0.78))
    rush = svf_sweep_filter(src, cutoff, q=1.05, mode="band")

    chamber = fft_bandpass(brown_noise(n, rng), low_hz=70.0, high_hz=680.0, order=2.5)
    swell = (np.sin(math.pi * np.clip(frac, 0.0, 1.0)) ** 0.65) * (0.35 + 0.65 * frac)
    taper = np.where(t > 1.72, np.clip((1.98 - t) / 0.26, 0.0, 1.0), 1.0)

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

    clunk_env = np.exp(-t / 0.042)
    f_drop = 108.0 - 38.0 * np.clip(t / 0.06, 0.0, 1.0)
    clunk_body = clunk_env * np.sin(TWO_PI * np.cumsum(f_drop) / SR)
    metal_ring = np.exp(-t / 0.055) * (
        0.34 * np.sin(TWO_PI * 425.0 * t)
        + 0.24 * np.sin(TWO_PI * 812.0 * t)
        + 0.14 * np.sin(TWO_PI * 1490.0 * t)
    )
    dog_hit = fft_bandpass(rng.standard_normal(n), 300.0, 3200.0, 2.0) * np.exp(-t / 0.016) * 0.45

    s_start, s_end = 0.11, 0.94
    s_u = np.clip((t - s_start) / (s_end - s_start), 0.0, 1.0)
    slide_env = np.where((t >= s_start) & (t <= s_end), np.sin(math.pi * s_u) ** 0.75, 0.0)
    servo_hz = 135.0 + 38.0 * np.sin(math.pi * s_u)
    servo = 0.22 * np.sin(TWO_PI * np.cumsum(servo_hz) / SR) + 0.10 * np.sin(TWO_PI * 2.0 * np.cumsum(servo_hz) / SR)
    track = fft_bandpass(pink_noise(n, rng), low_hz=95.0, high_hz=920.0, order=2.5) * 0.55
    pneu = fft_bandpass(rng.standard_normal(n), low_hz=1200.0, high_hz=4400.0, order=2.0) * 0.16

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

    u = np.clip(t / 0.37, 0.0, 1.0)
    glide_env = np.where(t <= 0.37, np.sin(math.pi * u) ** 0.85, 0.0)
    rail = fft_bandpass(pink_noise(n, rng), low_hz=220.0, high_hz=1450.0, order=2.5)
    rail = fft_peaking_formant(rail, 520.0, q=2.0, gain_db=4.5)
    brush = fft_bandpass(rng.standard_normal(n), low_hz=1400.0, high_hz=3600.0, order=2.0) * 0.14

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

    run_env = raised_cosine_env(n, 0.045, 0.095)
    rpm_curve = 1.0 - 0.14 * np.exp(-t / 0.06) - 0.28 * np.clip((t - 0.72) / 0.13, 0.0, 1.0)
    f_motor = 238.0 * rpm_curve
    phase = TWO_PI * np.cumsum(f_motor) / SR
    roller_mod = 0.68 + 0.32 * np.sin(TWO_PI * 7.6 * t - 0.4) ** 2
    motor = (
        0.42 * np.sin(phase)
        + 0.28 * np.sin(2.0 * phase + 0.5)
        + 0.14 * np.sin(3.0 * phase + 1.1)
        + 0.07 * np.sin(5.0 * phase + 0.3)
    ) * roller_mod

    squirt_noise = fft_bandpass(pink_noise(n, rng), low_hz=450.0, high_hz=3100.0, order=2.5)
    squirt_pulses = np.maximum(0.0, np.sin(TWO_PI * 7.6 * t - 0.2)) ** 3.0
    wet_droplets = squirt_noise * squirt_pulses * 0.36
    chassis = 0.18 * np.sin(TWO_PI * 79.0 * t) * roller_mod

    sig = (motor * 0.58 + wet_droplets + chassis) * run_env
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_harvest_snip() -> np.ndarray:
    """0.35 s mono: crisp stainless shears snip + fresh leafy crunch."""
    dur = 0.35
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1010)

    ts = np.maximum(0.0, t - 0.005)
    ms = (t >= 0.005).astype(np.float64)
    blade_noise = fft_bandpass(rng.standard_normal(n), low_hz=2600.0, high_hz=9200.0, order=2.0)
    shears = ms * np.exp(-ts / 0.018) * (
        0.45 * blade_noise
        + 0.35 * np.sin(TWO_PI * 3150.0 * ts)
        + 0.24 * np.sin(TWO_PI * 5840.0 * ts)
    )

    crunch = np.zeros(n, dtype=np.float64)
    for idx, ft in enumerate([0.042, 0.068, 0.095, 0.128, 0.162, 0.198, 0.235]):
        start = int(ft * SR)
        glen = int(rng.uniform(0.014, 0.032) * SR)
        if start + glen >= n:
            continue
        gt = np.arange(glen, dtype=np.float64) / SR
        grain = rng.standard_normal(glen) * np.exp(-gt / 0.0065)
        crunch[start : start + glen] += float(rng.uniform(0.35, 0.85)) * (1.0 - 0.08 * idx) * grain
    crunch = fft_bandpass(crunch, low_hz=900.0, high_hz=6800.0, order=2.0)
    crunch = fft_peaking_formant(crunch, 2400.0, q=1.8, gain_db=5.0)

    sig = shears * 0.72 + crunch * 0.85
    sig *= raised_cosine_env(n, 0.002, 0.035)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_footstep_tile() -> np.ndarray:
    """0.17 s mono: ultra-soft padded sole on cork/mineral tile (90..420 Hz, zero heel clack)."""
    dur = 0.17
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1111)

    # Smooth low-frequency weight transfer cushion (zero sharp sine attack or heel clack)
    pad_thud = fft_bandpass(brown_noise(n, rng), low_hz=75.0, high_hz=260.0, order=3.5)
    thud_env = np.exp(-((t - 0.036) ** 2) / (2.0 * 0.020 ** 2))

    # Very subtle padded rubber/cork sole brush (strictly <= 420 Hz)
    brush = fft_bandpass(pink_noise(n, rng), low_hz=110.0, high_hz=420.0, order=3.5)
    brush_env = np.exp(-((t - 0.058) ** 2) / (2.0 * 0.030 ** 2))

    sig = pad_thud * thud_env * 0.72 + brush * brush_env * 0.34
    sig = fft_bandpass(sig, low_hz=85.0, high_hz=420.0, order=3.0)
    sig *= raised_cosine_env(n, 0.018, 0.055)
    return normalize_peak_db(soft_limit(sig), target_db=-11.5)


def gen_sfx_footstep_regolith() -> np.ndarray:
    """0.22 s mono: muffled low-pass EVA boot crunch on dry Martian gravel (0.6 kPa suit-conducted)."""
    dur = 0.22
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1212)

    f_boot = 42.0 + 44.0 * np.exp(-t / 0.024)
    thud = np.exp(-t / 0.038) * np.sin(TWO_PI * np.cumsum(f_boot) / SR)

    gravel = np.zeros(n, dtype=np.float64)
    for _ in range(34):
        st = int(rng.uniform(0.006, 0.145) * SR)
        gl = int(rng.uniform(0.005, 0.016) * SR)
        if st + gl >= n:
            continue
        gt = np.arange(gl, dtype=np.float64) / SR
        amp = float(rng.uniform(0.18, 0.72)) * math.exp(-((st / SR) - 0.045) ** 2 / (2.0 * 0.048 ** 2))
        gravel[st : st + gl] += amp * rng.standard_normal(gl) * np.exp(-gt / 0.004)
    # Tighter 1.45 kHz low-pass for muffled suit-borne EVA regolith crunch
    gravel = fft_bandpass(gravel, low_hz=160.0, high_hz=1450.0, order=3.0)

    sig = thud * 0.70 + gravel * 0.88
    sig *= raised_cosine_env(n, 0.004, 0.045)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_ui_beep_ok() -> np.ndarray:
    """0.14 s mono: subtle clean dual-tone NASA telemetry acknowledge chirp."""
    dur = 0.14
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR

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

    p1 = np.where((t >= 0.010) & (t <= 0.165), np.sin(math.pi * np.clip((t - 0.010) / 0.155, 0.0, 1.0)) ** 0.55, 0.0)
    p2 = np.where((t >= 0.215) & (t <= 0.395), np.sin(math.pi * np.clip((t - 0.215) / 0.180, 0.0, 1.0)) ** 0.55, 0.0)
    carrier = (
        0.72 * np.sin(TWO_PI * 880.0 * t)
        + 0.24 * np.sin(TWO_PI * 1318.5 * t)
        + 0.08 * np.sin(TWO_PI * 440.0 * t)
    )
    sig = carrier * (p1 + p2)
    sig *= raised_cosine_env(n, 0.004, 0.018)
    return normalize_peak_db(sig, target_db=-6.0)


def gen_sfx_toilet_vac_flush() -> np.ndarray:
    """1.80 s mono: crisp ISS-style vacuum-assist toilet flush + suction valve snap."""
    dur = 1.80
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1501)

    # Opening flush valve pop (0.00..0.05 s)
    pop = np.exp(-t / 0.016) * (0.48 * np.sin(TWO_PI * 210.0 * t) + 0.25 * np.sin(TWO_PI * 690.0 * t))

    # Vacuum suction air-whoosh sweeping down sharply as bowl seals (0.03..1.45 s)
    src = 0.55 * pink_noise(n, rng) + 0.45 * rng.standard_normal(n)
    frac = np.clip((t - 0.03) / 1.38, 0.0, 1.0)
    cutoff = 1850.0 * ((260.0 / 1850.0) ** (frac ** 0.72))
    whoosh = svf_sweep_filter(src, cutoff, q=1.35, mode="band")
    whoosh_env = np.clip((t - 0.02) / 0.08, 0.0, 1.0) * np.where(t < 1.35, 1.0 - 0.35 * frac, np.clip((1.55 - t) / 0.20, 0.0, 1.0))

    # Crisp suction-valve snap shut at t=1.50 s
    st = np.maximum(0.0, t - 1.50)
    smask = (t >= 1.50).astype(np.float64)
    snap = smask * np.exp(-st / 0.018) * (
        0.55 * np.sin(TWO_PI * 165.0 * st)
        + 0.32 * np.sin(TWO_PI * 940.0 * st)
    )

    sig = pop * 0.45 + whoosh * whoosh_env * 1.15 + snap * 0.70
    sig *= raised_cosine_env(n, 0.005, 0.04)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_faucet_wash() -> np.ndarray:
    """1.60 s mono: soft aerated Mars basin handwash rinse + tap shutoff."""
    dur = 1.60
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1502)

    # Aerated low-flow water stream (0.04..1.42 s)
    water = fft_bandpass(pink_noise(n, rng), low_hz=420.0, high_hz=3200.0, order=2.5)
    water = fft_peaking_formant(water, 1180.0, q=1.4, gain_db=3.5)
    env = np.clip((t - 0.03) / 0.14, 0.0, 1.0) * np.where(t <= 1.32, 0.88 + 0.12 * np.sin(TWO_PI * 2.4 * t), np.clip((1.50 - t) / 0.18, 0.0, 1.0))

    # Soft valve shutoff click at 1.46 s
    ct = np.maximum(0.0, t - 1.46)
    cmask = (t >= 1.46).astype(np.float64)
    click = cmask * np.exp(-ct / 0.012) * (0.38 * np.sin(TWO_PI * 520.0 * ct) + 0.22 * np.sin(TWO_PI * 1640.0 * ct))

    sig = water * env * 0.85 + click * 0.45
    sig *= raised_cosine_env(n, 0.006, 0.035)
    return normalize_peak_db(soft_limit(sig), target_db=-6.0)


def gen_sfx_visor_dust_tick() -> np.ndarray:
    """0.08 s mono: faint dry electrostatic sand-grain tick on polycarbonate xEMU visor."""
    dur = 0.08
    n = int(round(dur * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1503)

    t0 = np.maximum(0.0, t - 0.004)
    m0 = (t >= 0.004).astype(np.float64)
    grain = fft_bandpass(rng.standard_normal(n), low_hz=1800.0, high_hz=6200.0, order=2.5)
    # Polycarbonate dome micro-ping + dry electrostatic impulse
    ping = 0.45 * np.sin(TWO_PI * 2450.0 * t0) + 0.30 * np.sin(TWO_PI * 4180.0 * t0)
    sig = m0 * np.exp(-t0 / 0.0055) * (0.65 * grain + 0.35 * ping)
    sig *= raised_cosine_env(n, 0.001, 0.015)
    return normalize_peak_db(soft_limit(sig), target_db=-12.0)


# ---------------------------------------------------------------------------
# MANIFEST & VERIFICATION
# ---------------------------------------------------------------------------

GENERATORS: Dict[str, Tuple[Callable[[], np.ndarray], bool]] = {
    # (generator_fn, is_seamless_loop)
    "amb_xemu_plss_whisper.wav": (gen_amb_xemu_plss_whisper, True),
    "loop_cdra_airflow.wav": (gen_loop_cdra_airflow, True),
    "loop_pump_glycol.wav": (gen_loop_pump_glycol, True),
    "loop_eclss_core.wav": (gen_loop_eclss_core, True),
    "loop_hydro_sump.wav": (gen_loop_hydro_sump, True),
    "loop_hydro_dwc_bubbles.wav": (gen_loop_hydro_dwc_bubbles, True),
    "loop_fridge_hum.wav": (gen_loop_fridge_hum, True),
    "loop_cnc_shop.wav": (gen_loop_cnc_shop, True),
    "loop_gym_treadmill.wav": (gen_loop_gym_treadmill, True),
    "loop_gym_bike.wav": (gen_loop_gym_bike, True),
    "loop_shower_mist.wav": (gen_loop_shower_mist, True),
    "loop_kiln_thermal.wav": (gen_loop_kiln_thermal, True),
    "loop_galley_cook.wav": (gen_loop_galley_cook, True),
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
    "sfx_toilet_vac_flush.wav": (gen_sfx_toilet_vac_flush, False),
    "sfx_faucet_wash.wav": (gen_sfx_faucet_wash, False),
    "sfx_visor_dust_tick.wav": (gen_sfx_visor_dust_tick, False),
}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Remove retired vague location-wide drone WAVs so pack stays lean and clean
    for old_name in RETIRED_FILES:
        old_path = OUT_DIR / old_name
        if old_path.exists():
            old_path.unlink()
            print(f"Retired legacy global drone: {old_name}")
        old_imp = OUT_DIR / (old_name + ".import")
        if old_imp.exists():
            old_imp.unlink()

    total_bytes = 0
    errors = []

    print(f"Generating {len(GENERATORS)} diegetic WAV assets -> {OUT_DIR}")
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
            if peak > 0.16:
                errors.append(f"{fname}: loop peak {peak:.4f} > 0.16 (-16 dBFS ceiling)")

        if rms <= 1e-4:
            errors.append(f"{fname}: RMS too low ({rms:.6f})")
        if peak > 0.95:
            errors.append(f"{fname}: peak {peak:.4f} > 0.95 (clipping risk)")

        print(f"{fname:<30} {ch:>2} {dur:>7.2f} {size_bytes / 1024.0:>9.1f} {peak:>7.4f} {rms:>7.4f} {seam_str}")

    total_mb = total_bytes / (1024.0 * 1024.0)
    print("-" * 78)
    print(f"Total audio folder size: {total_mb:.2f} MB (budget < 7.50 MB)")
    if total_mb >= 7.5:
        errors.append(f"Total size {total_mb:.2f} MB exceeds 7.50 MB cap")

    if errors:
        print("\nVERIFICATION FAILED:")
        for e in errors:
            print("  ERROR:", e)
        return 1

    print(f"\nPASS: All {len(GENERATORS)} WAV clips verified (broadband-natural, -18 dBFS loops, clean seams, < 7.5 MB).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
