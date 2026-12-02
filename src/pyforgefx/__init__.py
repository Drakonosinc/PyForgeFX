"""PyForgeFX: Modular 2D SpriteSheet Animation, Procedural Frame Generation, Particles, Motion Trails, Game Feel, and Camera Effects library for Pygame."""

from ._version import __version__
from .camera import CameraZoom, ScreenFlash, ScreenShake, StarNode, StarfieldParallax
from .easing import (
    EASINGS,
    ease_in_back,
    ease_in_cubic,
    ease_in_expo,
    ease_in_out_cubic,
    ease_in_out_quad,
    ease_in_quad,
    ease_out_back,
    ease_out_bounce,
    ease_out_cubic,
    ease_out_elastic,
    ease_out_expo,
    ease_out_quad,
    lerp,
    linear,
    resolve_easing,
    smoothstep,
)
from .feel import HitStop, SpriteFlash, SquashStretch, flash_surface
from .fx import FX
from .particles import ForceField, Particle, ParticleEmitter, ShockwaveManager, ShockwaveRing
from .sprites import (
    AnimationClip,
    Animator,
    AsepriteData,
    AsepriteTag,
    RowMetadata,
    SpriteFXGenerator,
    SpriteSheet,
    load_aseprite_json,
    load_gif,
)
from .trails import TrailRenderer

__author__ = "Drakonosinc"

__all__ = [
    "__version__",
    "AnimationClip",
    "Animator",
    "AsepriteData",
    "AsepriteTag",
    "CameraZoom",
    "EASINGS",
    "FX",
    "ForceField",
    "HitStop",
    "Particle",
    "ParticleEmitter",
    "RowMetadata",
    "ScreenFlash",
    "ScreenShake",
    "ShockwaveManager",
    "ShockwaveRing",
    "SpriteFXGenerator",
    "SpriteFlash",
    "SpriteSheet",
    "SquashStretch",
    "StarNode",
    "StarfieldParallax",
    "TrailRenderer",
    "ease_in_back",
    "ease_in_cubic",
    "ease_in_expo",
    "ease_in_out_cubic",
    "ease_in_out_quad",
    "ease_in_quad",
    "ease_out_back",
    "ease_out_bounce",
    "ease_out_cubic",
    "ease_out_elastic",
    "ease_out_expo",
    "ease_out_quad",
    "flash_surface",
    "lerp",
    "linear",
    "load_aseprite_json",
    "load_gif",
    "resolve_easing",
    "smoothstep",
]
