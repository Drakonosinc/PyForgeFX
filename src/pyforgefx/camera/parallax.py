"""Multi-layer procedural twinkling starfield & parallax overlay (`StarfieldParallax`)."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
import pygame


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
    ) -> None:
        self.width = max(64, int(width))
        self.height = max(64, int(height))
        self._rng = random.Random(seed)
        self.time: float = 0.0
        self.stars: list[StarNode] = []
        self._init_stars(int(num_stars))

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
        if (int(width), int(height)) != (self.width, self.height):
            self.width = max(64, int(width))
            self.height = max(64, int(height))
            self._init_stars(len(self.stars))

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        drift_x: float = -1.0,
        drift_y: float = 0.2,
    ) -> None:
        step = max(0.0, float(dt))
        self.time += step
        for star in self.stars:
            star.x = (star.x + drift_x * star.speed * step) % self.width
            star.y = (star.y + drift_y * star.speed * step) % self.height
            twinkle = 0.55 + 0.45 * math.sin(self.time * 3.2 + star.phase)
            c = (
                int(star.color[0] * twinkle),
                int(star.color[1] * twinkle),
                int(star.color[2] * twinkle),
            )
            pygame.draw.circle(surface, c, (int(star.x), int(star.y)), star.radius)
