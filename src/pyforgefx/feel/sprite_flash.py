"""Alpha-preserving sprite hit-flash helper (``flash_surface`` & ``SpriteFlash``)."""

from __future__ import annotations

import math
from typing import Callable
import pygame

from .._utils import clamp_rgb, ensure_32bit
from ..easing import ease_out_quad, resolve_easing


def flash_surface(
    surface: pygame.Surface,
    color: tuple[int, int, int] = (255, 255, 255),
    strength: float = 1.0,
) -> pygame.Surface:
    """Return a copy of ``surface`` tinted toward ``color`` by ``strength`` while preserving alpha."""
    if not math.isfinite(strength) or strength <= 1e-4:
        return surface.copy()
    s = min(1.0, float(strength))
    base = ensure_32bit(surface)
    out = base.copy()

    inv = max(0, min(255, int(round(255.0 * (1.0 - s)))))
    out.fill((inv, inv, inv, 255), special_flags=pygame.BLEND_RGBA_MULT)

    r, g, b = clamp_rgb(color)
    mask = pygame.mask.from_surface(base, threshold=1)
    tint = mask.to_surface(
        setcolor=(
            max(0, min(255, int(round(r * s)))),
            max(0, min(255, int(round(g * s)))),
            max(0, min(255, int(round(b * s)))),
            0,
        ),
        unsetcolor=(0, 0, 0, 0),
    )
    out.blit(tint, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return out


class SpriteFlash:
    """Timed hit-flash controller for sprites (white damage flash or colored status flash)."""

    def __init__(
        self,
        color: tuple[int, int, int] = (255, 255, 255),
        duration: float = 0.12,
        easing: str | Callable[[float], float] = ease_out_quad,
    ) -> None:
        self.color: tuple[int, int, int] = clamp_rgb(color)
        self.default_duration: float = max(1e-3, float(duration))
        self.duration: float = 0.0
        self.elapsed: float = 0.0
        self._peak_strength: float = 1.0
        self._easing = resolve_easing(easing)

    @property
    def active(self) -> bool:
        """Whether the flash is currently visible."""
        return self.duration > 0.0 and self.elapsed < self.duration

    @property
    def strength(self) -> float:
        """Current eased flash strength in ``[0.0, 1.0]``."""
        if not self.active:
            return 0.0
        progress = max(0.0, min(1.0, self.elapsed / self.duration))
        return max(0.0, min(1.0, self._peak_strength * (1.0 - self._easing(progress))))

    def clear(self) -> None:
        """Stop any active sprite flash."""
        self.duration = 0.0
        self.elapsed = 0.0
        self._peak_strength = 0.0

    def trigger(
        self,
        duration: float | None = None,
        color: tuple[int, int, int] | None = None,
        strength: float = 1.0,
    ) -> None:
        """Trigger a sprite flash pulse."""
        if color is not None:
            self.color = clamp_rgb(color)
        self.duration = self.default_duration if duration is None else max(1e-3, float(duration))
        self.elapsed = 0.0
        self._peak_strength = max(0.0, min(1.0, float(strength)))

    def update(self, dt: float) -> float:
        """Advance flash timer by ``dt`` seconds and return current strength."""
        if not self.active:
            return 0.0
        if not math.isfinite(dt) or dt <= 0.0:
            return self.strength
        self.elapsed += float(dt)
        if self.elapsed >= self.duration:
            self.clear()
            return 0.0
        return self.strength

    def apply(self, surface: pygame.Surface) -> pygame.Surface:
        """Return ``surface`` with the current flash applied (returns original when inactive)."""
        s = self.strength
        if s <= 1e-4:
            return surface
        return flash_surface(surface, self.color, s)
