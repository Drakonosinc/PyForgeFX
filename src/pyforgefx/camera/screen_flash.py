"""Full-screen impact flash overlay (``ScreenFlash``) for Pygame."""

from __future__ import annotations

import math
from typing import Callable
import pygame

from .._utils import clamp_rgb
from ..easing import ease_out_quad, resolve_easing


class ScreenFlash:
    """Renders an alpha-faded full-screen color flash overlay."""

    def __init__(
        self,
        easing: str | Callable[[float], float] = ease_out_quad,
    ) -> None:
        self.color: tuple[int, int, int] = (255, 255, 255)
        self.max_alpha: int = 0
        self.duration: float = 0.0
        self.elapsed: float = 0.0
        self._easing = resolve_easing(easing)
        self._overlay: pygame.Surface | None = None

    @property
    def active(self) -> bool:
        return self.duration > 0.0 and self.elapsed < self.duration and self.max_alpha > 0

    @property
    def current_alpha(self) -> int:
        if not self.active:
            return 0
        progress = max(0.0, min(1.0, self.elapsed / self.duration))
        val = self.max_alpha * (1.0 - self._easing(progress))
        return max(0, min(255, int(round(val))))

    def clear(self) -> None:
        self.max_alpha = 0
        self.duration = 0.0
        self.elapsed = 0.0

    def trigger(
        self,
        color: tuple[int, int, int] = (255, 255, 255),
        alpha: int = 160,
        duration: float = 0.15,
    ) -> None:
        """Start a full-screen flash overlay."""
        self.color = clamp_rgb(color)
        self.max_alpha = max(0, min(255, int(alpha)))
        self.duration = max(1e-3, float(duration))
        self.elapsed = 0.0

    def update(self, dt: float) -> int:
        """Advance flash timer by ``dt`` seconds and return the current alpha."""
        if not self.active:
            return 0
        if not math.isfinite(dt) or dt <= 0.0:
            return self.current_alpha
        self.elapsed += float(dt)
        if self.elapsed >= self.duration:
            self.clear()
            return 0
        return self.current_alpha

    def draw(self, surface: pygame.Surface) -> None:
        """Blit the current flash overlay onto ``surface`` if active."""
        alpha = self.current_alpha
        if alpha <= 0:
            return
        size = surface.get_size()
        if self._overlay is None or self._overlay.get_size() != size:
            self._overlay = pygame.Surface(size, pygame.SRCALPHA)
        self._overlay.fill((*self.color, alpha))
        surface.blit(self._overlay, (0, 0))

    def update_and_draw(self, surface: pygame.Surface, dt: float) -> None:
        self.update(dt)
        self.draw(surface)
