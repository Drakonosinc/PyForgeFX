"""Multi-layer procedural twinkling starfield & parallax overlay (``StarfieldParallax``)."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
import pygame

from .._utils import blit_batch, clamp_rgb


@dataclass(slots=True)
class StarNode:
    x: float
    y: float
    speed: float
    radius: int
    phase: float
    color: tuple[int, int, int]


class StarfieldParallax:
    """Renders a multi-depth scrolling and twinkling starfield over or behind any background."""

    def __init__(
        self,
        width: int,
        height: int,
        num_stars: int = 55,
        seed: int | None = 42,
        *,
        max_cache_size: int = 512,
    ) -> None:
        self.width = max(64, int(width))
        self.height = max(64, int(height))
        self._rng = random.Random(seed)
        self.time: float = 0.0
        self.stars: list[StarNode] = []
        self._max_cache_size = max(0, int(max_cache_size))
        self._star_cache: dict[tuple[tuple[int, int, int], int, int], pygame.Surface] = {}
        self._init_stars(int(num_stars))

    def clear_cache(self) -> None:
        """Clear cached star surfaces."""
        self._star_cache.clear()

    def _init_stars(self, count: int) -> None:
        palette = [
            (226, 232, 240),
            (125, 211, 252),
            (196, 181, 253),
            (253, 230, 138),
        ]
        self.stars.clear()
        for _ in range(max(5, count)):
            depth = self._rng.choice((1, 2, 3))
            self.stars.append(
                StarNode(
                    x=self._rng.uniform(0, self.width),
                    y=self._rng.uniform(0, self.height),
                    speed=12.0 * depth,
                    radius=1 if depth < 3 else 2,
                    phase=self._rng.uniform(0.0, math.pi * 2.0),
                    color=self._rng.choice(palette),
                )
            )

    def resize(self, width: int, height: int) -> None:
        new_w = max(64, int(width))
        new_h = max(64, int(height))
        if (new_w, new_h) == (self.width, self.height):
            return
        sx = new_w / self.width
        sy = new_h / self.height
        for star in self.stars:
            star.x = (star.x * sx) % new_w
            star.y = (star.y * sy) % new_h
        self.width = new_w
        self.height = new_h

    def update(
        self,
        dt: float,
        drift_x: float = -1.0,
        drift_y: float = 0.2,
    ) -> None:
        """Advance star positions and twinkle clock by ``dt`` seconds."""
        if not math.isfinite(dt) or dt <= 0.0:
            return
        step = float(dt)
        self.time += step
        for star in self.stars:
            star.x = (star.x + drift_x * star.speed * step) % self.width
            star.y = (star.y + drift_y * star.speed * step) % self.height

    def _create_star_surface(
        self,
        key: tuple[tuple[int, int, int], int, int],
    ) -> pygame.Surface:
        raw_color, radius, alpha_q = key
        color = clamp_rgb(raw_color)
        half = radius + 1
        dim = half * 2
        surf = pygame.Surface((dim, dim), pygame.SRCALPHA)
        pygame.draw.circle(surf, (*color, alpha_q), (half, half), radius)

        if self._max_cache_size > 0:
            if len(self._star_cache) >= self._max_cache_size:
                self._star_cache.pop(next(iter(self._star_cache)))
            self._star_cache[key] = surf

        return surf

    def draw(
        self,
        surface: pygame.Surface,
        offset: tuple[int, int] = (0, 0),
    ) -> None:
        """Render the starfield onto ``surface`` using alpha-modulated star sprites."""
        if not self.stars:
            return
        ox, oy = int(offset[0]), int(offset[1])
        sw, sh = surface.get_size()
        t32 = self.time * 3.2
        sin = math.sin
        cache = self._star_cache
        blits: list[tuple[pygame.Surface, tuple[int, int]]] = []

        for star in self.stars:
            twinkle = 0.55 + 0.45 * sin(t32 + star.phase)
            alpha_q = (int(255.0 * twinkle + 0.5) // 8) * 8
            if alpha_q < 8:
                alpha_q = 8
            elif alpha_q > 255:
                alpha_q = 255

            rad = star.radius
            half = rad + 1
            dim = half * 2
            dx = int(star.x + 0.5) + ox - half
            dy = int(star.y + 0.5) + oy - half
            if dx + dim <= 0 or dy + dim <= 0 or dx >= sw or dy >= sh:
                continue

            key = (star.color, rad, alpha_q)
            surf = cache.get(key)
            if surf is None:
                surf = self._create_star_surface(key)
            blits.append((surf, (dx, dy)))

        blit_batch(surface, blits)

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        drift_x: float = -1.0,
        drift_y: float = 0.2,
        offset: tuple[int, int] = (0, 0),
    ) -> None:
        self.update(dt, drift_x=drift_x, drift_y=drift_y)
        self.draw(surface, offset=offset)
