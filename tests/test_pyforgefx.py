"""Comprehensive unit test suite for PyForgeFX (headless Pygame verification)."""

from __future__ import annotations

import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import warnings
import zlib

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

import pyforgefx
from pyforgefx import (
    AnimationClip,
    Animator,
    ParticleEmitter,
    RowMetadata,
    ScreenShake,
    ShockwaveManager,
    SpriteFXGenerator,
    SpriteSheet,
    StarfieldParallax,
    TrailRenderer,
    __version__,
)


def _make_8bit_paletted_png() -> bytes:
    """Create a minimal valid 8x8 8-bit indexed PNG in memory."""

    def chunk(ctype: bytes, data: bytes) -> bytes:
        c = ctype + data
        return (
            struct.pack(">I", len(data))
            + c
            + struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", 8, 8, 8, 3, 0, 0, 0)
    plte = bytes([255, 40, 40, 40, 255, 40])
    raw = b"".join(b"\x00" + bytes([i % 2] * 8) for i in range(8))
    idat = zlib.compress(raw)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"PLTE", plte)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def _surface_pixel_bounds(surf: pygame.Surface) -> tuple[int, int, int, int] | None:
    """Return bounding box (min_x, min_y, max_x, max_y) of non-transparent pixels."""
    w, h = surf.get_size()
    min_x, min_y = w, h
    max_x, max_y = -1, -1
    for y in range(h):
        for x in range(w):
            if surf.get_at((x, y)).a > 0:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
    if max_x < min_x:
        return None
    return (min_x, min_y, max_x, max_y)


class TestPackagingAndMetadata(unittest.TestCase):
    def test_packaging_metadata_and_py_typed(self) -> None:
        pkg_dir = Path(pyforgefx.__file__).resolve().parent
        self.assertTrue((pkg_dir / "py.typed").is_file())
        self.assertEqual(__version__, "1.2.0")

        pyproject_path = Path(__file__).resolve().parents[1] / "pyproject.toml"
        if pyproject_path.is_file():
            text = pyproject_path.read_text(encoding="utf-8")
            if sys.version_info >= (3, 11):
                import tomllib

                data = tomllib.loads(text)
                proj = data["project"]
                self.assertEqual(proj["requires-python"], ">=3.10")
                self.assertEqual(proj["license"], "MIT")
                self.assertEqual(proj["dependencies"], ["pygame-ce>=2.4.0"])
                self.assertEqual(
                    proj.get("optional-dependencies", {}).get("gif"),
                    ["Pillow>=10.0.0"],
                )
                self.assertIn("version", proj.get("dynamic", []))
                self.assertIn("Development Status :: 4 - Beta", proj["classifiers"])
                self.assertNotIn(
                    "License :: OSI Approved :: MIT License", proj["classifiers"]
                )
            else:
                self.assertIn('requires-python = ">=3.10"', text)
                self.assertIn('license = "MIT"', text)
                self.assertIn('"pygame-ce>=2.4.0"', text)
                self.assertIn("[project.optional-dependencies]", text)
                self.assertNotIn("numpy", text)


class TestAnimator(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    @staticmethod
    def _make_frames(count: int, size: tuple[int, int] = (16, 16)) -> list[pygame.Surface]:
        frames: list[pygame.Surface] = []
        for i in range(count):
            s = pygame.Surface(size, pygame.SRCALPHA)
            s.fill((min(255, 40 + i * 40), 120, 220, 255))
            frames.append(s)
        return frames

    def test_a1_return_to_default_false_stays_on_last_frame(self) -> None:
        idle = self._make_frames(2)
        death = self._make_frames(3)
        anim = (
            Animator(default_state="idle")
            .add_clip("idle", idle, fps=10, loop=True)
            .add_clip("death", death, fps=10, loop=False, return_to_default=False)
        )
        anim.play("death")
        for _ in range(10):
            frame = anim.update(0.1)
        self.assertEqual(anim.current_state, "death")
        self.assertTrue(anim.finished)
        self.assertEqual(anim.frame_index, 2)
        self.assertIs(frame, death[-1])

    def test_a2_on_complete_play_is_not_overwritten_by_default_state(self) -> None:
        idle = self._make_frames(2)
        attack = self._make_frames(2)
        recover = self._make_frames(2)
        anim = Animator(default_state="idle")
        anim.add_clip("idle", idle, fps=10, loop=True)
        anim.add_clip("recover", recover, fps=10, loop=True)
        anim.add_clip(
            "attack",
            attack,
            fps=10,
            loop=False,
            on_complete=lambda: anim.play("recover", force_restart=True),
        )
        anim.play("attack")
        anim.update(0.25)
        self.assertEqual(anim.current_state, "recover")
        self.assertFalse(anim.finished)

    def test_a3_explicit_default_state_preserved_when_first_clip_differs(self) -> None:
        walk = self._make_frames(2)
        idle = self._make_frames(2)
        anim = Animator(default_state="idle")
        anim.add_clip("walk", walk, fps=10, loop=True)
        self.assertEqual(anim.default_state, "idle")
        anim.add_clip("idle", idle, fps=10, loop=True)
        self.assertEqual(anim.default_state, "idle")
        anim.play("walk")
        self.assertEqual(anim.current_state, "walk")

    def test_a4_single_frame_oneshot_completes_and_triggers_callback(self) -> None:
        idle = self._make_frames(2)
        flash = self._make_frames(1)
        called: list[str] = []
        anim = (
            Animator(default_state="idle")
            .add_clip("idle", idle, fps=10, loop=True)
            .add_clip(
                "flash",
                flash,
                fps=10,
                loop=False,
                on_complete=lambda: called.append("done"),
            )
        )
        anim.play("flash")
        anim.update(0.05)
        self.assertEqual(anim.current_state, "flash")
        self.assertEqual(called, [])
        anim.update(0.06)
        self.assertEqual(called, ["done"])
        self.assertEqual(anim.current_state, "idle")

    def test_a5_clip_cache_is_bounded_lru(self) -> None:
        clip = AnimationClip(
            name="idle",
            frames=self._make_frames(2),
            max_cache_entries=4,
        )
        for i in range(20):
            clip.get_transformed_frames(scale=(10 + i, 10 + i))
        self.assertLessEqual(len(clip._scaled_cache), 4)
        clip.clear_cache()
        self.assertEqual(len(clip._scaled_cache), 0)

    def test_a6_flip_without_scale_preserves_distinct_frame_sizes(self) -> None:
        f0 = pygame.Surface((16, 16), pygame.SRCALPHA)
        f1 = pygame.Surface((32, 24), pygame.SRCALPHA)
        clip = AnimationClip(name="mixed", frames=[f0, f1])
        flipped = clip.get_transformed_frames(flip_x=True)
        self.assertEqual(flipped[0].get_size(), (16, 16))
        self.assertEqual(flipped[1].get_size(), (32, 24))

    def test_a7_unknown_state_warns(self) -> None:
        anim = Animator().add_clip("idle", self._make_frames(2))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            anim.play("missing_state")
        self.assertEqual(len(caught), 1)
        self.assertTrue(issubclass(caught[0].category, UserWarning))

    def test_x3_smooth_false_and_g10_8bit_and_huge_nan_dt(self) -> None:
        surf = pygame.Surface((2, 2), pygame.SRCALPHA)
        surf.set_at((0, 0), (255, 0, 0, 255))
        surf.set_at((1, 0), (0, 255, 0, 255))
        surf.set_at((0, 1), (0, 0, 255, 255))
        surf.set_at((1, 1), (255, 255, 0, 255))

        anim = Animator().add_clip("idle", [surf, surf], fps=10, loop=True)
        crisp = anim.get_frame(scale=(8, 8), smooth=False)
        self.assertEqual(crisp.get_at((0, 0)), (255, 0, 0, 255))
        self.assertEqual(crisp.get_at((3, 3)), (255, 0, 0, 255))
        self.assertEqual(crisp.get_at((4, 0)), (0, 255, 0, 255))

        surf8 = pygame.Surface((8, 8), depth=8)
        clip8 = AnimationClip(name="p8", frames=[surf8])
        scaled8 = clip8.get_transformed_frames(scale=(16, 16), smooth=True)
        self.assertEqual(scaled8[0].get_size(), (16, 16))

        # Large dt (O(1)) and NaN dt safety
        anim.update(1e9)
        anim.update(float("nan"))
        self.assertIn(anim.frame_index, (0, 1))


class TestSpriteSheetAndGenerator(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()
        cls.base_surface = pygame.Surface((32, 32), pygame.SRCALPHA)
        cls.base_surface.fill((220, 40, 40, 255))

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_h1_multi_row_sheet_slices_exact_cell_sizes_per_row(self) -> None:
        idle = SpriteFXGenerator.generate_bobbing_strip(self.base_surface, num_frames=8)
        thrust = SpriteFXGenerator.generate_thruster_strip(self.base_surface, num_frames=8)
        shield = SpriteFXGenerator.generate_shield_hit_strip(self.base_surface, num_frames=6)

        master = SpriteFXGenerator.build_multi_row_sheet([idle, thrust, shield])
        self.assertEqual(master.num_rows, 3)

        shield_frames = master.slice_strip(row=2)
        self.assertEqual(len(shield_frames), 6)
        self.assertEqual(shield_frames[0].get_size(), (44, 44))

        idle_frames = master.slice_strip(row=0)
        self.assertEqual(len(idle_frames), 8)
        self.assertEqual(idle_frames[0].get_size(), (46, 46))

    def test_h2_h3_h4_warnings_and_validation(self) -> None:
        sheet = SpriteSheet(pygame.Surface((100, 32), pygame.SRCALPHA))

        with warnings.catch_warnings(record=True) as w_row:
            warnings.simplefilter("always")
            res = sheet.slice_strip(4, row=1)
        self.assertEqual(res, [])
        self.assertTrue(any("total_rows" in str(x.message) for x in w_row))

        with warnings.catch_warnings(record=True) as w_div:
            warnings.simplefilter("always")
            sheet.slice_strip(3)
        self.assertTrue(any("evenly divisible" in str(x.message) for x in w_div))

        with warnings.catch_warnings(record=True) as w_oob:
            warnings.simplefilter("always")
            sheet.get_frame(90, 0, 20, 10)
        self.assertTrue(any("exceeds SpriteSheet bounds" in str(x.message) for x in w_oob))

        gen = SpriteFXGenerator.generate_bobbing_strip(self.base_surface, num_frames=6)
        self.assertEqual(len(gen.slice_strip()), 6)
        with warnings.catch_warnings(record=True) as w_count:
            warnings.simplefilter("always")
            partial = gen.slice_strip(4)
        self.assertEqual(len(partial), 4)
        self.assertTrue(any("recorded row frame count" in str(x.message) for x in w_count))

        with self.assertRaises(ValueError):
            sheet.get_frame(0, 0, 0, 10)
        with self.assertRaises(ValueError):
            sheet.slice_strip()

    def test_g1_shield_blends_without_replacing_sprite_pixels(self) -> None:
        solid = pygame.Surface((32, 32), pygame.SRCALPHA)
        solid.fill((240, 20, 20, 255))
        shield = SpriteFXGenerator.generate_shield_hit_strip(
            solid, num_frames=6, shield_color=(0, 180, 255)
        )
        frames = shield.slice_strip()
        # Check border of the sprite (pad=6): outer/inner shield ellipses overlap sprite border
        mid_frame = frames[len(frames) // 2]
        for y in range(6, 38):
            for x in range(6, 38):
                px = mid_frame.get_at((x, y))
                self.assertEqual(px.a, 255)
                self.assertGreater(px.r, 50)

    def test_g2_rotation_fit_diagonal_preserves_corners(self) -> None:
        rect_sprite = pygame.Surface((32, 32), pygame.SRCALPHA)
        rect_sprite.fill((255, 255, 255, 255))
        rot = SpriteFXGenerator.generate_rotation_strip(
            rect_sprite, num_frames=8, aura_color=None, fit_diagonal=True, smooth=False
        )
        frames = rot.slice_strip()
        expected_diag = math.ceil(math.hypot(32, 32))
        self.assertEqual(frames[0].get_size(), (expected_diag, expected_diag))
        # Frame 1 is rotated 45 degrees; count opaque pixels — must preserve ~32*32 area
        opaque = sum(
            1
            for y in range(expected_diag)
            for x in range(expected_diag)
            if frames[1].get_at((x, y)).a > 128
        )
        self.assertGreater(opaque, 950)

    def test_g3_g4_thruster_all_directions_and_unclipped_flames(self) -> None:
        for side in ("bottom", "top", "left", "right", "vertical", "horizontal", "both", "all"):
            strip = SpriteFXGenerator.generate_thruster_strip(
                self.base_surface, num_frames=8, nozzle_side=side
            )
            frames = strip.slice_strip()
            self.assertEqual(len(frames), 8)
            for frame in frames:
                bounds = _surface_pixel_bounds(frame)
                self.assertIsNotNone(bounds)
                assert bounds is not None
                min_x, min_y, max_x, max_y = bounds
                fw, fh = frame.get_size()
                # Never clipped at frame edges
                self.assertGreater(min_x, 0)
                self.assertGreater(min_y, 0)
                self.assertLess(max_x, fw - 1)
                self.assertLess(max_y, fh - 1)

        # Verify left & right nozzles actually draw visible flame pixels beyond the sprite pad
        left_frame = SpriteFXGenerator.generate_thruster_strip(
            self.base_surface, num_frames=4, nozzle_side="left"
        ).slice_strip()[1]
        bounds_l = _surface_pixel_bounds(left_frame)
        assert bounds_l is not None
        self.assertLess(bounds_l[0], 10)  # extends left of sprite

        right_frame = SpriteFXGenerator.generate_thruster_strip(
            self.base_surface, num_frames=4, nozzle_side="right"
        ).slice_strip()[1]
        bounds_r = _surface_pixel_bounds(right_frame)
        assert bounds_r is not None
        self.assertGreater(bounds_r[2], right_frame.get_width() - 10)

        with self.assertRaises(ValueError):
            SpriteFXGenerator.generate_thruster_strip(
                self.base_surface, nozzle_side="diagonal"
            )

    def test_g6_bobbing_halo_not_clipped(self) -> None:
        strip = SpriteFXGenerator.generate_bobbing_strip(
            self.base_surface, num_frames=8, amplitude_px=3
        )
        for frame in strip.slice_strip():
            bounds = _surface_pixel_bounds(frame)
            assert bounds is not None
            self.assertGreater(bounds[1], 0)
            self.assertLess(bounds[3], frame.get_height() - 1)

    def test_g7_common_frame_size_across_all_generators(self) -> None:
        target = (64, 64)
        s1 = SpriteFXGenerator.generate_bobbing_strip(self.base_surface, frame_size=target)
        s2 = SpriteFXGenerator.generate_thruster_strip(self.base_surface, frame_size=target)
        s3 = SpriteFXGenerator.generate_shield_hit_strip(self.base_surface, frame_size=target)
        s4 = SpriteFXGenerator.generate_rotation_strip(self.base_surface, frame_size=target)
        for s in (s1, s2, s3, s4):
            self.assertEqual(s.slice_strip()[0].get_size(), target)

    def test_g8_two_frame_shield_visible_on_both_frames(self) -> None:
        shield = SpriteFXGenerator.generate_shield_hit_strip(
            self.base_surface, num_frames=2, shield_color=(0, 255, 255)
        )
        frames = shield.slice_strip()
        self.assertEqual(len(frames), 2)
        for frame in frames:
            # Outer ring sits inside pad area outside base_surface (0..5)
            has_ring = any(frame.get_at((x, 2)).a > 0 for x in range(frame.get_width()))
            self.assertTrue(has_ring)

    def test_g10_8bit_paletted_png_headless_smoothscale(self) -> None:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(_make_8bit_paletted_png())
            png_path = Path(f.name)
        try:
            sheet = SpriteFXGenerator.generate_bobbing_strip(png_path, size=(16, 16))
            self.assertEqual(len(sheet.slice_strip()), 8)
        finally:
            png_path.unlink(missing_ok=True)


class TestParticlesAndShockwaves(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_p1_drag_is_framerate_independent_and_dt_zero_freezes(self) -> None:
        e_60 = ParticleEmitter(seed=1)
        e_6 = ParticleEmitter(seed=1)
        e_60.emit_burst(0, 0, count=1, speed_range=(100.0, 100.0), life_range=(5.0, 5.0), angle_range_deg=(0.0, 0.0), drag=0.9)
        e_6.emit_burst(0, 0, count=1, speed_range=(100.0, 100.0), life_range=(5.0, 5.0), angle_range_deg=(0.0, 0.0), drag=0.9)

        vx_before = e_60.particles[0].vx
        e_60.update(0.0)
        self.assertEqual(e_60.particles[0].vx, vx_before)

        for _ in range(10):
            e_60.update(1.0 / 60.0)
        e_6.update(10.0 / 60.0)
        self.assertAlmostEqual(e_60.particles[0].vx, e_6.particles[0].vx, places=6)

    def test_p2_thruster_preset_accepts_direction_angle(self) -> None:
        emitter = ParticleEmitter(seed=5)
        emitter.emit_preset(0, 0, "thruster", angle_deg=90.0, spread_deg=20.0, count=20)
        self.assertEqual(len(emitter.particles), 20)
        for p in emitter.particles:
            ang = math.degrees(math.atan2(p.vy, p.vx))
            self.assertGreaterEqual(ang, 79.9)
            self.assertLessEqual(ang, 100.1)

    def test_p3_low_life_and_unglowed_particles_preserve_alpha(self) -> None:
        canvas = pygame.Surface((40, 40), pygame.SRCALPHA)
        canvas.fill((255, 255, 255, 255))
        emitter = ParticleEmitter(seed=2)
        emitter.emit_burst(
            20,
            20,
            count=1,
            color=(0, 0, 0),
            speed_range=(0.0, 0.0),
            size_range=(1.0, 1.0),
            life_range=(1.0, 1.0),
            glow=False,
        )
        emitter.update(0.7)  # remaining ratio 0.3 -> alpha ~72 -> never opaque 0,0,0
        emitter.draw(canvas)
        px = canvas.get_at((20, 20))
        self.assertGreater(px.r, 120)
        self.assertLess(px.r, 250)

    def test_p4_emit_rate_is_framerate_independent(self) -> None:
        e_60 = ParticleEmitter(max_particles=500, seed=1)
        e_120 = ParticleEmitter(max_particles=500, seed=1)
        c60 = sum(e_60.emit_rate(10, 10, 1.0 / 60.0, rate=45.0, preset="thruster") for _ in range(60))
        c120 = sum(e_120.emit_rate(10, 10, 1.0 / 120.0, rate=45.0, preset="thruster") for _ in range(120))
        self.assertEqual(c60, 45)
        self.assertEqual(c120, 45)

    def test_p5_custom_color_does_not_mix_orange(self) -> None:
        emitter = ParticleEmitter(seed=3)
        emitter.emit_burst(0, 0, count=30, color=(0, 255, 0))
        self.assertTrue(all(p.color == (0, 255, 0) for p in emitter.particles))

        emitter_default = ParticleEmitter(seed=3)
        emitter_default.emit_burst(0, 0, count=30)
        colors = {p.color for p in emitter_default.particles}
        self.assertEqual(colors, {(255, 190, 80), (255, 90, 30)})

    def test_p6_p7_p8_wraparound_warning_and_drag_glow_params(self) -> None:
        emitter = ParticleEmitter(seed=4)
        emitter.emit_burst(
            0,
            0,
            count=25,
            angle_range_deg=(350.0, 10.0),
            drag=0.5,
            glow=False,
        )
        for p in emitter.particles:
            ang = math.degrees(math.atan2(p.vy, p.vx))
            self.assertGreaterEqual(ang, -10.1)
            self.assertLessEqual(ang, 10.1)
            self.assertEqual(p.drag, 0.5)
            self.assertFalse(p.glow)

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            emitter.emit_preset(0, 0, "nonexistent_preset")
        self.assertEqual(len(caught), 1)
        self.assertTrue(issubclass(caught[0].category, UserWarning))

    def test_x2_particle_and_shockwave_caches_bounded(self) -> None:
        canvas = pygame.Surface((200, 200), pygame.SRCALPHA)
        emitter = ParticleEmitter(max_particles=500, seed=9, max_cache_size=32)
        for i in range(60):
            emitter.emit_burst(100, 100, count=2, color=((i * 17) % 255, (i * 31) % 255, 150))
        emitter.draw(canvas)
        self.assertLessEqual(len(emitter._sprite_cache), 32)

        sw = ShockwaveManager(max_cache_size=16, max_cached_radius=120)
        for i in range(30):
            sw.spawn(100, 100, max_radius=200.0, speed=150.0, color=(i * 7, 150, 220))
            sw.update(0.02)
        sw.draw(canvas)
        self.assertLessEqual(len(sw._ring_cache), 16)
        sw.update(float("nan"))


class TestTrailRenderer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_t1_t2_trail_expires_in_time_independent_of_fps(self) -> None:
        t60 = TrailRenderer(start_radius=8.0, lifetime=0.3)
        t120 = TrailRenderer(start_radius=8.0, lifetime=0.3)
        t60.push(50, 50)
        t120.push(50, 50)

        for _ in range(9):
            t60.update(1.0 / 60.0)
        for _ in range(18):
            t120.update(1.0 / 120.0)
        self.assertEqual(len(t60.points), 1)
        self.assertEqual(len(t120.points), 1)

        for _ in range(10):
            t60.update(1.0 / 60.0)
        for _ in range(20):
            t120.update(1.0 / 120.0)
        self.assertEqual(len(t60.points), 0)
        self.assertEqual(len(t120.points), 0)

    def test_t3_fast_movement_connects_segments(self) -> None:
        canvas = pygame.Surface((120, 100), pygame.SRCALPHA)
        trail = TrailRenderer(start_radius=6.0, color=(0, 255, 255))
        trail.push(10, 50)
        trail.push(90, 50)
        trail.draw(canvas)
        self.assertGreater(canvas.get_at((50, 50)).a, 0)

    def test_t4_stationary_points_do_not_compound_alpha(self) -> None:
        canvas = pygame.Surface((60, 60), pygame.SRCALPHA)
        trail = TrailRenderer(max_points=25, start_radius=8.0)
        for _ in range(25):
            trail.push(30, 30)
        trail.draw(canvas)
        self.assertLessEqual(canvas.get_at((30, 30)).a, 145)

    def test_t5_start_radius_is_unscaled(self) -> None:
        canvas = pygame.Surface((60, 60), pygame.SRCALPHA)
        trail = TrailRenderer(start_radius=10.0, lifetime=1.0)
        trail.push(30, 30)
        trail.draw(canvas)
        # At radius=10, pixel at offset +9 must be drawn (0.85 * 10 = 8.5 -> 8 or 9; +10 boundary)
        self.assertGreater(canvas.get_at((39, 30)).a, 0)

    def test_x2_teleported_trail_clips_to_target_surface_without_oom(self) -> None:
        canvas = pygame.Surface((100, 100), pygame.SRCALPHA)
        trail = TrailRenderer(start_radius=6.0)
        trail.push(10, 10)
        trail.push(50000, 50000)
        trail.draw(canvas)
        self.assertGreater(canvas.get_at((10, 10)).a, 0)


class TestCamera(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_c1_c2_c3_screen_shake_semantics(self) -> None:
        shake = ScreenShake(seed=10)
        shake.trigger(intensity=20.0, duration=1.0)
        shake.update(0.95)  # remaining magnitude = 1.0
        shake.trigger(intensity=2.0, duration=0.2)
        self.assertAlmostEqual(shake.intensity, 2.0, places=5)

        shake.trigger(intensity=20.0, duration=1.0)
        shake.update(0.95)  # remaining magnitude = 1.0
        shake.trigger(intensity=0.5, duration=0.2)
        self.assertLessEqual(shake.intensity, 1.01)

        # C2: dt=0 repeats last offset
        s_pause = ScreenShake(seed=7)
        s_pause.trigger(10.0, 0.5)
        first = s_pause.update(0.05)
        self.assertEqual(s_pause.update(0.0), first)
        self.assertEqual(s_pause.update(0.0), first)

        # C3: framerate-independent noise sampling
        s_coarse = ScreenShake(seed=123)
        s_fine = ScreenShake(seed=123)
        s_coarse.trigger(10.0, 0.5)
        s_fine.trigger(10.0, 0.5)
        off_coarse = s_coarse.update(0.05)
        off_fine = (0, 0)
        for _ in range(5):
            off_fine = s_fine.update(0.01)
        self.assertEqual(off_coarse, off_fine)

    def test_c4_c5_x1_starfield_alpha_and_proportional_resize(self) -> None:
        # C4: stars on bright white background never turn dark gray
        bright = pygame.Surface((200, 200), pygame.SRCALPHA)
        bright.fill((255, 255, 255, 255))
        sf = StarfieldParallax(200, 200, num_stars=60, seed=42)
        sf.update(0.25)
        sf.draw(bright)
        for y in range(200):
            for x in range(200):
                px = bright.get_at((x, y))
                self.assertGreaterEqual(min(px.r, px.g, px.b), 120)

        # C5: clamped resize does not regenerate; real resize scales positions proportionally
        before = [(s.x, s.y, s.phase, s.color) for s in sf.stars]
        sf.resize(32, 32)
        after_first_clamp = [(s.x, s.y, s.phase, s.color) for s in sf.stars]
        sf.resize(16, 16)
        after_second_clamp = [(s.x, s.y, s.phase, s.color) for s in sf.stars]
        self.assertEqual(after_first_clamp, after_second_clamp)

        for (bx, by, bphase, bcolor), s in zip(before, sf.stars):
            self.assertAlmostEqual(s.x, (bx * (64.0 / 200.0)) % 64.0, places=5)
            self.assertAlmostEqual(s.y, (by * (64.0 / 200.0)) % 64.0, places=5)
            self.assertEqual(s.phase, bphase)
            self.assertEqual(s.color, bcolor)

        sf.resize(400, 400)
        for (ax, ay, aphase, acolor), s in zip(after_second_clamp, sf.stars):
            self.assertAlmostEqual(s.x, (ax * (400.0 / 64.0)) % 400.0, places=5)
            self.assertAlmostEqual(s.y, (ay * (400.0 / 64.0)) % 400.0, places=5)
            self.assertEqual(s.phase, aphase)
            self.assertEqual(s.color, acolor)


class TestV100Compatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_v100_public_api_flow_runs_cleanly(self) -> None:
        sprite = pygame.Surface((32, 32), pygame.SRCALPHA)
        pygame.draw.circle(sprite, (80, 180, 255, 255), (16, 16), 12)

        idle_sheet = SpriteFXGenerator.generate_bobbing_strip(sprite, num_frames=8)
        thrust_sheet = SpriteFXGenerator.generate_thruster_strip(sprite, num_frames=8)
        hit_sheet = SpriteFXGenerator.generate_shield_hit_strip(sprite, num_frames=6)

        animator = (
            Animator(default_state="idle")
            .add_clip("idle", idle_sheet.slice_strip(8), fps=10, loop=True)
            .add_clip("thrust", thrust_sheet.slice_strip(8), fps=16, loop=True)
            .add_clip("hit", hit_sheet.slice_strip(6), fps=18, loop=False)
        )

        particles = ParticleEmitter()
        shockwaves = ShockwaveManager()
        trail = TrailRenderer(max_points=18, start_radius=10.0)
        shake = ScreenShake()
        parallax = StarfieldParallax(320, 240, num_stars=40)

        screen = pygame.Surface((320, 240), pygame.SRCALPHA)
        shake.trigger(8.0)
        particles.emit_preset(160, 120, "explosion")
        shockwaves.spawn(160, 120)
        animator.play("hit")

        for i in range(6):
            dt = 1.0 / 60.0
            frame = animator.update(dt)
            ox, oy = shake.update(dt)
            trail.push(80 + i * 15, 120)
            parallax.update_and_draw(screen, dt)
            trail.draw(screen, offset=(ox, oy))
            particles.update_and_draw(screen, dt, offset=(ox, oy))
            shockwaves.update_and_draw(screen, dt, offset=(ox, oy))
            screen.blit(frame, (100 + ox, 100 + oy))


if __name__ == "__main__":
    unittest.main()
