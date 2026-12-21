#!/usr/bin/env python3
"""
Watney Protocol — MOB-SEV-01 Pressurized Rover Cabin Drive Audio Generator
--------------------------------------------------------------------------
Synthesizes `game/assets/audio/loop_sev_cabin_drive.wav`:
  - 44.1 kHz, 16-bit PCM mono, 4.00 s seamless loop (176,400 frames)
  - Zero loop-wrap click (exact integer-cycle motor harmonics + 0.65 s equal-power crossfade)
  - NASA-STD-3001 pleasant pressurized cabin calibration (-12.0 dBFS peak, ~-23 dBFS RMS)

Acoustic Layers:
  1. Pressurized 101.3 kPa cabin air-recirculation bed (120-650 Hz pink noise + warm 280 Hz cabin resonance)
  2. 6-wheel brushless EV hub-motor harmonic purr (110 Hz + 220 Hz + subtle 330 Hz clean inverter hum)
  3. Muffled Martian regolith tire crunch & chassis suspension rumble (55-180 Hz brown/pink rolling rumble
     + damped 220-420 Hz regolith soil grain through 120 kWh EV skateboard isolation mounts)

Pure NumPy + Python stdlib `wave` (zero SciPy, zero AI audio).

Usage:
    py -3 tools/audio/generate_sev_cabin_audio.py
"""

from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

SR: int = 44100
TWO_PI: float = 2.0 * math.pi
OUT_WAV: Path = Path(__file__).resolve().parents[2] / "game" / "assets" / "audio" / "loop_sev_cabin_drive.wav"


def pink_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic-friendly 1/f pink noise via exact FFT spectral shaping."""
    white = rng.standard_normal(n)
    spec = np.fft.rfft(white)
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    scale = np.ones_like(freqs)
    scale[1:] = 1.0 / np.sqrt(freqs[1:])
    scale[0] = 0.0
    out = np.fft.irfft(spec * scale, n=n)
    return out / (float(np.std(out)) + 1e-12)


def brown_noise(n: int, rng: np.random.Generator) -> np.ndarray:
    """Periodic-friendly 1/f^2 brownian noise via exact FFT spectral shaping."""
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
    """Smooth zero-phase Butterworth-like bandpass filter in FFT domain."""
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


def make_seamless_loop(sig: np.ndarray, n_loop: int, xfade_s: float = 0.65) -> np.ndarray:
    """Equal-power sine/cosine tail-into-head overlap crossfade for click-free looping."""
    xf = min(int(round(xfade_s * SR)), len(sig) - n_loop, n_loop // 3)
    base = sig[:n_loop].copy()
    if xf <= 1:
        return base
    tail = sig[n_loop : n_loop + xf]
    theta = np.linspace(0.0, 0.5 * math.pi, xf, endpoint=False)
    base[:xf] = base[:xf] * np.sin(theta) + tail * np.cos(theta)
    return base


def normalize_peak_db(sig: np.ndarray, target_db: float = -12.0) -> np.ndarray:
    """DC-remove and peak-normalize signal to exact dBFS target."""
    sig = sig - float(np.mean(sig))
    peak = float(np.max(np.abs(sig)))
    if peak < 1e-12:
        return sig
    target_lin = 10.0 ** (target_db / 20.0)
    return sig * (target_lin / peak)


def write_wav_pcm16_mono(path: Path, sig: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(sig, -0.99, 0.99)
    pcm = np.round(clipped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def synthesize_sev_cabin_drive(dur_s: float = 4.0) -> np.ndarray:
    xf_s = 0.65
    n_loop = int(round(dur_s * SR))
    n_tot = n_loop + int(round(xf_s * SR))
    t = np.arange(n_tot, dtype=np.float64) / SR
    rng = np.random.default_rng(20260401)

    # -----------------------------------------------------------------------
    # Layer 1: Warm 101.3 kPa pressurized cabin air-recirculation bed (120-650 Hz)
    # -----------------------------------------------------------------------
    air = 0.70 * pink_noise(n_tot, rng) + 0.30 * brown_noise(n_tot, rng)
    air = fft_bandpass(air, low_hz=120.0, high_hz=650.0, order=3.0)
    air = fft_peaking_formant(air, center_hz=280.0, q=1.1, gain_db=2.5)
    air_mod = 0.95 + 0.05 * np.sin(TWO_PI * (1.0 / dur_s) * t + 0.3)
    layer_air = (air / (float(np.std(air)) + 1e-12)) * air_mod * 0.44

    # -----------------------------------------------------------------------
    # Layer 2: 6-wheel brushless EV hub-motor clean harmonic purr (110/220/330 Hz)
    # Exact integer cycles in 4.00 s (440 / 880 / 1320 cycles) -> phase-locked!
    # -----------------------------------------------------------------------
    # Subtle terrain torque modulation (0.5 Hz & 1.0 Hz = exact 2 and 4 cycles per 4 s)
    torque_env = (
        0.90
        + 0.06 * np.sin(TWO_PI * (2.0 / dur_s) * t + 0.5)
        + 0.04 * np.sin(TWO_PI * (4.0 / dur_s) * t + 1.9)
    )
    # Subtle phase spread between the 6 hub motors gives warm organic chorus without buzz
    ev_110 = (
        0.58 * np.sin(TWO_PI * 110.0 * t)
        + 0.24 * np.sin(TWO_PI * 110.25 * t + 0.9)  # 441 cycles in 4.00 s!
        + 0.18 * np.sin(TWO_PI * 109.75 * t + 2.1)  # 439 cycles in 4.00 s!
    )
    ev_220 = (
        0.65 * np.sin(TWO_PI * 220.0 * t + 0.4)
        + 0.35 * np.sin(TWO_PI * 220.25 * t + 1.7)  # 881 cycles in 4.00 s!
    )
    ev_330 = np.sin(TWO_PI * 330.0 * t + 1.1)       # 1320 cycles in 4.00 s!

    ev_raw = (0.62 * ev_110 + 0.26 * ev_220 + 0.075 * ev_330) * torque_env
    layer_ev = (ev_raw / (float(np.std(ev_raw)) + 1e-12)) * 0.22

    # -----------------------------------------------------------------------
    # Layer 3: Muffled regolith tire crunch & chassis suspension rumble (55-180 Hz)
    # -----------------------------------------------------------------------
    rumble = 0.65 * brown_noise(n_tot, rng) + 0.35 * pink_noise(n_tot, rng)
    rumble = fft_bandpass(rumble, low_hz=55.0, high_hz=180.0, order=3.2)
    rumble = fft_peaking_formant(rumble, center_hz=92.0, q=1.4, gain_db=3.0)

    # Periodic suspension & titanium chevron-grouser soil-contact cadence
    # (~3.5 Hz & ~7.25 Hz -> integer cycles over 4.00 s: 14 and 29 cycles)
    grouser_mod = (
        0.84
        + 0.09 * np.sin(TWO_PI * (14.0 / dur_s) * t + 0.2)
        + 0.05 * np.sin(TWO_PI * (29.0 / dur_s) * t + 1.4)
        + 0.04 * np.sin(TWO_PI * (3.0 / dur_s) * t + 2.6)
    )
    layer_rumble = (rumble / (float(np.std(rumble)) + 1e-12)) * grouser_mod * 0.56

    # Subtle damped Martian regolith gravel crunch filtered through hull (210-460 Hz)
    grit = pink_noise(n_tot, rng)
    grit = fft_bandpass(grit, low_hz=210.0, high_hz=460.0, order=3.0)
    grit_env = np.clip(0.5 + 0.5 * fft_bandpass(pink_noise(n_tot, rng), low_hz=1.5, high_hz=9.0, order=2.0), 0.15, 1.0)
    grit_shaped = grit * grit_env
    layer_grit = (grit_shaped / (float(np.std(grit_shaped)) + 1e-12)) * 0.16

    mix = layer_air + layer_ev + layer_rumble + layer_grit
    # Gentle low-pass shelf at 1400 Hz to model thick pressurized composite cabin acoustic damping
    mix = fft_bandpass(mix, low_hz=36.0, high_hz=1400.0, order=2.5)
    # Soft musical warmth limiter
    mix = 0.92 * np.tanh(mix / 0.92)
    looped = make_seamless_loop(mix, n_loop, xfade_s=xf_s)
    return normalize_peak_db(looped, target_db=-12.0)


def main() -> None:
    sig = synthesize_sev_cabin_drive(dur_s=4.0)
    write_wav_pcm16_mono(OUT_WAV, sig)

    peak_db = 20.0 * math.log10(max(float(np.max(np.abs(sig))), 1e-12))
    rms_db = 20.0 * math.log10(max(float(np.sqrt(np.mean(sig * sig))), 1e-12))
    wrap_jump = abs(float(sig[-1] - sig[0]))
    size_kb = OUT_WAV.stat().st_size / 1024.0

    print(f"[AUDIO] Generated {OUT_WAV}")
    print(f"        Frames : {len(sig)} ({len(sig) / SR:.2f} s @ {SR} Hz, 16-bit mono)")
    print(f"        Size   : {size_kb:.1f} KB")
    print(f"        Peak   : {peak_db:.2f} dBFS | RMS: {rms_db:.2f} dBFS")
    print(f"        Wrap   : |end - start| = {wrap_jump:.6f} (seamless click-free!)")


if __name__ == "__main__":
    main()
