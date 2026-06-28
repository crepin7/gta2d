"""
Procedural city map generation with districts and varied terrain.
"""

import random
import math
from typing import List, Tuple, Dict, Optional
from constants import MAP_SIZE, TILE_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from world.map_data import (
    TILE_EMPTY, TILE_ROAD, TILE_SIDEWALK, TILE_BUILDING, TILE_GRASS,
    TILE_WATER, TILE_PARK, TILE_DIRT, TILE_HIGHWAY, TILE_BRIDGE, TILE_RAIL,
    TILE_SAND, TILE_CONCRETE, BUILDING_TYPES, DISTRICTS
)


class MapGenerator:
    """Generates a procedural city map with districts."""

    def __init__(self, seed=None):
        self.seed = seed if seed else random.randint(0, 999999)
        random.seed(self.seed)
        self.map = [[TILE_EMPTY for _ in range(MAP_SIZE)] for _ in range(MAP_SIZE)]
        self.buildings = []  # (x, y, type, color)
        self.district_map = [["" for _ in range(MAP_SIZE)] for _ in range(MAP_SIZE)]
        self.road_network = set()
        self.spawn_points = []

    def generate(self):
        """Generate the complete map."""
        print(f"Generating map with seed {self.seed}...")
        self._generate_base_terrain()
        self._generate_road_grid()
        self._generate_districts()
        self._generate_buildings()
        self._generate_parks()
        self._generate_river()
        self._generate_sidewalks()
        self._generate_highways()
        self._generate_rail()
        self._generate_special_tiles()
        self._find_spawn_points()
        print(f"Map generated: {len(self.buildings)} buildings")
        return self.map

    def _generate_base_terrain(self):
        """Fill map with base grass and dirt."""
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                # Border is water
                if x < 2 or x >= MAP_SIZE - 2 or y < 2 or y >= MAP_SIZE - 2:
                    self.map[y][x] = TILE_WATER
                else:
                    self.map[y][x] = TILE_GRASS

    def _generate_road_grid(self):
        """Generate main road grid."""
        block_size = 8  # Size of city blocks

        # Horizontal roads
        for y in range(4, MAP_SIZE - 4, block_size):
            for x in range(MAP_SIZE):
                self.map[y][x] = TILE_ROAD
                self.road_network.add((x, y))

        # Vertical roads
        for x in range(4, MAP_SIZE - 4, block_size):
            for y in range(MAP_SIZE):
                self.map[y][x] = TILE_ROAD
                self.road_network.add((x, y))

        # Main boulevard (wider)
        center_x = MAP_SIZE // 2
        center_y = MAP_SIZE // 2
        for i in range(MAP_SIZE):
            for dx in range(-1, 2):
                if 0 <= center_x + dx < MAP_SIZE:
                    self.map[center_y][center_x + dx] = TILE_HIGHWAY
                    self.road_network.add((center_x + dx, center_y))
            for dy in range(-1, 2):
                if 0 <= center_y + dy < MAP_SIZE:
                    self.map[center_y + dy][center_x] = TILE_HIGHWAY
                    self.road_network.add((center_x, center_y + dy))

    def _generate_districts(self):
        """Assign district types to different areas."""
        quarter = MAP_SIZE // 4

        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                # Determine district based on position
                cx = x // quarter
                cy = y // quarter

                if cx == 0 and cy == 0:
                    district = "industrial"
                elif cx == 1 and cy == 0:
                    district = "downtown"
                elif cx == 2 and cy == 0:
                    district = "downtown"
                elif cx == 3 and cy == 0:
                    district = "commercial" if "commercial" in DISTRICTS else "downtown"
                elif cx == 0 and cy == 1:
                    district = "suburbs"
                elif cx == 1 and cy == 1:
                    district = "downtown"
                elif cx == 2 and cy == 1:
                    district = "suburbs"
                elif cx == 3 and cy == 1:
                    district = "suburbs"
                elif cx == 0 and cy == 2:
                    district = "suburbs"
                elif cx == 1 and cy == 2:
                    district = "suburbs"
                elif cx == 2 and cy == 2:
                    district = "beach"
                elif cx == 3 and cy == 2:
                    district = "beach"
                elif cy == 3:
                    district = "airport" if cx >= 2 else "suburbs"
                else:
                    district = "suburbs"

                self.district_map[y][x] = district

    def _generate_buildings(self):
        """Generate buildings based on districts."""
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                if self.map[y][x] != TILE_GRASS:
                    continue

                district = self.district_map[y][x]
                props = DISTRICTS.get(district, DISTRICTS["suburbs"])

                if random.random() < props["building_density"]:
                    # Determine building type
                    r = random.random()
                    if r < props.get("skyscraper_chance", 0):
                        btype = "skyscraper"
                    elif r < props.get("commercial_chance", 0) + props.get("skyscraper_chance", 0):
                        btype = "commercial"
                    elif r < props.get("residential_chance", 0) + props.get("commercial_chance", 0) + props.get("skyscraper_chance", 0):
                        btype = "residential"
                    else:
                        btype = random.choice(["shop", "church", "hospital", "police_station"])

                    colors = BUILDING_TYPES[btype]["colors"]
                    color = random.choice(colors)
                    self.map[y][x] = TILE_BUILDING
                    self.buildings.append((x, y, btype, color))

    def _generate_parks(self):
        """Generate parks in suitable areas."""
        for y in range(MAP_SIZE - 4):
            for x in range(MAP_SIZE - 4):
                if self.map[y][x] == TILE_GRASS and random.random() < 0.02:
                    # Create a small park
                    for dy in range(3):
                        for dx in range(3):
                            ny, nx = y + dy, x + dx
                            if 0 <= ny < MAP_SIZE and 0 <= nx < MAP_SIZE:
                                if self.map[ny][nx] == TILE_GRASS:
                                    self.map[ny][nx] = TILE_PARK

    def _generate_river(self):
        """Generate a river through the map."""
        river_y = MAP_SIZE // 3
        for x in range(MAP_SIZE):
            width = random.randint(2, 4)
            for dx in range(width):
                y = river_y + dx
                if 0 <= y < MAP_SIZE:
                    self.map[y][x] = TILE_WATER
            river_y += random.choice([-1, 0, 0, 0, 1])
            river_y = max(5, min(MAP_SIZE - 5, river_y))

        # Add bridges across the river
        for x in range(10, MAP_SIZE - 10, 15):
            if random.random() < 0.7:
                for dx in range(-1, 2):
                    y = river_y + dx
                    if 0 <= y < MAP_SIZE and self.map[y][x] == TILE_WATER:
                        self.map[y][x] = TILE_BRIDGE

    def _generate_sidewalks(self):
        """Add sidewalks next to roads."""
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                if self.map[y][x] != TILE_GRASS:
                    continue

                # Check if adjacent to road
                adjacent_to_road = False
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < MAP_SIZE and 0 <= ny < MAP_SIZE:
                        if self.map[ny][nx] in (TILE_ROAD, TILE_HIGHWAY):
                            adjacent_to_road = True
                            break

                if adjacent_to_road and random.random() < 0.6:
                    self.map[y][x] = TILE_SIDEWALK

    def _generate_highways(self):
        """Add a highway loop around the city."""
        highway_y1 = MAP_SIZE // 6
        highway_y2 = MAP_SIZE - MAP_SIZE // 6 - 1
        highway_x1 = MAP_SIZE // 6
        highway_x2 = MAP_SIZE - MAP_SIZE // 6 - 1

        for x in range(highway_x1, highway_x2):
            self.map[highway_y1][x] = TILE_HIGHWAY
            self.map[highway_y2][x] = TILE_HIGHWAY
        for y in range(highway_y1, highway_y2):
            self.map[y][highway_x1] = TILE_HIGHWAY
            self.map[y][highway_x2] = TILE_HIGHWAY

    def _generate_rail(self):
        """Add railway line."""
        rail_y = MAP_SIZE // 4
        for x in range(MAP_SIZE):
            if self.map[rail_y][x] == TILE_ROAD:
                continue
            self.map[rail_y][x] = TILE_RAIL

    def _generate_special_tiles(self):
        """Add concrete plazas and dirt paths."""
        # Concrete plazas in downtown
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                if self.map[y][x] == TILE_GRASS and self.district_map[y][x] == "downtown":
                    if random.random() < 0.15:
                        self.map[y][x] = TILE_CONCRETE

        # Sand near beach
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                if self.map[y][x] == TILE_GRASS and self.district_map[y][x] == "beach":
                    if random.random() < 0.3:
                        self.map[y][x] = TILE_SAND

    def _find_spawn_points(self):
        """Find valid spawn points on roads."""
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                if self.map[y][x] == TILE_ROAD:
                    self.spawn_points.append((x * TILE_SIZE + TILE_SIZE // 2,
                                              y * TILE_SIZE + TILE_SIZE // 2))
        random.shuffle(self.spawn_points)

    def get_spawn_point(self):
        """Get a random spawn point."""
        if self.spawn_points:
            return self.spawn_points[0]
        return (WORLD_WIDTH // 2, WORLD_HEIGHT // 2)

    def is_walkable(self, tx, ty):
        """Check if tile is walkable."""
        if tx < 0 or tx >= MAP_SIZE or ty < 0 or ty >= MAP_SIZE:
            return False
        from world.map_data import TILE_PROPERTIES
        props = TILE_PROPERTIES.get(self.map[ty][tx], {})
        return props.get("walkable", False)

    def is_driveable(self, tx, ty):
        """Check if tile is driveable."""
        if tx < 0 or tx >= MAP_SIZE or ty < 0 or ty >= MAP_SIZE:
            return False
        from world.map_data import TILE_PROPERTIES
        props = TILE_PROPERTIES.get(self.map[ty][tx], {})
        return props.get("driveable", False)

    def is_solid(self, tx, ty):
        """Check if tile is solid (blocks movement)."""
        if tx < 0 or tx >= MAP_SIZE or ty < 0 or ty >= MAP_SIZE:
            return True
        from world.map_data import TILE_PROPERTIES
        props = TILE_PROPERTIES.get(self.map[ty][tx], {})
        return props.get("solid", False)

    def get_tile_color(self, tx, ty, time_of_day=0.5):
        """Get tile color adjusted for time of day."""
        from world.map_data import TILE_PROPERTIES
        tile = self.map[ty][tx]
        props = TILE_PROPERTIES.get(tile, {"color": (100, 100, 100)})
        base_color = props["color"]

        # Time of day adjustment
        brightness = 0.5 + 0.5 * max(0, (1 - abs(time_of_day - 0.5) * 2))
        return tuple(int(c * brightness) for c in base_color)

    def get_building_color(self, tx, ty):
        """Get the color of a building at position."""
        for bx, by, btype, color in self.buildings:
            if bx == tx and by == ty:
                return color
        return (140, 130, 120)

    def get_district(self, tx, ty):
        """Get district name at position."""
        if 0 <= tx < MAP_SIZE and 0 <= ty < MAP_SIZE:
            return self.district_map[ty][tx]
        return ""
