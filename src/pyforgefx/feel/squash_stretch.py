"""Damped spring squash-and-stretch controller (``SquashStretch``) for juicy 2D motion."""

from __future__ import annotations

import math
import pygame

from .._utils import scale_surface


class SquashStretch:
    """Area-preserving spring-damped scale controller for sprite impacts, jumps, and landings."""

    def __init__(
        self,
        stiffness: float = 280.0,
        damping: float = 18.0,
        min_scale: float = 0.35,
        max_scale: float = 2.2,
    ) -> None:
        self.stiffness = max(10.0, float(stiffness))
        self.damping = max(1.0, float(damping))
        self.min_scale = max(0.1, float(min_scale))
        self.max_scale = max(self.min_scale + 0.1, float(max_scale))
        self.scale_x: float = 1.0
        self.scale_y: float = 1.0
        self.vel_x: float = 0.0
        self.vel_y: float = 0.0

    @property
    def active(self) -> bool:
        """Whether the spring is still oscillating away from ``(1.0, 1.0)``."""
        return (
            abs(self.scale_x - 1.0) > 1e-3
            or abs(self.scale_y - 1.0) > 1e-3
            or abs(self.vel_x) > 1e-3
            or abs(self.vel_y) > 1e-3
        )

    def clear(self) -> None:
        """Reset scale and velocity immediately to rest ``(1.0, 1.0)``."""
        self.scale_x = 1.0
        self.scale_y = 1.0
        self.vel_x = 0.0
        self.vel_y = 0.0

    def trigger(self, scale_x: float = 1.25, scale_y: float | None = None) -> None:
        """Impulse scale to ``(scale_x, scale_y)`` (auto-computes area-preserving ``scale_y`` if omitted)."""
        sx = max(self.min_scale, min(self.max_scale, float(scale_x)))
        if scale_y is None:
            sy = 1.0 / max(0.2, sx)
        else:
            sy = float(scale_y)
        sy = max(self.min_scale, min(self.max_scale, sy))
        self.scale_x = sx
        self.scale_y = sy

    def impact(self, strength: float = 0.25) -> None:
        """Squash horizontally and stretch vertically on hit."""
        s = max(0.0, min(0.8, float(strength)))
        self.trigger(1.0 + s)

    def jump(self, strength: float = 0.25) -> None:
        """Stretch vertically and narrow horizontally on launch."""
        s = max(0.0, min(0.8, float(strength)))
        sx = 1.0 - s * 0.65
        self.trigger(sx, 1.0 / max(0.3, sx))

    def land(self, strength: float = 0.30) -> None:
        """Flatten vertically and widen horizontally on landing."""
        s = max(0.0, min(0.8, float(strength)))
        self.trigger(1.0 + s)

    def update(self, dt: float) -> tuple[float, float]:
        """Advance spring physics by ``dt`` seconds and return ``(scale_x, scale_y)``."""
        if not math.isfinite(dt) or dt <= 0.0:
            return self.scale_x, self.scale_y

        remaining = min(0.25, float(dt))
        max_step = 1.0 / 120.0
        k = self.stiffness
        c = self.damping

        while remaining > 1e-6:
            h = min(remaining, max_step)
            ax = -k * (self.scale_x - 1.0) - c * self.vel_x
            ay = -k * (self.scale_y - 1.0) - c * self.vel_y
            self.vel_x += ax * h
            self.vel_y += ay * h
            self.scale_x = max(self.min_scale, min(self.max_scale, self.scale_x + self.vel_x * h))
            self.scale_y = max(self.min_scale, min(self.max_scale, self.scale_y + self.vel_y * h))
            remaining -= h

        if (
            abs(self.scale_x - 1.0) < 1e-3
            and abs(self.scale_y - 1.0) < 1e-3
            and abs(self.vel_x) < 1e-2
            and abs(self.vel_y) < 1e-2
        ):
            self.clear()

        return self.scale_x, self.scale_y

    def apply(self, surface: pygame.Surface, *, smooth: bool = True) -> pygame.Surface:
        """Return ``surface`` scaled by current ``(scale_x, scale_y)`` (returns original if at rest)."""
        if not self.active:
            return surface
        w, h = surface.get_size()
        tw = max(1, int(round(w * self.scale_x)))
        th = max(1, int(round(h * self.scale_y)))
        if (tw, th) == (w, h):
            return surface
        return scale_surface(surface, (tw, th), smooth=smooth)
