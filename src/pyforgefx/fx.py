"""Optional one-line FX facade (``FX``) combining particles, shockwaves, trails, camera, and feel."""

from __future__ import annotations

from typing import Any, Sequence
import pygame

from .camera import CameraZoom, ScreenFlash, ScreenShake
from .feel import HitStop
from .particles import ForceField, ParticleEmitter, ShockwaveManager
from .trails import TrailRenderer


class FX:
    """High-level per-instance orchestrator for one-line juice & visual effects.

    Exposes every underlying standalone controller (``fx.particles``, ``fx.shockwaves``,
    ``fx.shake``, ``fx.screen_flash``, ``fx.hitstop``, ``fx.zoom``, ``fx.trails``) so you
    can drop down to fine-grained control anytime.
    """

    def __init__(self, *, max_particles: int = 450, seed: int | None = None) -> None:
        self.particles = ParticleEmitter(max_particles=max_particles, seed=seed)
        self.shockwaves = ShockwaveManager()
        self.shake = ScreenShake(seed=seed)
        self.screen_flash = ScreenFlash()
        self.hitstop = HitStop()
        self.zoom = CameraZoom()
        self.trails: dict[str, TrailRenderer] = {}
        self.offset: tuple[int, int] = (0, 0)

    def clear(self) -> None:
        """Reset all particles, shockwaves, trails, camera shakes, flashes, hit-stop, and zoom."""
        self.particles.clear()
        self.shockwaves.clear()
        self.shake.clear()
        self.screen_flash.clear()
        self.hitstop.clear()
        self.zoom.clear()
        self.trails.clear()
        self.offset = (0, 0)

    def explosion(
        self,
        x: float,
        y: float,
        *,
        intensity: float = 1.0,
        color: tuple[int, int, int] | None = None,
        additive: bool = True,
    ) -> None:
        """Trigger a full explosion (particles, shockwave ring, camera shake, subtle flash, zoom pulse)."""
        scale = max(0.2, float(intensity))
        kw: dict[str, Any] = {
            "count": max(6, int(round(32 * scale))),
            "additive": additive,
        }
        if color is not None:
            kw["color"] = color
        self.particles.emit_preset(x, y, "explosion", **kw)
        ring_color = color if color is not None else (255, 165, 65)
        self.shockwaves.spawn(
            x,
            y,
            max_radius=75.0 * scale,
            speed=260.0 * max(0.7, scale),
            color=ring_color,
            width=max(2, int(round(3 * scale))),
            additive=additive,
        )
        self.shake.trigger(intensity=8.0 * scale, duration=0.25)
        self.screen_flash.trigger(color=ring_color, alpha=min(120, int(55 * scale)), duration=0.12)
        self.zoom.pulse(amount=min(0.15, 0.04 * scale), duration=0.18)

    def hit(
        self,
        x: float,
        y: float,
        *,
        intensity: float = 1.0,
        color: tuple[int, int, int] | None = None,
        hitstop: float = 0.04,
    ) -> None:
        """Trigger a crisp impact (sparks, tight shockwave, camera shake, and optional hit-stop)."""
        scale = max(0.2, float(intensity))
        kw: dict[str, Any] = {
            "count": max(4, int(round(16 * scale))),
            "additive": True,
        }
        if color is not None:
            kw["color"] = color
        self.particles.emit_preset(x, y, "sparks", **kw)
        self.shockwaves.spawn(
            x,
            y,
            max_radius=45.0 * scale,
            speed=280.0,
            color=color if color is not None else (255, 235, 150),
            width=2,
            additive=True,
        )
        self.shake.trigger(intensity=5.0 * scale, duration=0.15)
        if hitstop > 0.0:
            self.hitstop.trigger(duration=hitstop)

    def sparks(
        self,
        x: float,
        y: float,
        *,
        angle_deg: float | None = None,
        spread_deg: float = 60.0,
        count: int | None = None,
        additive: bool = True,
    ) -> None:
        self.particles.emit_preset(
            x,
            y,
            "sparks",
            angle_deg=angle_deg,
            spread_deg=spread_deg,
            count=count,
            additive=additive,
        )

    def pickup(
        self,
        x: float,
        y: float,
        *,
        color: tuple[int, int, int] | None = None,
    ) -> None:
        kw: dict[str, Any] = {}
        if color is not None:
            kw["color"] = color
        self.particles.emit_preset(x, y, "pickup", **kw)
        self.shockwaves.spawn(
            x,
            y,
            max_radius=42.0,
            speed=200.0,
            color=color if color is not None else (253, 224, 71),
            width=2,
            additive=True,
        )

    def goal(self, x: float, y: float) -> None:
        self.particles.emit_preset(x, y, "goal", additive=True)
        self.shockwaves.spawn(x, y, max_radius=110.0, speed=260.0, color=(56, 189, 248), width=4, additive=True)
        self.shake.trigger(intensity=6.5, duration=0.22)
        self.screen_flash.trigger(color=(125, 211, 252), alpha=75, duration=0.16)

    def smoke(
        self,
        x: float,
        y: float,
        *,
        count: int | None = None,
        angle_deg: float | None = None,
    ) -> None:
        self.particles.emit_preset(x, y, "smoke", count=count, angle_deg=angle_deg)

    def fire(
        self,
        x: float,
        y: float,
        *,
        count: int | None = None,
        angle_deg: float | None = None,
    ) -> None:
        self.particles.emit_preset(x, y, "fire", count=count, angle_deg=angle_deg)

    def dust(
        self,
        x: float,
        y: float,
        *,
        count: int | None = None,
        angle_deg: float | None = None,
    ) -> None:
        self.particles.emit_preset(x, y, "dust", count=count, angle_deg=angle_deg)

    def magic(self, x: float, y: float, *, count: int | None = None) -> None:
        self.particles.emit_preset(x, y, "magic", count=count)

    def thruster(
        self,
        x: float,
        y: float,
        dt: float,
        *,
        rate: float = 45.0,
        angle_deg: float = 90.0,
        spread_deg: float = 25.0,
        stream_id: str = "thruster",
    ) -> int:
        return self.particles.emit_rate(
            x,
            y,
            dt,
            rate=rate,
            preset="thruster",
            angle_deg=angle_deg,
            spread_deg=spread_deg,
            stream_id=stream_id,
            additive=True,
        )

    def trail(
        self,
        name: str,
        x: float,
        y: float,
        *,
        start_radius: float = 8.0,
        color: tuple[int, int, int] = (56, 189, 248),
        tail_color: tuple[int, int, int] | None = (99, 102, 241),
        lifetime: float = 0.35,
        additive: bool = False,
    ) -> TrailRenderer:
        """Push ``(x, y)`` onto the named ``TrailRenderer`` (creating it on first use)."""
        renderer = self.trails.get(name)
        if renderer is None:
            renderer = TrailRenderer(
                start_radius=start_radius,
                color=color,
                tail_color=tail_color,
                lifetime=lifetime,
                additive=additive,
            )
            self.trails[name] = renderer
        renderer.push(x, y)
        return renderer

    def remove_trail(self, name: str) -> None:
        """Remove a named trail renderer."""
        self.trails.pop(name, None)

    def update(
        self,
        dt: float,
        *,
        forces: Sequence[ForceField] | None = None,
    ) -> tuple[int, int]:
        """Advance all controllers and return the current camera shake ``(ox, oy)`` offset."""
        eff_dt = self.hitstop.update(dt)
        self.offset = self.shake.update(dt)
        self.screen_flash.update(dt)
        self.zoom.update(dt)

        self.particles.update(eff_dt, forces=forces)
        self.shockwaves.update(eff_dt)
        for tr in self.trails.values():
            tr.update(eff_dt)

        return self.offset

    def draw(
        self,
        surface: pygame.Surface,
        *,
        offset: tuple[int, int] | None = None,
    ) -> None:
        """Draw active trails, particles, shockwaves, and screen flash onto ``surface``."""
        off = self.offset if offset is None else offset
        for tr in self.trails.values():
            tr.draw(surface, offset=off)
        self.particles.draw(surface, offset=off)
        self.shockwaves.draw(surface, offset=off)
        self.screen_flash.draw(surface)

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        *,
        forces: Sequence[ForceField] | None = None,
    ) -> tuple[int, int]:
        """Update all controllers and render them onto ``surface`` in one call."""
        off = self.update(dt, forces=forces)
        self.draw(surface, offset=off)
        return off
