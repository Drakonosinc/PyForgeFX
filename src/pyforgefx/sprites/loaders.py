"""External sprite sheet loaders: Aseprite JSON export and optional animated GIFs."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any
import pygame

from .._utils import scale_surface
from .spritesheet import SpriteSheet


@dataclass(frozen=True, slots=True)
class AsepriteTag:
    """Represents one tagged animation clip extracted from an Aseprite JSON export."""

    name: str
    frames: list[pygame.Surface]
    durations: list[float]
    loop: bool
    direction: str


@dataclass(frozen=True, slots=True)
class AsepriteData:
    """Loaded Aseprite spritesheet frames, per-frame durations (seconds), and tags."""

    sheet: SpriteSheet
    frames: list[pygame.Surface]
    durations: list[float]
    tags: dict[str, AsepriteTag]


def _extract_frame_entries(data: dict[str, Any]) -> list[dict[str, Any]]:
    raw_frames = data.get("frames")
    if isinstance(raw_frames, dict):
        entries = list(raw_frames.values())
    elif isinstance(raw_frames, list):
        entries = list(raw_frames)
    else:
        raise ValueError("Aseprite JSON 'frames' must be a dict or list.")
    if not entries:
        raise ValueError("Aseprite JSON contains no frames.")
    return entries


def _apply_tag_direction(
    indices: list[int],
    direction: str,
) -> list[int]:
    mode = direction.strip().lower()
    if mode == "reverse":
        return list(reversed(indices))
    if mode == "pingpong":
        if len(indices) >= 3:
            return indices + list(reversed(indices[1:-1]))
        return indices
    if mode == "pingpong_reverse":
        rev = list(reversed(indices))
        if len(rev) >= 3:
            return rev + list(reversed(rev[1:-1]))
        return rev
    return indices


def load_aseprite_json(
    json_path: str | Path,
    *,
    image_path: str | Path | pygame.Surface | None = None,
    scale: tuple[int, int] | None = None,
    smooth: bool = True,
) -> AsepriteData:
    """Load an Aseprite JSON spritesheet export (hash or array format) into frames and tags."""
    jpath = Path(json_path)
    raw = json.loads(jpath.read_text(encoding="utf-8"))
    entries = _extract_frame_entries(raw)
    meta = raw.get("meta", {})

    if image_path is not None:
        source: str | Path | pygame.Surface = image_path
    else:
        img_name = meta.get("image")
        if not img_name:
            raise ValueError(
                "Aseprite JSON missing 'meta.image'; pass image_path explicitly."
            )
        source = jpath.parent / str(img_name)

    sheet = SpriteSheet(source)
    frames: list[pygame.Surface] = []
    durations: list[float] = []
    for entry in entries:
        rect = entry.get("frame", {})
        fw = int(rect["w"])
        fh = int(rect["h"])
        fx = int(rect["x"])
        fy = int(rect["y"])
        frames.append(sheet.get_frame(fx, fy, fw, fh, scale=scale, smooth=smooth))
        durations.append(max(0.001, float(entry.get("duration", 100)) / 1000.0))

    tags: dict[str, AsepriteTag] = {}
    for tag in meta.get("frameTags", []):
        tag_name = str(tag["name"])
        start = max(0, int(tag["from"]))
        end = min(len(frames) - 1, int(tag["to"]))
        if start > end:
            continue
        direction = str(tag.get("direction", "forward")).strip().lower()
        seq = _apply_tag_direction(list(range(start, end + 1)), direction)
        repeat_val = tag.get("repeat")
        loop = not (repeat_val is not None and str(repeat_val).strip() == "1")
        tags[tag_name] = AsepriteTag(
            name=tag_name,
            frames=[frames[i] for i in seq],
            durations=[durations[i] for i in seq],
            loop=loop,
            direction=direction,
        )

    return AsepriteData(sheet=sheet, frames=frames, durations=durations, tags=tags)


def load_gif(
    gif_path: str | Path,
    *,
    scale: tuple[int, int] | None = None,
    smooth: bool = True,
) -> tuple[list[pygame.Surface], list[float]]:
    """Load an animated GIF into ``(frames, durations_sec)`` using optional Pillow (``pyforgefx[gif]``)."""
    try:
        from PIL import Image, ImageSequence
    except ImportError as exc:
        raise ImportError(
            'Loading animated GIFs requires Pillow. Install with: pip install "pyforgefx[gif]"'
        ) from exc

    frames: list[pygame.Surface] = []
    durations: list[float] = []
    has_display = bool(pygame.display.get_init() and pygame.display.get_surface())

    with Image.open(Path(gif_path)) as img:
        for frame in ImageSequence.Iterator(img):
            rgba = frame.convert("RGBA")
            surf = pygame.image.frombytes(rgba.tobytes(), rgba.size, "RGBA")
            if has_display:
                surf = surf.convert_alpha()
            if scale is not None:
                surf = scale_surface(surf, scale, smooth=smooth)
            frames.append(surf)
            ms = frame.info.get("duration", img.info.get("duration", 100))
            durations.append(max(0.01, float(ms or 100) / 1000.0))

    if not frames:
        raise ValueError(f"GIF '{gif_path}' contains no frames.")
    return frames, durations
