"""Minimal example: one-line FX facade (explosion, hit, thruster, trail)."""

from __future__ import annotations

import argparse
import math
import os
import pygame
from pyforgefx import FX


def run(headless_frames: int = 0) -> None:
    if headless_frames > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    screen = pygame.Surface((640, 480)) if headless_frames > 0 else pygame.display.set_mode((640, 480))
    clock = pygame.time.Clock()
    fx = FX(seed=1)
    fx.explosion(320, 240)

    t = 0.0
    for i in range(headless_frames if headless_frames > 0 else 10**9):
        dt = 1.0 / 60.0 if headless_frames > 0 else clock.tick(60) / 1000.0
        t += dt
        if headless_frames <= 0:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    return
                if e.type == pygame.MOUSEBUTTONDOWN:
                    fx.explosion(*e.pos)
        x = 320 + math.cos(t * 2.5) * 140
        y = 240 + math.sin(t * 5.0) * 70
        fx.trail("comet", x, y, additive=True)
        fx.thruster(x, y, dt)
        screen.fill((15, 20, 32))
        fx.update_and_draw(screen, dt)
        if headless_frames <= 0:
            pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--headless-frames", type=int, default=0)
    run(p.parse_args().headless_frames)
