"""
Base entity class.
"""

import math
from typing import Any
from constants import WORLD_WIDTH, WORLD_HEIGHT, TILE_SIZE


class Entity:
    """Base class for all game entities."""

    def __init__(self, x: float, y: float, radius: float):
        self.x = x
        self.y = y
        self.radius = radius
        self.alive = True
        self.velocity_x = 0.0
        self.velocity_y = 0.0

    def move(self, dx: float, dy: float, game_map: Any):
        """Move entity with collision detection."""
        new_x = self.x + dx
        new_y = self.y + dy

        # World bounds
        if new_x - self.radius < 0 or new_x + self.radius > WORLD_WIDTH:
            new_x = self.x
        if new_y - self.radius < 0 or new_y + self.radius > WORLD_HEIGHT:
            new_y = self.y

        # Tile collision - handle both MapGenerator and raw list
        tx = int(new_x // TILE_SIZE)
        ty = int(new_y // TILE_SIZE)

        is_solid = False
        if hasattr(game_map, 'is_solid'):
            is_solid = game_map.is_solid(tx, ty)
        elif isinstance(game_map, list):
            # Raw map list
            if 0 <= ty < len(game_map) and 0 <= tx < len(game_map[0]):
                from world.map_data import TILE_PROPERTIES
                tile = game_map[ty][tx]
                props = TILE_PROPERTIES.get(tile, {})
                is_solid = props.get("solid", False)
            else:
                is_solid = True

        if not is_solid:
            self.x = new_x
            self.y = new_y
        else:
            # Try sliding
            tx_x = int(new_x // TILE_SIZE)
            ty_x = int(self.y // TILE_SIZE)
            tx_y = int(self.x // TILE_SIZE)
            ty_y = int(new_y // TILE_SIZE)

            can_x = False
            can_y = False
            if hasattr(game_map, 'is_solid'):
                can_x = not game_map.is_solid(tx_x, ty_x)
                can_y = not game_map.is_solid(tx_y, ty_y)
            elif isinstance(game_map, list):
                if 0 <= ty_x < len(game_map) and 0 <= tx_x < len(game_map[0]):
                    from world.map_data import TILE_PROPERTIES
                    can_x = not TILE_PROPERTIES.get(game_map[ty_x][tx_x], {}).get("solid", False)
                if 0 <= ty_y < len(game_map) and 0 <= tx_y < len(game_map[0]):
                    can_y = not TILE_PROPERTIES.get(game_map[ty_y][tx_y], {}).get("solid", False)

            if can_x:
                self.x = new_x
            if can_y:
                self.y = new_y

    def distance_to(self, other):
        """Distance to another entity."""
        return math.hypot(self.x - other.x, self.y - other.y)

    def angle_to(self, other):
        """Angle to another entity."""
        return math.atan2(other.y - self.y, other.x - self.x)

    def update(self, dt, game_map):
        """Update entity."""
        pass

    def draw(self, surface, camera):
        """Draw entity."""
        pass
