"""Public headless rendering benchmark for PyForgeFX (and optional comparison libraries)."""

from __future__ import annotations

import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from pyforgefx import (
    FX,
    ForceField,
    ParticleEmitter,
    ShockwaveManager,
    StarfieldParallax,
    TrailRenderer,
)


def _bench_particles(screen: pygame.Surface, *, additive: bool, with_forces: bool) -> float:
    emitter = ParticleEmitter(max_particles=450, seed=42)
    forces = [ForceField.wind(60.0), ForceField.vortex(400.0, 300.0, strength=250.0)] if with_forces else None
    for _ in range(12):
        emitter.emit_preset(400, 300, "explosion", additive=additive)
    t0 = time.perf_counter()
    for _ in range(120):
        if len(emitter.particles) < 350:
            emitter.emit_preset(400, 300, "explosion", additive=additive)
        emitter.update_and_draw(screen, 1.0 / 60.0, forces=forces)
    return (time.perf_counter() - t0) * 1000.0


def _bench_shockwaves(screen: pygame.Surface) -> float:
    sw = ShockwaveManager()
    t0 = time.perf_counter()
    for i in range(200):
        if i % 10 == 0:
            sw.spawn(400, 300, max_radius=120.0, speed=200.0, additive=(i % 20 == 0))
        sw.update_and_draw(screen, 1.0 / 60.0)
    return (time.perf_counter() - t0) * 1000.0


def _bench_trails(screen: pygame.Surface) -> float:
    trail = TrailRenderer(max_points=32, start_radius=12.0, lifetime=0.5)
    for i in range(32):
        trail.push(100 + i * 15, 300)
    t0 = time.perf_counter()
    for i in range(300):
        trail.push(100 + (i % 40) * 15, 300)
        trail.update_and_draw(screen, 1.0 / 60.0)
    return (time.perf_counter() - t0) * 1000.0


def _bench_starfield(screen: pygame.Surface) -> float:
    sf = StarfieldParallax(800, 600, num_stars=150, seed=42)
    t0 = time.perf_counter()
    for _ in range(300):
        sf.update_and_draw(screen, 1.0 / 60.0)
    return (time.perf_counter() - t0) * 1000.0


def _bench_fx_facade(screen: pygame.Surface) -> float:
    fx = FX(max_particles=450, seed=42)
    fx.explosion(400, 300)
    t0 = time.perf_counter()
    for i in range(120):
        if i % 20 == 0:
            fx.explosion(400, 300)
        fx.trail("ball", 200 + i * 3, 300)
        fx.update_and_draw(screen, 1.0 / 60.0)
    return (time.perf_counter() - t0) * 1000.0


def _optional_particlepy_bench(screen: pygame.Surface) -> str:
    try:
        import particlepy  # type: ignore[import-not-found]
    except ImportError:
        return "not installed"
    system = particlepy.particle.ParticleSystem()
    t0 = time.perf_counter()
    for _ in range(120):
        if len(system.particle_list) < 350:
            for _ in range(32):
                system.emit(
                    particlepy.particle.Particle(
                        shape=particlepy.shape.Circle(radius=5, color=(255, 200, 80)),
                        position=(400, 300),
                        velocity=(40, -40),
                        delta_radius=0.1,
                    )
                )
        system.update(1.0 / 60.0)
        system.make_shape()
        system.draw(screen)
    return f"{(time.perf_counter() - t0) * 1000.0:.2f} ms"


def _optional_particlefx_bench() -> str:
    try:
        import particlefx  # type: ignore[import-not-found]
    except ImportError:
        return "not installed"
    return f"installed ({getattr(particlefx, '__version__', 'unknown')})"


def main() -> None:
    pygame.init()
    screen = pygame.Surface((800, 600), pygame.SRCALPHA)

    results = [
        ("particles (400 active, 120f)", _bench_particles(screen, additive=False, with_forces=False)),
        ("particles additive (400, 120f)", _bench_particles(screen, additive=True, with_forces=False)),
        ("particles + forces (400, 120f)", _bench_particles(screen, additive=True, with_forces=True)),
        ("shockwaves (10 rings, 200f)", _bench_shockwaves(screen)),
        ("trail ribbon (32 pts, 300f)", _bench_trails(screen)),
        ("starfield (150 stars, 300f)", _bench_starfield(screen)),
        ("FX facade combo (120f)", _bench_fx_facade(screen)),
    ]

    print("| Benchmark | Total (ms) | Per Frame (ms) |")
    print("| :--- | ---: | ---: |")
    for label, total_ms in results:
        frames = 120 if "120f" in label else (200 if "200f" in label else 300)
        print(f"| {label} | {total_ms:.2f} | {total_ms / frames:.3f} |")

    print()
    print(f"Optional comparison -> particlepy: {_optional_particlepy_bench(screen)}")
    print(f"Optional comparison -> particlefx: {_optional_particlefx_bench()}")
    pygame.quit()


if __name__ == "__main__":
    main()
