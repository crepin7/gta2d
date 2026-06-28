"""
Vehicle entity with realistic physics.
"""

import math
import random
import pygame
from typing import List, Optional
from constants import (
    VEHICLE_TYPES, VEHICLE_RADIUS, WORLD_WIDTH, WORLD_HEIGHT, TILE_SIZE
)
from entities.entity import Entity


class Vehicle(Entity):
    """Vehicle with physics and damage system."""

    def __init__(self, x: float, y: float, vehicle_type: str = "sedan"):
        super().__init__(x, y, VEHICLE_RADIUS)
        self.vehicle_type = vehicle_type
        data = VEHICLE_TYPES.get(vehicle_type, VEHICLE_TYPES["sedan"])

        # Physics
        self.max_speed = data["max_speed"]
        self.acceleration = data["acceleration"]
        self.turn_speed = data["turn"]
        self.direction = random.uniform(0, 2 * math.pi)
        self.speed = 0.0
        self.health = data["health"]
        self.max_health = data["health"]
        self.color = data["color"]
        self.max_seats = data["seats"]

        # State
        self.driver: Optional['Player'] = None
        self.passengers: List['Player'] = []
        self.honking = False
        self.headlights = False
        self.engine_running = False
        self.last_update = 0

        # Damage visuals
        self.damage_level = 0  # 0-3
        self.smoke_timer = 0

    def enter_vehicle(self, player: 'Player') -> bool:
        """Player enters as driver."""
        if self.driver is None:
            self.driver = player
            self.engine_running = True
            return True
        return False

    def exit_vehicle(self, player: 'Player'):
        """Player exits vehicle."""
        if self.driver == player:
            self.driver = None
            if player in self.passengers:
                self.passengers.remove(player)
            if not self.passengers:
                self.engine_running = False
        elif player in self.passengers:
            self.passengers.remove(player)

    def accelerate(self):
        """Apply acceleration."""
        self.speed = min(self.max_speed, self.speed + self.acceleration)

    def brake(self):
        """Apply brakes."""
        self.speed = max(-self.max_speed * 0.4, self.speed - self.acceleration * 1.5)

    def reverse(self):
        """Reverse."""
        self.speed = max(-self.max_speed * 0.4, self.speed - self.acceleration)

    def turn_left(self):
        """Turn left."""
        if abs(self.speed) > 0.1:
            turn = self.turn_speed * (1 if self.speed > 0 else -1)
            self.direction -= turn

    def turn_right(self):
        """Turn right."""
        if abs(self.speed) > 0.1:
            turn = self.turn_speed * (1 if self.speed > 0 else -1)
            self.direction += turn

    def handbrake(self):
        """Apply handbrake (drift)."""
        self.speed *= 0.92

    def honk(self):
        """Honk horn."""
        self.honking = True

    def take_damage(self, amount: float):
        """Apply damage to vehicle."""
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.alive = False
            self.explode()
        elif self.health < self.max_health * 0.3:
            self.damage_level = 3
        elif self.health < self.max_health * 0.6:
            self.damage_level = 2
        elif self.health < self.max_health * 0.8:
            self.damage_level = 1

    def explode(self):
        """Vehicle explosion."""
        self.engine_running = False
        # TODO: spawn explosion particles, damage nearby

    def update(self, game_map, dt: float = 1.0):
        """Update vehicle physics."""
        if not self.alive:
            return

        # Friction
        self.speed *= 0.98

        # Move
        dx = math.cos(self.direction) * self.speed
        dy = math.sin(self.direction) * self.speed
        self.move(dx, dy, game_map)

        # Smoke when damaged
        if self.damage_level >= 2:
            self.smoke_timer += dt

    def get_speed_kmh(self) -> float:
        """Get speed in km/h."""
        return abs(self.speed) * 25

    def draw(self, surface, camera):
        """Draw vehicle."""
        if not self.alive:
            return

        sx, sy = camera.world_to_screen(self.x, self.y)
        zoom = camera.zoom

        # Calculate corners for rotated rectangle
        w = self.radius * 2.0 * zoom
        h = self.radius * 1.4 * zoom

        # Create rotated surface
        car_surf = pygame.Surface((int(w * 1.5), int(h * 1.5)), pygame.SRCALPHA)
        car_surf.fill((0, 0, 0, 0))

        # Body
        body_rect = pygame.Rect(0, 0, int(w * 1.2), int(h))
        body_rect.center = (car_surf.get_width() // 2, car_surf.get_height() // 2)
        pygame.draw.rect(car_surf, self.color, body_rect, border_radius=int(4 * zoom))
        pygame.draw.rect(car_surf, (0, 0, 0), body_rect, int(2 * zoom), border_radius=int(4 * zoom))

        # Windshield
        windshield = pygame.Rect(0, 0, int(w * 0.4), int(h * 0.7))
        windshield.center = (car_surf.get_width() // 2 + int(w * 0.25), car_surf.get_height() // 2)
        pygame.draw.rect(car_surf, (150, 200, 255), windshield)

        # Headlights
        if self.headlights:
            hl_pos = (car_surf.get_width() // 2 + int(w * 0.55), car_surf.get_height() // 2)
            pygame.draw.circle(car_surf, (255, 255, 200), hl_pos, int(3 * zoom))

        # Rotate and draw
        angle_deg = -math.degrees(self.direction)
        rotated = pygame.transform.rotate(car_surf, angle_deg)
        surface.blit(rotated, (int(sx - rotated.get_width() // 2), int(sy - rotated.get_height() // 2)))

        # Damage indicators
        if self.damage_level >= 2:
            # Smoke
            smoke_x = sx + random.uniform(-5, 5)
            smoke_y = sy + random.uniform(-5, 5)
            pygame.draw.circle(surface, (80, 80, 80), (int(smoke_x), int(smoke_y)), int(3 * zoom))

        # Health bar if damaged
        if self.health < self.max_health:
            bar_width = int(30 * zoom)
            bar_height = int(3 * zoom)
            bar_x = int(sx - bar_width // 2)
            bar_y = int(sy - self.radius * zoom - 8 * zoom)
            health_pct = self.health / self.max_health
            pygame.draw.rect(surface, (60, 0, 0), (bar_x, bar_y, bar_width, bar_height))
            color = (220, 50, 50) if health_pct < 0.33 else (220, 200, 50) if health_pct < 0.66 else (50, 200, 50)
            pygame.draw.rect(surface, color, (bar_x, bar_y, int(bar_width * health_pct), bar_height))
