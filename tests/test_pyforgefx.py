"""Unit test suite for PyForgeFX (headless Pygame verification)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from pyforgefx import (
    Animator,
    ParticleEmitter,
    ScreenShake,
    ShockwaveManager,
    SpriteFXGenerator,
    SpriteSheet,
    StarfieldParallax,
    TrailRenderer,
)


class TestPyForgeFX(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        cls.base_surface = pygame.Surface((32, 32), pygame.SRCALPHA)
        pygame.draw.circle(cls.base_surface, (80, 180, 255, 255), (16, 16), 12)

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_01_spritesheet_slicing_and_saving(self) -> None:
        sheet_surf = pygame.Surface((128, 32), pygame.SRCALPHA)
        sheet = SpriteSheet(sheet_surf)
        frames = sheet.slice_strip(4)
        self.assertEqual(len(frames), 4)
        self.assertEqual(frames[0].get_size(), (32, 32))

        scaled = sheet.slice_strip(4, scale=(64, 64), flip_x=True)
        self.assertEqual(scaled[0].get_size(), (64, 64))

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "test_sheet.png"
            sheet.save(out_path)
            self.assertTrue(out_path.exists())
            reloaded = SpriteSheet(out_path)
            self.assertEqual(reloaded.width, 128)

    def test_02_procedural_fx_generator_and_animator(self) -> None:
        idle_sheet = SpriteFXGenerator.generate_bobbing_strip(self.base_surface, num_frames=6)
        thrust_sheet = SpriteFXGenerator.generate_thruster_strip(self.base_surface, num_frames=6)
        hit_sheet = SpriteFXGenerator.generate_shield_hit_strip(self.base_surface, num_frames=4)
        rot_sheet = SpriteFXGenerator.generate_rotation_strip(self.base_surface, num_frames=8)

        self.assertEqual(len(rot_sheet.slice_strip(8)), 8)

        master = SpriteFXGenerator.build_multi_row_sheet([idle_sheet, thrust_sheet, hit_sheet])
        self.assertEqual(master.height, idle_sheet.height * 3)

        animator = (
            Animator(default_state="idle")
            .add_clip("idle", idle_sheet.slice_strip(6), fps=12, loop=True)
            .add_clip("thrust", thrust_sheet.slice_strip(6), fps=12, loop=True)
            .add_clip("hit", hit_sheet.slice_strip(4), fps=20, loop=False)
        )

        f0 = animator.update(0.1)
        self.assertIsInstance(f0, pygame.Surface)

        # Trigger one-shot 'hit' clip and verify it auto-returns to 'idle' upon completion
        animator.play("hit")
        self.assertEqual(animator.current_state, "hit")
        for _ in range(10):
            animator.update(0.05)
        self.assertEqual(animator.current_state, "idle")

    def test_03_particles_shockwaves_trails_and_camera(self) -> None:
        canvas = pygame.Surface((300, 200), pygame.SRCALPHA)
        emitter = ParticleEmitter(max_particles=100, seed=1)
        emitter.emit_preset(150, 100, "explosion")
        emitter.emit_preset(150, 100, "sparks")
        self.assertGreater(len(emitter.particles), 20)
        emitter.update_and_draw(canvas, 0.05)

        shockwaves = ShockwaveManager()
        shockwaves.spawn(150, 100, max_radius=50.0, speed=200.0)
        self.assertEqual(len(shockwaves.rings), 1)
        shockwaves.update_and_draw(canvas, 0.05)

        trail = TrailRenderer(max_points=10, start_radius=8.0)
        for i in range(6):
            trail.push(20 + i * 10, 50 + i * 5)
        trail.draw(canvas)

        shake = ScreenShake(seed=7)
        shake.trigger(intensity=8.0, duration=0.2)
        ox, oy = shake.update(0.05)
        self.assertIsInstance(ox, int)
        self.assertIsInstance(oy, int)

        parallax = StarfieldParallax(300, 200, num_stars=25)
        parallax.update_and_draw(canvas, 0.05)


if __name__ == "__main__":
    unittest.main()
