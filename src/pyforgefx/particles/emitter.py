"""Lightweight 2D Particle System and preset emitter (`ParticleEmitter`) for Pygame."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
import pygame


@dataclass(slots=True)
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    radius: float
    color: tuple[int, int, int]
    life: float
    max_life: float
    gravity: float = 0.0
    drag: float = 0.98
    glow: bool = True


class ParticleEmitter:
    """Standalone 2D particle emitter supporting sparks, explosions, thrusters, and ambient effects."""

    def __init__(self, max_particles: int = 450, seed: int | None = None) -> None:
        self.max_particles = max(10, int(max_particles))
        self.particles: list[Particle] = []
        self._rng = random.Random(seed)

    def clear(self) -> None:
        self.particles.clear()

    def emit_burst(
        self,
        x: float,
        y: float,
        count: int = 18,
        color: tuple[int, int, int] = (255, 190, 80),
        secondary_color: tuple[int, int, int] | None = (255, 90, 30),
        speed_range: tuple[float, float] = (60.0, 240.0),
        size_range: tuple[float, float] = (2.5, 6.0),
        life_range: tuple[float, float] = (0.22, 0.55),
        angle_range_deg: tuple[float, float] = (0.0, 360.0),
        gravity: float = 0.0,
    ) -> None:
        """Spawn a radial or directional burst of particles at `(x, y)`."""
        palette = [color]
        if secondary_color is not None:
            palette.append(secondary_color)

        for _ in range(int(count)):
            if len(self.particles) >= self.max_particles:
                self.particles.pop(0)
            angle = math.radians(self._rng.uniform(angle_range_deg[0], angle_range_deg[1]))
            speed = self._rng.uniform(speed_range[0], speed_range[1])
            life = self._rng.uniform(life_range[0], life_range[1])
            radius = self._rng.uniform(size_range[0], size_range[1])
            chosen_color = self._rng.choice(palette)
            self.particles.append(
                Particle(
                    x=float(x),
                    y=float(y),
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    radius=radius,
                    color=chosen_color,
                    life=life,
                    max_life=life,
                    gravity=float(gravity),
                )
            )

    def emit_preset(self, x: float, y: float, preset: str = "sparks") -> None:
        """Emit particles using a built-in visual preset (`sparks`, `explosion`, `thruster`, `goal`)."""
        mode = preset.strip().lower()
        if mode == "explosion":
            self.emit_burst(
                x,
                y,
                count=32,
                color=(255, 220, 90),
                secondary_color=(255, 70, 30),
                speed_range=(80.0, 310.0),
                size_range=(3.0, 7.5),
                life_range=(0.3, 0.75),
            )
        elif mode == "goal":
            self.emit_burst(
                x,
                y,
                count=40,
                color=(56, 189, 248),
                secondary_color=(168, 85, 247),
                speed_range=(90.0, 340.0),
                size_range=(3.5, 8.0),
                life_range=(0.4, 0.85),
            )
        elif mode == "thruster":
            self.emit_burst(
                x,
                y,
                count=3,
                color=(125, 211, 252),
                secondary_color=(59, 130, 246),
                speed_range=(25.0, 75.0),
                size_range=(2.0, 4.2),
                life_range=(0.12, 0.26),
            )
        else:
            # Default: collision sparks
            self.emit_burst(
                x,
                y,
                count=16,
                color=(255, 240, 150),
                secondary_color=(56, 189, 248),
                speed_range=(70.0, 220.0),
                size_range=(2.2, 5.0),
                life_range=(0.18, 0.42),
            )

    def update(self, dt: float) -> None:
        """Advance particle physics by `dt` seconds and prune expired particles."""
        step = max(0.0, float(dt))
        alive: list[Particle] = []
        for p in self.particles:
            p.life -= step
            if p.life <= 0.0:
                continue
            p.vy += p.gravity * step
            p.vx *= p.drag
            p.vy *= p.drag
            p.x += p.vx * step
            p.y += p.vy * step
            alive.append(p)
        self.particles = alive

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Render active particles with smooth alpha decay onto `surface`."""
        ox, oy = int(offset[0]), int(offset[1])
        for p in self.particles:
            ratio = max(0.0, min(1.0, p.life / max(1e-5, p.max_life)))
            cur_r = max(1, int(round(p.radius * ratio)))
            alpha = int(245 * ratio)
            px = int(round(p.x)) + ox
            py = int(round(p.y)) + oy

            if p.glow and cur_r >= 2:
                glow_r = cur_r * 2
                glow_surf = pygame.Surface((glow_r * 2 + 2, glow_r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(
                    glow_surf,
                    (*p.color[:3], max(15, alpha // 3)),
                    (glow_r + 1, glow_r + 1),
                    glow_r,
                )
                pygame.draw.circle(
                    glow_surf,
                    (*p.color[:3], alpha),
                    (glow_r + 1, glow_r + 1),
                    cur_r,
                )
                surface.blit(glow_surf, (px - glow_r - 1, py - glow_r - 1))
            else:
                pygame.draw.circle(surface, p.color, (px, py), cur_r)

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        offset: tuple[int, int] = (0, 0),
    ) -> None:
        self.update(dt)
        self.draw(surface, offset=offset)
