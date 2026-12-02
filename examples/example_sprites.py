"""Minimal example: SpriteFXGenerator multi-row sheet + Animator state machine."""

from __future__ import annotations

import argparse
import os
import pygame
from pyforgefx import Animator, SpriteFXGenerator


def run(headless_frames: int = 0) -> None:
    if headless_frames > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    screen = pygame.Surface((400, 300)) if headless_frames > 0 else pygame.display.set_mode((400, 300))
    clock = pygame.time.Clock()

    ship = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.polygon(ship, (80, 180, 255), [(16, 2), (28, 28), (16, 22), (4, 28)])

    master = SpriteFXGenerator.build_multi_row_sheet([
        SpriteFXGenerator.generate_bobbing_strip(ship, num_frames=8),
        SpriteFXGenerator.generate_thruster_strip(ship, num_frames=8),
        SpriteFXGenerator.generate_shield_hit_strip(ship, num_frames=6),
    ])

    anim = (
        Animator(default_state="idle")
        .add_clip("idle", master.slice_strip(row=0), fps=10, loop=True)
        .add_clip("thrust", master.slice_strip(row=1), fps=16, loop=True)
        .add_clip("hit", master.slice_strip(row=2), fps=18, loop=False)
    )
    anim.play("hit")

    for _ in range(headless_frames if headless_frames > 0 else 10**9):
        dt = 1.0 / 60.0 if headless_frames > 0 else clock.tick(60) / 1000.0
        if headless_frames <= 0 and any(e.type == pygame.QUIT for e in pygame.event.get()):
            break
        screen.fill((16, 20, 30))
        frame = anim.update(dt)
        screen.blit(frame, frame.get_rect(center=(200, 150)))
        if headless_frames <= 0:
            pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--headless-frames", type=int, default=0)
    run(p.parse_args().headless_frames)
