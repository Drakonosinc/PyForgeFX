"""Minimal example: ParticleEmitter presets, continuous rate emission, additive glow, and ForceField."""

from __future__ import annotations

import argparse
import os
import pygame
from pyforgefx import ForceField, ParticleEmitter


def run(headless_frames: int = 0) -> None:
    if headless_frames > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    screen = pygame.Surface((640, 480)) if headless_frames > 0 else pygame.display.set_mode((640, 480))
    clock = pygame.time.Clock()

    emitter = ParticleEmitter(max_particles=400, seed=42)
    emitter.add_force(ForceField.wind(80.0, -20.0))
    emitter.add_force(ForceField.vortex(320.0, 240.0, strength=240.0, pull=60.0))

    for _ in range(headless_frames if headless_frames > 0 else 10**9):
        dt = 1.0 / 60.0 if headless_frames > 0 else clock.tick(60) / 1000.0
        if headless_frames <= 0 and any(e.type == pygame.QUIT for e in pygame.event.get()):
            break
        emitter.emit_rate(240, 320, dt, rate=50.0, preset="fire")
        emitter.emit_rate(400, 320, dt, rate=30.0, preset="magic")
        screen.fill((10, 12, 20))
        emitter.update_and_draw(screen, dt)
        if headless_frames <= 0:
            pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--headless-frames", type=int, default=0)
    run(p.parse_args().headless_frames)
