"""World package."""
from world.map_generator import MapGenerator
from world.map_data import TILE_PROPERTIES, MINIMAP_COLORS
from constants import TILE_SIZE

__all__ = ["MapGenerator", "TILE_SIZE", "TILE_PROPERTIES", "MINIMAP_COLORS"]
