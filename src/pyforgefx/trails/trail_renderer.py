"""Tapering, time-expiring motion trail renderer (``TrailRenderer``) for projectiles and characters."""

from __future__ import annotations

from collections import deque
import math
import pygame

from .._utils import clamp_rgb


class _UnsetType:
    """Internal sentinel distinguishing omitted arguments from ``None``."""


_UNSET = _UnsetType()


class TrailRenderer:
    """Renders a smooth, tapering, alpha-faded motion ribbon behind any moving ``(x, y)`` coordinate."""

    def __init__(
        self,
        max_points: int | None | _UnsetType = _UNSET,
        start_radius: float = 9.0,
        color: tuple[int, int, int] = (56, 189, 248),
        tail_color: tuple[int, int, int] | None = (99, 102, 241),
        *,
        lifetime: float | None = None,
        connected: bool = True,
        additive: bool = False,
    ) -> None:
        if isinstance(max_points, _UnsetType):
            cap = 256 if lifetime is not None else 16
        elif max_points is None:
            cap = 512
        else:
            cap = max(2, int(max_points))

        self.points: deque[tuple[float, float]] = deque(maxlen=cap)
        self._ages: deque[float] = deque(maxlen=cap)
        self.start_radius = max(1.0, float(start_radius))
        self.color = clamp_rgb(color)
        self.tail_color = clamp_rgb(tail_color) if tail_color is not None else self.color
        self.lifetime: float = 0.35 if lifetime is None else max(1e-3, float(lifetime))
        self._uses_lifetime: bool = lifetime is not None
        self.connected = bool(connected)
        self.additive = bool(additive)

    def clear(self) -> None:
        self.points.clear()
        self._ages.clear()

    def push(self, x: float, y: float) -> None:
        """Record the latest center position ``(x, y)`` of the tracked object."""
        self.points.append((float(x), float(y)))
        self._ages.append(0.0)

    def _sync_ages(self) -> None:
        """Keep ``_ages`` aligned with ``points`` if callers mutate ``points`` directly."""
        n = len(self.points)
        if len(self._ages) == n:
            return
        self._ages = deque([0.0] * n, maxlen=self.points.maxlen)

    def update(self, dt: float) -> None:
        """Advance trail point ages by ``dt`` seconds and expire points older than ``lifetime``."""
        self._uses_lifetime = True
        if not math.isfinite(dt) or dt <= 0.0:
            return
        self._sync_ages()
        if not self.points:
            return

        step = float(dt)
        kept_pts: deque[tuple[float, float]] = deque(maxlen=self.points.maxlen)
        kept_ages: deque[float] = deque(maxlen=self._ages.maxlen)
        for pt, age in zip(self.points, self._ages):
            new_age = age + step
            if new_age < self.lifetime:
                kept_pts.append(pt)
                kept_ages.append(new_age)
        self.points = kept_pts
        self._ages = kept_ages

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Draw the tapering trail onto ``surface``."""
        n = len(self.points)
        if n == 0:
            return
        if not self._uses_lifetime and n < 2:
            return

        self._sync_ages()
        ox, oy = int(offset[0]), int(offset[1])

        nodes: list[tuple[float, float, float, tuple[int, int, int, int]]] = []
        min_x = math.inf
        min_y = math.inf
        max_x = -math.inf
        max_y = -math.inf

        for idx, (pt, age) in enumerate(zip(self.points, self._ages)):
            if self._uses_lifetime:
                t = max(0.0, min(1.0, 1.0 - (age / self.lifetime)))
            else:
                t = (idx + 1) / n
            r_i = max(1.0, self.start_radius * t)
            alpha = int(145 * (t ** 1.6))
            if alpha <= 0:
                continue
            cr = int(self.tail_color[0] + (self.color[0] - self.tail_color[0]) * t)
            cg = int(self.tail_color[1] + (self.color[1] - self.tail_color[1]) * t)
            cb = int(self.tail_color[2] + (self.color[2] - self.tail_color[2]) * t)

            if self.additive:
                a_scale = alpha / 255.0
                rgba = (
                    int(cr * a_scale),
                    int(cg * a_scale),
                    int(cb * a_scale),
                    255,
                )
            else:
                rgba = (cr, cg, cb, alpha)

            sx = pt[0] + ox
            sy = pt[1] + oy
            if sx < min_x:
                min_x = sx
            if sy < min_y:
                min_y = sy
            if sx > max_x:
                max_x = sx
            if sy > max_y:
                max_y = sy
            nodes.append((sx, sy, r_i, rgba))

        if not nodes:
            return

        pad = math.ceil(self.start_radius) + 2
        bx = int(math.floor(min_x)) - pad
        by = int(math.floor(min_y)) - pad
        bw = int(math.ceil(max_x)) + pad - bx
        bh = int(math.ceil(max_y)) + pad - by
        clip = pygame.Rect(bx, by, max(1, bw), max(1, bh)).clip(surface.get_rect())
        if clip.w <= 0 or clip.h <= 0:
            return

        layer = pygame.Surface((clip.w, clip.h), pygame.SRCALPHA)
        cx, cy = clip.x, clip.y

        prev_lx = 0.0
        prev_ly = 0.0
        prev_r = 0.0
        for idx, (sx, sy, r_i, rgba) in enumerate(nodes):
            lx = sx - cx
            ly = sy - cy
            if self.connected and idx > 0:
                dx = lx - prev_lx
                dy = ly - prev_ly
                dist = math.hypot(dx, dy)
                if dist > 1e-4:
                    nx = -dy / dist
                    ny = dx / dist
                    quad = (
                        (prev_lx + nx * prev_r, prev_ly + ny * prev_r),
                        (prev_lx - nx * prev_r, prev_ly - ny * prev_r),
                        (lx - nx * r_i, ly - ny * r_i),
                        (lx + nx * r_i, ly + ny * r_i),
                    )
                    pygame.draw.polygon(layer, rgba, quad)

            pygame.draw.circle(layer, rgba, (int(round(lx)), int(round(ly))), max(1, int(round(r_i))))
            prev_lx = lx
            prev_ly = ly
            prev_r = r_i

        if self.additive:
            surface.blit(layer, clip.topleft, special_flags=pygame.BLEND_RGB_ADD)
        else:
            surface.blit(layer, clip.topleft)

    def update_and_draw(
        self,
        surface: pygame.Surface,
        dt: float,
        offset: tuple[int, int] = (0, 0),
    ) -> None:
        self.update(dt)
        self.draw(surface, offset=offset)
