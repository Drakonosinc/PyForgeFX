"""PyForgeFX: Modular 2D SpriteSheet Animation, Procedural Frame Generation, Particles, Motion Trails, and Camera Effects library for Pygame."""

from .camera import ScreenShake, StarNode, StarfieldParallax
from .particles import Particle, ParticleEmitter, ShockwaveManager, ShockwaveRing
from .sprites import AnimationClip, Animator, SpriteFXGenerator, SpriteSheet
from .trails import TrailRenderer

__version__ = "1.0.0"
__author__ = "Drakonosinc"

__all__ = [
    "__version__",
    "AnimationClip",
    "Animator",
    "Particle",
    "ParticleEmitter",
    "ScreenShake",
    "ShockwaveManager",
    "ShockwaveRing",
    "SpriteFXGenerator",
    "SpriteSheet",
    "StarNode",
    "StarfieldParallax",
    "TrailRenderer",
]
