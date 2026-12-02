"""Hit-stop / freeze-frame impact pause controller (``HitStop``)."""

from __future__ import annotations

import math


class HitStop:
    """Temporarily freezes or slows simulation time on heavy impacts."""

    def __init__(self, time_scale: float = 0.0) -> None:
        self.default_time_scale: float = max(0.0, min(1.0, float(time_scale)))
        self.remaining: float = 0.0
        self._active_scale: float = self.default_time_scale

    @property
    def active(self) -> bool:
        """Whether hit-stop is currently active."""
        return self.remaining > 0.0

    def clear(self) -> None:
        """Cancel any active hit-stop immediately."""
        self.remaining = 0.0
        self._active_scale = self.default_time_scale

    def trigger(
        self,
        duration: float = 0.06,
        time_scale: float | None = None,
    ) -> None:
        """Start or extend a hit-stop freeze for ``duration`` seconds."""
        if not math.isfinite(duration) or duration <= 0.0:
            return
        dur = float(duration)
        if dur > self.remaining:
            self.remaining = dur
        if time_scale is not None:
            self._active_scale = max(0.0, min(1.0, float(time_scale)))
        elif self.remaining == dur:
            self._active_scale = self.default_time_scale

    def update(self, dt: float) -> float:
        """Consume hit-stop time and return the scaled ``dt`` for gameplay simulation."""
        if not math.isfinite(dt) or dt <= 0.0:
            return 0.0
        step = float(dt)
        if self.remaining <= 0.0:
            return step

        if step <= self.remaining:
            self.remaining -= step
            return step * self._active_scale

        frozen_part = self.remaining
        free_part = step - frozen_part
        self.remaining = 0.0
        scale = self._active_scale
        self._active_scale = self.default_time_scale
        return frozen_part * scale + free_part
