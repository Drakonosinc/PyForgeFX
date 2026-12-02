"""Camera trauma and screen-shake controller (``ScreenShake``) for 2D games."""

from __future__ import annotations

import math
import random


def _hash_unit(idx: int, seed: int) -> float:
    """Deterministic integer hash mapped uniformly to ``[-1.0, 1.0]``."""
    h = ((idx * 0x9E3779B1) ^ seed) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 0x85EBCA6B) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return (h / 2147483647.5) - 1.0


class ScreenShake:
    """Computes damped ``(offset_x, offset_y)`` camera shake displacements on impacts."""

    def __init__(self, seed: int | None = None, *, frequency: float = 45.0) -> None:
        self.intensity: float = 0.0
        self.duration: float = 0.0
        self.elapsed: float = 0.0
        self.frequency: float = max(1.0, float(frequency))
        self._rng = random.Random(seed)
        self._last_offset: tuple[int, int] = (0, 0)
        self._noise_seed_x: int = 0
        self._noise_seed_y: int = 0

    @property
    def current_intensity(self) -> float:
        """Current damped shake magnitude taking elapsed decay into account."""
        if self.intensity <= 0.01 or self.duration <= 0.0 or self.elapsed >= self.duration:
            return 0.0
        remaining = max(0.0, 1.0 - (self.elapsed / self.duration))
        return self.intensity * remaining

    def clear(self) -> None:
        """Immediately stop any active camera shake."""
        self.intensity = 0.0
        self.duration = 0.0
        self.elapsed = 0.0
        self._last_offset = (0, 0)

    def trigger(self, intensity: float = 7.0, duration: float = 0.22) -> None:
        """Start or amplify a screen-shake impulse without resurrecting decayed peaks."""
        new_intensity = max(0.0, float(intensity))
        new_duration = max(0.05, float(duration))
        cur_mag = self.current_intensity
        rem_time = max(0.0, self.duration - self.elapsed) if cur_mag > 0.0 else 0.0

        if new_intensity >= cur_mag:
            self.intensity = new_intensity
            self.duration = max(rem_time, new_duration)
            self.elapsed = 0.0
            self._noise_seed_x = self._rng.getrandbits(32)
            self._noise_seed_y = self._rng.getrandbits(32)
        else:
            self.intensity = cur_mag
            self.duration = max(rem_time, new_duration)
            self.elapsed = 0.0

    def _sample_axis(self, t: float, seed: int) -> float:
        u = t * self.frequency
        i0 = math.floor(u)
        f = u - i0
        s = f * f * (3.0 - 2.0 * f)
        v0 = _hash_unit(i0, seed)
        v1 = _hash_unit(i0 + 1, seed)
        return v0 + (v1 - v0) * s

    def update(self, dt: float) -> tuple[int, int]:
        """Advance the shake timer by ``dt`` seconds and return ``(offset_x, offset_y)``."""
        if self.intensity <= 0.01 or self.duration <= 0.0 or self.elapsed >= self.duration:
            self.intensity = 0.0
            self._last_offset = (0, 0)
            return 0, 0

        if not math.isfinite(dt) or dt <= 0.0:
            return self._last_offset

        self.elapsed += float(dt)
        if self.elapsed >= self.duration:
            self.intensity = 0.0
            self._last_offset = (0, 0)
            return 0, 0

        remaining = max(0.0, 1.0 - (self.elapsed / self.duration))
        mag = self.intensity * remaining
        ox = int(round(self._sample_axis(self.elapsed, self._noise_seed_x) * mag))
        oy = int(round(self._sample_axis(self.elapsed, self._noise_seed_y) * mag))
        self._last_offset = (ox, oy)
        return ox, oy
