"""Internal shared surface, scaling, color, and batch-blitting helpers."""

from __future__ import annotations

from typing import Sequence
import pygame


def ensure_32bit(surface: pygame.Surface) -> pygame.Surface:
    """Return a 24-bit or 32-bit surface suitable for ``pygame.transform.smoothscale``."""
    if surface.get_bitsize() in (24, 32):
        return surface
    converted = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    converted.blit(surface, (0, 0))
    return converted


def scale_surface(
    surface: pygame.Surface,
    size: tuple[int, int],
    smooth: bool = True,
) -> pygame.Surface:
    """Resize ``surface`` to positive ``(w, h)`` using smooth or nearest-neighbor scaling."""
    w, h = int(size[0]), int(size[1])
    if w <= 0 or h <= 0:
        raise ValueError(f"Scale dimensions must be positive, got ({w}, {h}).")
    if surface.get_size() == (w, h):
        return surface
    if smooth:
        return pygame.transform.smoothscale(ensure_32bit(surface), (w, h))
    return pygame.transform.scale(surface, (w, h))


def blit_batch(
    surface: pygame.Surface,
    items: Sequence[tuple[pygame.Surface, tuple[int, int]]],
    *,
    special_flags: int = 0,
) -> None:
    """Blit ``(source, dest)`` pairs in one call via ``fblits`` or ``blits`` fallback."""
    if not items:
        return
    if hasattr(surface, "fblits"):
        if special_flags:
            surface.fblits(items, special_flags)
        else:
            surface.fblits(items)
    else:
        if special_flags:
            surface.blits(
                [(src, pos, None, special_flags) for src, pos in items],
                doreturn=False,
            )
        else:
            surface.blits(items, doreturn=False)


def clamp_rgb(color: tuple[int, int, int]) -> tuple[int, int, int]:
    """Clamp an RGB 3-tuple into valid ``0..255`` integer channel bounds."""
    return (
        max(0, min(255, int(color[0]))),
        max(0, min(255, int(color[1]))),
        max(0, min(255, int(color[2]))),
    )
