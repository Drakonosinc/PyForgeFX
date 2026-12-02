"""Procedural multi-frame SpriteSheet generator (``SpriteFXGenerator``).

Transforms any static 2D sprite (``pygame.Surface`` or PNG file) into rich multi-frame animation strips
(plasma thrusters, energy shields, 360-degree smooth rotations with corona glow, hit flashes, and
floating idle animations) that can be used directly in memory or saved as PNG spritesheets on disk.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence
import pygame

from .._utils import clamp_rgb, ensure_32bit, scale_surface
from .spritesheet import RowMetadata, SpriteSheet

_VALID_NOZZLE_SIDES = frozenset(
    {"bottom", "top", "left", "right", "vertical", "horizontal", "both", "all"}
)


def _load_surface(
    source: str | Path | pygame.Surface,
    size: tuple[int, int] | None = None,
    smooth: bool = True,
) -> pygame.Surface:
    if isinstance(source, pygame.Surface):
        surf = source.copy()
    else:
        loaded = pygame.image.load(str(source))
        surf = (
            loaded.convert_alpha()
            if pygame.display.get_init() and pygame.display.get_surface()
            else loaded
        )
    surf = ensure_32bit(surf)
    if size is not None:
        surf = scale_surface(surf, size, smooth=smooth)
    return surf


def _validate_frame_size(frame_size: tuple[int, int] | None) -> tuple[int, int] | None:
    if frame_size is None:
        return None
    tw, th = int(frame_size[0]), int(frame_size[1])
    if tw <= 0 or th <= 0:
        raise ValueError(f"frame_size dimensions must be positive, got ({tw}, {th}).")
    return (tw, th)


def _finalize_frame(
    frame: pygame.Surface,
    target_size: tuple[int, int] | None,
) -> pygame.Surface:
    if target_size is None or frame.get_size() == target_size:
        return frame
    tw, th = target_size
    canvas = pygame.Surface((tw, th), pygame.SRCALPHA)
    ox = (tw - frame.get_width()) // 2
    oy = (th - frame.get_height()) // 2
    canvas.blit(frame, (ox, oy))
    return canvas


class SpriteFXGenerator:
    """Generates multi-frame animated ``SpriteSheet`` strips from static images or Pygame surfaces."""

    @staticmethod
    def generate_bobbing_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 8,
        amplitude_px: int = 3,
        glow_color: tuple[int, int, int] | None = (80, 180, 255),
        size: tuple[int, int] | None = None,
        *,
        frame_size: tuple[int, int] | None = None,
        smooth: bool = True,
    ) -> SpriteSheet:
        """Create a smooth vertical hover/breathing animation strip from a single static image."""
        base = _load_surface(source, size=size, smooth=smooth)
        target_size = _validate_frame_size(frame_size)
        n = max(2, int(num_frames))
        amp = abs(int(amplitude_px))
        pad = max(4, amp + 4)
        fw = base.get_width() + pad * 2
        fh = base.get_height() + pad * 2
        out_w, out_h = target_size if target_size is not None else (fw, fh)
        strip = pygame.Surface((out_w * n, out_h), pygame.SRCALPHA)
        glow_rgb = clamp_rgb(glow_color) if glow_color is not None else None
        glow_radius = max(4, min(base.get_width(), base.get_height()) // 2 + 2)

        for i in range(n):
            phase = (2.0 * math.pi * i) / n
            dy = int(round(math.sin(phase) * amp))
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)

            if glow_rgb is not None:
                pulse_alpha = int(35 + 25 * (0.5 + 0.5 * math.sin(phase)))
                glow_surf = pygame.Surface((fw, fh), pygame.SRCALPHA)
                pygame.draw.circle(
                    glow_surf,
                    (*glow_rgb, pulse_alpha),
                    (fw // 2, fh // 2 + dy),
                    glow_radius,
                )
                frame.blit(glow_surf, (0, 0))

            frame.blit(base, (pad, pad + dy))
            final_frame = _finalize_frame(frame, target_size)
            strip.blit(final_frame, (i * out_w, 0))

        return SpriteSheet(
            strip,
            row_metadata=(RowMetadata(out_w, out_h, n, 0),),
        )

    @staticmethod
    def generate_thruster_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 8,
        flame_color_core: tuple[int, int, int] = (200, 245, 255),
        flame_color_outer: tuple[int, int, int] = (0, 150, 255),
        nozzle_side: str = "bottom",
        size: tuple[int, int] | None = None,
        *,
        frame_size: tuple[int, int] | None = None,
        smooth: bool = True,
    ) -> SpriteSheet:
        """Generate an animated plasma thruster strip for a spaceship, paddle, or character."""
        side = nozzle_side.strip().lower()
        if side not in _VALID_NOZZLE_SIDES:
            raise ValueError(
                f"Invalid nozzle_side '{nozzle_side}'. Expected one of {sorted(_VALID_NOZZLE_SIDES)}."
            )

        base = _load_surface(source, size=size, smooth=smooth)
        target_size = _validate_frame_size(frame_size)
        n = max(2, int(num_frames))

        ref_dim = min(base.get_width(), base.get_height())
        base_flame = max(6, int(round(ref_dim * 0.20)))
        flame_amp = max(4, int(round(ref_dim * 0.16)))
        max_flame = base_flame + flame_amp
        half_w_outer = max(5, int(round(ref_dim * 0.22)))
        half_w_core = max(3, int(round(half_w_outer * 0.57)))
        pad = max(6, max_flame + 2)

        fw = base.get_width() + pad * 2
        fh = base.get_height() + pad * 2
        out_w, out_h = target_size if target_size is not None else (fw, fh)
        strip = pygame.Surface((out_w * n, out_h), pygame.SRCALPHA)

        core_rgb = clamp_rgb(flame_color_core)
        outer_rgb = clamp_rgb(flame_color_outer)

        has_bottom = side in ("bottom", "vertical", "both", "all")
        has_top = side in ("top", "vertical", "both", "all")
        has_left = side in ("left", "horizontal", "both", "all")
        has_right = side in ("right", "horizontal", "both", "all")

        cx = fw // 2
        cy = fh // 2
        bx = pad
        by_top = pad
        by_bottom = pad + base.get_height()
        bx_right = pad + base.get_width()

        for i in range(n):
            phase = (2.0 * math.pi * i) / n
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)
            flame_len = int(round(base_flame + flame_amp * abs(math.sin(phase * 1.5))))
            core_len = max(3, int(round(flame_len * 0.72)))

            # Subtle engine rim glow on an isolated alpha layer
            rim_alpha = int(45 + 35 * abs(math.cos(phase)))
            rim_layer = pygame.Surface((fw, fh), pygame.SRCALPHA)
            pygame.draw.ellipse(
                rim_layer,
                (*outer_rgb, rim_alpha),
                pygame.Rect(
                    max(1, pad - 4),
                    max(1, pad - 2),
                    min(fw - 2, base.get_width() + 8),
                    min(fh - 2, base.get_height() + 4),
                ),
                width=2,
            )
            frame.blit(rim_layer, (0, 0))

            plume_outer_layer = pygame.Surface((fw, fh), pygame.SRCALPHA)
            plume_core_layer = pygame.Surface((fw, fh), pygame.SRCALPHA)

            if has_bottom:
                anchor = by_bottom - 2
                pygame.draw.polygon(
                    plume_outer_layer,
                    (*outer_rgb, 210),
                    [(cx - half_w_outer, anchor - 4), (cx + half_w_outer, anchor - 4), (cx, anchor + flame_len)],
                )
                pygame.draw.polygon(
                    plume_core_layer,
                    (*core_rgb, 245),
                    [(cx - half_w_core, anchor - 3), (cx + half_w_core, anchor - 3), (cx, anchor + core_len)],
                )

            if has_top:
                anchor = by_top + 2
                pygame.draw.polygon(
                    plume_outer_layer,
                    (*outer_rgb, 210),
                    [(cx - half_w_outer, anchor + 4), (cx + half_w_outer, anchor + 4), (cx, anchor - flame_len)],
                )
                pygame.draw.polygon(
                    plume_core_layer,
                    (*core_rgb, 245),
                    [(cx - half_w_core, anchor + 3), (cx + half_w_core, anchor + 3), (cx, anchor - core_len)],
                )

            if has_left:
                anchor = bx + 2
                pygame.draw.polygon(
                    plume_outer_layer,
                    (*outer_rgb, 210),
                    [(anchor + 4, cy - half_w_outer), (anchor + 4, cy + half_w_outer), (anchor - flame_len, cy)],
                )
                pygame.draw.polygon(
                    plume_core_layer,
                    (*core_rgb, 245),
                    [(anchor + 3, cy - half_w_core), (anchor + 3, cy + half_w_core), (anchor - core_len, cy)],
                )

            if has_right:
                anchor = bx_right - 2
                pygame.draw.polygon(
                    plume_outer_layer,
                    (*outer_rgb, 210),
                    [(anchor - 4, cy - half_w_outer), (anchor - 4, cy + half_w_outer), (anchor + flame_len, cy)],
                )
                pygame.draw.polygon(
                    plume_core_layer,
                    (*core_rgb, 245),
                    [(anchor - 3, cy - half_w_core), (anchor - 3, cy + half_w_core), (anchor + core_len, cy)],
                )

            frame.blit(plume_outer_layer, (0, 0))
            frame.blit(plume_core_layer, (0, 0))
            frame.blit(base, (pad, pad))
            final_frame = _finalize_frame(frame, target_size)
            strip.blit(final_frame, (i * out_w, 0))

        return SpriteSheet(
            strip,
            row_metadata=(RowMetadata(out_w, out_h, n, 0),),
        )

    @staticmethod
    def generate_shield_hit_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 6,
        shield_color: tuple[int, int, int] = (56, 189, 248),
        size: tuple[int, int] | None = None,
        *,
        frame_size: tuple[int, int] | None = None,
        smooth: bool = True,
    ) -> SpriteSheet:
        """Generate an impact energy-shield pulse strip for collision feedback."""
        base = _load_surface(source, size=size, smooth=smooth)
        target_size = _validate_frame_size(frame_size)
        n = max(2, int(num_frames))
        pad = 6
        fw = base.get_width() + pad * 2
        fh = base.get_height() + pad * 2
        out_w, out_h = target_size if target_size is not None else (fw, fh)
        strip = pygame.Surface((out_w * n, out_h), pygame.SRCALPHA)
        shield_rgb = clamp_rgb(shield_color)

        for i in range(n):
            progress = (i + 0.5) / n
            envelope = math.sin(progress * math.pi)
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)
            frame.blit(base, (pad, pad))

            # Energy shield aura composited over sprite via independent SRCALPHA layers
            alpha = int(190 * envelope)
            thickness = max(2, int(4 * envelope))
            if alpha > 5:
                outer_layer = pygame.Surface((fw, fh), pygame.SRCALPHA)
                pygame.draw.ellipse(
                    outer_layer,
                    (*shield_rgb, alpha),
                    pygame.Rect(1, 1, fw - 2, fh - 2),
                    width=thickness,
                )
                frame.blit(outer_layer, (0, 0))

                inner_layer = pygame.Surface((fw, fh), pygame.SRCALPHA)
                pygame.draw.ellipse(
                    inner_layer,
                    (255, 255, 255, int(alpha * 0.7)),
                    pygame.Rect(4, 4, fw - 8, fh - 8),
                    width=1,
                )
                frame.blit(inner_layer, (0, 0))

            final_frame = _finalize_frame(frame, target_size)
            strip.blit(final_frame, (i * out_w, 0))

        return SpriteSheet(
            strip,
            row_metadata=(RowMetadata(out_w, out_h, n, 0),),
        )

    @staticmethod
    def generate_rotation_strip(
        source: str | Path | pygame.Surface,
        num_frames: int = 12,
        aura_color: tuple[int, int, int] | None = (255, 120, 40),
        size: tuple[int, int] | None = None,
        *,
        fit_diagonal: bool = False,
        frame_size: tuple[int, int] | None = None,
        smooth: bool = True,
    ) -> SpriteSheet:
        """Generate a 360-degree smooth rotation strip with optional pulsing plasma/fire corona."""
        base = _load_surface(source, size=size, smooth=smooth)
        target_size = _validate_frame_size(frame_size)
        n = max(4, int(num_frames))
        if fit_diagonal:
            diag = math.ceil(math.hypot(base.get_width(), base.get_height()))
            fw = diag
            fh = diag
        else:
            fw = base.get_width()
            fh = base.get_height()
        out_w, out_h = target_size if target_size is not None else (fw, fh)
        strip = pygame.Surface((out_w * n, out_h), pygame.SRCALPHA)
        aura_rgb = clamp_rgb(aura_color) if aura_color is not None else None

        for i in range(n):
            angle = -(360.0 * i) / n
            phase = (2.0 * math.pi * i) / n
            frame = pygame.Surface((fw, fh), pygame.SRCALPHA)

            if aura_rgb is not None:
                pulse_r = max(4, min(fw, fh) // 2 - 1)
                alpha = int(60 + 40 * math.sin(phase * 2.0))
                aura_layer = pygame.Surface((fw, fh), pygame.SRCALPHA)
                pygame.draw.circle(
                    aura_layer,
                    (*aura_rgb, alpha),
                    (fw // 2, fh // 2),
                    pulse_r,
                )
                frame.blit(aura_layer, (0, 0))

            if smooth:
                rotated = pygame.transform.rotozoom(base, angle, 1.0)
            else:
                rotated = pygame.transform.rotate(base, angle)
            rx = (fw - rotated.get_width()) // 2
            ry = (fh - rotated.get_height()) // 2
            frame.blit(rotated, (rx, ry))
            final_frame = _finalize_frame(frame, target_size)
            strip.blit(final_frame, (i * out_w, 0))

        return SpriteSheet(
            strip,
            row_metadata=(RowMetadata(out_w, out_h, n, 0),),
        )

    @staticmethod
    def build_multi_row_sheet(
        strips: Sequence[SpriteSheet],
        output_path: str | Path | None = None,
    ) -> SpriteSheet:
        """Combine multiple horizontal ``SpriteSheet`` strips into a single multi-row master spritesheet."""
        if not strips:
            raise ValueError("At least one SpriteSheet strip is required.")
        max_w = max(s.width for s in strips)
        row_h = max(s.height for s in strips)
        master = pygame.Surface((max_w, row_h * len(strips)), pygame.SRCALPHA)

        rows_meta: list[RowMetadata] = []
        has_all_meta = True
        for idx, s in enumerate(strips):
            y_off = idx * row_h
            master.blit(s.sheet, (0, y_off))
            if s.row_metadata:
                for m in s.row_metadata:
                    rows_meta.append(
                        RowMetadata(
                            frame_width=m.frame_width,
                            frame_height=m.frame_height,
                            num_frames=m.num_frames,
                            y_offset=y_off + m.y_offset,
                        )
                    )
            else:
                has_all_meta = False

        sheet = SpriteSheet(
            master,
            row_metadata=rows_meta if has_all_meta else None,
        )
        if output_path is not None:
            sheet.save(output_path)
        return sheet
