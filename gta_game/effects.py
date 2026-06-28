"""
effects.py - Particle and visual effects system for GTA 2D top-down game.

Provides a Particle class, a pooled ParticleSystem manager, a high-level
Effects class with game-specific effects (sparks, blood, explosions, etc.),
a FloatingText class for damage numbers / pickups / messages, and a simple
camera screen-shake helper.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import pygame

# ---------------------------------------------------------------------------
# Tunables
# ---------------------------------------------------------------------------

MAX_PARTICLES = 2000          # hard cap for the particle pool
GRAVITY_DEFAULT = 200.0       # px / s^2
DT_MAX = 1.0 / 30.0           # clamp huge frame spikes (tab-out, breakpoints)

# ---------------------------------------------------------------------------
# Particle
# ---------------------------------------------------------------------------

@dataclass
class Particle:
    """A single physics-driven visual particle.

    All fields are plain Python types so the pool can recycle them cheaply.
    """

    # State
    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    life: float = 0.0           # seconds remaining
    max_life: float = 1.0       # original lifetime (for fade ratio)
    size: float = 2.0           # current radius / half-width
    size_end: float = 0.0       # size at end of life (linear interp)
    color: Tuple[int, int, int] = (255, 255, 255)
    gravity: float = GRAVITY_DEFAULT
    drag: float = 0.0           # velocity damping per second (0 = none)
    fade: bool = True           # alpha fades as life decreases
    shape: str = "circle"       # "circle" | "square" | "line"
    active: bool = False        # pool flag - False means slot is free

    # -- lifecycle ---------------------------------------------------------

    def spawn(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        life: float,
        size: float = 2.0,
        size_end: float = 0.0,
        color: Tuple[int, int, int] = (255, 255, 255),
        gravity: float = GRAVITY_DEFAULT,
        drag: float = 0.0,
        fade: bool = True,
        shape: str = "circle",
    ) -> None:
        """Initialise / reset a particle from the pool."""
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.size = size
        self.size_end = size_end
        self.color = color
        self.gravity = gravity
        self.drag = drag
        self.fade = fade
        self.shape = shape
        self.active = True

    def update(self, dt: float) -> None:
        """Advance physics by *dt* seconds. Deactivates when life expires."""
        if not self.active:
            return

        self.life -= dt
        if self.life <= 0.0:
            self.active = False
            return

        # Gravity & drag
        self.vy += self.gravity * dt
        if self.drag > 0.0:
            damp = max(0.0, 1.0 - self.drag * dt)
            self.vx *= damp
            self.vy *= damp

        # Integrate
        self.x += self.vx * dt
        self.y += self.vy * dt

        # Size interpolation
        t = 1.0 - (self.life / self.max_life)   # 0 -> 1 over lifetime
        self.size = self.size + (self.size_end - self.size) * t

    def draw(self, surface: pygame.Surface, camera_offset: Tuple[float, float] = (0, 0)) -> None:
        """Render the particle onto *surface*, shifted by the camera."""
        if not self.active:
            return

        cx, cy = camera_offset
        sx = int(self.x - cx)
        sy = int(self.y - cy)

        # Skip if off-screen (small margin)
        if sx < -32 or sy < -32 or sx > surface.get_width() + 32 or sy > surface.get_height() + 32:
            return

        # Alpha fade
        alpha = 255
        if self.fade and self.max_life > 0:
            alpha = max(0, min(255, int(255 * (self.life / self.max_life))))

        r = max(1, int(self.size))
        color = (*self.color, alpha) if self.fade else (self.color, 255)

        if self.shape == "circle":
            if alpha < 255:
                # Need per-pixel alpha -> use a small surface
                s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, color, (r, r), r)
                surface.blit(s, (sx - r, sy - r))
            else:
                pygame.draw.circle(surface, self.color, (sx, sy), r)

        elif self.shape == "square":
            rect = pygame.Rect(sx - r, sy - r, r * 2, r * 2)
            if alpha < 255:
                s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                s.fill(color)
                surface.blit(s, rect.topleft)
            else:
                pygame.draw.rect(surface, self.color, rect)

        elif self.shape == "line":
            # Short streak in the direction of velocity
            ex = sx - int(self.vx * 0.02)
            ey = sy - int(self.vy * 0.02)
            if alpha < 255:
                s = pygame.Surface((abs(ex - sx) + 4, abs(ey - sy) + 4), pygame.SRCALPHA)
                pygame.draw.line(s, color, (sx - s.get_rect().x, sy - s.get_rect().y),
                                 (ex - s.get_rect().x, ey - s.get_rect().y), max(1, r))
                surface.blit(s, (sx - 2, sy - 2))
            else:
                pygame.draw.line(surface, self.color, (sx, sy), (ex, ey), max(1, r))


# ---------------------------------------------------------------------------
# ParticleSystem (pooled manager)
# ---------------------------------------------------------------------------

class ParticleSystem:
    """Fixed-capacity particle pool with O(1) acquire / release.

    Usage::

        ps = ParticleSystem()
        p = ps.emit(x, y, vx, vy, life=0.5, color=(255, 0, 0))
        ps.update(dt)
        ps.draw(screen, camera_offset)
    """

    def __init__(self, max_particles: int = MAX_PARTICLES) -> None:
        self._pool: List[Particle] = [Particle() for _ in range(max_particles)]
        self._active: List[Particle] = []

    # -- public API ---------------------------------------------------------

    def emit(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        life: float = 1.0,
        size: float = 2.0,
        size_end: float = 0.0,
        color: Tuple[int, int, int] = (255, 255, 255),
        gravity: float = GRAVITY_DEFAULT,
        drag: float = 0.0,
        fade: bool = True,
        shape: str = "circle",
    ) -> Optional[Particle]:
        """Spawn a single particle. Returns None if pool is exhausted."""
        p = self._acquire()
        if p is None:
            return None
        p.spawn(x, y, vx, vy, life, size, size_end, color, gravity, drag, fade, shape)
        self._active.append(p)
        return p

    def emit_burst(
        self,
        x: float,
        y: float,
        count: int,
        speed: float = 100.0,
        spread: math.tau = math.tau,
        base_angle: float = 0.0,
        life: float = 0.5,
        life_jitter: float = 0.0,
        size: float = 2.0,
        size_end: float = 0.0,
        color: Tuple[int, int, int] = (255, 255, 255),
        gravity: float = GRAVITY_DEFAULT,
        drag: float = 0.0,
        fade: bool = True,
        shape: str = "circle",
    ) -> int:
        """Emit *count* particles in a radial burst. Returns number actually spawned."""
        spawned = 0
        for _ in range(count):
            if spawned >= count:
                break
            angle = base_angle + random.uniform(-spread / 2, spread / 2)
            spd = speed * random.uniform(0.5, 1.0)
            l = life + random.uniform(-life_jitter, life_jitter) if life_jitter else life
            p = self.emit(
                x, y,
                math.cos(angle) * spd,
                math.sin(angle) * spd,
                life=max(0.05, l),
                size=size, size_end=size_end,
                color=color, gravity=gravity, drag=drag, fade=fade, shape=shape,
            )
            if p is not None:
                spawned += 1
        return spawned

    def update(self, dt: float) -> None:
        """Update all active particles; prune dead ones."""
        dt = min(dt, DT_MAX)
        still_active: List[Particle] = []
        for p in self._active:
            p.update(dt)
            if p.active:
                still_active.append(p)
            else:
                p.active = False   # reset flag for next spawn
        self._active = still_active

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        # Handle both Camera object and tuple offset
        if isinstance(camera, tuple):
            camera_offset = camera
        elif camera is not None:
            camera_offset = camera.get_offset()
        else:
            camera_offset = (0, 0)
        for p in self._active:
            p.draw(surface, camera_offset)

    def clear(self) -> None:
        for p in self._active:
            p.active = False
        self._active.clear()

    @property
    def count(self) -> int:
        return len(self._active)

    # -- internals ----------------------------------------------------------

    def _acquire(self) -> Optional[Particle]:
        for p in self._pool:
            if not p.active:
                return p
        return None


# ---------------------------------------------------------------------------
# Screen shake state (module-level singleton)
# ---------------------------------------------------------------------------

_shake_intensity: float = 0.0
_shake_duration: float = 0.0
_shake_elapsed: float = 0.0


def screen_shake(intensity: float, duration: float) -> None:
    """Trigger a camera shake. Call each frame: offset = get_shake_offset(dt)."""
    global _shake_intensity, _shake_duration, _shake_elapsed
    _shake_intensity = intensity
    _shake_duration = duration
    _shake_elapsed = 0.0


def get_shake_offset(dt: float) -> Tuple[float, float]:
    """Return a random (x, y) camera offset for this frame."""
    global _shake_intensity, _shake_duration, _shake_elapsed
    if _shake_duration <= 0.0:
        return 0.0, 0.0
    _shake_elapsed += dt
    t = _shake_elapsed / _shake_duration
    if t >= 1.0:
        _shake_duration = 0.0
        _shake_intensity = 0.0
        return 0.0, 0.0
    # Decay linearly
    current = _shake_intensity * (1.0 - t)
    return random.uniform(-current, current), random.uniform(-current, current)


# ---------------------------------------------------------------------------
# Effects - high-level helpers
# ---------------------------------------------------------------------------

class Effects:
    """One-stop shop for game-specific visual effects.

    Each method spawns particles through the underlying ParticleSystem.
    A single instance is expected to be owned by the game and updated/drawn
    every frame.
    """

    def __init__(self, max_particles: int = MAX_PARTICLES) -> None:
        self.particles = ParticleSystem(max_particles)

    # -- lifecycle ---------------------------------------------------------

    def update(self, dt: float) -> None:
        self.particles.update(dt)

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        self.particles.draw(surface, camera)

    def clear(self) -> None:
        self.particles.clear()

    # -- effects -----------------------------------------------------------

    def bullet_spark(self, x: float, y: float, angle: float) -> None:
        """Small yellow sparks when a bullet hits a wall."""
        count = random.randint(4, 8)
        for _ in range(count):
            a = angle + random.uniform(-0.6, 0.6)
            spd = random.uniform(80, 220)
            self.particles.emit(
                x, y,
                math.cos(a) * spd,
                math.sin(a) * spd,
                life=random.uniform(0.15, 0.35),
                size=random.uniform(1.0, 2.5),
                size_end=0.0,
                color=(255, random.randint(200, 240), random.randint(50, 120)),
                gravity=120.0,
                drag=3.0,
                fade=True,
                shape="circle",
            )

    def blood_splat(self, x: float, y: float) -> None:
        """Red particles when a pedestrian is shot."""
        count = random.randint(10, 18)
        for _ in range(count):
            a = random.uniform(0, math.tau)
            spd = random.uniform(40, 180)
            r = random.randint(150, 255)
            self.particles.emit(
                x, y,
                math.cos(a) * spd,
                math.sin(a) * spd,
                life=random.uniform(0.4, 0.9),
                size=random.uniform(1.5, 3.5),
                size_end=0.5,
                color=(r, random.randint(0, 40), random.randint(0, 30)),
                gravity=260.0,
                drag=2.0,
                fade=True,
                shape="circle",
            )

    def explosion(self, x: float, y: float, size: float = 1.0) -> None:
        """Fire / smoke explosion for grenades, RPGs, car explosions.

        *size* scales particle count and speed (1.0 = grenade-ish).
        """
        # Fire core
        fire_count = int(30 * size)
        for _ in range(fire_count):
            a = random.uniform(0, math.tau)
            spd = random.uniform(60, 260) * size
            r = random.randint(200, 255)
            g = random.randint(80, 180)
            self.particles.emit(
                x, y,
                math.cos(a) * spd,
                math.sin(a) * spd,
                life=random.uniform(0.3, 0.7),
                size=random.uniform(4, 10) * size,
                size_end=random.uniform(1, 3) * size,
                color=(r, g, 0),
                gravity=-40.0,       # fire rises
                drag=1.5,
                fade=True,
                shape="circle",
            )
        # Smoke
        smoke_count = int(18 * size)
        for _ in range(smoke_count):
            a = random.uniform(0, math.tau)
            spd = random.uniform(30, 120) * size
            grey = random.randint(60, 110)
            self.particles.emit(
                x, y,
                math.cos(a) * spd,
                math.sin(a) * spd,
                life=random.uniform(0.8, 1.6),
                size=random.uniform(6, 14) * size,
                size_end=random.uniform(10, 22) * size,
                color=(grey, grey, grey),
                gravity=-20.0,
                drag=0.8,
                fade=True,
                shape="circle",
            )
        # Bright flash
        self.particles.emit(
            x, y, 0, 0,
            life=0.12,
            size=30 * size,
            size_end=0,
            color=(255, 240, 180),
            gravity=0, drag=0, fade=True, shape="circle",
        )

    def muzzle_flash(self, x: float, y: float, angle: float) -> None:
        """Bright flash when shooting."""
        # Core flash
        self.particles.emit(
            x, y, 0, 0,
            life=0.06,
            size=6.0,
            size_end=0,
            color=(255, 240, 160),
            gravity=0, drag=0, fade=True, shape="circle",
        )
        # Streak in the firing direction
        for _ in range(3):
            spd = random.uniform(120, 260)
            self.particles.emit(
                x, y,
                math.cos(angle) * spd,
                math.sin(angle) * spd,
                life=random.uniform(0.05, 0.12),
                size=random.uniform(1.5, 3.0),
                size_end=0,
                color=(255, random.randint(200, 240), random.randint(100, 180)),
                gravity=0, drag=4.0, fade=True, shape="line",
            )

    def tire_smoke(self, x: float, y: float) -> None:
        """White smoke when a car drifts."""
        for _ in range(2):
            grey = random.randint(190, 230)
            self.particles.emit(
                x + random.uniform(-4, 4),
                y + random.uniform(-4, 4),
                random.uniform(-20, 20),
                random.uniform(-20, 20),
                life=random.uniform(0.6, 1.2),
                size=random.uniform(3, 6),
                size_end=random.uniform(8, 14),
                color=(grey, grey, grey),
                gravity=-10.0,
                drag=1.0,
                fade=True,
                shape="circle",
            )

    def debris(self, x: float, y: float) -> None:
        """Small debris particles when a car crashes."""
        count = random.randint(8, 14)
        for _ in range(count):
            a = random.uniform(0, math.tau)
            spd = random.uniform(60, 240)
            grey = random.randint(80, 160)
            self.particles.emit(
                x, y,
                math.cos(a) * spd,
                math.sin(a) * spd,
                life=random.uniform(0.4, 0.9),
                size=random.uniform(1.5, 3.5),
                size_end=0.5,
                color=(grey, grey, grey),
                gravity=320.0,
                drag=2.0,
                fade=True,
                shape="square",
            )

    def water_splash(self, x: float, y: float) -> None:
        """When something hits water."""
        count = random.randint(8, 14)
        for _ in range(count):
            a = random.uniform(-math.pi, 0.0)   # upward hemisphere
            spd = random.uniform(60, 200)
            b = random.randint(170, 230)
            self.particles.emit(
                x, y,
                math.cos(a) * spd,
                math.sin(a) * spd,
                life=random.uniform(0.3, 0.6),
                size=random.uniform(1.5, 3.0),
                size_end=0.0,
                color=(random.randint(120, 170), b, 255),
                gravity=360.0,
                drag=1.0,
                fade=True,
                shape="circle",
            )

    def fire(self, x: float, y: float) -> None:
        """Continuous fire particles for burning objects / bodies."""
        for _ in range(3):
            r = random.randint(200, 255)
            g = random.randint(60, 160)
            self.particles.emit(
                x + random.uniform(-3, 3),
                y + random.uniform(-3, 3),
                random.uniform(-15, 15),
                random.uniform(-40, -10),
                life=random.uniform(0.3, 0.6),
                size=random.uniform(3, 6),
                size_end=random.uniform(1, 2),
                color=(r, g, 0),
                gravity=-60.0,
                drag=1.0,
                fade=True,
                shape="circle",
            )

    def hit_marker(self, x: float, y: float) -> None:
        """Red X when the player hits an enemy."""
        # Four short line particles forming an X
        for dx, dy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
            for _ in range(3):
                spd = random.uniform(40, 90)
                self.particles.emit(
                    x, y,
                    dx * spd * random.uniform(0.5, 1.0),
                    dy * spd * random.uniform(0.5, 1.0),
                    life=random.uniform(0.15, 0.3),
                    size=random.uniform(1.0, 2.0),
                    size_end=0,
                    color=(255, 40, 40),
                    gravity=0, drag=4.0, fade=True, shape="line",
                )

    def pickup_glow(self, x: float, y: float, color: Tuple[int, int, int]) -> None:
        """Floating glow for collectible pickups."""
        for _ in range(2):
            c = tuple(min(255, max(0, v + random.randint(-20, 20))) for v in color)
            self.particles.emit(
                x + random.uniform(-6, 6),
                y + random.uniform(-6, 6),
                random.uniform(-8, 8),
                random.uniform(-15, -5),
                life=random.uniform(0.5, 0.9),
                size=random.uniform(2, 4),
                size_end=0,
                color=c,
                gravity=-15.0,
                drag=1.0,
                fade=True,
                shape="circle",
            )

    def wanted_star_glow(self, screen_rect: pygame.Rect) -> None:
        """Glow effect around HUD wanted stars when a new level is reached.

        Spawns a handful of bright yellow/white particles near the top-right
        of the screen (where HUD stars typically live).
        """
        cx = screen_rect.right - 40
        cy = screen_rect.top + 20
        for _ in range(12):
            a = random.uniform(0, math.tau)
            dist = random.uniform(10, 40)
            px = cx + math.cos(a) * dist
            py = cy + math.sin(a) * dist
            self.particles.emit(
                px, py,
                random.uniform(-10, 10),
                random.uniform(-10, 10),
                life=random.uniform(0.4, 0.8),
                size=random.uniform(2, 5),
                size_end=0,
                color=(255, random.randint(220, 255), random.randint(80, 160)),
                gravity=0, drag=2.0, fade=True, shape="circle",
            )

    def car_headlight_beam(
        self,
        x: float,
        y: float,
        angle: float,
        length: float = 180.0,
        color: Tuple[int, int, int] = (255, 255, 220),
    ) -> None:
        """Headlight cone for vehicles at night.

        Emits a triangle of faint particles in front of the car.
        """
        half_angle = 0.25   # ~14 degrees each side
        count = 10
        for _ in range(count):
            a = angle + random.uniform(-half_angle, half_angle)
            dist = random.uniform(0.3, 1.0) * length
            spd = random.uniform(5, 15)
            c = tuple(min(255, v + random.randint(-15, 15)) for v in color)
            self.particles.emit(
                x, y,
                math.cos(a) * spd,
                math.sin(a) * spd,
                life=random.uniform(0.25, 0.5),
                size=random.uniform(2, 4),
                size_end=0,
                color=c,
                gravity=0, drag=2.0, fade=True, shape="circle",
            )


# ---------------------------------------------------------------------------
# FloatingText
# ---------------------------------------------------------------------------

@dataclass
class _FloatingTextInstance:
    text: str
    x: float
    y: float
    vy: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    outline_color: Tuple[int, int, int] = (0, 0, 0)
    font: Optional[pygame.font.Font] = None
    active: bool = True


class FloatingText:
    """Manages floating text overlays: damage numbers, money, busted, etc.

    Each instance rises (or moves) and fades out over its lifetime.
    """

    def __init__(self, x=None, y=None, text=None, color=None, lifetime=None,
                 font: Optional[pygame.font.Font] = None, max_items: int = 64) -> None:
        self._items: List[_FloatingTextInstance] = []
        self._font = font or pygame.font.SysFont("arial", 16, bold=True)
        self._max = max_items
        self.alive = True  # Backward compatibility
        # Backward-compatible: allow FloatingText(x, y, text, color, lifetime)
        if x is not None and y is not None and text is not None:
            self.spawn(
                text=text,
                x=x, y=y,
                color=color or (255, 255, 255),
                vy=-60.0,
                life=lifetime or 1.0,
            )

    def update(self, dt: float) -> None:
        """Update all floating texts (backward compat)."""
        # Update items and remove dead ones
        for item in self._items:
            item.life -= dt / 1000.0
            item.y += item.vy * (dt / 1000.0)
            item.vy *= 1.0 - 1.5 * (dt / 1000.0)
        self._items = [i for i in self._items if i.life > 0]
        if not self._items:
            self.alive = False

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        """Draw all floating texts (backward compat)."""
        if isinstance(camera, tuple):
            cx, cy = camera
        elif camera is not None:
            cx, cy = camera.get_offset()
        else:
            cx, cy = 0, 0
        for item in self._items:
            if item.life <= 0:
                continue
            alpha = max(0, min(255, int(255 * (item.life / item.max_life))))
            txt_surf = item.font.render(item.text, True, item.color)
            if alpha < 255:
                txt_surf.set_alpha(alpha)
            rect = txt_surf.get_rect(center=(int(item.x - cx), int(item.y - cy)))
            surface.blit(txt_surf, rect)

    # -- public API ---------------------------------------------------------

    def spawn(
        self,
        text: str,
        x: float,
        y: float,
        color: Tuple[int, int, int] = (255, 255, 255),
        vy: float = -60.0,
        life: float = 1.0,
        outline: bool = True,
    ) -> None:
        """Add a new floating text at world position (*x*, *y*)."""
        if len(self._items) >= self._max:
            # Recycle oldest
            self._items.pop(0)
        self._items.append(_FloatingTextInstance(
            text=text,
            x=x,
            y=y,
            vy=vy,
            life=life,
            max_life=life,
            color=color,
            outline_color=(0, 0, 0) if outline else (0, 0, 0),
            font=self._font,
            active=True,
        ))

    # -- Convenience helpers -----------------------------------------------

    def damage(self, x: float, y: float, amount: int, crit: bool = False) -> None:
        color = (255, 80, 80) if crit else (255, 220, 80)
        txt = self._font.render(str(amount), True, color)
        size = 1.4 if crit else 1.0
        self.spawn(
            text=f"{amount}",
            x=x, y=y,
            color=color,
            vy=-80.0 if crit else -60.0,
            life=0.9 if crit else 0.7,
        )

    def money(self, x: float, y: float, amount: int = 500) -> None:
        self.spawn(
            text=f"+${amount}",
            x=x, y=y,
            color=(80, 255, 80),
            vy=-70.0,
            life=1.2,
        )

    def busted(self, x: float, y: float) -> None:
        self.spawn(
            text="Busted!",
            x=x, y=y,
            color=(255, 60, 60),
            vy=-50.0,
            life=2.0,
        )

    def wasted(self, x: float, y: float) -> None:
        self.spawn(
            text="Wasted!",
            x=x, y=y,
            color=(255, 60, 60),
            vy=-50.0,
            life=2.0,
        )

    def mission_update(self, x: float, y: float, msg: str) -> None:
        self.spawn(
            text=msg,
            x=x, y=y,
            color=(200, 200, 255),
            vy=-40.0,
            life=3.0,
        )

    # -- update / draw -----------------------------------------------------

    def update(self, dt: float) -> None:
        dt = min(dt, DT_MAX)
        alive: List[_FloatingTextInstance] = []
        for it in self._items:
            it.life -= dt
            if it.life <= 0:
                continue
            it.y += it.vy * dt
            it.vy *= 1.0 - 1.5 * dt   # slow down
            alive.append(it)
        self._items = alive

    def draw(self, surface: pygame.Surface, camera=None) -> None:
        if isinstance(camera, tuple):
            cx, cy = camera
        elif camera is not None:
            cx, cy = camera.get_offset()
        else:
            cx, cy = 0, 0
        for it in self._items:
            alpha = max(0, min(255, int(255 * (it.life / it.max_life))))
            txt_surf = self._font.render(it.text, True, it.color)
            if alpha < 255:
                txt_surf.set_alpha(alpha)
            rect = txt_surf.get_rect(center=(int(it.x - cx), int(it.y - cy)))
            surface.blit(txt_surf, rect)

    def clear(self) -> None:
        self._items.clear()
