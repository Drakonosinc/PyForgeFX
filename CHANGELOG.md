# Changelog

All notable changes to PyForgeFX are documented in this file.

## [1.2.0] - 2026-12-02

### Added
- **One-Line `FX` Facade (`pyforgefx.fx`)**
  - Added optional per-instance `FX` orchestrator (`explosion`, `hit`, `sparks`, `pickup`, `goal`, `smoke`, `fire`, `dust`, `magic`, `thruster`, `trail`, `update`, `draw`, `update_and_draw`, `clear`) exposing all underlying controllers (`fx.particles`, `fx.shockwaves`, `fx.shake`, `fx.screen_flash`, `fx.hitstop`, `fx.zoom`, `fx.trails`).
- **More Particle Presets, Forces & Additive Glow (`pyforgefx.particles`, `pyforgefx.trails`)**
  - Added 5 built-in presets: `smoke`, `fire`, `dust`, `magic`, and `pickup`.
  - Added `ForceField` (`wind`, `gravity`, `attract`, `repel`, `vortex`) attachable via `ParticleEmitter.add_force()` or passed per-frame to `update(..., forces=...)`.
  - Added premultiplied `additive: bool = False` glow rendering (`BLEND_RGB_ADD`) to `ParticleEmitter`, `ShockwaveManager`, and `TrailRenderer`.
- **Game Feel Toolkit (`pyforgefx.feel`, `pyforgefx.camera`, `pyforgefx.easing`)**
  - Added `HitStop` for freeze-frames and slow-motion time scaling with exact sub-frame remainders.
  - Added `flash_surface` and `SpriteFlash` for alpha-preserving white or colored damage flashes.
  - Added `SquashStretch` for area-preserving spring-damped motion scaling (`impact`, `jump`, `land`).
  - Added `ScreenFlash` and `CameraZoom` (smooth zoom interpolation and transient zoom pulses).
  - Added `pyforgefx.easing` (`EASINGS`, `lerp`, `resolve_easing`, quad/cubic/expo/back/elastic/bounce/smoothstep curves).
- **Aseprite JSON, Variable Frame Durations & Optional GIF Loader (`pyforgefx.sprites`)**
  - Added per-frame `frame_durations` support on `AnimationClip` and `Animator.add_clip()`.
  - Added `load_aseprite_json()` and `Animator.from_aseprite()` supporting both hash and array Aseprite JSON exports, frame tags, `forward` / `reverse` / `pingpong` / `pingpong_reverse` directions, `repeat`, and exact per-frame durations.
  - Added `load_gif()` and `Animator.from_gif()` backed by the optional `pyforgefx[gif]` (`Pillow>=10.0.0`) extra.
- **Demos & Benchmarks**
  - Added interactive `examples/demo_gallery.py`, 6 focused per-module examples under `examples/`, and `benchmarks/benchmark.py`.

---

## [1.1.0] - 2026-12-02

### Packaging & Typing
- Set `requires-python = ">=3.10"` (matches `@dataclass(slots=True)` usage).
- Removed the `python_version >= '3.12'` marker from `pygame-ce>=2.4.0` so Pygame installs on all supported Python versions.
- Removed unused `Pillow` and `numpy` runtime dependencies.
- Added PEP 561 `py.typed` marker and `Typing :: Typed` classifier.
- Adopted PEP 639 SPDX license metadata (`license = "MIT"`, `license-files = ["LICENSE.md"]`) with `setuptools>=77.0`.
- Updated development status classifier to `4 - Beta` and single-sourced `__version__` in `pyforgefx._version`.
- Added GitHub Actions CI matrix across Linux/Windows and Python 3.10–3.14 testing the built wheel directly.
- Updated `README.md` with installation instructions and a self-contained runnable example.

### Fixed
- **Animator (`pyforgefx.sprites.animator`)**
  - Added `return_to_default: bool = True` to `AnimationClip` and `Animator.add_clip()` so non-looping clips (e.g. death animations) can stay on their final frame.
  - Prevented `Animator.update()` from overwriting a clip transition triggered inside `on_complete`.
  - Preserved an explicit `default_state` passed to `Animator(default_state=...)` instead of overwriting it with the first added clip.
  - Allowed single-frame non-looping clips to count down `1 / fps`, finish, fire `on_complete`, and optionally return to default.
  - Replaced the unbounded `AnimationClip._scaled_cache` dict with a bounded LRU `OrderedDict` (`max_cache_entries=32` + `clear_cache()`).
  - Fixed `flip_x`/`flip_y` without `scale` so frames keep their own dimensions instead of stretching to frame 0.
  - Added `UserWarning` when `Animator.play()` is called with an unregistered state.
  - Replaced the per-frame `while` loop in `update()` with `O(1)` division and guarded against non-finite/negative `dt`.
  - Added optional `smooth: bool = True` to `get_frame()` and `get_transformed_frames()`.

- **SpriteSheet & Generator (`pyforgefx.sprites`)**
  - Added `RowMetadata` so multi-row sheets built via `build_multi_row_sheet()` and strips from `SpriteFXGenerator` remember exact per-row `(frame_width, frame_height, num_frames, y_offset)`, fixing mismatched slicing on uneven strips.
  - Added `UserWarning` diagnostics on out-of-bounds `get_frame()`, missing `total_rows` / out-of-range rows, mismatched `num_frames`, and non-divisible dimensions; raised `ValueError` on non-positive frame/grid dimensions.
  - Added `smooth: bool = True` to `SpriteSheet` and `SpriteFXGenerator` methods for crisp nearest-neighbor pixel art scaling/rotation.
  - Fixed `SpriteFXGenerator.generate_shield_hit_strip()` to composite shield layers onto `SRCALPHA` surfaces instead of replacing sprite pixels, and to evaluate frame progress at `(i + 0.5) / n` so `num_frames=2` is visible on both frames.
  - Fixed `SpriteFXGenerator.generate_thruster_strip()` to scale flame length and padding proportionally without clipping, and added full directional support (`top`, `bottom`, `left`, `right`, `vertical`, `horizontal`, `both`, `all`) with validation.
  - Fixed `SpriteFXGenerator.generate_bobbing_strip()` halo radius/padding so glow circles never clip at peak vertical displacement.
  - Added `fit_diagonal: bool = False` to `generate_rotation_strip()` and `frame_size: tuple[int, int] | None = None` across all generators.
  - Converted 8-bit/paletted surfaces to 32-bit `SRCALPHA` prior to `smoothscale` (`ensure_32bit`).

- **Particles & Shockwaves (`pyforgefx.particles`)**
  - Fixed `ParticleEmitter.update()` drag to be framerate-independent (`drag ** (dt * 60.0)`) and freeze when `dt <= 0` or non-finite.
  - Added directional `angle_deg` / `spread_deg`, optional `count`, `color`, `secondary_color`, `gravity`, `drag`, `glow` overrides to `emit_preset()`, and `UserWarning` on unknown preset names.
  - Added `emit_rate()` for framerate-independent continuous particle emission.
  - Added `drag` and `glow` optional parameters to `emit_burst()`, fixed wraparound `angle_range_deg` (e.g. `(350, 10)`), and stopped mixing default orange when a custom `color` is passed.
  - Added bounded surface caching (`max_cache_size`, `clear_cache()`), off-screen culling, and `fblits`/`blits` batch rendering to both `ParticleEmitter` and `ShockwaveManager`.

- **Trails (`pyforgefx.trails`)**
  - Added time-based expiration via `TrailRenderer.update(dt)`, `update_and_draw(surface, dt, offset)`, and `lifetime: float | None = None`.
  - Connected consecutive trail points with tapered polygon quads (`connected: bool = True`) and composited onto a single clipped `SRCALPHA` layer so stationary/slow points do not compound alpha.
  - Removed the undocumented `0.85` radius multiplier on `start_radius` and corrected inaccurate docstrings.

- **Camera (`pyforgefx.camera`)**
  - Fixed `ScreenShake.trigger()` to compare against `current_intensity` so weak hits never resurrect nearly finished strong shakes or shorten remaining duration.
  - Fixed `ScreenShake.update(0)` to freeze at the last offset instead of jittering when paused, and replaced per-call RNG sampling with framerate-independent continuous 1D value noise.
  - Fixed `StarfieldParallax.draw()` to modulate star alpha on cached `SRCALPHA` surfaces instead of darkening RGB channels.
  - Fixed `StarfieldParallax.resize()` to clamp before comparing dimensions and rescale existing star coordinates proportionally instead of regenerating the field.
  - Split `StarfieldParallax.update()` and `draw()` alongside `update_and_draw()`, and switched star rendering to batch blitting.

### Visual & Behavioral Notes
- **Particles (`P3`, `P5`)**: 1 px and `glow=False` particles now fade smoothly via alpha blending instead of snapping opaque; `emit_burst(color=...)` uses only the supplied `color` unless `secondary_color` is also specified.
- **Trails (`T3`, `T4`, `T5`)**: Trails now draw connected tapered ribbons at full `start_radius` without dark/opaque circle overlap when moving slowly.
- **Starfield (`C4`)**: Twinkling modulates alpha rather than RGB brightness, preventing dark speckles on bright backgrounds.
- **Procedural Strips (`G1`, `G3`, `G6`, `G8`)**: Shield hits blend cleanly over sprites, 2-frame shields pulse visibly on both frames, and thruster/bobbing margins expand to avoid clipping plumes or glow halos.
