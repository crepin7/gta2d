"""
Player entity with weapons, inventory, and stats.
"""

import math
import pygame
from typing import List, Dict, Optional
from constants import (
    PLAYER_SPEED, PLAYER_SPRINT_MULT, PLAYER_MAX_HEALTH, PLAYER_MAX_ARMOR,
    PLAYER_RADIUS, PLAYER_START_MONEY, PLAYER_RESPAWN_TIME,
    WEAPONS, PICKUP_TYPES, WANTED_LEVELS, FPS, WORLD_WIDTH, WORLD_HEIGHT
)
from entities.entity import Entity


class PlayerStats:
    """Player statistics tracking."""

    def __init__(self):
        self.kills = 0
        self.deaths = 0
        self.police_killed = 0
        self.civilians_killed = 0
        self.vehicles_destroyed = 0
        self.shots_fired = 0
        self.shots_hit = 0
        self.distance_traveled = 0.0
        self.money_earned = 0
        self.money_spent = 0
        self.missions_completed = 0
        self.time_played = 0.0
        self.pickups_collected = 0
        self.max_wanted_level = 0

    def add_kill(self, is_police=False):
        self.kills += 1
        if is_police:
            self.police_killed += 1
        else:
            self.civilians_killed += 1

    def add_shot(self, hit=False):
        self.shots_fired += 1
        if hit:
            self.shots_hit += 1

    @property
    def accuracy(self):
        if self.shots_fired == 0:
            return 0.0
        return self.shots_hit / self.shots_fired


class PlayerInventory:
    """Player inventory with weapons and items."""

    def __init__(self):
        self.weapons = ["fists"]
        self.current_weapon_idx = 0
        self.ammo = {"fists": float('inf')}
        self.money = PLAYER_START_MONEY
        self.armor = 0
        self.health = PLAYER_MAX_HEALTH
        self.max_health = PLAYER_MAX_HEALTH
        self.items = {}

    def add_weapon(self, weapon_id: str) -> bool:
        """Add weapon to inventory if not already owned."""
        if weapon_id not in WEAPONS or weapon_id in self.weapons:
            return False
        self.weapons.append(weapon_id)
        w = WEAPONS[weapon_id]
        self.ammo[weapon_id] = w["ammo"]
        return True

    def next_weapon(self):
        """Switch to next weapon."""
        if len(self.weapons) > 1:
            self.current_weapon_idx = (self.current_weapon_idx + 1) % len(self.weapons)

    def previous_weapon(self):
        """Switch to previous weapon."""
        if len(self.weapons) > 1:
            self.current_weapon_idx = (self.current_weapon_idx - 1) % len(self.weapons)

    def set_weapon(self, idx: int):
        """Set current weapon by index."""
        if 0 <= idx < len(self.weapons):
            self.current_weapon_idx = idx

    @property
    def current_weapon(self) -> str:
        return self.weapons[self.current_weapon_idx]

    def has_weapon(self, weapon_id: str) -> bool:
        return weapon_id in self.weapons

    def get_ammo(self, weapon_id: Optional[str] = None) -> int:
        wid = weapon_id or self.current_weapon
        return self.ammo.get(wid, 0)

    def use_ammo(self, weapon_id: Optional[str] = None) -> bool:
        wid = weapon_id or self.current_weapon
        if self.ammo.get(wid, 0) > 0:
            self.ammo[wid] -= 1
            return True
        return False

    def add_ammo(self, weapon_id: str, amount: int):
        if weapon_id in self.ammo:
            self.ammo[weapon_id] = min(WEAPONS[weapon_id]["ammo"], self.ammo[weapon_id] + amount)


class WantedLevel:
    """Manages player's wanted level."""

    def __init__(self):
        self.level = 0
        self.points = 0
        self.last_crime_time = 0
        self.last_increase_time = 0
        self.star_timer = 0

    def add_points(self, points: int, current_time: int):
        """Add wanted points."""
        self.points += points
        self.last_crime_time = current_time

        # Check for level up
        sorted_levels = sorted(WANTED_LEVELS.items(), key=lambda x: x[1]["threshold"])
        for level, data in sorted_levels:
            if self.points >= data["threshold"] and level > self.level:
                self.level = level
                self.last_increase_time = current_time
                self.star_timer = 3000
                return True
        return False

    def update(self, current_time: int):
        """Update wanted level."""
        self.star_timer = max(0, self.star_timer - 16)

        # Decay wanted level over time
        if self.level > 0 and current_time - self.last_crime_time > WANTED_LEVELS[self.level]["respawn"]:
            self.level = max(0, self.level - 1)
            self.points = 0
            self.last_crime_time = current_time

        # Decay points slowly
        if self.points > 0 and current_time - self.last_crime_time > 60000:
            self.points = max(0, self.points - 10)

    def add_wanted(self, level: int = 1, current_time: int = 0):
        """Directly add wanted level."""
        self.level = min(6, self.level + level)
        self.points = WANTED_LEVELS.get(self.level, {"threshold": 0})["threshold"]
        self.last_crime_time = current_time
        self.last_increase_time = current_time
        self.star_timer = 3000


class Player(Entity):
    """Player character."""

    def __init__(self, x: float, y: float):
        super().__init__(x, y, PLAYER_RADIUS)
        self.stats = PlayerStats()
        self.inventory = PlayerInventory()
        self.wanted = WantedLevel()

        # State
        self.direction = 0.0  # Facing direction (radians)
        self.moving = False
        self.sprinting = False
        self.in_vehicle = False
        self.vehicle: Optional['Vehicle'] = None
        self.last_shot_time = 0
        self.invuln_timer = 0

        # Input state
        self.move_dx = 0.0
        self.move_dy = 0.0

    @property
    def health(self):
        return self.inventory.health

    @health.setter
    def health(self, value):
        self.inventory.health = min(self.inventory.max_health, max(0, value))

    @property
    def money(self):
        return self.inventory.money

    @money.setter
    def money(self, value):
        self.inventory.money = max(0, value)

    @property
    def armor(self):
        return self.inventory.armor

    @armor.setter
    def armor(self, value):
        self.inventory.armor = min(PLAYER_MAX_ARMOR, max(0, value))

    def take_damage(self, amount: float, ignore_armor: bool = False):
        """Apply damage to player."""
        if self.invuln_timer > 0:
            return

        if not ignore_armor and self.armor > 0:
            armor_dmg = min(self.armor, amount * 0.66)
            self.armor -= armor_dmg
            amount -= armor_dmg

        self.health -= amount
        if self.health <= 0:
            self.d = True
            self.stats.deaths += 1
            if self.vehicle:
                try:
                    self.vehicle.exit_vehicle()
                except:
                    pass

    def heal(self, amount: float):
        self.health = min(self.inventory.max_health, self.health + amount)

    def heal_armor(self, amount: float):
        self.armor = min(PLAYER_MAX_ARMOR, self.armor + amount)

    def give_money(self, amount: int):
        self.money += amount
        if amount > 0:
            self.stats.money_earned += amount
        else:
            self.stats.money_spent -= amount

    def shoot(self, target_x: float, target_y: float, current_time: int) -> List['Bullet']:
        """Shoot current weapon."""
        if self.in_vehicle or not self.alive:
            return []

        weapon_id = self.inventory.current_weapon
        weapon = WEAPONS[weapon_id]

        # Check cooldown
        if current_time - self.last_shot_time < weapon["rate"]:
            return []

        # Check ammo
        if weapon_id != "fists" and not self.inventory.use_ammo(weapon_id):
            return []

        self.last_shot_time = current_time
        self.stats.add_shot()

        angle = math.atan2(target_y - self.y, target_x - self.x)
        bullets = []

        for _ in range(weapon["projectiles"]):
            spread = random.uniform(-weapon["spread"], weapon["spread"])
            bullets.append(Bullet(self.x + math.cos(angle) * 15,
                                  self.y + math.sin(angle) * 15,
                                  angle + spread, weapon, self))

        return bullets

    def update(self, dt: float, game_map, current_time: int):
        """Update player state."""
        if not self.alive:
            return

        self.invuln_timer = max(0, self.invuln_timer - 16)

        if self.vehicle:
            return

        # Movement
        speed = PLAYER_SPEED
        if self.sprinting:
            speed *= PLAYER_SPRINT_MULT

        if self.move_dx != 0 or self.move_dy != 0:
            self.move(self.move_dx * speed, self.move_dy * speed, game_map)
            self.stats.distance_traveled += speed
            self.moving = True
        else:
            self.moving = False

        # Update wanted
        self.wanted.update(current_time)

    def enter_vehicle(self, vehicle: 'Vehicle') -> bool:
        """Enter a vehicle."""
        if vehicle and not self.in_vehicle and len(vehicle.passengers) < vehicle.max_seats:
            self.vehicle = vehicle
            self.in_vehicle = True
            vehicle.driver = self
            vehicle.passengers.append(self)
            self.x = vehicle.x
            self.y = vehicle.y
            return True
        return False

    def exit_vehicle(self):
        """Exit current vehicle."""
        if self.vehicle and self.in_vehicle:
            self.vehicle.driver = None
            if self in self.vehicle.passengers:
                self.vehicle.passengers.remove(self)
            # Place next to vehicle
            self.x = self.vehicle.x + 30
            self.y = self.vehicle.y
            self.vehicle = None
            self.in_vehicle = False

    def respawn(self, spawn_point):
        """Player respawn after death."""
        self.alive = True
        self.health = PLAYER_MAX_HEALTH
        self.armor = 0
        self.x, self.y = spawn_point
        self.invuln_timer = 3000
        self.wanted.level = 0
        self.wanted.points = 0
        if self.vehicle:
            self.exit_vehicle()

    def draw(self, surface, camera):
        """Draw player."""
        if not self.alive:
            return

        sx, sy = camera.world_to_screen(self.x, self.y)
        zoom = camera.zoom

        # Invulnerability flicker
        if self.invuln_timer > 0 and int(self.invuln_timer / 100) % 2 == 0:
            return

        # Body
        body_color = (60, 140, 220)
        pygame.draw.circle(surface, body_color, (int(sx), int(sy)), int(self.radius * zoom))
        pygame.draw.circle(surface, (40, 100, 180), (int(sx), int(sy)), int(self.radius * zoom), 2)

        # Direction indicator (gun)
        gun_length = self.radius * 1.5
        end_x = sx + math.cos(self.direction) * gun_length * zoom
        end_y = sy + math.sin(self.direction) * gun_length * zoom
        pygame.draw.line(surface, (200, 200, 200), (sx, sy), (end_x, end_y), max(1, int(3 * zoom)))

        # Health bar above head if damaged
        if self.health < self.inventory.max_health:
            bar_width = int(24 * zoom)
            bar_height = int(4 * zoom)
            bar_x = int(sx - bar_width // 2)
            bar_y = int(sy - self.radius * zoom - 8 * zoom)
            health_pct = self.health / self.inventory.max_health
            pygame.draw.rect(surface, (60, 0, 0), (bar_x, bar_y, bar_width, bar_height))
            color = (220, 50, 50) if health_pct < 0.33 else (220, 200, 50) if health_pct < 0.66 else (50, 200, 50)
            pygame.draw.rect(surface, color, (bar_x, bar_y, int(bar_width * health_pct), bar_height))


import random


class Bullet:
    """Projectile."""

    def __init__(self, x: float, y: float, angle: float, weapon_data: dict, shooter: Entity):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = 12.0
        self.damage = weapon_data["damage"]
        self.shooter = shooter
        self.weapon_type = weapon_data["type"]
        self.color = weapon_data.get("color", (255, 230, 100))
        self.radius = 3
        self.alive = True
        self.lifetime = weapon_data.get("range", 300) / self.speed * 16
        self.age = 0
        self.explosion_radius = weapon_data.get("explosion_radius", 0)
        self.stun_time = weapon_data.get("stun_time", 0)
        self.fuse = weapon_data.get("fuse", 0)
        self.fire = weapon_data.get("fire", False)

    def distance_to(self, other):
        """Distance to another entity."""
        return math.hypot(self.x - other.x, self.y - other.y)

    def update(self, game_map, dt_ms: float):
        """Update bullet position."""
        self.age += dt_ms
        if self.age > self.lifetime:
            self.alive = False
            return

        # Grenade/molotov fuse
        if self.fuse:
            if self.age > self.fuse:
                self.explode(game_map)
                self.alive = False
                return

        # Move
        dx = math.cos(self.angle) * self.speed
        dy = math.sin(self.angle) * self.speed
        self.x += dx
        self.y += dy

        # Bounds
        if not (0 < self.x < WORLD_WIDTH and 0 < self.y < WORLD_HEIGHT):
            self.alive = False
            return

        # Tile collision
        tx = int(self.x // 32)
        ty = int(self.y // 32)
        # Handle both MapGenerator and raw list
        is_solid = False
        if hasattr(game_map, 'is_solid'):
            is_solid = game_map.is_solid(tx, ty)
        elif isinstance(game_map, list):
            if 0 <= ty < len(game_map) and 0 <= tx < len(game_map[0]):
                from world.map_data import TILE_PROPERTIES
                is_solid = TILE_PROPERTIES.get(game_map[ty][tx], {}).get("solid", False)
            else:
                is_solid = True

        if is_solid:
            if self.explosion_radius > 0:
                self.explode(game_map)
            self.alive = False

    def explode(self, game_map):
        """Explode projectile."""
        pass

    def draw(self, surface, camera):
        """Draw bullet."""
        sx, sy = camera.world_to_screen(self.x, self.y)
        zoom = camera.zoom
        pygame.draw.circle(surface, self.color, (int(sx), int(sy)), max(2, int(self.radius * zoom)))
        trail_x = sx - math.cos(self.angle) * 6 * zoom
        trail_y = sy - math.sin(self.angle) * 6 * zoom
        pygame.draw.circle(surface, (255, 200, 100), (int(trail_x), int(trail_y)), max(1, int(2 * zoom)))

    def update(self, game_map, dt: float):
        """Update bullet."""
        self.age += 16  # ms
        if self.age > self.lifetime:
            self.alive = False
            return

        # Grenade/molotov fuse
        if self.fuse:
            if self.age > self.fuse:
                self.explode(game_map)
                self.alive = False
                return

        # Move
        dx = math.cos(self.angle) * self.speed
        dy = math.sin(self.angle) * self.speed
        self.x += dx
        self.y += dy

        # Bounds
        if not (0 < self.x < WORLD_WIDTH and 0 < self.y < WORLD_HEIGHT):
            self.alive = False
            return

        # Tile collision
        tx = int(self.x // 32)
        ty = int(self.y // 32)
        if game_map.is_solid(tx, ty):
            if self.explosion_radius > 0:
                self.explode(game_map)
            self.alive = False

    def explode(self, game_map):
        """Explode projectile."""
        # TODO: area damage
        pass

    def draw(self, surface, camera):
        """Draw bullet."""
        sx, sy = camera.world_to_screen(self.x, self.y)
        zoom = camera.zoom
        pygame.draw.circle(surface, self.color, (int(sx), int(sy)), max(2, int(3 * zoom)))
        # Trail
        trail_x = sx - math.cos(self.angle) * 6 * zoom
        trail_y = sy - math.sin(self.angle) * 6 * zoom
        pygame.draw.circle(surface, (255, 200, 100), (int(trail_x), int(trail_y)), max(1, int(2 * zoom)))
