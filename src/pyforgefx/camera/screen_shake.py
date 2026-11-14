"""Camera trauma and screen-shake controller (`ScreenShake`) for 2D games."""

from __future__ import annotations

import random


class ScreenShake:
    """Computes damped `(offset_x, offset_y)` camera shake displacements on impacts."""

    def __init__(self, seed: int | None = None) -> None:
        self.intensity: float = 0.0
        self.duration: float = 0.0
        self.elapsed: float = 0.0
        self._rng = random.Random(seed)

    def trigger(self, intensity: float = 7.0, duration: float = 0.22) -> None:
        """Start or amplify a screen-shake impulse."""
        self.intensity = max(self.intensity, float(intensity))
        self.duration = max(0.05, float(duration))
        self.elapsed = 0.0

    def update(self, dt: float) -> tuple[int, int]:
        """Advance the shake timer by `dt` seconds and return `(offset_x, offset_y)`."""
        if self.intensity <= 0.01 or self.elapsed >= self.duration:
            self.intensity = 0.0
            return 0, 0

        self.elapsed += max(0.0, float(dt))
        remaining = max(0.0, 1.0 - (self.elapsed / self.duration))
        mag = self.intensity * remaining
        ox = int(round(self._rng.uniform(-mag, mag)))
        oy = int(round(self._rng.uniform(-mag, mag)))
        return ox, oy
