# ✨ PyForgeFX — Modular 2D SpriteSheet Animation, Procedural FX, Game Feel & Particle Engine for Pygame

[![CI](https://github.com/Drakonosinc/PyForgeFX/actions/workflows/ci.yml/badge.svg)](https://github.com/Drakonosinc/PyForgeFX/actions/workflows/ci.yml)
[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-4B32C3?logo=read-the-docs&logoColor=white)](https://deepwiki.com/Drakonosinc/PyForgeFX)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame--CE-2D_Graphics-00B4AB)
![License](https://img.shields.io/badge/License-MIT-green)

**PyForgeFX** (`pyforgefx`) is a lightweight, pure-Pygame **2D Animation, Procedural SpriteSheet Generation, Particle System, Motion Trail, Game Feel, and Camera Effects library** built on top of `pygame-ce` / `pygame`.

Every component accepts standard Pygame primitives (`pygame.Surface`, `(x, y)` coordinates, `dt: float`) with **zero coupling** to any specific game loop, scene graph, or base class.

---

## 📦 Installation

```bash
pip install pyforgefx
```

For optional animated GIF loading (`load_gif` / `Animator.from_gif`):

```bash
pip install "pyforgefx[gif]"
```

PyForgeFX installs `pygame-ce>=2.4.0` automatically (both `pygame-ce` and classic `pygame` import under the `pygame` namespace). Requires **Python 3.10+**.

---

## 🚀 Key Features

| Module | Classes / Helpers | Description |
| :--- | :--- | :--- |
| **`pyforgefx.fx`** | `FX` | Optional one-line juice orchestrator (`fx.explosion(x, y)`, `fx.hit(x, y)`, `fx.update_and_draw(screen, dt)`) exposing all standalone controllers (`fx.particles`, `fx.shake`, `fx.hitstop`, `fx.zoom`, etc.). |
| **`pyforgefx.sprites`** | `SpriteSheet`, `RowMetadata`, `Animator`, `AnimationClip`, `SpriteFXGenerator`, `load_aseprite_json`, `load_gif` | Slice sheets, run multi-state animations with variable frame durations, generate procedural FX strips, or load Aseprite JSON tags and animated GIFs. |
| **`pyforgefx.particles`** | `ParticleEmitter`, `ForceField`, `ShockwaveManager` | Radial, directional, and continuous rate emission (`sparks`, `explosion`, `thruster`, `goal`, `smoke`, `fire`, `dust`, `magic`, `pickup`), additive glow blending, force fields (`wind`, `gravity`, `attract`, `repel`, `vortex`), and shockwaves. |
| **`pyforgefx.trails`** | `TrailRenderer` | Smooth, connected, tapering, time-expiring motion ribbon with optional additive glow. |
| **`pyforgefx.feel`** | `HitStop`, `SpriteFlash`, `flash_surface`, `SquashStretch` | Frame-freeze impact pause, alpha-preserving white/color hit flashes, and area-preserving spring squash-and-stretch. |
| **`pyforgefx.camera`** | `ScreenShake`, `ScreenFlash`, `CameraZoom`, `StarfieldParallax` | Framerate-independent camera trauma shake, full-screen impact flash, smooth zoom/pulses, and alpha-twinkling parallax starfield. |
| **`pyforgefx.easing`** | `EASINGS`, `lerp`, `resolve_easing`, standard curves | Clamped `[0, 1]` quad, cubic, expo, back, elastic, bounce, and smoothstep curves. |

---

## ⚡ Quick Usage Example (Drop-in into any Pygame script)

```python
import math
import pygame
from pyforgefx import (
    FX,
    Animator,
    SpriteFXGenerator,
    StarfieldParallax,
)

pygame.init()
screen = pygame.display.set_mode((800, 600))
clock = pygame.time.Clock()

# 1. Create a base sprite (or load any PNG / Aseprite JSON) and generate animated strips
ship = pygame.Surface((32, 32), pygame.SRCALPHA)
pygame.draw.polygon(ship, (80, 180, 255), [(16, 2), (28, 28), (16, 22), (4, 28)])

idle_sheet = SpriteFXGenerator.generate_bobbing_strip(ship, num_frames=8)
hit_sheet = SpriteFXGenerator.generate_shield_hit_strip(ship, num_frames=6)

animator = (
    Animator(default_state="idle")
    .add_clip("idle", idle_sheet.slice_strip(), fps=10, loop=True)
    .add_clip("hit", hit_sheet.slice_strip(), fps=18, loop=False)
)

# 2. Initialize standalone FX controllers (or use FX() as a one-line facade)
parallax = StarfieldParallax(800, 600, num_stars=60)
fx = FX()

t = 0.0
running = True
while running:
    dt = clock.tick(60) / 1000.0
    t += dt
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            animator.play("hit")
            fx.explosion(400, 300)  # particles + shockwave + shake + flash + zoom pulse

    bx = 400 + math.cos(t * 2.5) * 180
    by = 300 + math.sin(t * 5.0) * 90

    screen.fill((12, 16, 28))
    ox, oy = fx.update(dt)
    parallax.update_and_draw(screen, dt, offset=(ox, oy))
    fx.trail("ship", bx, by, additive=True)
    fx.thruster(bx, by, dt)
    fx.draw(screen)

    frame = animator.update(dt)
    screen.blit(frame, frame.get_rect(center=(400 + ox, 300 + oy)))
    pygame.display.flip()

pygame.quit()
```

---

## 🎮 Interactive Demo Gallery & Benchmarks

```bash
python examples/demo_gallery.py
python benchmarks/benchmark.py
```

Additional per-module scripts are available in `examples/` (`example_fx_facade.py`, `example_game_feel.py`, `example_particles.py`, `example_trails.py`, `example_camera.py`, `example_sprites.py`).

---

## 🧪 Running Tests

```bash
pip install -e .
python -m unittest discover -s tests -v
```
