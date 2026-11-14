"""Velocity-reactive tapering motion trail renderer (`TrailRenderer`) for projectiles and characters."""

from __future__ import annotations

from collections import deque
import pygame


class TrailRenderer:
    """Renders a smooth, tapering, alpha-faded motion ribbon behind any moving `(x, y)` coordinate."""

    def __init__(
        self,
        max_points: int = 16,
        start_radius: float = 9.0,
        color: tuple[int, int, int] = (56, 189, 248),
        tail_color: tuple[int, int, int] | None = (99, 102, 241),
    ) -> None:
        self.points: deque[tuple[float, float]] = deque(maxlen=max(2, int(max_points)))
        self.start_radius = max(1.0, float(start_radius))
        self.color = color
        self.tail_color = tail_color if tail_color is not None else color

    def clear(self) -> None:
        self.points.clear()

    def push(self, x: float, y: float) -> None:
        """Record the latest center position `(x, y)` of the tracked object."""
        self.points.append((float(x), float(y)))

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Draw the tapering trail onto `surface`."""
        n = len(self.points)
        if n < 2:
            return
        ox, oy = int(offset[0]), int(offset[1])
        for idx, (px, py) in enumerate(self.points):
            t = (idx + 1) / n
            radius = max(1, int(round(self.start_radius * t * 0.85)))
            alpha = int(145 * (t ** 1.6))
            r = int(self.tail_color[0] + (self.color[0] - self.tail_color[0]) * t)
            g = int(self.tail_color[1] + (self.color[1] - self.tail_color[1]) * t)
            b = int(self.tail_color[2] + (self.color[2] - self.tail_color[2]) * t)

            diam = radius * 2 + 2
            node_surf = pygame.Surface((diam, diam), pygame.SRCALPHA)
            pygame.draw.circle(node_surf, (r, g, b, alpha), (diam // 2, diam // 2), radius)
            surface.blit(node_surf, (int(round(px)) + ox - diam // 2, int(round(py)) + oy - diam // 2))
