"""State-machine animation controller (``Animator`` & `AnimationClip`) for 2D Pygame sprites."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
import math
from pathlib import Path
from typing import Callable, Sequence
import warnings
import pygame

from .._utils import scale_surface
from .loaders import load_aseprite_json, load_gif


@dataclass
class AnimationClip:
    """Represents a named sequence of ``pygame.Surface`` frames with its playback rate and loop policy."""

    name: str
    frames: list[pygame.Surface]
    fps: float = 12.0
    loop: bool = True
    on_complete: Callable[[], None] | None = None
    return_to_default: bool = True
    max_cache_entries: int = 32
    frame_durations: Sequence[float] | None = None
    _total_duration: float = field(default=0.0, init=False, repr=False)
    _scaled_cache: OrderedDict[
        tuple[tuple[int, int] | None, bool, bool, bool], list[pygame.Surface]
    ] = field(
        default_factory=OrderedDict,
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        if not self.frames:
            raise ValueError(f"AnimationClip '{self.name}' requires at least 1 frame.")
        if self.frame_durations is not None:
            durs = tuple(max(1e-4, float(d)) for d in self.frame_durations)
            if len(durs) != len(self.frames):
                raise ValueError(
                    f"frame_durations length ({len(durs)}) must match frames length ({len(self.frames)})."
                )
            self.frame_durations = durs
            self._total_duration = sum(durs)

    def clear_cache(self) -> None:
        """Clear cached transformed frames for this clip."""
        self._scaled_cache.clear()

    def get_transformed_frames(
        self,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
        smooth: bool = True,
    ) -> list[pygame.Surface]:
        if scale is None and not flip_x and not flip_y:
            return self.frames

        norm_scale: tuple[int, int] | None = None
        if scale is not None:
            w, h = int(scale[0]), int(scale[1])
            if w <= 0 or h <= 0:
                raise ValueError(f"Scale dimensions must be positive, got ({w}, {h}).")
            norm_scale = (w, h)

        key = (norm_scale, bool(flip_x), bool(flip_y), bool(smooth))
        cached = self._scaled_cache.get(key)
        if cached is not None:
            self._scaled_cache.move_to_end(key)
            return cached

        transformed: list[pygame.Surface] = []
        for f in self.frames:
            surf = f
            if flip_x or flip_y:
                surf = pygame.transform.flip(surf, flip_x, flip_y)
            if norm_scale is not None and surf.get_size() != norm_scale:
                surf = scale_surface(surf, norm_scale, smooth=smooth)
            transformed.append(surf)

        if self.max_cache_entries > 0:
            self._scaled_cache[key] = transformed
            while len(self._scaled_cache) > self.max_cache_entries:
                self._scaled_cache.popitem(last=False)

        return transformed


class Animator:
    """Multi-state sprite animation controller (``idle``, ``thrust``, ``hit``, ``shield``, etc.)."""

    def __init__(self, default_state: str | None = None) -> None:
        self.clips: dict[str, AnimationClip] = {}
        if default_state is None:
            self.default_state = "idle"
            self.current_state = "idle"
            self._explicit_default = False
        else:
            self.default_state = str(default_state)
            self.current_state = str(default_state)
            self._explicit_default = True
        self.frame_index: int = 0
        self.elapsed: float = 0.0
        self.finished: bool = False

    def add_clip(
        self,
        name: str,
        frames: Sequence[pygame.Surface],
        fps: float = 12.0,
        loop: bool = True,
        on_complete: Callable[[], None] | None = None,
        return_to_default: bool = True,
        max_cache_entries: int = 32,
        frame_durations: Sequence[float] | None = None,
    ) -> Animator:
        frame_list = list(frames)
        if not frame_list:
            raise ValueError(f"AnimationClip '{name}' requires at least 1 frame.")
        self.clips[name] = AnimationClip(
            name=name,
            frames=frame_list,
            fps=max(1e-3, float(fps)),
            loop=bool(loop),
            on_complete=on_complete,
            return_to_default=bool(return_to_default),
            max_cache_entries=max(0, int(max_cache_entries)),
            frame_durations=frame_durations,
        )
        if len(self.clips) == 1 and not self._explicit_default:
            self.current_state = name
            self.default_state = name
        return self

    @classmethod
    def from_aseprite(
        cls,
        json_path: str | Path,
        *,
        image_path: str | Path | pygame.Surface | None = None,
        default_state: str | None = None,
        scale: tuple[int, int] | None = None,
        smooth: bool = True,
    ) -> Animator:
        """Build an ``Animator`` directly from an Aseprite JSON export and its spritesheet image."""
        data = load_aseprite_json(
            json_path,
            image_path=image_path,
            scale=scale,
            smooth=smooth,
        )
        anim = cls(default_state=default_state)
        if data.tags:
            for tag in data.tags.values():
                anim.add_clip(
                    tag.name,
                    tag.frames,
                    loop=tag.loop,
                    frame_durations=tag.durations,
                )
        else:
            anim.add_clip(
                default_state or "default",
                data.frames,
                loop=True,
                frame_durations=data.durations,
            )
        return anim

    @classmethod
    def from_gif(
        cls,
        gif_path: str | Path,
        *,
        state: str = "idle",
        loop: bool = True,
        scale: tuple[int, int] | None = None,
        smooth: bool = True,
    ) -> Animator:
        """Build an ``Animator`` from an animated GIF (requires optional ``pyforgefx[gif]`` extra)."""
        frames, durations = load_gif(gif_path, scale=scale, smooth=smooth)
        anim = cls(default_state=state)
        anim.add_clip(state, frames, loop=loop, frame_durations=durations)
        return anim

    def _resolve_clip(self) -> AnimationClip:
        clip = self.clips.get(self.current_state) or self.clips.get(self.default_state)
        if clip is None:
            if not self.clips:
                raise RuntimeError("Animator has no registered AnimationClips.")
            clip = next(iter(self.clips.values()))
        return clip

    def play(self, state: str, force_restart: bool = False) -> None:
        """Switch to ``state``. If already playing ``state`` and ``force_restart`` is False, continues smoothly."""
        if state not in self.clips:
            warnings.warn(
                f"Animator state '{state}' is not registered. Available states: {sorted(self.clips)}",
                UserWarning,
                stacklevel=2,
            )
            return
        if self.current_state != state or force_restart or self.finished:
            self.current_state = state
            self.frame_index = 0
            self.elapsed = 0.0
            self.finished = False

    def _complete_oneshot(self, clip: AnimationClip) -> None:
        self.frame_index = len(clip.frames) - 1
        self.elapsed = 0.0
        self.finished = True
        if clip.on_complete is not None:
            clip.on_complete()
        if (
            self.finished
            and clip.return_to_default
            and self.current_state != self.default_state
            and self.default_state in self.clips
        ):
            self.play(self.default_state, force_restart=True)

    def update(self, dt: float) -> pygame.Surface:
        """Advance the animation clock by ``dt`` seconds and return the active frame."""
        clip = self._resolve_clip()
        step = float(dt) if math.isfinite(dt) and dt > 0.0 else 0.0

        if not self.finished and step > 0.0 and (len(clip.frames) > 1 or not clip.loop):
            durs = clip.frame_durations
            if durs is not None:
                self.elapsed += step
                if clip.loop:
                    if clip._total_duration > 0.0 and self.elapsed >= clip._total_duration:
                        self.elapsed %= clip._total_duration
                    while self.elapsed >= durs[self.frame_index]:
                        self.elapsed -= durs[self.frame_index]
                        self.frame_index = (self.frame_index + 1) % len(clip.frames)
                else:
                    while self.elapsed >= durs[self.frame_index]:
                        self.elapsed -= durs[self.frame_index]
                        if self.frame_index + 1 >= len(clip.frames):
                            self._complete_oneshot(clip)
                            break
                        self.frame_index += 1
            else:
                self.elapsed += step
                frame_duration = 1.0 / clip.fps
                if self.elapsed >= frame_duration:
                    steps = int(self.elapsed // frame_duration)
                    self.elapsed -= steps * frame_duration
                    if clip.loop:
                        self.frame_index = (self.frame_index + steps) % len(clip.frames)
                    else:
                        next_idx = self.frame_index + steps
                        if next_idx >= len(clip.frames):
                            self._complete_oneshot(clip)
                        else:
                            self.frame_index = next_idx

        return self.get_frame()

    def get_frame(
        self,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
        smooth: bool = True,
    ) -> pygame.Surface:
        """Return the current active ``pygame.Surface`` frame, optionally scaled/flipped with caching."""
        clip = self._resolve_clip()
        frames = clip.get_transformed_frames(
            scale=scale,
            flip_x=flip_x,
            flip_y=flip_y,
            smooth=smooth,
        )
        idx = max(0, min(self.frame_index, len(frames) - 1))
        return frames[idx]
