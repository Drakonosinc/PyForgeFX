"""Force fields (wind, gravity, attraction, repulsion, vortex) for ``ParticleEmitter``."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .emitter import Particle

_VALID_FORCE_KINDS = frozenset({"wind", "gravity", "attract", "repel", "vortex"})


@dataclass(slots=True)
class ForceField:
    """Directional or radial force affecting particles during ``ParticleEmitter.update()``."""

    kind: str
    ax: float = 0.0
    ay: float = 0.0
    x: float = 0.0
    y: float = 0.0
    strength: float = 200.0
    radius: float | None = None
    min_distance: float = 12.0
    pull: float = 0.0

    def __post_init__(self) -> None:
        normalized = self.kind.strip().lower()
        if normalized not in _VALID_FORCE_KINDS:
            raise ValueError(
                f"Invalid ForceField kind '{self.kind}'. Expected one of {sorted(_VALID_FORCE_KINDS)}."
            )
        self.kind = normalized
        self.min_distance = max(1e-3, float(self.min_distance))
        if self.radius is not None:
            self.radius = max(1e-3, float(self.radius))

    @classmethod
    def wind(cls, ax: float, ay: float = 0.0) -> ForceField:
        """Create a uniform directional wind acceleration ``(ax, ay)`` in px/s^2."""
        return cls(kind="wind", ax=float(ax), ay=float(ay))

    @classmethod
    def gravity(cls, ay: float = 420.0, ax: float = 0.0) -> ForceField:
        """Create a uniform directional gravity acceleration ``(ax, ay)`` in px/s^2."""
        return cls(kind="gravity", ax=float(ax), ay=float(ay))

    @classmethod
    def attract(
        cls,
        x: float,
        y: float,
        strength: float = 400.0,
        radius: float | None = None,
        min_distance: float = 12.0,
    ) -> ForceField:
        """Create a radial attractor pulling particles toward ``(x, y)``."""
        return cls(
            kind="attract",
            x=float(x),
            y=float(y),
            strength=float(strength),
            radius=radius,
            min_distance=min_distance,
        )

    @classmethod
    def repel(
        cls,
        x: float,
        y: float,
        strength: float = 400.0,
        radius: float | None = None,
        min_distance: float = 12.0,
    ) -> ForceField:
        """Create a radial repulsor pushing particles away from ``(x, y)``."""
        return cls(
            kind="repel",
            x=float(x),
            y=float(y),
            strength=float(strength),
            radius=radius,
            min_distance=min_distance,
        )

    @classmethod
    def vortex(
        cls,
        x: float,
        y: float,
        strength: float = 300.0,
        pull: float = 0.0,
        radius: float | None = None,
        min_distance: float = 12.0,
    ) -> ForceField:
        """Create a swirling tangential vortex around ``(x, y)`` with optional inward ``pull``."""
        return cls(
            kind="vortex",
            x=float(x),
            y=float(y),
            strength=float(strength),
            pull=float(pull),
            radius=radius,
            min_distance=min_distance,
        )

    def apply_to(self, particle: Particle, dt: float) -> None:
        """Apply this force field's acceleration to ``particle`` over ``dt`` seconds."""
        if self.kind in ("wind", "gravity"):
            particle.vx += self.ax * dt
            particle.vy += self.ay * dt
            return

        dx = self.x - particle.x
        dy = self.y - particle.y
        dist = math.hypot(dx, dy)
        if self.radius is not None and dist > self.radius:
            return

        if dist > 1e-6:
            nx = dx / dist
            ny = dy / dist
        else:
            nx = 0.0
            ny = 0.0

        eff_dist = max(self.min_distance, dist)
        if self.radius is not None:
            falloff = max(0.0, 1.0 - (dist / self.radius))
        else:
            falloff = self.min_distance / eff_dist

        if self.kind == "attract":
            acc = self.strength * falloff
            particle.vx += nx * acc * dt
            particle.vy += ny * acc * dt
        elif self.kind == "repel":
            acc = self.strength * falloff
            particle.vx -= nx * acc * dt
            particle.vy -= ny * acc * dt
        elif self.kind == "vortex":
            tx = -ny
            ty = nx
            particle.vx += (tx * self.strength + nx * self.pull) * falloff * dt
            particle.vy += (ty * self.strength + ny * self.pull) * falloff * dt
