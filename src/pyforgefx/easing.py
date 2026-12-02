"""Standard clamped ``[0.0, 1.0]`` easing curves and interpolation helpers."""

from __future__ import annotations

import math
from typing import Callable


def _clamp01(t: float) -> float:
    if not math.isfinite(t) or t <= 0.0:
        return 0.0
    if t >= 1.0:
        return 1.0
    return float(t)


def linear(t: float) -> float:
    return _clamp01(t)


def smoothstep(t: float) -> float:
    x = _clamp01(t)
    return x * x * (3.0 - 2.0 * x)


def lerp(a: float, b: float, t: float) -> float:
    """Linearly interpolate between ``a`` and ``b`` using clamped ``t``."""
    return a + (b - a) * _clamp01(t)


def ease_in_quad(t: float) -> float:
    x = _clamp01(t)
    return x * x


def ease_out_quad(t: float) -> float:
    x = _clamp01(t)
    return 1.0 - (1.0 - x) * (1.0 - x)


def ease_in_out_quad(t: float) -> float:
    x = _clamp01(t)
    if x < 0.5:
        return 2.0 * x * x
    return 1.0 - ((-2.0 * x + 2.0) ** 2) / 2.0


def ease_in_cubic(t: float) -> float:
    x = _clamp01(t)
    return x * x * x


def ease_out_cubic(t: float) -> float:
    x = _clamp01(t)
    return 1.0 - ((1.0 - x) ** 3)


def ease_in_out_cubic(t: float) -> float:
    x = _clamp01(t)
    if x < 0.5:
        return 4.0 * x * x * x
    return 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def ease_in_expo(t: float) -> float:
    x = _clamp01(t)
    if x == 0.0:
        return 0.0
    return 2.0 ** (10.0 * x - 10.0)


def ease_out_expo(t: float) -> float:
    x = _clamp01(t)
    if x == 1.0:
        return 1.0
    return 1.0 - (2.0 ** (-10.0 * x))


def ease_in_back(t: float) -> float:
    x = _clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return c3 * x * x * x - c1 * x * x


def ease_out_back(t: float) -> float:
    x = _clamp01(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def ease_out_elastic(t: float) -> float:
    x = _clamp01(t)
    if x == 0.0 or x == 1.0:
        return x
    c4 = (2.0 * math.pi) / 3.0
    return (2.0 ** (-10.0 * x)) * math.sin((x * 10.0 - 0.75) * c4) + 1.0


def ease_out_bounce(t: float) -> float:
    x = _clamp01(t)
    n1 = 7.5625
    d1 = 2.75
    if x < 1.0 / d1:
        return n1 * x * x
    if x < 2.0 / d1:
        x -= 1.5 / d1
        return n1 * x * x + 0.75
    if x < 2.5 / d1:
        x -= 2.25 / d1
        return n1 * x * x + 0.9375
    x -= 2.625 / d1
    return n1 * x * x + 0.984375


EASINGS: dict[str, Callable[[float], float]] = {
    "linear": linear,
    "smoothstep": smoothstep,
    "ease_in_quad": ease_in_quad,
    "ease_out_quad": ease_out_quad,
    "ease_in_out_quad": ease_in_out_quad,
    "ease_in_cubic": ease_in_cubic,
    "ease_out_cubic": ease_out_cubic,
    "ease_in_out_cubic": ease_in_out_cubic,
    "ease_in_expo": ease_in_expo,
    "ease_out_expo": ease_out_expo,
    "ease_in_back": ease_in_back,
    "ease_out_back": ease_out_back,
    "ease_out_elastic": ease_out_elastic,
    "ease_out_bounce": ease_out_bounce,
}


def resolve_easing(easing: str | Callable[[float], float]) -> Callable[[float], float]:
    """Resolve an easing name or callable into a clamped easing function."""
    if callable(easing):
        return easing
    key = str(easing).strip().lower()
    if key not in EASINGS:
        raise ValueError(
            f"Unknown easing '{easing}'. Available: {sorted(EASINGS)}."
        )
    return EASINGS[key]
