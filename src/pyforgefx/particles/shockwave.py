"""Expanding shockwave ring effect (`ShockwaveManager`) for impact and scoring feedback."""

from __future__ import annotations

from dataclasses import dataclass
import pygame


@dataclass(slots=True)
class ShockwaveRing:
    x: float
    y: float
    radius: float
    max_radius: float
    speed: float
    color: tuple[int, int, int]
    width: int = 3


class ShockwaveManager:
    """Manages expanding circular shockwaves with smooth alpha fade."""

    def __init__(self) -> None:
        self.rings: list[ShockwaveRing] = []

    def clear(self) -> None:
        self.rings.clear()

    def spawn(
        self,
        x: float,
        y: float,
        max_radius: float = 65.0,
        speed: float = 240.0,
        color: tuple[int, int, int] = (56, 189, 248),
        width: int = 3,
    ) -> None:
        self.rings.append(
            ShockwaveRing(
                x=float(x),
                y=float(y),
                radius=4.0,
                max_radius=max(10.0, float(max_radius)),
                speed=max(20.0, float(speed)),
                color=color,
                width=max(1, int(width)),
            )
        )

    def update(self, dt: float) -> None:
        step = max(0.0, float(dt))
        active: list[ShockwaveRing] = []
        for r in self.rings:
            r.radius += r.speed * step
            if r.radius < r.max_radius:
                active.append(r)
        self.rings = active

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        ox, oy = int(offset[0]), int(offset[1])
        for r in self.rings:
            progress = max(0.0, min(1.0, r.radius / r.max_radius))
            alpha = int(210 * (1.0 - progress))
            rad = int(round(r.radius))
            if alpha <= 4 or rad <= 1:
                continue
            diam = rad * 2 + 4
            ring_surf = pygame.Surface((diam, diam), pygame.SRCALPHA)
            pygame.draw.circle(
                ring_surf,
                (*r.color[:3], alpha),
                (diam // 2, diam // 2),
                rad,
                width=min(rad, r.width),
            )
            surface.blit(ring_surf, (int(round(r.x)) + ox - diam // 2, int(round(r.y)) + oy - diam // 2))

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        offset: tuple[int, int] = (0, 0),
    ) -> None:
        self.update(dt)
        self.draw(surface, offset=offset)
