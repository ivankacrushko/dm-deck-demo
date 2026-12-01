"""Synthetic WAV audio generator for DM Deck demo.

Automatically creates placeholder .wav music loops and SFX effects when
assets/music or assets/sfx directories are empty.
"""

from __future__ import annotations

import array
import math
import random
import wave
from pathlib import Path

SAMPLE_RATE = 44100
AUDIO_EXTENSIONS = {".wav", ".ogg", ".mp3", ".flac"}


def _has_audio_files(directory: Path) -> bool:
    if not directory.exists():
        return False
    return any(
        p.is_file() and p.suffix.lower() in AUDIO_EXTENSIONS
        for p in directory.iterdir()
    )


def _write_wav(path: Path, samples: list[float], sample_rate: int = SAMPLE_RATE) -> None:
    """Write normalized float samples (-1.0..1.0) to a 16-bit mono WAV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = array.array(
        "h",
        (max(-32767, min(32767, int(s * 32767.0))) for s in samples),
    )
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _gen_tavern_loop(duration: float = 4.0) -> list[float]:
    """Warm folk lute-like arpeggio in D major / Dorian (seamless 4s loop)."""
    n_samples = int(SAMPLE_RATE * duration)
    notes = [293.66, 369.99, 440.00, 587.33, 440.00, 392.00, 329.63, 293.66]
    step_dur = duration / len(notes)
    samples = [0.0] * n_samples
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        step_idx = min(len(notes) - 1, int(t / step_dur))
        local_t = t - step_idx * step_dur
        freq = notes[step_idx]
        env = math.exp(-local_t * 4.5) * min(1.0, local_t / 0.015)
        pluck = (
            0.55 * math.sin(2 * math.pi * freq * t)
            + 0.25 * math.sin(2 * math.pi * freq * 2 * t)
            + 0.12 * math.sin(2 * math.pi * freq * 3 * t)
        )
        pad = 0.14 * math.sin(2 * math.pi * 146.83 * t) + 0.09 * math.sin(2 * math.pi * 220.0 * t)
        samples[i] = 0.45 * (pluck * env + pad)
    return samples


def _gen_dungeon_loop(duration: float = 4.0) -> list[float]:
    """Deep ominous dungeon drone with slow eerie modulation."""
    n_samples = int(SAMPLE_RATE * duration)
    samples = [0.0] * n_samples
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        lfo = 0.5 + 0.5 * math.sin(2 * math.pi * 0.25 * t)
        d1 = math.sin(2 * math.pi * 73.42 * t)
        d2 = math.sin(2 * math.pi * 110.0 * t)
        d3 = math.sin(2 * math.pi * 155.56 * t) * (0.2 + 0.35 * lfo)
        sub = math.sin(2 * math.pi * 55.0 * t) * 0.4
        samples[i] = 0.22 * (d1 + 0.6 * d2 + d3 + sub)
    return samples


def _gen_boss_loop(duration: float = 2.0) -> list[float]:
    """Driving rhythmic battle pulse with tense minor fifths."""
    n_samples = int(SAMPLE_RATE * duration)
    beat_dur = 0.25
    samples = [0.0] * n_samples
    bass_pattern = [110.0, 110.0, 130.81, 123.47, 110.0, 110.0, 146.83, 130.81]
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        beat_idx = min(len(bass_pattern) - 1, int(t / beat_dur))
        local_t = t - beat_idx * beat_dur
        freq = bass_pattern[beat_idx]
        env = math.exp(-local_t * 8.0) * min(1.0, local_t / 0.008)
        bass = math.sin(2 * math.pi * freq * t) + 0.45 * math.sin(2 * math.pi * freq * 1.5 * t)
        brass = 0.22 * math.sin(2 * math.pi * 220.0 * t) + 0.18 * math.sin(2 * math.pi * 329.63 * t)
        samples[i] = 0.42 * (bass * env + brass)
    return samples


def _gen_storm_loop(duration: float = 4.0) -> list[float]:
    """Filtered rain texture with low wind resonance (seamless loop)."""
    rng = random.Random(42)
    n_samples = int(SAMPLE_RATE * duration)
    samples = [0.0] * n_samples
    lp = 0.0
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        white = rng.uniform(-1.0, 1.0)
        lp = lp * 0.92 + white * 0.08
        wind = 0.14 * math.sin(2 * math.pi * 82.41 * t) * (0.6 + 0.4 * math.sin(2 * math.pi * 0.5 * t))
        samples[i] = max(-0.9, min(0.9, lp * 1.35 + wind))
    # Crossfade ends for click-free loop
    fade = int(SAMPLE_RATE * 0.1)
    for j in range(fade):
        alpha = j / fade
        samples[j] = samples[j] * alpha + samples[n_samples - fade + j] * (1.0 - alpha)
    return samples


def _gen_thunder_sfx(duration: float = 2.2) -> list[float]:
    """Sharp lightning crack followed by rolling thunder rumble."""
    rng = random.Random(7)
    n_samples = int(SAMPLE_RATE * duration)
    samples = [0.0] * n_samples
    lp = 0.0
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        noise = rng.uniform(-1.0, 1.0)
        lp = lp * 0.96 + noise * 0.04
        crack = noise * math.exp(-t * 18.0) * 0.85
        rumble = lp * 2.8 * math.exp(-t * 1.5) * (0.65 + 0.35 * math.sin(2 * math.pi * 6.0 * t))
        sub = math.sin(2 * math.pi * 48.0 * t) * math.exp(-t * 2.0) * 0.35
        samples[i] = max(-0.95, min(0.95, crack + rumble + sub))
    return samples


def _gen_sword_sfx(duration: float = 0.9) -> list[float]:
    """Metallic FM sword clash transient."""
    rng = random.Random(13)
    n_samples = int(SAMPLE_RATE * duration)
    samples = [0.0] * n_samples
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        mod = 340.0 * math.sin(2 * math.pi * 612.0 * t) * math.exp(-t * 14.0)
        clang = (
            math.sin(2 * math.pi * 920.0 * t + mod * 0.02)
            + 0.7 * math.sin(2 * math.pi * 1480.0 * t)
            + 0.45 * math.sin(2 * math.pi * 2310.0 * t)
        )
        scrape = rng.uniform(-1.0, 1.0) * math.exp(-t * 35.0) * 0.5
        samples[i] = max(-0.95, min(0.95, (clang * math.exp(-t * 5.5) * 0.35) + scrape))
    return samples


def _gen_fireball_sfx(duration: float = 1.4) -> list[float]:
    """Rising magic whoosh followed by low detonation."""
    rng = random.Random(21)
    n_samples = int(SAMPLE_RATE * duration)
    samples = [0.0] * n_samples
    lp = 0.0
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        noise = rng.uniform(-1.0, 1.0)
        lp = lp * 0.90 + noise * 0.10
        whoosh_env = math.sin(min(1.0, t / 0.35) * math.pi) if t < 0.35 else 0.0
        boom_t = max(0.0, t - 0.25)
        boom_env = math.exp(-boom_t * 3.2) if t >= 0.25 else 0.0
        boom = (math.sin(2 * math.pi * 65.0 * boom_t) * 0.5 + lp * 1.9) * boom_env
        whoosh = (lp * 1.4 + math.sin(2 * math.pi * (240.0 + 700.0 * t) * t) * 0.25) * whoosh_env
        samples[i] = max(-0.95, min(0.95, whoosh + boom))
    return samples


def _gen_tavern_cheer_sfx(duration: float = 1.2) -> list[float]:
    """Warm celebratory chime & mug clink."""
    n_samples = int(SAMPLE_RATE * duration)
    samples = [0.0] * n_samples
    chord = [523.25, 659.25, 783.99, 1046.50]
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        clink = math.sin(2 * math.pi * 2200.0 * t) * math.exp(-t * 22.0) * 0.35
        chime = sum(
            math.sin(2 * math.pi * f * t) * math.exp(-max(0.0, t - idx * 0.04) * 3.8)
            for idx, f in enumerate(chord)
            if t >= idx * 0.04
        )
        samples[i] = max(-0.95, min(0.95, clink + chime * 0.22))
    return samples


def ensure_demo_audio_assets(music_dir: Path, sfx_dir: Path) -> dict[str, list[str]]:
    """Ensure both music and sfx folders contain audio files; generate synthetic WAVs if empty."""
    music_dir.mkdir(parents=True, exist_ok=True)
    sfx_dir.mkdir(parents=True, exist_ok=True)
    generated: dict[str, list[str]] = {"music": [], "sfx": []}

    if not _has_audio_files(music_dir):
        music_tracks = {
            "karczma_lute.wav": _gen_tavern_loop(),
            "lochy_drone.wav": _gen_dungeon_loop(),
            "walka_boss.wav": _gen_boss_loop(),
            "burza_deszcz.wav": _gen_storm_loop(),
        }
        for filename, data in music_tracks.items():
            _write_wav(music_dir / filename, data)
            generated["music"].append(filename)

    if not _has_audio_files(sfx_dir):
        sfx_tracks = {
            "grzmot.wav": _gen_thunder_sfx(),
            "szczek_miecza.wav": _gen_sword_sfx(),
            "kula_ognia.wav": _gen_fireball_sfx(),
            "karczma_wiwat.wav": _gen_tavern_cheer_sfx(),
        }
        for filename, data in sfx_tracks.items():
            _write_wav(sfx_dir / filename, data)
            generated["sfx"].append(filename)

    return generated
