"""State-machine animation controller (`Animator` & `AnimationClip`) for 2D Pygame sprites."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Sequence
import pygame


@dataclass
class AnimationClip:
    """Represents a named sequence of `pygame.Surface` frames with its playback rate and loop policy."""

    name: str
    frames: list[pygame.Surface]
    fps: float = 12.0
    loop: bool = True
    on_complete: Callable[[], None] | None = None
    _scaled_cache: dict[tuple[int, int, bool, bool], list[pygame.Surface]] = field(
        default_factory=dict,
        init=False,
        repr=False,
    )

    def get_transformed_frames(
        self,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
    ) -> list[pygame.Surface]:
        if scale is None and not flip_x and not flip_y:
            return self.frames
        w = int(scale[0]) if scale is not None else self.frames[0].get_width()
        h = int(scale[1]) if scale is not None else self.frames[0].get_height()
        key = (w, h, bool(flip_x), bool(flip_y))
        if key not in self._scaled_cache:
            transformed: list[pygame.Surface] = []
            for f in self.frames:
                surf = f
                if flip_x or flip_y:
                    surf = pygame.transform.flip(surf, flip_x, flip_y)
                if (surf.get_width(), surf.get_height()) != (w, h):
                    surf = pygame.transform.smoothscale(surf, (w, h))
                transformed.append(surf)
            self._scaled_cache[key] = transformed
        return self._scaled_cache[key]


class Animator:
    """Multi-state sprite animation controller (`idle`, `thrust`, `hit`, `shield`, etc.)."""

    def __init__(self, default_state: str = "idle") -> None:
        self.clips: dict[str, AnimationClip] = {}
        self.current_state: str = default_state
        self.default_state: str = default_state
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
    ) -> Animator:
        frame_list = list(frames)
        if not frame_list:
            raise ValueError(f"AnimationClip '{name}' requires at least 1 frame.")
        self.clips[name] = AnimationClip(
            name=name,
            frames=frame_list,
            fps=max(0.5, float(fps)),
            loop=bool(loop),
            on_complete=on_complete,
        )
        if len(self.clips) == 1:
            self.current_state = name
            self.default_state = name
        return self

    def play(self, state: str, force_restart: bool = False) -> None:
        """Switch to `state`. If already playing `state` and `force_restart` is False, continues smoothly."""
        if state not in self.clips:
            return
        if self.current_state != state or force_restart or self.finished:
            self.current_state = state
            self.frame_index = 0
            self.elapsed = 0.0
            self.finished = False

    def update(self, dt: float) -> pygame.Surface:
        """Advance the animation clock by `dt` seconds and return the active frame."""
        clip = self.clips.get(self.current_state) or self.clips.get(self.default_state)
        if clip is None:
            raise RuntimeError("Animator has no registered AnimationClips.")

        if not self.finished and len(clip.frames) > 1:
            self.elapsed += max(0.0, float(dt))
            frame_duration = 1.0 / clip.fps
            while self.elapsed >= frame_duration:
                self.elapsed -= frame_duration
                self.frame_index += 1
                if self.frame_index >= len(clip.frames):
                    if clip.loop:
                        self.frame_index = 0
                    else:
                        self.frame_index = len(clip.frames) - 1
                        self.finished = True
                        if clip.on_complete is not None:
                            clip.on_complete()
                        # Automatically return to default_state after one-shot clip finishes
                        if self.current_state != self.default_state and self.default_state in self.clips:
                            self.play(self.default_state, force_restart=True)
                        break

        return self.get_frame()

    def get_frame(
        self,
        scale: tuple[int, int] | None = None,
        flip_x: bool = False,
        flip_y: bool = False,
    ) -> pygame.Surface:
        """Return the current active `pygame.Surface` frame, optionally scaled/flipped with caching."""
        clip = self.clips.get(self.current_state) or self.clips.get(self.default_state)
        if clip is None:
            raise RuntimeError("Animator has no registered AnimationClips.")
        frames = clip.get_transformed_frames(scale=scale, flip_x=flip_x, flip_y=flip_y)
        idx = max(0, min(self.frame_index, len(frames) - 1))
        return frames[idx]
