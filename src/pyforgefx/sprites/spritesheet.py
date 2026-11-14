"""SpriteSheet loader and frame slicer for Pygame surfaces and image files."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence
import pygame


class SpriteSheet:
    """Slices any `pygame.Surface` or image file into individual animation frames.

    Completely decoupled from any specific game architecture: accepts standard
    file paths or `pygame.Surface` instances and returns lists of `pygame.Surface` frames.
    """

    def __init__(self, source: str | Path | pygame.Surface) -> None:
        if isinstance(source, pygame.Surface):
            self.sheet = source.convert_alpha() if pygame.display.get_init() and pygame.display.get_surface() else source.copy()
        else:
            loaded = pygame.image.load(str(source))
            self.sheet = loaded.convert_alpha() if pygame.display.get_init() and pygame.display.get_surface() else loaded

    @property
    def width(self) -> int:
        return self.sheet.get_width()

    @property
    def height(self) -> int:
        return self.sheet.get_height()

    def get_frame(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
    ) -> pygame.Surface:
        """Extract a rectangular region `(x, y, width, height)` as an independent alpha Surface."""
        frame = pygame.Surface((int(width), int(height)), pygame.SRCALPHA)
        frame.blit(self.sheet, (0, 0), pygame.Rect(int(x), int(y), int(width), int(height)))
        if flip_x or flip_y:
            frame = pygame.transform.flip(frame, flip_x, flip_y)
        if scale is not None and (frame.get_width(), frame.get_height()) != (int(scale[0]), int(scale[1])):
            frame = pygame.transform.smoothscale(frame, (int(scale[0]), int(scale[1])))
        return frame

    def slice_grid(
        self,
        frame_width: int,
        frame_height: int,
        num_frames: int | None = None,
        row: int | None = None,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
    ) -> list[pygame.Surface]:
        """Slice the sprite sheet into a list of frames using a fixed cell size `(frame_width, frame_height)`."""
        fw = max(1, int(frame_width))
        fh = max(1, int(frame_height))
        cols = max(1, self.width // fw)
        rows = max(1, self.height // fh)

        row_indices: Sequence[int] = [int(row)] if row is not None else range(rows)
        frames: list[pygame.Surface] = []
        for r in row_indices:
            if r < 0 or r >= rows:
                continue
            for c in range(cols):
                frames.append(
                    self.get_frame(
                        c * fw,
                        r * fh,
                        fw,
                        fh,
                        scale=scale,
                        flip_x=flip_x,
                        flip_y=flip_y,
                    )
                )
                if num_frames is not None and len(frames) >= int(num_frames):
                    return frames
        return frames

    def slice_strip(
        self,
        num_frames: int,
        row: int = 0,
        total_rows: int = 1,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
    ) -> list[pygame.Surface]:
        """Slice a horizontal strip of `num_frames` equal-width cells from `row`."""
        n = max(1, int(num_frames))
        r_total = max(1, int(total_rows))
        fw = max(1, self.width // n)
        fh = max(1, self.height // r_total)
        return self.slice_grid(
            frame_width=fw,
            frame_height=fh,
            num_frames=n,
            row=row,
            scale=scale,
            flip_x=flip_x,
            flip_y=flip_y,
        )

    def save(self, output_path: str | Path) -> Path:
        """Persist the underlying spritesheet surface to a PNG file on disk."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(self.sheet, str(out))
        return out
