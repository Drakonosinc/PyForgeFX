"""Lightweight 2D Particle System, presets, force fields, and additive glow for Pygame."""

from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Any, Sequence
import warnings
import pygame

from .._utils import blit_batch, clamp_rgb
from .forces import ForceField


class _UnsetType:
    """Internal sentinel distinguishing omitted arguments from ``None``."""


_UNSET = _UnsetType()

_PRESETS: dict[str, dict[str, Any]] = {
    "explosion": {
        "count": 32,
        "color": (255, 220, 90),
        "secondary_color": (255, 70, 30),
        "speed_range": (80.0, 310.0),
        "size_range": (3.0, 7.5),
        "life_range": (0.3, 0.75),
    },
    "goal": {
        "count": 40,
        "color": (56, 189, 248),
        "secondary_color": (168, 85, 247),
        "speed_range": (90.0, 340.0),
        "size_range": (3.5, 8.0),
        "life_range": (0.4, 0.85),
    },
    "thruster": {
        "count": 3,
        "color": (125, 211, 252),
        "secondary_color": (59, 130, 246),
        "speed_range": (25.0, 75.0),
        "size_range": (2.0, 4.2),
        "life_range": (0.12, 0.26),
    },
    "sparks": {
        "count": 16,
        "color": (255, 240, 150),
        "secondary_color": (56, 189, 248),
        "speed_range": (70.0, 220.0),
        "size_range": (2.2, 5.0),
        "life_range": (0.18, 0.42),
    },
    "smoke": {
        "count": 12,
        "color": (165, 175, 190),
        "secondary_color": (100, 110, 125),
        "speed_range": (18.0, 65.0),
        "size_range": (5.0, 11.0),
        "life_range": (0.55, 1.15),
        "gravity": -45.0,
        "drag": 0.96,
        "glow": False,
        "additive": False,
        "angle_range_deg": (240.0, 300.0),
    },
    "fire": {
        "count": 14,
        "color": (255, 200, 60),
        "secondary_color": (255, 70, 20),
        "speed_range": (35.0, 120.0),
        "size_range": (3.0, 7.0),
        "life_range": (0.25, 0.55),
        "gravity": -110.0,
        "drag": 0.95,
        "glow": True,
        "additive": True,
        "angle_range_deg": (245.0, 295.0),
    },
    "dust": {
        "count": 10,
        "color": (210, 195, 165),
        "secondary_color": (165, 150, 125),
        "speed_range": (25.0, 95.0),
        "size_range": (2.0, 5.0),
        "life_range": (0.25, 0.55),
        "gravity": 35.0,
        "drag": 0.92,
        "glow": False,
        "additive": False,
    },
    "magic": {
        "count": 22,
        "color": (192, 132, 252),
        "secondary_color": (56, 189, 248),
        "speed_range": (40.0, 180.0),
        "size_range": (2.2, 5.5),
        "life_range": (0.35, 0.8),
        "gravity": -15.0,
        "drag": 0.97,
        "glow": True,
        "additive": True,
    },
    "pickup": {
        "count": 18,
        "color": (253, 224, 71),
        "secondary_color": (74, 222, 128),
        "speed_range": (60.0, 190.0),
        "size_range": (2.5, 5.5),
        "life_range": (0.25, 0.55),
        "gravity": -60.0,
        "drag": 0.95,
        "glow": True,
        "additive": True,
    },
}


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
    additive: bool = False


class ParticleEmitter:
    """Standalone 2D particle emitter supporting sparks, explosions, thrusters, forces, and additive glow."""

    def __init__(
        self,
        max_particles: int = 450,
        seed: int | None = None,
        *,
        max_cache_size: int = 1024,
    ) -> None:
        self.max_particles = max(10, int(max_particles))
        self.particles: list[Particle] = []
        self.forces: list[ForceField] = []
        self._rng = random.Random(seed)
        self._max_cache_size = max(0, int(max_cache_size))
        self._sprite_cache: dict[
            tuple[tuple[int, int, int], int, bool, int, bool], pygame.Surface
        ] = {}
        self._emission_accum: dict[str, float] = {}

    def clear(self) -> None:
        self.particles.clear()
        self._emission_accum.clear()

    def clear_cache(self) -> None:
        """Clear cached particle surfaces."""
        self._sprite_cache.clear()

    def reset_stream(self, stream_id: str | None = None) -> None:
        """Reset fractional emission accumulators for ``stream_id`` or all streams."""
        if stream_id is None:
            self._emission_accum.clear()
        else:
            self._emission_accum.pop(stream_id, None)

    def add_force(self, force: ForceField) -> ParticleEmitter:
        """Attach a persistent ``ForceField`` to this emitter (chainable)."""
        self.forces.append(force)
        return self

    def remove_force(self, force: ForceField) -> None:
        """Remove a previously attached ``ForceField`` if present."""
        if force in self.forces:
            self.forces.remove(force)

    def clear_forces(self) -> None:
        """Remove all attached ``ForceField`` instances."""
        self.forces.clear()

    def emit_burst(
        self,
        x: float,
        y: float,
        count: int = 18,
        color: tuple[int, int, int] | _UnsetType = _UNSET,
        secondary_color: tuple[int, int, int] | None | _UnsetType = _UNSET,
        speed_range: tuple[float, float] = (60.0, 240.0),
        size_range: tuple[float, float] = (2.5, 6.0),
        life_range: tuple[float, float] = (0.22, 0.55),
        angle_range_deg: tuple[float, float] = (0.0, 360.0),
        gravity: float = 0.0,
        *,
        drag: float = 0.98,
        glow: bool = True,
        additive: bool = False,
    ) -> None:
        """Spawn a radial or directional burst of particles at ``(x, y)``."""
        n = max(0, int(count))
        if n == 0:
            return

        if isinstance(color, _UnsetType):
            primary = (255, 190, 80)
            sec = (255, 90, 30) if isinstance(secondary_color, _UnsetType) else secondary_color
        else:
            primary = clamp_rgb(color)
            sec = None if isinstance(secondary_color, _UnsetType) else secondary_color

        palette = [primary]
        if sec is not None:
            palette.append(clamp_rgb(sec))

        a0, a1 = float(angle_range_deg[0]), float(angle_range_deg[1])
        if a1 < a0:
            a1 += 360.0 * math.ceil((a0 - a1) / 360.0)

        s0, s1 = float(speed_range[0]), float(speed_range[1])
        r0, r1 = float(size_range[0]), float(size_range[1])
        l0, l1 = float(life_range[0]), float(life_range[1])
        grav = float(gravity)
        drag_val = max(0.0, float(drag))
        glow_flag = bool(glow)
        add_flag = bool(additive)
        px = float(x)
        py = float(y)

        if n >= self.max_particles:
            self.particles.clear()
            n = self.max_particles
        else:
            overflow = len(self.particles) + n - self.max_particles
            if overflow > 0:
                del self.particles[:overflow]

        for _ in range(n):
            angle = math.radians(self._rng.uniform(a0, a1))
            speed = self._rng.uniform(s0, s1)
            life = max(1e-4, self._rng.uniform(l0, l1))
            radius = max(0.5, self._rng.uniform(r0, r1))
            chosen_color = self._rng.choice(palette)
            self.particles.append(
                Particle(
                    x=px,
                    y=py,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    radius=radius,
                    color=chosen_color,
                    life=life,
                    max_life=life,
                    gravity=grav,
                    drag=drag_val,
                    glow=glow_flag,
                    additive=add_flag,
                )
            )

    def emit_preset(
        self,
        x: float,
        y: float,
        preset: str = "sparks",
        *,
        angle_deg: float | None = None,
        spread_deg: float = 35.0,
        count: int | None = None,
        color: tuple[int, int, int] | _UnsetType = _UNSET,
        secondary_color: tuple[int, int, int] | None | _UnsetType = _UNSET,
        gravity: float | None = None,
        drag: float | None = None,
        glow: bool | None = None,
        additive: bool | None = None,
    ) -> None:
        """Emit particles using a built-in visual preset."""
        mode = preset.strip().lower()
        if mode not in _PRESETS:
            warnings.warn(
                f"Unknown particle preset '{preset}'; falling back to 'sparks'. "
                f"Valid presets: {sorted(_PRESETS)}.",
                UserWarning,
                stacklevel=2,
            )
            mode = "sparks"

        cfg = _PRESETS[mode]
        if angle_deg is not None:
            half = abs(float(spread_deg)) * 0.5
            angle_range = (float(angle_deg) - half, float(angle_deg) + half)
        else:
            angle_range = cfg.get("angle_range_deg", (0.0, 360.0))

        chosen_color: tuple[int, int, int] | _UnsetType = (
            cfg["color"] if isinstance(color, _UnsetType) else color
        )
        if not isinstance(secondary_color, _UnsetType):
            chosen_secondary: tuple[int, int, int] | None | _UnsetType = secondary_color
        elif isinstance(color, _UnsetType):
            chosen_secondary = cfg["secondary_color"]
        else:
            chosen_secondary = None

        self.emit_burst(
            x,
            y,
            count=cfg["count"] if count is None else count,
            color=chosen_color,
            secondary_color=chosen_secondary,
            speed_range=cfg["speed_range"],
            size_range=cfg["size_range"],
            life_range=cfg["life_range"],
            angle_range_deg=angle_range,
            gravity=cfg.get("gravity", 0.0) if gravity is None else gravity,
            drag=cfg.get("drag", 0.98) if drag is None else drag,
            glow=cfg.get("glow", True) if glow is None else glow,
            additive=cfg.get("additive", False) if additive is None else additive,
        )

    def emit_rate(
        self,
        x: float,
        y: float,
        dt: float,
        rate: float = 30.0,
        preset: str | None = None,
        *,
        stream_id: str = "default",
        angle_deg: float | None = None,
        spread_deg: float = 35.0,
        **burst_kwargs: Any,
    ) -> int:
        """Emit particles continuously at ``rate`` particles/second regardless of frame rate."""
        if not math.isfinite(dt) or dt <= 0.0 or not math.isfinite(rate) or rate <= 0.0:
            return 0
        acc = self._emission_accum.get(stream_id, 0.0) + float(rate) * float(dt)
        emit_count = int(acc)
        self._emission_accum[stream_id] = acc - emit_count
        if emit_count <= 0:
            return 0

        if preset is not None:
            self.emit_preset(
                x,
                y,
                preset=preset,
                angle_deg=angle_deg,
                spread_deg=spread_deg,
                count=emit_count,
                **burst_kwargs,
            )
        else:
            kw = dict(burst_kwargs)
            if angle_deg is not None and "angle_range_deg" not in kw:
                half = abs(float(spread_deg)) * 0.5
                kw["angle_range_deg"] = (float(angle_deg) - half, float(angle_deg) + half)
            self.emit_burst(x, y, count=emit_count, **kw)
        return emit_count

    def update(
        self,
        dt: float,
        forces: Sequence[ForceField] | None = None,
    ) -> None:
        """Advance particle physics by ``dt`` seconds, apply forces, and prune expired particles."""
        if not math.isfinite(dt) or dt <= 0.0:
            return
        step = float(dt)
        drag_exp = step * 60.0
        active_forces: Sequence[ForceField]
        if forces:
            active_forces = (*self.forces, *forces) if self.forces else forces
        else:
            active_forces = self.forces

        alive: list[Particle] = []
        for p in self.particles:
            p.life -= step
            if p.life <= 0.0:
                continue
            p.vy += p.gravity * step
            for f in active_forces:
                f.apply_to(p, step)
            drag_factor = p.drag ** drag_exp
            p.vx *= drag_factor
            p.vy *= drag_factor
            p.x += p.vx * step
            p.y += p.vy * step
            alive.append(p)
        self.particles = alive

    def _create_particle_sprite(
        self,
        key: tuple[tuple[int, int, int], int, bool, int, bool],
    ) -> pygame.Surface:
        raw_color, cur_r, use_glow, alpha_q, is_additive = key
        color = clamp_rgb(raw_color)

        if is_additive:
            core_scale = alpha_q / 255.0
            core_rgb = (
                int(color[0] * core_scale),
                int(color[1] * core_scale),
                int(color[2] * core_scale),
                255,
            )
            if use_glow:
                glow_r = cur_r * 2
                half_extent = glow_r + 1
                dim = half_extent * 2
                surf = pygame.Surface((dim, dim), pygame.SRCALPHA)
                glow_scale = max(15, alpha_q // 3) / 255.0
                glow_rgb = (
                    int(color[0] * glow_scale),
                    int(color[1] * glow_scale),
                    int(color[2] * glow_scale),
                    255,
                )
                pygame.draw.circle(surf, glow_rgb, (half_extent, half_extent), glow_r)
                pygame.draw.circle(surf, core_rgb, (half_extent, half_extent), cur_r)
            else:
                half_extent = cur_r + 1
                dim = half_extent * 2
                surf = pygame.Surface((dim, dim), pygame.SRCALPHA)
                pygame.draw.circle(surf, core_rgb, (half_extent, half_extent), cur_r)
        elif use_glow:
            glow_r = cur_r * 2
            half_extent = glow_r + 1
            dim = half_extent * 2
            surf = pygame.Surface((dim, dim), pygame.SRCALPHA)
            pygame.draw.circle(
                surf,
                (*color, max(15, alpha_q // 3)),
                (half_extent, half_extent),
                glow_r,
            )
            pygame.draw.circle(
                surf,
                (*color, alpha_q),
                (half_extent, half_extent),
                cur_r,
            )
        else:
            half_extent = cur_r + 1
            dim = half_extent * 2
            surf = pygame.Surface((dim, dim), pygame.SRCALPHA)
            pygame.draw.circle(
                surf,
                (*color, alpha_q),
                (half_extent, half_extent),
                cur_r,
            )

        if self._max_cache_size > 0:
            if len(self._sprite_cache) >= self._max_cache_size:
                self._sprite_cache.pop(next(iter(self._sprite_cache)))
            self._sprite_cache[key] = surf

        return surf

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Render active particles with smooth alpha decay onto ``surface``."""
        if not self.particles:
            return
        ox, oy = int(offset[0]), int(offset[1])
        sw, sh = surface.get_size()
        cache = self._sprite_cache
        blits_normal: list[tuple[pygame.Surface, tuple[int, int]]] = []
        blits_additive: list[tuple[pygame.Surface, tuple[int, int]]] = []

        for p in self.particles:
            ratio = p.life / max(1e-5, p.max_life)
            if ratio <= 0.0:
                continue
            if ratio > 1.0:
                ratio = 1.0
            cur_r = int(p.radius * ratio + 0.5)
            if cur_r < 1:
                cur_r = 1
            alpha_q = (int(245 * ratio) // 4) * 4
            if alpha_q <= 0:
                continue

            px = int(p.x + 0.5) + ox
            py = int(p.y + 0.5) + oy
            use_glow = p.glow and cur_r >= 2
            half_extent = (cur_r * 2 + 1) if use_glow else (cur_r + 1)
            dx = px - half_extent
            dy = py - half_extent
            dim = half_extent * 2
            if dx + dim <= 0 or dy + dim <= 0 or dx >= sw or dy >= sh:
                continue

            is_add = p.additive
            key = (p.color, cur_r, use_glow, alpha_q, is_add)
            sprite = cache.get(key)
            if sprite is None:
                sprite = self._create_particle_sprite(key)
            if is_add:
                blits_additive.append((sprite, (dx, dy)))
            else:
                blits_normal.append((sprite, (dx, dy)))

        blit_batch(surface, blits_normal)
        blit_batch(surface, blits_additive, special_flags=pygame.BLEND_RGB_ADD)

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        offset: tuple[int, int] = (0, 0),
        forces: Sequence[ForceField] | None = None,
    ) -> None:
        self.update(dt, forces=forces)
        self.draw(surface, offset=offset)
