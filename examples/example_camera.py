"""Minimal example: ScreenShake, StarfieldParallax, ScreenFlash, and CameraZoom."""

from __future__ import annotations

import argparse
import os
import pygame
from pyforgefx import CameraZoom, ScreenFlash, ScreenShake, StarfieldParallax


def run(headless_frames: int = 0) -> None:
    if headless_frames > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    screen = pygame.Surface((640, 480)) if headless_frames > 0 else pygame.display.set_mode((640, 480))
    clock = pygame.time.Clock()

    stars = StarfieldParallax(640, 480, num_stars=80, seed=42)
    shake = ScreenShake(seed=7)
    flash = ScreenFlash()
    zoom = CameraZoom()
    shake.trigger(8.0, duration=0.3)
    flash.trigger((120, 200, 255), alpha=100, duration=0.2)
    zoom.pulse(0.1)

    for _ in range(headless_frames if headless_frames > 0 else 10**9):
        dt = 1.0 / 60.0 if headless_frames > 0 else clock.tick(60) / 1000.0
        if headless_frames <= 0 and any(e.type == pygame.QUIT for e in pygame.event.get()):
            break
        ox, oy = shake.update(dt)
        zoom.update(dt)
        screen.fill((10, 14, 24))
        stars.update_and_draw(screen, dt, offset=(ox, oy))
        flash.update_and_draw(screen, dt)
        view = zoom.apply(screen)
        if headless_frames <= 0:
            if view is not screen:
                screen.blit(view, (0, 0))
            pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--headless-frames", type=int, default=0)
    run(p.parse_args().headless_frames)
