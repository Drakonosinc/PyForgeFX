"""Minimal example: Game Feel toolkit (HitStop, SpriteFlash, SquashStretch, ScreenFlash, CameraZoom)."""

from __future__ import annotations

import argparse
import os
import pygame
from pyforgefx import CameraZoom, HitStop, ScreenFlash, SpriteFlash, SquashStretch


def run(headless_frames: int = 0) -> None:
    if headless_frames > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    screen = pygame.Surface((640, 480)) if headless_frames > 0 else pygame.display.set_mode((640, 480))
    clock = pygame.time.Clock()

    sprite = pygame.Surface((48, 48), pygame.SRCALPHA)
    pygame.draw.rect(sprite, (90, 200, 255), (4, 4, 40, 40), border_radius=8)

    hitstop = HitStop()
    flash = SpriteFlash((255, 255, 255), duration=0.14)
    squash = SquashStretch()
    screen_flash = ScreenFlash()
    zoom = CameraZoom()

    hitstop.trigger(0.05)
    flash.trigger()
    squash.impact(0.35)
    screen_flash.trigger((255, 220, 180), alpha=90, duration=0.12)
    zoom.pulse(0.12, duration=0.2)

    for _ in range(headless_frames if headless_frames > 0 else 10**9):
        dt = 1.0 / 60.0 if headless_frames > 0 else clock.tick(60) / 1000.0
        if headless_frames <= 0:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    return
                if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                    hitstop.trigger(0.05)
                    flash.trigger()
                    squash.impact(0.35)
                    screen_flash.trigger((255, 255, 255), alpha=100)
                    zoom.pulse(0.12)

        sim_dt = hitstop.update(dt)
        flash.update(dt)
        squash.update(sim_dt)
        zoom.update(dt)

        screen.fill((18, 22, 34))
        framed = squash.apply(flash.apply(sprite))
        screen.blit(framed, framed.get_rect(center=(320, 240)))
        screen_flash.update_and_draw(screen, dt)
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
