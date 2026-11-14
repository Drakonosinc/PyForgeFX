"""Procedural multi-frame SpriteSheet generator (`SpriteFXGenerator`).

Transforms any static 2D sprite (`pygame.Surface` or PNG file) into rich multi-frame animation strips
(plasma thrusters, energy shields, 360-degree smooth rotations with corona glow, hit flashes, and
floating idle animations) that can be used directly in memory or saved as PNG spritesheets on disk.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence
import pygame

from .spritesheet import SpriteSheet


def _load_surface(source: str | Path | pygame.Surface, size: tuple[int, int] | None = None) -> pygame.Surface:
    if isinstance(source, pygame.Surface):
        surf = source.copy()
    else:
        loaded = pygame.image.load(str(source))
        surf = loaded.convert_alpha() if pygame.display.get_init() and pygame.display.get_surface() else loaded
    if size is not None and (surf.get_width(), surf.get_height()) != (int(size[0]), int(size[1])):
        surf = pygame.transform.smoothscale(surf, (int(size[0]), int(size[1])))
    return surf


class SpriteFXGenerator:
    """Generates multi-frame animated `SpriteSheet` strips from static images or Pygame surfaces."""

    @staticmethod
    def generate_bobbing_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 8,
        amplitude_px: int = 3,
        glow_color: tuple[int, int, int] | None = (80, 180, 255),
        size: tuple[int, int] | None = None,
    ) -> SpriteSheet:
        """Create a smooth vertical hover/breathing animation strip from a single static image."""
        base = _load_surface(source, size=size)
        n = max(2, int(num_frames))
        pad = max(2, int(amplitude_px) + 4)
        fw = base.get_width() + pad * 2
        fh = base.get_height() + pad * 2
        strip = pygame.Surface((fw * n, fh), pygame.SRCALPHA)

        for i in range(n):
            phase = (2.0 * math.pi * i) / n
            dy = int(round(math.sin(phase) * amplitude_px))
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)

            if glow_color is not None:
                pulse_alpha = int(35 + 25 * (0.5 + 0.5 * math.sin(phase)))
                glow_radius = min(fw, fh) // 2 - 2
                glow_surf = pygame.Surface((fw, fh), pygame.SRCALPHA)
                pygame.draw.circle(
                    glow_surf,
                    (*glow_color[:3], pulse_alpha),
                    (fw // 2, fh // 2 + dy),
                    max(4, glow_radius),
                )
                frame.blit(glow_surf, (0, 0))

            frame.blit(base, (pad, pad + dy))
            strip.blit(frame, (i * fw, 0))

        return SpriteSheet(strip)

    @staticmethod
    def generate_thruster_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 8,
        flame_color_core: tuple[int, int, int] = (200, 245, 255),
        flame_color_outer: tuple[int, int, int] = (0, 150, 255),
        nozzle_side: str = "bottom",
        size: tuple[int, int] | None = None,
    ) -> SpriteSheet:
        """Generate an animated plasma thruster strip for a spaceship, paddle, or character."""
        base = _load_surface(source, size=size)
        n = max(2, int(num_frames))
        pad = 6
        fw = base.get_width() + pad * 2
        fh = base.get_height() + pad * 2
        strip = pygame.Surface((fw * n, fh), pygame.SRCALPHA)

        for i in range(n):
            phase = (2.0 * math.pi * i) / n
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)

            # Draw oscillating plasma thruster plumes at top & bottom or behind nozzle
            flame_len = int(6 + 5 * abs(math.sin(phase * 1.5)))
            cx = fw // 2

            if nozzle_side in ("both", "vertical", "bottom"):
                # Bottom thruster plume
                by = fh - pad - 2
                pts_outer = [(cx - 7, by - 4), (cx + 7, by - 4), (cx, by + flame_len)]
                pts_core = [(cx - 4, by - 3), (cx + 4, by - 3), (cx, by + max(3, flame_len - 3))]
                pygame.draw.polygon(frame, (*flame_color_outer[:3], 210), pts_outer)
                pygame.draw.polygon(frame, (*flame_color_core[:3], 245), pts_core)

            if nozzle_side in ("both", "vertical", "top"):
                ty = pad + 2
                pts_outer_t = [(cx - 7, ty + 4), (cx + 7, ty + 4), (cx, ty - flame_len)]
                pts_core_t = [(cx - 4, ty + 3), (cx + 4, ty + 3), (cx, ty - max(3, flame_len - 3))]
                pygame.draw.polygon(frame, (*flame_color_outer[:3], 210), pts_outer_t)
                pygame.draw.polygon(frame, (*flame_color_core[:3], 245), pts_core_t)

            # Subtle engine rim glow
            rim_alpha = int(45 + 35 * abs(math.cos(phase)))
            pygame.draw.ellipse(
                frame,
                (*flame_color_outer[:3], rim_alpha),
                pygame.Rect(2, 4, fw - 4, fh - 8),
                width=2,
            )

            frame.blit(base, (pad, pad))
            strip.blit(frame, (i * fw, 0))

        return SpriteSheet(strip)

    @staticmethod
    def generate_shield_hit_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 6,
        shield_color: tuple[int, int, int] = (56, 189, 248),
        size: tuple[int, int] | None = None,
    ) -> SpriteSheet:
        """Generate an impact energy-shield pulse strip for collision feedback."""
        base = _load_surface(source, size=size)
        n = max(2, int(num_frames))
        pad = 6
        fw = base.get_width() + pad * 2
        fh = base.get_height() + pad * 2
        strip = pygame.Surface((fw * n, fh), pygame.SRCALPHA)

        for i in range(n):
            progress = i / max(1, n - 1)
            envelope = math.sin(progress * math.pi)
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)
            frame.blit(base, (pad, pad))

            # Energy shield aura expanding and fading
            alpha = int(190 * envelope)
            thickness = max(2, int(4 * envelope))
            if alpha > 5:
                rect = pygame.Rect(1, 1, fw - 2, fh - 2)
                pygame.draw.ellipse(frame, (*shield_color[:3], alpha), rect, width=thickness)
                inner_rect = pygame.Rect(4, 4, fw - 8, fh - 8)
                pygame.draw.ellipse(frame, (255, 255, 255, int(alpha * 0.7)), inner_rect, width=1)

            strip.blit(frame, (i * fw, 0))

        return SpriteSheet(strip)

    @staticmethod
    def generate_rotation_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 12,
        aura_color: tuple[int, int, int] | None = (255, 120, 40),
        size: tuple[int, int] | None = None,
    ) -> SpriteSheet:
        """Generate a 360-degree smooth rotation strip with optional pulsing plasma/fire corona."""
        base = _load_surface(source, size=size)
        n = max(4, int(num_frames))
        fw = base.get_width()
        fh = base.get_height()
        strip = pygame.Surface((fw * n, fh), pygame.SRCALPHA)

        for i in range(n):
            angle = -(360.0 * i) / n
            phase = (2.0 * math.pi * i) / n
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)

            if aura_color is not None:
                pulse_r = max(4, min(fw, fh) // 2 - 1)
                alpha = int(60 + 40 * math.sin(phase * 2.0))
                pygame.draw.circle(
                    frame,
                    (*aura_color[:3], alpha),
                    (fw // 2, fh // 2),
                    pulse_r,
                )

            rotated = pygame.transform.rotozoom(base, angle, 1.0)
            rx = (fw - rotated.get_width()) // 2
            ry = (fh - rotated.get_height()) // 2
            frame.blit(rotated, (rx, ry))
            strip.blit(frame, (i * fw, 0))

        return SpriteSheet(strip)

    @staticmethod
    def build_multi_row_sheet(strips: Sequence[SpriteSheet], output_path: str | Path | None = None) -> SpriteSheet:
        """Combine multiple horizontal `SpriteSheet` strips into a single multi-row master spritesheet."""
        if not strips:
            raise ValueError("At least one SpriteSheet strip is required.")
        max_w = max(s.width for s in strips)
        row_h = max(s.height for s in strips)
        master = pygame.Surface((max_w, row_h * len(strips)), pygame.SRCALPHA)
        for idx, s in enumerate(strips):
            master.blit(s.sheet, (0, idx * row_h))
        sheet = SpriteSheet(master)
        if output_path is not None:
            sheet.save(output_path)
        return sheet
