# ✨ PyForgeFX — Modular 2D SpriteSheet Animation, Procedural FX & Particle Engine for Pygame

[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-4B32C3?logo=read-the-docs&logoColor=white)](https://deepwiki.com/Drakonosinc/PyForgeFX)
![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame--CE-2D_Graphics-00B4AB)
![License](https://img.shields.io/badge/License-MIT-green)

**PyForgeFX** (`pyforgefx`) is a lightweight, 100% framework-agnostic **2D Animation, Procedural SpriteSheet Generation, Particle System, Motion Trail, and Camera Effects library** built on top of `pygame` / `pygame-ce`.

Every component accepts standard Pygame primitives (`pygame.Surface`, `(x, y)` coordinates, `dt: float`) with **zero coupling** to any specific game loop or project structure.

---

## 🚀 Key Features

| Module | Classes | Description |
| :--- | :--- | :--- |
| **`pyforgefx.sprites`** | `SpriteSheet`, `Animator`, `AnimationClip`, `SpriteFXGenerator` | Slice any spritesheet into frames, manage multi-state animations (`idle`, `thrust`, `hit`, `shield`), or procedurally generate animated spritesheets from a single static PNG. |
| **`pyforgefx.particles`** | `ParticleEmitter`, `ShockwaveManager` | Emit radial or directional particle bursts (`sparks`, `explosion`, `thruster`, `goal`) and expanding alpha-faded shockwave rings. |
| **`pyforgefx.trails`** | `TrailRenderer` | Smooth, tapering, color-interpolated motion ribbon behind fast-moving projectiles or characters. |
| **`pyforgefx.camera`** | `ScreenShake`, `StarfieldParallax` | Damped trauma camera shake `(offset_x, offset_y)` and multi-depth twinkling parallax starfield. |

---

## ⚡ Quick Usage Example (Drop-in into any Pygame script)

```python
import pygame
from pyforgefx import (
    Animator,
    ParticleEmitter,
    ScreenShake,
    ShockwaveManager,
    SpriteFXGenerator,
    TrailRenderer,
)

# 1. Turn any static sprite into an animated multi-state Animator
idle_sheet = SpriteFXGenerator.generate_bobbing_strip("spaceship.png", num_frames=8)
thrust_sheet = SpriteFXGenerator.generate_thruster_strip("spaceship.png", num_frames=8)
hit_sheet = SpriteFXGenerator.generate_shield_hit_strip("spaceship.png", num_frames=6)

animator = (
    Animator(default_state="idle")
    .add_clip("idle", idle_sheet.slice_strip(8), fps=10, loop=True)
    .add_clip("thrust", thrust_sheet.slice_strip(8), fps=16, loop=True)
    .add_clip("hit", hit_sheet.slice_strip(6), fps=18, loop=False)
)

# 2. Initialize standalone FX controllers
particles = ParticleEmitter()
shockwaves = ShockwaveManager()
trail = TrailRenderer(max_points=18, start_radius=10.0)
shake = ScreenShake()

# Inside your game loop (dt in seconds):
frame_surface = animator.update(dt)
ox, oy = shake.update(dt)
trail.push(ball_x, ball_y)
trail.draw(screen, offset=(ox, oy))
particles.update_and_draw(screen, dt, offset=(ox, oy))
shockwaves.update_and_draw(screen, dt, offset=(ox, oy))
```

---

## 🧪 Running Tests

```bash
python -m unittest discover -s tests -v
```
