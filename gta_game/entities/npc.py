"""
NPC and Cop entities for the GTA 2D top-down crime game.

Contains:
- NPC: Civilians with daily routines, flee/panic behavior, and loot drops.
- Cop / RegularCop / SWATCop / FBICop: Law enforcement with escalating
  effectiveness tied to the player's wanted level.
- PedestrianDirector: Manages spawning, crime heat, and police dispatch.
"""

from __future__ import annotations

import math
import random
from enum import Enum, auto
from typing import TYPE_CHECKING, Optional

from constants import (
    NPC_SPEED,
    NPC_RADIUS,
    NPC_FLEE_RANGE,
    POLICE_SIGHT_RANGE,
    POLICE_SHOOT_RANGE,
    POLICE_FIRE_RATE,
    POLICE_HEALTH,
    SWAT_HEALTH,
    FBI_HEALTH,
    WANTED_LEVELS,
    TILE_SIZE,
    WORLD_WIDTH,
    WORLD_HEIGHT,
)
from entities.entity import Entity
from entities.player import Bullet

if TYPE_CHECKING:
    from world.map_generator import MapGenerator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class NPCType(Enum):
    """Civilian pedestrian archetypes."""
    WORKER = auto()
    TOURIST = auto()
    GANGSTER = auto()
    MEDIC = auto()


class NPCState(Enum):
    """Behavioral states for civilian NPCs."""
    IDLE = auto()
    WANDER = auto()
    FLEE = auto()
    PANIC = auto()


class CopState(Enum):
    """Behavioral states for law enforcement."""
    PATROL = auto()
    INVESTIGATE = auto()
    CHASE = auto()
    SHOOT = auto()
    CALL_BACKUP = auto()


class CopRank(Enum):
    """Law enforcement tiers tied to wanted levels."""
    REGULAR = auto()
    SWAT = auto()
    FBI = auto()


# ---------------------------------------------------------------------------
# Lookup tables
# ---------------------------------------------------------------------------

# (body_color, accent_color) per NPC type
NPC_COLORS: dict[NPCType, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    NPCType.WORKER: ((80, 80, 160), (200, 200, 200)),
    NPCType.TOURIST: ((200, 160, 60), (255, 255, 255)),
    NPCType.GANGSTER: ((40, 40, 40), (180, 40, 40)),
    NPCType.MEDIC: ((240, 240, 240), (220, 50, 50)),
}

NPC_HEALTH: dict[NPCType, int] = {
    NPCType.WORKER: 30,
    NPCType.TOURIST: 25,
    NPCType.GANGSTER: 50,
    NPCType.MEDIC: 40,
}

# Loot table: (item_name, probability, min_qty, max_qty)
NPC_LOOT: dict[NPCType, list[tuple[str, float, int, int]]] = {
    NPCType.WORKER: [("money", 0.6, 5, 20)],
    NPCType.TOURIST: [("money", 0.8, 10, 50), ("ammo", 0.2, 1, 3)],
    NPCType.GANGSTER: [("money", 0.5, 15, 40), ("ammo", 0.4, 2, 5)],
    NPCType.MEDIC: [("health", 0.5, 10, 30), ("armor", 0.2, 5, 15)],
}

NPC_TYPE_SPEED: dict[NPCType, float] = {
    NPCType.WORKER: 1.0,
    NPCType.TOURIST: 0.8,
    NPCType.GANGSTER: 1.2,
    NPCType.MEDIC: 1.0,
}

# Cop rank -> health / fire_rate / accuracy / speed / sight / shoot / chase_mult
COP_PROFILES: dict[CopRank, dict[str, float]] = {
    CopRank.REGULAR: {
        "health": POLICE_HEALTH, "fire_rate": POLICE_FIRE_RATE,
        "accuracy": 0.55, "speed": NPC_SPEED * 1.1,
        "sight_range": POLICE_SIGHT_RANGE, "shoot_range": POLICE_SHOOT_RANGE,
        "chase_speed_mult": 1.0,
    },
    CopRank.SWAT: {
        "health": SWAT_HEALTH, "fire_rate": POLICE_FIRE_RATE * 0.6,
        "accuracy": 0.75, "speed": NPC_SPEED * 1.0,
        "sight_range": POLICE_SIGHT_RANGE * 1.2, "shoot_range": POLICE_SHOOT_RANGE * 1.3,
        "chase_speed_mult": 0.9,
    },
    CopRank.FBI: {
        "health": FBI_HEALTH, "fire_rate": POLICE_FIRE_RATE * 0.45,
        "accuracy": 0.92, "speed": NPC_SPEED * 1.15,
        "sight_range": POLICE_SIGHT_RANGE * 1.5, "shoot_range": POLICE_SHOOT_RANGE * 1.6,
        "chase_speed_mult": 1.05,
    },
}

COP_COLORS: dict[CopRank, tuple[int, int, int]] = {
    CopRank.REGULAR: (30, 30, 180),
    CopRank.SWAT: (20, 20, 20),
    CopRank.FBI: (10, 10, 60),
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _dist(x1: float, y1: float, x2: float, y2: float) -> float:
    return math.hypot(x1 - x2, y1 - y2)


def _clamp_to_world(x: float, y: float, margin: float) -> tuple[float, float]:
    return (
        max(margin, min(WORLD_WIDTH - margin, x)),
        max(margin, min(WORLD_HEIGHT - margin, y)),
    )


# ---------------------------------------------------------------------------
# NPC
# ---------------------------------------------------------------------------

class NPC(Entity):
    """A civilian pedestrian with daily routines and reactive behavior.

    Civilians wander between waypoints, flee from danger, and drop loot
    (money, ammo, health) when killed.
    """

    def __init__(
        self,
        x: float,
        y: float,
        npc_type: NPCType = NPCType.WORKER,
        routine_waypoints: Optional[list[tuple[float, float]]] = None,
    ) -> None:
        super().__init__(x, y, NPC_RADIUS)
        self.npc_type = npc_type
        self.state = NPCState.IDLE
        self.health = NPC_HEALTH[npc_type]
        self.max_health = NPC_HEALTH[npc_type]
        self.speed = NPC_SPEED * NPC_TYPE_SPEED[npc_type]
        self.direction = random.uniform(0, 2 * math.pi)
        self.routine_waypoints = routine_waypoints or []
        self._waypoint_idx = 0
        self._idle_timer = random.uniform(1.0, 4.0)
        self._wander_target: Optional[tuple[float, float]] = None
        self._flee_source: Optional[tuple[float, float]] = None
        self._flee_timer = 0.0
        self.body_color, self.accent_color = NPC_COLORS[npc_type]

    def distance_to_point(self, point: tuple[float, float]) -> float:
        return _dist(self.x, self.y, point[0], point[1])

    def _move_toward(self, tx: float, ty: float, game_map: MapGenerator, dt: float) -> None:
        angle = math.atan2(ty - self.y, tx - self.x)
        self.direction = angle
        s = self.speed * dt * 60
        self.move(math.cos(angle) * s, math.sin(angle) * s, game_map)

    def _wander(self, game_map: MapGenerator, dt: float) -> None:
        if self._wander_target is None or self.distance_to_point(self._wander_target) < TILE_SIZE * 0.5:
            a = random.uniform(0, 2 * math.pi)
            d = random.uniform(TILE_SIZE * 2, TILE_SIZE * 6)
            self._wander_target = _clamp_to_world(
                self.x + math.cos(a) * d, self.y + math.sin(a) * d, self.radius
            )
        self._move_toward(self._wander_target[0], self._wander_target[1], game_map, dt)

    def _follow_routine(self, game_map: MapGenerator, dt: float) -> None:
        if not self.routine_waypoints:
            self._wander(game_map, dt)
            return
        target = self.routine_waypoints[self._waypoint_idx]
        if self.distance_to_point(target) < TILE_SIZE * 0.5:
            self._waypoint_idx = (self._waypoint_idx + 1) % len(self.routine_waypoints)
            self.state = NPCState.IDLE
            self._idle_timer = random.uniform(2.0, 6.0)
        else:
            self._move_toward(target[0], target[1], game_map, dt)

    def _flee_from(self, source: tuple[float, float], game_map: MapGenerator, dt: float) -> None:
        angle = math.atan2(self.y - source[1], self.x - source[0])
        self.direction = angle
        s = self.speed * 1.6 * dt * 60
        self.move(math.cos(angle) * s, math.sin(angle) * s, game_map)

    def take_damage(self, amount: int) -> None:
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.alive = False

    def get_loot(self) -> list[dict[str, int]]:
        """Roll loot drops on death."""
        drops: list[dict[str, int]] = []
        for item_name, prob, qty_min, qty_max in NPC_LOOT.get(self.npc_type, []):
            if random.random() < prob:
                drops.append({item_name: random.randint(qty_min, qty_max)})
        return drops

    def on_danger_nearby(self, source: tuple[float, float], radius: float = NPC_FLEE_RANGE) -> bool:
        return self.distance_to_point(source) < radius

    def trigger_flee(self, source: tuple[float, float], duration: float = 3.0) -> None:
        """Force flee/panic mode. Gangsters sometimes stand their ground."""
        if self.npc_type == NPCType.GANGSTER and random.random() < 0.3:
            return
        self.state = NPCState.FLEE
        self._flee_source = source
        self._flee_timer = duration

    def update(self, dt: float, game_map: MapGenerator) -> None:
        if not self.alive:
            return
        if self.state == NPCState.IDLE:
            self._idle_timer -= dt
            if self._idle_timer <= 0:
                self.state = NPCState.WANDER
        elif self.state == NPCState.WANDER:
            if self.routine_waypoints:
                self._follow_routine(game_map, dt)
            else:
                self._wander(game_map, dt)
        elif self.state == NPCState.FLEE:
            if self._flee_source:
                self._flee_from(self._flee_source, game_map, dt)
            self._flee_timer -= dt
            if self._flee_timer <= 0:
                self.state = NPCState.PANIC
        elif self.state == NPCState.PANIC:
            if self._flee_source:
                self._flee_from(self._flee_source, game_map, dt)
            else:
                self._wander(game_map, dt)
            self._flee_timer -= dt
            if self._flee_timer <= 0:
                self.state = NPCState.WANDER

    def draw(self, surface, camera) -> None:
        import pygame
        sx, sy = camera.world_to_screen(self.x, self.y)
        r = int(self.radius)
        pygame.draw.circle(surface, self.body_color, (sx, sy), r)
        pygame.draw.circle(surface, (0, 0, 0), (sx, sy), r, 1)
        # Direction nose
        nx = sx + int(math.cos(self.direction) * r * 1.3)
        ny = sy + int(math.sin(self.direction) * r * 1.3)
        pygame.draw.circle(surface, self.accent_color, (nx, ny), max(2, r // 3))
        # Health bar (only if damaged)
        if self.health < self.max_health:
            bar_w = r * 2
            bar_h = 3
            bx = sx - bar_w // 2
            by = sy - r - 6
            pygame.draw.rect(surface, (60, 0, 0), (bx, by, bar_w, bar_h))
            pygame.draw.rect(surface, (200, 40, 40), (bx, by, int(bar_w * self.health / self.max_health), bar_h))


# ---------------------------------------------------------------------------
# Cop
# ---------------------------------------------------------------------------

class Cop(Entity):
    """Law enforcement with patrol, chase, and shoot behavior.

    Subclassed by RegularCop, SWATCop, FBICop for escalating difficulty.
    """

    def __init__(
        self,
        x: float,
        y: float,
        rank: CopRank = CopRank.REGULAR,
        patrol_waypoints: Optional[list[tuple[float, float]]] = None,
    ) -> None:
        super().__init__(x, y, NPC_RADIUS + 2)
        self.rank = rank
        self.state = CopState.PATROL
        p = COP_PROFILES[rank]
        self.health = int(p["health"])
        self.max_health = int(p["health"])
        self.fire_rate = p["fire_rate"]
        self.accuracy = p["accuracy"]
        self.speed = p["speed"]
        self.sight_range = p["sight_range"]
        self.shoot_range = p["shoot_range"]
        self.direction = 0.0
        self.color = COP_COLORS[rank]
        self.patrol_waypoints = patrol_waypoints or []
        self._patrol_idx = 0
        self._last_shot_time = 0.0
        self._target: Optional[Entity] = None
        self._backup_called = False
        self.radio_callout = ""
        self._radio_timer = 0.0

    def distance_to_point(self, point: tuple[float, float]) -> float:
        return _dist(self.x, self.y, point[0], point[1])

    def can_see(self, target: Entity) -> bool:
        """Check if target is within sight range and vision cone."""
        if self.distance_to(target) > self.sight_range:
            return False
        cone_half = math.radians(120 if self.rank == CopRank.FBI else 90) / 2
        diff = abs(math.atan2(
            math.sin(self.angle_to(target) - self.direction),
            math.cos(self.angle_to(target) - self.direction),
        ))
        return diff <= cone_half

    def detect_crime(self, player: Entity, crime_pos: tuple[float, float],
                     crime_radius: float = POLICE_SIGHT_RANGE) -> bool:
        return self.distance_to_point(crime_pos) < crime_radius

    def _shoot_at(self, target: Entity, current_time: float) -> Optional[Bullet]:
        if current_time - self._last_shot_time < self.fire_rate:
            return None
        self._last_shot_time = current_time
        dist = self.distance_to(target)
        dist_factor = max(0.3, 1.0 - (dist / self.shoot_range) * 0.5)
        effective_acc = self.accuracy * dist_factor
        spread = (1.0 - effective_acc) * 0.4
        angle = self.angle_to(target) + random.uniform(-spread, spread)
        bullet = Bullet(self.x, self.y, angle, shooter=self)
        bullet.speed = 10.0
        bullet.damage = 10 if self.rank == CopRank.REGULAR else (18 if self.rank == CopRank.SWAT else 25)
        bullet.color = (255, 255, 100)
        bullet.lifetime = 1.5
        return bullet

    def _chase(self, target: Entity, game_map: MapGenerator, dt: float) -> None:
        if self.distance_to(target) > self.radius * 2:
            self._move_toward(target.x, target.y, game_map, dt)
        self.direction = self.angle_to(target)

    def _move_toward(self, tx: float, ty: float, game_map: MapGenerator, dt: float) -> None:
        angle = math.atan2(ty - self.y, tx - self.x)
        self.direction = angle
        s = self.speed * dt * 60
        self.move(math.cos(angle) * s, math.sin(angle) * s, game_map)

    def _patrol_step(self, game_map: MapGenerator, dt: float) -> None:
        if not self.patrol_waypoints:
            if random.random() < 0.01:
                self.direction = random.uniform(0, 2 * math.pi)
            s = self.speed * 0.5 * dt * 60
            self.move(math.cos(self.direction) * s, math.sin(self.direction) * s, game_map)
            return
        target = self.patrol_waypoints[self._patrol_idx]
        if self.distance_to_point(target) < TILE_SIZE * 0.5:
            self._patrol_idx = (self._patrol_idx + 1) % len(self.patrol_waypoints)
        else:
            self._move_toward(target[0], target[1], game_map, dt)

    def call_backup(self) -> None:
        """Trigger radio callout and flag backup requested."""
        if not self._backup_called:
            self._backup_called = True
            self._radio_timer = 3.0
            callouts = [
                "Dispatch, suspect spotted!", "Backup requested, all units!",
                "Engaging suspect, need assistance!", "Officer in pursuit, requesting support!",
            ]
            if self.rank == CopRank.FBI:
                callouts = [
                    "FBI on site, tactical engagement.", "Hostile confirmed, moving to neutralize.",
                    "Federal authority, stand down civilians.",
                ]
            self.radio_callout = random.choice(callouts)

    def take_damage(self, amount: int) -> None:
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.alive = False

    def engage_target(self, target: Entity) -> None:
        """Switch to investigate/engage mode."""
        self._target = target
        self.state = CopState.CHASE if self.can_see(target) else CopState.INVESTIGATE

    def update(self, dt: float, game_map: MapGenerator,
               current_time: float = 0.0) -> Optional[Bullet]:
        """Tick AI. Returns a Bullet if the cop fired this frame."""
        if not self.alive:
            return None
        bullet: Optional[Bullet] = None
        if self._radio_timer > 0:
            self._radio_timer -= dt
            if self._radio_timer <= 0:
                self.radio_callout = ""

        if self.state == CopState.PATROL:
            self._patrol_step(game_map, dt)
        elif self.state == CopState.INVESTIGATE:
            if self._target and self._target.alive:
                if self.distance_to(self._target) < self.shoot_range and self.can_see(self._target):
                    self.state = CopState.SHOOT
                else:
                    self._move_toward(self._target.x, self._target.y, game_map, dt)
            else:
                self.state = CopState.PATROL
        elif self.state == CopState.CHASE:
            if self._target and self._target.alive:
                if self.distance_to(self._target) < self.shoot_range * 0.8 and self.can_see(self._target):
                    self.state = CopState.SHOOT
                else:
                    self._chase(self._target, game_map, dt)
                    if not self._backup_called and random.random() < 0.002:
                        self.call_backup()
            else:
                self.state = CopState.PATROL
        elif self.state == CopState.SHOOT:
            if self._target and self._target.alive and self.can_see(self._target):
                self.direction = self.angle_to(self._target)
                bullet = self._shoot_at(self._target, current_time)
                if self.distance_to(self._target) > self.shoot_range:
                    self.state = CopState.CHASE
            else:
                self.state = CopState.INVESTIGATE
        elif self.state == CopState.CALL_BACKUP:
            if self._target and self._target.alive:
                self.direction = self.angle_to(self._target)
                bullet = self._shoot_at(self._target, current_time)
            else:
                self.state = CopState.PATROL
                self._backup_called = False
        return bullet

    def draw(self, surface, camera) -> None:
        import pygame
        sx, sy = camera.world_to_screen(self.x, self.y)
        r = int(self.radius)
        pygame.draw.circle(surface, self.color, (sx, sy), r)
        pygame.draw.circle(surface, (255, 255, 255), (sx, sy), r, 2)
        # Badge (gold star)
        badge_r = max(3, r // 2)
        bx, by = sx, sy - r - badge_r - 2
        pygame.draw.circle(surface, (255, 215, 0), (bx, by), badge_r)
        pygame.draw.circle(surface, (0, 0, 0), (bx, by), badge_r, 1)
        # Gun barrel
        gx = sx + int(math.cos(self.direction) * r * 1.5)
        gy = sy + int(math.sin(self.direction) * r * 1.5)
        pygame.draw.line(surface, (100, 100, 100), (sx, sy), (gx, gy), 3)
        # Health bar
        if self.health < self.max_health:
            bar_w, bar_h = r * 2, 3
            bx, by = sx - bar_w // 2, sy + r + 4
            pygame.draw.rect(surface, (60, 0, 0), (bx, by, bar_w, bar_h))
            pygame.draw.rect(surface, (40, 180, 40), (bx, by, int(bar_w * self.health / self.max_health), bar_h))
        # Radio callout
        if self.radio_callout and self._radio_timer > 0:
            font = pygame.font.Font(None, 18)
            ts = font.render(self.radio_callout, True, (255, 255, 255))
            tr = ts.get_rect(center=(sx, sy - r - 18))
            bg = tr.inflate(4, 2)
            pygame.draw.rect(surface, (0, 0, 120), bg)
            surface.blit(ts, tr)


# ---------------------------------------------------------------------------
# Cop subclasses
# ---------------------------------------------------------------------------

class RegularCop(Cop):
    """Standard patrol officer, responds to low-level crimes."""
    def __init__(self, x: float, y: float,
                 patrol_waypoints: Optional[list[tuple[float, float]]] = None) -> None:
        super().__init__(x, y, CopRank.REGULAR, patrol_waypoints)


class SWATCop(Cop):
    """Heavy-armor SWAT officer with rifle, spawns at 4-5 wanted stars."""
    def __init__(self, x: float, y: float,
                 patrol_waypoints: Optional[list[tuple[float, float]]] = None) -> None:
        super().__init__(x, y, CopRank.SWAT, patrol_waypoints)
        self.color = (15, 15, 15)


class FBICop(Cop):
    """FBI agent with sniper-level accuracy, spawns at 5-6 wanted stars."""
    def __init__(self, x: float, y: float,
                 patrol_waypoints: Optional[list[tuple[float, float]]] = None) -> None:
        super().__init__(x, y, CopRank.FBI, patrol_waypoints)
        self.color = (5, 5, 40)


# ---------------------------------------------------------------------------
# PedestrianDirector
# ---------------------------------------------------------------------------

class PedestrianDirector:
    """Manages all NPCs and police in the world.

    Maintains a civilian budget, tracks global crime heat (affects response
    time), spawns police based on wanted level, and dispatches special units
    (SWAT van, FBI cars) at high heat.
    """

    def __init__(
        self,
        max_civilians: int = 40,
        max_police: int = 12,
        crime_heat_decay: float = 0.5,
    ) -> None:
        self.civilians: list[NPC] = []
        self.police: list[Cop] = []
        self.max_civilians = max_civilians
        self.max_police = max_police
        self.crime_heat = 0.0
        self.crime_heat_decay = crime_heat_decay
        self._time_since_response = 0.0
        self._response_cooldown = 2.0
        self._swat_dispatched = False
        self._fbi_dispatched = False

    def _random_pos(self) -> tuple[float, float]:
        m = TILE_SIZE * 2
        return (random.uniform(m, WORLD_WIDTH - m), random.uniform(m, WORLD_HEIGHT - m))

    def spawn_civilian(self, npc_type: Optional[NPCType] = None) -> NPC:
        if npc_type is None:
            npc_type = random.choice(list(NPCType))
        x, y = self._random_pos()
        npc = NPC(x, y, npc_type)
        self.civilians.append(npc)
        return npc

    def spawn_civilians(self, count: int) -> None:
        available = self.max_civilians - len(self.civilians)
        for _ in range(min(count, available)):
            self.spawn_civilian()

    def spawn_cop(
        self, x: float, y: float,
        rank: CopRank = CopRank.REGULAR,
        patrol_waypoints: Optional[list[tuple[float, float]]] = None,
    ) -> Cop:
        if rank == CopRank.SWAT:
            cop: Cop = SWATCop(x, y, patrol_waypoints)
        elif rank == CopRank.FBI:
            cop = FBICop(x, y, patrol_waypoints)
        else:
            cop = RegularCop(x, y, patrol_waypoints)
        self.police.append(cop)
        return cop

    def dispatch_police(self, count: int, crime_pos: tuple[float, float],
                        wanted_level: int) -> list[Cop]:
        """Spawn police near a crime scene based on wanted level."""
        spawned: list[Cop] = []
        for _ in range(count):
            a = random.uniform(0, 2 * math.pi)
            d = random.uniform(TILE_SIZE * 4, TILE_SIZE * 10)
            x, y = _clamp_to_world(
                crime_pos[0] + math.cos(a) * d,
                crime_pos[1] + math.sin(a) * d,
                TILE_SIZE,
            )
            rank = CopRank.REGULAR
            if wanted_level >= 5 and not self._fbi_dispatched:
                rank = CopRank.FBI
                self._fbi_dispatched = True
            elif wanted_level >= 4 and not self._swat_dispatched:
                rank = CopRank.SWAT
                self._swat_dispatched = True
            cop = self.spawn_cop(x, y, rank)
            cop.state = CopState.INVESTIGATE
            spawned.append(cop)
        return spawned

    def dispatch_swat_van(self, crime_pos: tuple[float, float]) -> list[Cop]:
        """Dispatch 4 SWAT officers around a crime scene."""
        spawned: list[Cop] = []
        for i in range(4):
            a = math.pi / 2 * i
            x, y = _clamp_to_world(
                crime_pos[0] + math.cos(a) * TILE_SIZE * 2,
                crime_pos[1] + math.sin(a) * TILE_SIZE * 2,
                TILE_SIZE,
            )
            spawned.append(self.spawn_cop(x, y, CopRank.SWAT))
        return spawned

    def dispatch_fbi_car(self, crime_pos: tuple[float, float]) -> list[Cop]:
        """Dispatch 2 FBI agents around a crime scene."""
        spawned: list[Cop] = []
        for i in range(2):
            x, y = _clamp_to_world(
                crime_pos[0] + (TILE_SIZE * 2 if i == 0 else -TILE_SIZE * 2),
                crime_pos[1],
                TILE_SIZE,
            )
            spawned.append(self.spawn_cop(x, y, CopRank.FBI))
        return spawned

    def add_crime_heat(self, amount: float) -> None:
        self.crime_heat = min(100.0, self.crime_heat + amount)

    def get_response_delay(self) -> float:
        """Seconds before police respond (0.5 - 5.0), lower at high heat."""
        heat_factor = self.crime_heat / 100.0
        return max(0.5, 5.0 * (1.0 - heat_factor))

    def update(
        self,
        dt: float,
        game_map: MapGenerator,
        current_time: float,
        player: Optional[Entity] = None,
    ) -> list[Bullet]:
        """Tick all NPCs/police. Returns bullets fired this frame."""
        bullets: list[Bullet] = []
        self.crime_heat = max(0.0, self.crime_heat - self.crime_heat_decay * dt)
        self._time_since_response += dt

        for npc in self.civilians:
            npc.update(dt, game_map)
        for cop in self.police:
            b = cop.update(dt, game_map, current_time)
            if b:
                bullets.append(b)

        self.civilians = [n for n in self.civilians if n.alive]
        self.police = [c for c in self.police if c.alive]

        if len(self.civilians) < self.max_civilians:
            self.spawn_civilians(min(2, self.max_civilians - len(self.civilians)))

        # Auto-dispatch based on wanted level
        if player is not None and hasattr(player, "wanted"):
            wl = player.wanted
            cfg = WANTED_LEVELS.get(wl.level, {"police": 0})
            target = cfg.get("police", 0)
            if len(self.police) < target and self._time_since_response >= self._response_cooldown:
                self._time_since_response = 0.0
                self.dispatch_police(target - len(self.police), (player.x, player.y), wl.level)
            if wl.level >= 4 and not self._swat_dispatched:
                self.dispatch_swat_van((player.x, player.y))
                self._swat_dispatched = True
            if wl.level >= 5 and not self._fbi_dispatched:
                self.dispatch_fbi_car((player.x, player.y))
                self._fbi_dispatched = True
            if wl.level < 4:
                self._swat_dispatched = False
            if wl.level < 5:
                self._fbi_dispatched = False
        return bullets

    def get_nearby_civilians(self, pos: tuple[float, float], radius: float) -> list[NPC]:
        return [n for n in self.civilians if n.distance_to_point(pos) < radius]

    def get_nearby_police(self, pos: tuple[float, float], radius: float) -> list[Cop]:
        return [c for c in self.police if c.distance_to_point(pos) < radius]

    def alert_civilians(self, danger_pos: tuple[float, float],
                        radius: float = NPC_FLEE_RANGE) -> None:
        for npc in self.civilians:
            if npc.on_danger_nearby(danger_pos, radius):
                npc.trigger_flee(danger_pos)

    def alert_police_to_crime(self, crime_pos: tuple[float, float], player: Entity) -> None:
        for cop in self.police:
            if cop.detect_crime(player, crime_pos, cop.sight_range):
                cop.engage_target(player)

    def draw(self, surface, camera) -> None:
        for npc in self.civilians:
            npc.draw(surface, camera)
        for cop in self.police:
            cop.draw(surface, camera)

    def reset(self) -> None:
        self.civilians.clear()
        self.police.clear()
        self.crime_heat = 0.0
        self._swat_dispatched = False
        self._fbi_dispatched = False
        self._time_since_response = 0.0
