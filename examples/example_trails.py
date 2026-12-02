"""Minimal example: time-expiring connected and additive TrailRenderer."""

from __future__ import annotations

import argparse
import math
import os
import pygame
from pyforgefx import TrailRenderer


def run(headless_frames: int = 0) -> None:
    if headless_frames > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    screen = pygame.Surface((640, 480)) if headless_frames > 0 else pygame.display.set_mode((640, 480))
    clock = pygame.time.Clock()
    trail = TrailRenderer(start_radius=12.0, lifetime=0.4, additive=True)

    t = 0.0
    for _ in range(headless_frames if headless_frames > 0 else 10**9):
        dt = 1.0 / 60.0 if headless_frames > 0 else clock.tick(60) / 1000.0
        t += dt
        if headless_frames <= 0 and any(e.type == pygame.QUIT for e in pygame.event.get()):
            break
        trail.push(320 + math.cos(t * 3.0) * 180, 240 + math.sin(t * 6.0) * 90)
        screen.fill((12, 16, 28))
        trail.update_and_draw(screen, dt)
        if headless_frames <= 0:
            pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--headless-frames", type=int, default=0)
    run(p.parse_args().headless_frames)
