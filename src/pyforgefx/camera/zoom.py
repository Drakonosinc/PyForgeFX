"""Smooth damped camera zoom and impact zoom-pulse controller (``CameraZoom``)."""

from __future__ import annotations

import math
from typing import Callable
import pygame

from .._utils import scale_surface
from ..easing import ease_out_quad, resolve_easing


class CameraZoom:
    """Manages smooth target zoom and transient impact zoom pulses for a rendered surface."""

    def __init__(
        self,
        zoom: float = 1.0,
        speed: float = 10.0,
        min_zoom: float = 0.25,
        max_zoom: float = 4.0,
    ) -> None:
        self.min_zoom = max(0.05, float(min_zoom))
        self.max_zoom = max(self.min_zoom + 0.1, float(max_zoom))
        self.speed = max(0.1, float(speed))
        initial = max(self.min_zoom, min(self.max_zoom, float(zoom)))
        self.base_zoom: float = initial
        self.target_zoom: float = initial
        self._pulse_amount: float = 0.0
        self._pulse_duration: float = 0.0
        self._pulse_elapsed: float = 0.0
        self._pulse_easing: Callable[[float], float] = ease_out_quad

    @property
    def current_zoom(self) -> float:
        """Combined base zoom plus active pulse, clamped to ``[min_zoom, max_zoom]``."""
        pulse = 0.0
        if self._pulse_duration > 0.0 and self._pulse_elapsed < self._pulse_duration:
            t = max(0.0, min(1.0, self._pulse_elapsed / self._pulse_duration))
            pulse = self._pulse_amount * (1.0 - self._pulse_easing(t))
        return max(self.min_zoom, min(self.max_zoom, self.base_zoom + pulse))

    def clear(self) -> None:
        """Reset zoom and pulses immediately to ``1.0``."""
        self.base_zoom = max(self.min_zoom, min(self.max_zoom, 1.0))
        self.target_zoom = self.base_zoom
        self._pulse_amount = 0.0
        self._pulse_duration = 0.0
        self._pulse_elapsed = 0.0

    def set_target(self, zoom: float) -> None:
        """Set smooth target zoom factor."""
        self.target_zoom = max(self.min_zoom, min(self.max_zoom, float(zoom)))

    def pulse(
        self,
        amount: float = 0.08,
        duration: float = 0.18,
        easing: str | Callable[[float], float] = ease_out_quad,
    ) -> None:
        """Trigger a transient zoom punch that decays back to ``target_zoom``."""
        self._pulse_amount = float(amount)
        self._pulse_duration = max(1e-3, float(duration))
        self._pulse_elapsed = 0.0
        self._pulse_easing = resolve_easing(easing)

    def update(self, dt: float) -> float:
        """Advance zoom interpolation and pulse decay by ``dt`` seconds."""
        if not math.isfinite(dt) or dt <= 0.0:
            return self.current_zoom
        step = float(dt)
        alpha = 1.0 - math.exp(-self.speed * step)
        self.base_zoom += (self.target_zoom - self.base_zoom) * alpha

        if self._pulse_duration > 0.0:
            self._pulse_elapsed += step
            if self._pulse_elapsed >= self._pulse_duration:
                self._pulse_amount = 0.0
                self._pulse_duration = 0.0
                self._pulse_elapsed = 0.0

        return self.current_zoom

    def apply(
        self,
        surface: pygame.Surface,
        *,
        center: tuple[float, float] | None = None,
        smooth: bool = True,
    ) -> pygame.Surface:
        """Return a zoomed view of ``surface`` preserving its exact output dimensions."""
        z = self.current_zoom
        if abs(z - 1.0) < 1e-3:
            return surface

        w, h = surface.get_size()
        if z > 1.0:
            crop_w = max(2, int(round(w / z)))
            crop_h = max(2, int(round(h / z)))
            cx, cy = center if center is not None else (w * 0.5, h * 0.5)
            x0 = max(0, min(w - crop_w, int(round(cx - crop_w * 0.5))))
            y0 = max(0, min(h - crop_h, int(round(cy - crop_h * 0.5))))
            cropped = surface.subsurface(pygame.Rect(x0, y0, crop_w, crop_h))
            return scale_surface(cropped, (w, h), smooth=smooth)

        scaled_w = max(2, int(round(w * z)))
        scaled_h = max(2, int(round(h * z)))
        scaled = scale_surface(surface, (scaled_w, scaled_h), smooth=smooth)
        flags = pygame.SRCALPHA if (surface.get_flags() & pygame.SRCALPHA) else 0
        out = pygame.Surface((w, h), flags)
        out.blit(scaled, ((w - scaled_w) // 2, (h - scaled_h) // 2))
        return out
