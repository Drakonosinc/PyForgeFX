"""SpriteSheet loader and frame slicer for Pygame surfaces and image files."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
import warnings
import pygame

from .._utils import scale_surface


@dataclass(frozen=True, slots=True)
class RowMetadata:
    """Describes the cell geometry and frame count of one row inside a SpriteSheet."""

    frame_width: int
    frame_height: int
    num_frames: int
    y_offset: int = 0


class SpriteSheet:
    """Slices any ``pygame.Surface`` or image file into individual animation frames.

    Completely decoupled from any specific game architecture: accepts standard
    file paths or ``pygame.Surface`` instances and returns lists of ``pygame.Surface`` frames.
    """

    def __init__(
        self,
        source: str | Path | pygame.Surface,
        *,
        frame_count: int | None = None,
        row_metadata: Sequence[RowMetadata] | None = None,
    ) -> None:
        if isinstance(source, pygame.Surface):
            self.sheet = (
                source.convert_alpha()
                if pygame.display.get_init() and pygame.display.get_surface()
                else source.copy()
            )
        else:
            loaded = pygame.image.load(str(source))
            self.sheet = (
                loaded.convert_alpha()
                if pygame.display.get_init() and pygame.display.get_surface()
                else loaded
            )

        if row_metadata is not None:
            self.row_metadata: tuple[RowMetadata, ...] | None = tuple(row_metadata)
        elif frame_count is not None and int(frame_count) > 0:
            n = int(frame_count)
            self.row_metadata = (
                RowMetadata(
                    frame_width=max(1, self.width // n),
                    frame_height=max(1, self.height),
                    num_frames=n,
                    y_offset=0,
                ),
            )
        else:
            self.row_metadata = None

    @property
    def width(self) -> int:
        return self.sheet.get_width()

    @property
    def height(self) -> int:
        return self.sheet.get_height()

    @property
    def num_rows(self) -> int:
        return len(self.row_metadata) if self.row_metadata is not None else 1

    def get_frame(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
        smooth: bool = True,
    ) -> pygame.Surface:
        """Extract a rectangular region ``(x, y, width, height)`` as an independent alpha Surface."""
        rx, ry = int(x), int(y)
        rw, rh = int(width), int(height)
        if rw <= 0 or rh <= 0:
            raise ValueError(f"Frame dimensions must be positive, got ({rw}, {rh}).")
        if rx < 0 or ry < 0 or rx + rw > self.width or ry + rh > self.height:
            warnings.warn(
                f"Region ({rx}, {ry}, {rw}, {rh}) exceeds SpriteSheet bounds ({self.width}, {self.height}).",
                UserWarning,
                stacklevel=2,
            )

        frame = pygame.Surface((rw, rh), pygame.SRCALPHA)
        frame.blit(self.sheet, (0, 0), pygame.Rect(rx, ry, rw, rh))
        if flip_x or flip_y:
            frame = pygame.transform.flip(frame, flip_x, flip_y)
        if scale is not None:
            frame = scale_surface(frame, scale, smooth=smooth)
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
        smooth: bool = True,
    ) -> list[pygame.Surface]:
        """Slice the sprite sheet into a list of frames using a fixed cell size ``(frame_width, frame_height)``."""
        fw = int(frame_width)
        fh = int(frame_height)
        if fw <= 0 or fh <= 0:
            raise ValueError(f"Grid cell dimensions must be positive, got ({fw}, {fh}).")
        if self.width % fw != 0 or self.height % fh != 0:
            warnings.warn(
                f"SpriteSheet size ({self.width}x{self.height}) is not evenly divisible by cell ({fw}x{fh}).",
                UserWarning,
                stacklevel=2,
            )

        cols = max(1, self.width // fw)
        rows = max(1, self.height // fh)

        if row is not None:
            r_idx = int(row)
            if r_idx < 0 or r_idx >= rows:
                warnings.warn(
                    f"Row {r_idx} is out of range for SpriteSheet grid with {rows} row(s).",
                    UserWarning,
                    stacklevel=2,
                )
                return []
            row_indices: Sequence[int] = [r_idx]
        else:
            row_indices = range(rows)

        frames: list[pygame.Surface] = []
        for r in row_indices:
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
                        smooth=smooth,
                    )
                )
                if num_frames is not None and len(frames) >= int(num_frames):
                    return frames
        return frames

    def slice_strip(
        self,
        num_frames: int | None = None,
        row: int = 0,
        total_rows: int | None = None,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
        smooth: bool = True,
    ) -> list[pygame.Surface]:
        """Slice a horizontal strip of ``num_frames`` equal-width cells from ``row``."""
        r_idx = int(row)

        if self.row_metadata is not None:
            actual_rows = len(self.row_metadata)
            if total_rows is not None and int(total_rows) != actual_rows:
                warnings.warn(
                    f"total_rows={total_rows} does not match recorded row count {actual_rows}.",
                    UserWarning,
                    stacklevel=2,
                )
            if r_idx < 0 or r_idx >= actual_rows:
                warnings.warn(
                    f"Row {r_idx} is out of range for SpriteSheet with {actual_rows} recorded row(s).",
                    UserWarning,
                    stacklevel=2,
                )
                return []

            meta = self.row_metadata[r_idx]
            if num_frames is None:
                n = meta.num_frames
            else:
                n = int(num_frames)
                if n <= 0:
                    raise ValueError(f"num_frames must be positive, got {n}.")
                if n != meta.num_frames:
                    warnings.warn(
                        f"Requested num_frames={n} differs from recorded row frame count {meta.num_frames}.",
                        UserWarning,
                        stacklevel=2,
                    )

            count = min(n, meta.num_frames)
            return [
                self.get_frame(
                    c * meta.frame_width,
                    meta.y_offset,
                    meta.frame_width,
                    meta.frame_height,
                    scale=scale,
                    flip_x=flip_x,
                    flip_y=flip_y,
                    smooth=smooth,
                )
                for c in range(count)
            ]

        if num_frames is None:
            raise ValueError(
                "num_frames is required when slicing a SpriteSheet without recorded strip metadata."
            )
        n = int(num_frames)
        if n <= 0:
            raise ValueError(f"num_frames must be positive, got {n}.")

        r_total = 1 if total_rows is None else int(total_rows)
        if r_total <= 0:
            raise ValueError(f"total_rows must be positive, got {r_total}.")

        if r_idx < 0 or r_idx >= r_total:
            warnings.warn(
                f"Row {r_idx} is out of range for total_rows={r_total}; pass total_rows >= {r_idx + 1}.",
                UserWarning,
                stacklevel=2,
            )
            return []

        if self.width % n != 0 or self.height % r_total != 0:
            warnings.warn(
                f"SpriteSheet size ({self.width}x{self.height}) is not evenly divisible by {n}x{r_total}.",
                UserWarning,
                stacklevel=2,
            )

        fw = max(1, self.width // n)
        fh = max(1, self.height // r_total)
        return [
            self.get_frame(
                c * fw,
                r_idx * fh,
                fw,
                fh,
                scale=scale,
                flip_x=flip_x,
                flip_y=flip_y,
                smooth=smooth,
            )
            for c in range(n)
        ]

    def save(self, output_path: str | Path) -> Path:
        """Persist the underlying spritesheet surface to a PNG file on disk."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(self.sheet, str(out))
        return out
