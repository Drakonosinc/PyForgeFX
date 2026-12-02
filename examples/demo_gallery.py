"""Interactive multi-scene demo gallery showcasing PyForgeFX v1.2.0 features."""

from __future__ import annotations

import argparse
import math
import os
import pygame

from pyforgefx import (
    FX,
    Animator,
    ForceField,
    ParticleEmitter,
    SpriteFXGenerator,
    SpriteFlash,
    SquashStretch,
    StarfieldParallax,
    TrailRenderer,
)


def _make_demo_ship() -> pygame.Surface:
    ship = pygame.Surface((36, 36), pygame.SRCALPHA)
    pygame.draw.polygon(ship, (80, 180, 255), [(18, 2), (32, 32), (18, 25), (4, 32)])
    pygame.draw.polygon(ship, (220, 245, 255), [(18, 8), (24, 24), (18, 20), (12, 24)])
    return ship


def run_gallery(headless_frames: int = 0) -> None:
    if headless_frames > 0:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    pygame.init()
    screen = (
        pygame.Surface((800, 600), pygame.SRCALPHA)
        if headless_frames > 0
        else pygame.display.set_mode((800, 600))
    )
    if headless_frames <= 0:
        pygame.display.set_caption("PyForgeFX Demo Gallery (1-5 switch scenes, SPACE triggers)")

    clock = pygame.time.Clock()
    ship = _make_demo_ship()
    idle_sheet = SpriteFXGenerator.generate_bobbing_strip(ship, num_frames=8)
    thrust_sheet = SpriteFXGenerator.generate_thruster_strip(ship, num_frames=8)
    hit_sheet = SpriteFXGenerator.generate_shield_hit_strip(ship, num_frames=6)
    anim = (
        Animator(default_state="idle")
        .add_clip("idle", idle_sheet.slice_strip(), fps=10, loop=True)
        .add_clip("thrust", thrust_sheet.slice_strip(), fps=16, loop=True)
        .add_clip("hit", hit_sheet.slice_strip(), fps=18, loop=False)
    )

    parallax = StarfieldParallax(800, 600, num_stars=70, seed=42)
    fx = FX(seed=7)
    flash = SpriteFlash(color=(255, 255, 255), duration=0.18)
    squash = SquashStretch()
    vortex_emitter = ParticleEmitter(seed=9)
    vortex_emitter.add_force(ForceField.vortex(400, 300, strength=260.0, pull=90.0))
    add_trail = TrailRenderer(start_radius=10.0, lifetime=0.45, additive=True)

    scene = 1
    t = 0.0
    frames_run = 0
    running = True

    while running:
        dt = 1.0 / 60.0 if headless_frames > 0 else min(0.05, clock.tick(60) / 1000.0)
        t += dt

        if headless_frames <= 0:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                        scene = event.key - pygame.K_0
                        fx.clear()
                    elif event.key == pygame.K_SPACE:
                        fx.explosion(400, 300)
                        flash.trigger()
                        squash.impact(0.35)
                        anim.play("hit")
        else:
            scene = (frames_run % 5) + 1
            if frames_run == 0:
                fx.explosion(400, 300)
                flash.trigger()
                squash.impact(0.35)
                anim.play("hit")

        bx = 400 + math.cos(t * 2.4) * 180
        by = 300 + math.sin(t * 4.8) * 90

        screen.fill((12, 16, 28))
        ox, oy = fx.update(dt)
        parallax.update_and_draw(screen, dt, offset=(ox, oy))

        if scene == 1:
            fx.trail("orb", bx, by, additive=True)
            fx.thruster(bx, by, dt)
        elif scene == 2:
            flash.update(dt)
            squash.update(dt)
        elif scene == 3:
            vortex_emitter.emit_rate(400 + math.cos(t) * 140, 300 + math.sin(t) * 140, dt, rate=80.0, preset="magic")
            vortex_emitter.update_and_draw(screen, dt, offset=(ox, oy))
        elif scene == 4:
            add_trail.push(bx, by)
            add_trail.update_and_draw(screen, dt, offset=(ox, oy))
        else:
            fx.fire(400, 360)

        frame = anim.update(dt)
        if scene == 2:
            frame = squash.apply(flash.apply(frame))
        screen.blit(frame, frame.get_rect(center=(int(bx) + ox, int(by) + oy)))
        fx.draw(screen, offset=(ox, oy))

        if headless_frames <= 0:
            zoomed = fx.zoom.apply(screen, center=(bx, by))
            if zoomed is not screen:
                screen.blit(zoomed, (0, 0))
            pygame.display.flip()
        else:
            _ = fx.zoom.apply(screen, center=(bx, by))
            frames_run += 1
            if frames_run >= headless_frames:
                running = False

    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="PyForgeFX Demo Gallery")
    parser.add_argument("--headless-frames", type=int, default=0, help="Run N frames headlessly and exit.")
    args = parser.parse_args()
    run_gallery(headless_frames=max(0, args.headless_frames))


if __name__ == "__main__":
    main()
