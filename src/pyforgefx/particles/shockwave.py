"""Expanding shockwave ring effect (``ShockwaveManager``) for impact and scoring feedback."""

from __future__ import annotations

from dataclasses import dataclass
import math
import pygame

from .._utils import blit_batch, clamp_rgb


@dataclass(slots=True)
class ShockwaveRing:
    x: float
    y: float
    radius: float
    max_radius: float
    speed: float
    color: tuple[int, int, int]
    width: int = 3
    additive: bool = False


class ShockwaveManager:
    """Manages expanding circular shockwaves with smooth alpha fade."""

    def __init__(
        self,
        *,
        max_cache_size: int = 256,
        max_cached_radius: int = 256,
    ) -> None:
        self.rings: list[ShockwaveRing] = []
        self._max_cache_size = max(0, int(max_cache_size))
        self._max_cached_radius = max(1, int(max_cached_radius))
        self._ring_cache: dict[
            tuple[tuple[int, int, int], int, int, int, bool], pygame.Surface
        ] = {}

    def clear(self) -> None:
        self.rings.clear()

    def clear_cache(self) -> None:
        """Clear cached shockwave ring surfaces."""
        self._ring_cache.clear()

    def spawn(
        self,
        x: float,
        y: float,
        max_radius: float = 65.0,
        speed: float = 240.0,
        color: tuple[int, int, int] = (56, 189, 248),
        width: int = 3,
        *,
        additive: bool = False,
    ) -> None:
        self.rings.append(
            ShockwaveRing(
                x=float(x),
                y=float(y),
                radius=4.0,
                max_radius=max(10.0, float(max_radius)),
                speed=max(20.0, float(speed)),
                color=clamp_rgb(color),
                width=max(1, int(width)),
                additive=bool(additive),
            )
        )

    def update(self, dt: float) -> None:
        if not math.isfinite(dt) or dt <= 0.0:
            return
        step = float(dt)
        active: list[ShockwaveRing] = []
        for r in self.rings:
            r.radius += r.speed * step
            if r.radius < r.max_radius:
                active.append(r)
        self.rings = active

    def _create_ring_surface(
        self,
        key: tuple[tuple[int, int, int], int, int, int, bool],
    ) -> pygame.Surface:
        raw_color, rad, stroke_w, alpha_q, is_additive = key
        color = clamp_rgb(raw_color)
        diam = rad * 2 + 4
        ring_surf = pygame.Surface((diam, diam), pygame.SRCALPHA)

        if is_additive:
            scale = alpha_q / 255.0
            rgba = (
                int(color[0] * scale),
                int(color[1] * scale),
                int(color[2] * scale),
                255,
            )
        else:
            rgba = (*color, alpha_q)

        pygame.draw.circle(
            ring_surf,
            rgba,
            (diam // 2, diam // 2),
            rad,
            width=stroke_w,
        )

        if self._max_cache_size > 0 and rad <= self._max_cached_radius:
            if len(self._ring_cache) >= self._max_cache_size:
                self._ring_cache.pop(next(iter(self._ring_cache)))
            self._ring_cache[key] = ring_surf

        return ring_surf

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        if not self.rings:
            return
        ox, oy = int(offset[0]), int(offset[1])
        sw, sh = surface.get_size()
        cache = self._ring_cache
        blits_normal: list[tuple[pygame.Surface, tuple[int, int]]] = []
        blits_additive: list[tuple[pygame.Surface, tuple[int, int]]] = []

        for r in self.rings:
            progress = max(0.0, min(1.0, r.radius / r.max_radius))
            alpha_q = (int(210 * (1.0 - progress)) // 4) * 4
            rad = int(round(r.radius))
            if alpha_q <= 4 or rad <= 1:
                continue

            diam = rad * 2 + 4
            dx = int(round(r.x)) + ox - diam // 2
            dy = int(round(r.y)) + oy - diam // 2
            if dx + diam <= 0 or dy + diam <= 0 or dx >= sw or dy >= sh:
                continue

            stroke_w = min(rad, r.width)
            is_add = r.additive
            key = (r.color, rad, stroke_w, alpha_q, is_add)
            ring_surf = cache.get(key)
            if ring_surf is None:
                ring_surf = self._create_ring_surface(key)
            if is_add:
                blits_additive.append((ring_surf, (dx, dy)))
            else:
                blits_normal.append((ring_surf, (dx, dy)))

        blit_batch(surface, blits_normal)
        blit_batch(surface, blits_additive, special_flags=pygame.BLEND_RGB_ADD)

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        offset: tuple[int, int] = (0, 0),
    ) -> None:
        self.update(dt)
        self.draw(surface, offset=offset)
