"""Comprehensive unit tests for PyForgeFX v1.2.0 (Phases 4-7 features)."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from pyforgefx import (
    EASINGS,
    FX,
    Animator,
    CameraZoom,
    ForceField,
    HitStop,
    ParticleEmitter,
    ScreenFlash,
    ShockwaveManager,
    SpriteFlash,
    SquashStretch,
    TrailRenderer,
    flash_surface,
    lerp,
    load_aseprite_json,
    load_gif,
    resolve_easing,
)

try:
    from PIL import Image as _PIL_Image  # noqa: F401

    _HAS_PIL = True
except ImportError:
    _HAS_PIL = False


class TestEasings(unittest.TestCase):
    def test_all_easings_endpoints_and_clamping(self) -> None:
        for name, fn in EASINGS.items():
            self.assertAlmostEqual(fn(0.0), 0.0, places=5, msg=name)
            self.assertAlmostEqual(fn(1.0), 1.0, places=5, msg=name)
            self.assertAlmostEqual(fn(-0.5), 0.0, places=5, msg=name)
            self.assertAlmostEqual(fn(2.0), 1.0, places=5, msg=name)
            self.assertAlmostEqual(fn(float("nan")), 0.0, places=5, msg=name)

        self.assertAlmostEqual(lerp(10.0, 20.0, 0.25), 12.5, places=6)
        self.assertIs(resolve_easing("ease_out_quad"), EASINGS["ease_out_quad"])
        with self.assertRaises(ValueError):
            resolve_easing("unknown_curve")


class TestGameFeelAndCamera(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_hit_stop_freeze_slowmo_and_subframe_remainder(self) -> None:
        hs = HitStop()
        hs.trigger(0.05)
        self.assertTrue(hs.active)
        self.assertEqual(hs.update(0.03), 0.0)
        # Remaining is 0.02; passing 0.05 returns 0.03 free dt
        self.assertAlmostEqual(hs.update(0.05), 0.03, places=6)
        self.assertFalse(hs.active)
        self.assertAlmostEqual(hs.update(0.02), 0.02, places=6)

        hs.trigger(0.10, time_scale=0.25)
        self.assertAlmostEqual(hs.update(0.04), 0.01, places=6)
        # Shorter trigger does not shorten remaining freeze
        hs.trigger(0.01)
        self.assertGreater(hs.remaining, 0.05)
        self.assertEqual(hs.update(float("nan")), 0.0)

    def test_flash_surface_and_sprite_flash_preserve_exact_alpha(self) -> None:
        sp = pygame.Surface((16, 16), pygame.SRCALPHA)
        pygame.draw.circle(sp, (40, 80, 160, 180), (8, 8), 5)

        white = flash_surface(sp, (255, 255, 255), strength=1.0)
        self.assertEqual(white.get_at((8, 8)), (255, 255, 255, 180))
        self.assertEqual(white.get_at((0, 0)), (0, 0, 0, 0))

        tinted = flash_surface(sp, (255, 50, 50), strength=0.5)
        px = tinted.get_at((8, 8))
        self.assertEqual(px.a, 180)
        self.assertGreater(px.r, 130)
        self.assertEqual(tinted.get_at((0, 0)), (0, 0, 0, 0))

        sf = SpriteFlash(duration=0.10)
        self.assertIs(sf.apply(sp), sp)  # zero-copy when inactive
        sf.trigger()
        self.assertTrue(sf.active)
        flashed = sf.apply(sp)
        self.assertEqual(flashed.get_at((8, 8)), (255, 255, 255, 180))
        sf.update(0.20)
        self.assertFalse(sf.active)
        self.assertIs(sf.apply(sp), sp)

    def test_squash_stretch_area_preservation_and_spring_settle(self) -> None:
        ss = SquashStretch()
        ss.trigger(1.5)
        self.assertAlmostEqual(ss.scale_x * ss.scale_y, 1.0, places=5)

        sprite = pygame.Surface((20, 20), pygame.SRCALPHA)
        scaled = ss.apply(sprite, smooth=False)
        self.assertEqual(scaled.get_size()[0], 30)

        for _ in range(120):
            ss.update(1.0 / 60.0)
        self.assertFalse(ss.active)
        self.assertEqual((ss.scale_x, ss.scale_y), (1.0, 1.0))
        self.assertIs(ss.apply(sprite), sprite)

        # Large dt stability
        ss.impact(0.4)
        ss.update(1.0)
        self.assertTrue(0.35 <= ss.scale_x <= 2.2)

    def test_screen_flash_and_camera_zoom(self) -> None:
        canvas = pygame.Surface((80, 60), pygame.SRCALPHA)
        canvas.fill((20, 20, 40, 255))

        sf = ScreenFlash()
        sf.trigger((255, 255, 255), alpha=128, duration=0.2)
        sf.draw(canvas)
        self.assertGreater(canvas.get_at((40, 30)).r, 100)
        sf.update(0.25)
        self.assertFalse(sf.active)

        zoom = CameraZoom(zoom=1.0)
        self.assertIs(zoom.apply(canvas), canvas)
        zoom.pulse(0.5, duration=0.2)
        zoomed_in = zoom.apply(canvas, smooth=False)
        self.assertEqual(zoomed_in.get_size(), (80, 60))

        zoom.clear()
        zoom.set_target(0.5)
        for _ in range(60):
            zoom.update(1.0 / 30.0)
        zoomed_out = zoom.apply(canvas, smooth=False)
        self.assertEqual(zoomed_out.get_size(), (80, 60))
        # Outer border is empty when zoomed out
        self.assertEqual(zoomed_out.get_at((0, 0)).a, 0)


class TestForcesAdditiveAndFX(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_force_fields_wind_gravity_attract_repel_vortex(self) -> None:
        with self.assertRaises(ValueError):
            ForceField(kind="invalid_force")

        e = ParticleEmitter(seed=1)
        e.emit_burst(100, 100, count=1, speed_range=(0, 0), life_range=(5, 5), drag=1.0)
        e.add_force(ForceField.wind(100.0, 0.0))
        e.update(0.5)
        self.assertAlmostEqual(e.particles[0].vx, 50.0, places=5)

        e2 = ParticleEmitter(seed=1)
        e2.emit_burst(100, 100, count=1, speed_range=(0, 0), life_range=(5, 5), drag=1.0)
        e2.update(0.5, forces=[ForceField.attract(200, 100, strength=100.0, radius=200.0)])
        self.assertGreater(e2.particles[0].vx, 0.0)

        e3 = ParticleEmitter(seed=1)
        e3.emit_burst(100, 100, count=1, speed_range=(0, 0), life_range=(5, 5), drag=1.0)
        e3.update(0.5, forces=[ForceField.repel(200, 100, strength=100.0, radius=200.0)])
        self.assertLess(e3.particles[0].vx, 0.0)

        # Radius cutoff & zero-distance singularity safety
        e4 = ParticleEmitter(seed=1)
        e4.emit_burst(100, 100, count=1, speed_range=(0, 0), life_range=(5, 5), drag=1.0)
        e4.update(0.5, forces=[ForceField.vortex(100, 100, strength=200.0, pull=50.0)])
        self.assertTrue(all(abs(v) < 1e9 for v in (e4.particles[0].vx, e4.particles[0].vy)))

        e5 = ParticleEmitter(seed=1)
        e5.emit_burst(100, 100, count=1, speed_range=(0, 0), life_range=(5, 5), drag=1.0)
        e5.update(0.5, forces=[ForceField.attract(500, 500, strength=1000.0, radius=50.0)])
        self.assertEqual(e5.particles[0].vx, 0.0)

    def test_additive_particles_shockwaves_and_trails_brighten_cleanly(self) -> None:
        canvas = pygame.Surface((80, 80), pygame.SRCALPHA)
        canvas.fill((30, 20, 10, 255))

        emitter = ParticleEmitter(seed=3)
        emitter.emit_burst(
            40,
            40,
            count=2,
            color=(100, 80, 50),
            speed_range=(0, 0),
            size_range=(4, 4),
            life_range=(1.0, 1.0),
            additive=True,
        )
        emitter.draw(canvas)
        px = canvas.get_at((40, 40))
        self.assertGreater(px.r, 150)
        self.assertEqual(canvas.get_at((0, 0)), (30, 20, 10, 255))

        sw = ShockwaveManager()
        sw.spawn(40, 40, max_radius=30.0, speed=200.0, color=(80, 120, 200), additive=True)
        sw.update(0.05)
        sw.draw(canvas)
        self.assertEqual(canvas.get_at((0, 0)), (30, 20, 10, 255))

        tr = TrailRenderer(start_radius=6.0, color=(80, 80, 80), tail_color=(40, 40, 40), additive=True)
        tr.push(15, 15)
        tr.push(30, 15)
        tr.draw(canvas)
        self.assertGreater(canvas.get_at((30, 15)).r, 30)
        self.assertEqual(canvas.get_at((0, 0)), (30, 20, 10, 255))

    def test_new_presets_and_fx_facade_one_liners(self) -> None:
        emitter = ParticleEmitter(seed=11)
        for name in ("smoke", "fire", "dust", "magic", "pickup"):
            emitter.clear()
            emitter.emit_preset(50, 50, name)
            self.assertGreater(len(emitter.particles), 0, msg=name)

        canvas = pygame.Surface((240, 180), pygame.SRCALPHA)
        fx = FX(seed=5)
        fx.explosion(120, 90)
        fx.hit(120, 90, hitstop=0.02)
        fx.pickup(80, 60)
        fx.goal(160, 120)
        fx.smoke(50, 50)
        fx.fire(60, 60)
        fx.dust(70, 70)
        fx.magic(90, 90)
        fx.sparks(100, 100, angle_deg=0.0)
        fx.thruster(120, 90, 1.0 / 30.0)
        fx.trail("hero", 40, 40)
        fx.trail("hero", 100, 80)

        self.assertIsInstance(fx.particles, ParticleEmitter)
        off = fx.update_and_draw(canvas, 0.05)
        self.assertEqual(len(off), 2)
        fx.clear()
        self.assertEqual(len(fx.particles.particles), 0)
        self.assertEqual(len(fx.trails), 0)


class TestLoadersAndVariableDurations(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_variable_frame_durations_loop_oneshot_and_validation(self) -> None:
        f0 = pygame.Surface((8, 8), pygame.SRCALPHA)
        f1 = pygame.Surface((8, 8), pygame.SRCALPHA)
        f2 = pygame.Surface((8, 8), pygame.SRCALPHA)

        with self.assertRaises(ValueError):
            Animator().add_clip("bad", [f0, f1], frame_durations=[0.1])

        anim = (
            Animator(default_state="idle")
            .add_clip("idle", [f0, f1], loop=True, frame_durations=[0.1, 0.3])
            .add_clip("atk", [f0, f1, f2], loop=False, frame_durations=[0.05, 0.2, 0.05], return_to_default=False)
        )
        self.assertIs(anim.update(0.05), f0)
        self.assertIs(anim.update(0.06), f1)  # 0.11 -> past 0.10
        self.assertIs(anim.update(0.20), f1)  # 0.31 -> still in 0.30 frame
        anim.update(1e9)  # O(1) modulo safety
        self.assertIn(anim.frame_index, (0, 1))

        anim.play("atk")
        self.assertIs(anim.update(0.06), f1)
        self.assertIs(anim.update(0.21), f2)
        self.assertIs(anim.update(0.10), f2)
        self.assertTrue(anim.finished)

    def test_load_aseprite_json_hash_and_array_formats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            sheet_path = tdir / "hero.png"
            sheet = pygame.Surface((48, 16), pygame.SRCALPHA)
            colors = [(255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)]
            for i, col in enumerate(colors):
                pygame.draw.rect(sheet, col, (i * 16, 0, 16, 16))
            pygame.image.save(sheet, str(sheet_path))

            hash_json = tdir / "hero_hash.json"
            hash_json.write_text(
                json.dumps(
                    {
                        "frames": {
                            "hero 0.ase": {"frame": {"x": 0, "y": 0, "w": 16, "h": 16}, "duration": 100},
                            "hero 1.ase": {"frame": {"x": 16, "y": 0, "w": 16, "h": 16}, "duration": 200},
                            "hero 2.ase": {"frame": {"x": 32, "y": 0, "w": 16, "h": 16}, "duration": 300},
                        },
                        "meta": {
                            "image": "hero.png",
                            "frameTags": [
                                {"name": "fwd", "from": 0, "to": 2, "direction": "forward"},
                                {"name": "rev", "from": 0, "to": 2, "direction": "reverse"},
                                {"name": "pp", "from": 0, "to": 2, "direction": "pingpong"},
                                {"name": "once", "from": 1, "to": 2, "direction": "forward", "repeat": "1"},
                            ],
                        },
                    }
                ),
                encoding="utf-8",
            )

            data = load_aseprite_json(hash_json)
            self.assertEqual(len(data.frames), 3)
            self.assertEqual(data.durations, [0.1, 0.2, 0.3])
            self.assertEqual(len(data.tags["pp"].frames), 4)  # 0,1,2,1
            self.assertEqual(data.tags["rev"].frames[0].get_at((8, 8)), (0, 0, 255, 255))
            self.assertFalse(data.tags["once"].loop)

            anim = Animator.from_aseprite(hash_json, default_state="fwd")
            self.assertEqual(anim.default_state, "fwd")
            anim.play("once")
            anim.update(0.21)
            self.assertEqual(anim.frame_index, 1)
            anim.update(0.31)
            self.assertEqual(anim.current_state, "fwd")

            # Array format test
            array_json = tdir / "hero_arr.json"
            array_json.write_text(
                json.dumps(
                    {
                        "frames": [
                            {"frame": {"x": 0, "y": 0, "w": 16, "h": 16}, "duration": 150},
                            {"frame": {"x": 16, "y": 0, "w": 16, "h": 16}, "duration": 250},
                        ],
                        "meta": {"image": "hero.png"},
                    }
                ),
                encoding="utf-8",
            )
            anim_arr = Animator.from_aseprite(array_json)
            self.assertIn("default", anim_arr.clips)
            self.assertEqual(anim_arr.clips["default"].frame_durations, (0.15, 0.25))

    def test_load_gif_missing_pillow_error_and_real_gif_when_available(self) -> None:
        with patch.dict(sys.modules, {"PIL": None, "PIL.Image": None, "PIL.ImageSequence": None}):
            with self.assertRaises(ImportError) as ctx:
                load_gif("dummy.gif")
            self.assertIn("pyforgefx[gif]", str(ctx.exception))

        if _HAS_PIL:
            from PIL import Image

            with tempfile.TemporaryDirectory() as tmp:
                gif_path = Path(tmp) / "anim.gif"
                im1 = Image.new("RGBA", (12, 12), (255, 0, 0, 255))
                im2 = Image.new("RGBA", (12, 12), (0, 255, 0, 255))
                im1.save(
                    gif_path,
                    save_all=True,
                    append_images=[im2],
                    duration=[80, 160],
                    loop=0,
                )
                frames, durations = load_gif(gif_path, scale=(24, 24), smooth=False)
                self.assertEqual(len(frames), 2)
                self.assertEqual(frames[0].get_size(), (24, 24))
                self.assertAlmostEqual(durations[0], 0.08, places=2)
                self.assertAlmostEqual(durations[1], 0.16, places=2)

                anim = Animator.from_gif(gif_path, state="spin")
                self.assertIn("spin", anim.clips)


class TestExamplesAndBenchmarkSmoke(unittest.TestCase):
    def test_demo_gallery_examples_and_benchmark_run_headlessly(self) -> None:
        root = Path(__file__).resolve().parents[1]
        scripts = [
            [sys.executable, str(root / "examples" / "demo_gallery.py"), "--headless-frames", "5"],
            [sys.executable, str(root / "examples" / "example_fx_facade.py"), "--headless-frames", "3"],
            [sys.executable, str(root / "examples" / "example_game_feel.py"), "--headless-frames", "3"],
            [sys.executable, str(root / "examples" / "example_particles.py"), "--headless-frames", "3"],
            [sys.executable, str(root / "examples" / "example_trails.py"), "--headless-frames", "3"],
            [sys.executable, str(root / "examples" / "example_camera.py"), "--headless-frames", "3"],
            [sys.executable, str(root / "examples" / "example_sprites.py"), "--headless-frames", "3"],
            [sys.executable, str(root / "benchmarks" / "benchmark.py")],
        ]
        env = dict(os.environ, SDL_VIDEODRIVER="dummy")
        for cmd in scripts:
            if not Path(cmd[1]).is_file():
                continue
            proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, msg=f"{cmd[1]} failed:\n{proc.stderr}")


if __name__ == "__main__":
    unittest.main()
