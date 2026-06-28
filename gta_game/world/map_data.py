"""
Map tile data and constants.
"""

# Tile types
TILE_EMPTY = 0
TILE_ROAD = 1
TILE_SIDEWALK = 2
TILE_BUILDING = 3
TILE_GRASS = 4
TILE_WATER = 5
TILE_PARK = 6
TILE_DIRT = 7
TILE_HIGHWAY = 8
TILE_BRIDGE = 9
TILE_RAIL = 10
TILE_SAND = 11
TILE_CONCRETE = 12

# Tile properties
TILE_PROPERTIES = {
    TILE_EMPTY: {"walkable": True, "driveable": False, "solid": False, "color": (80, 80, 80)},
    TILE_ROAD: {"walkable": True, "driveable": True, "solid": False, "color": (60, 60, 65)},
    TILE_SIDEWALK: {"walkable": True, "driveable": False, "solid": False, "color": (150, 150, 155)},
    TILE_BUILDING: {"walkable": False, "driveable": False, "solid": True, "color": (140, 130, 120)},
    TILE_GRASS: {"walkable": True, "driveable": False, "solid": False, "color": (70, 150, 55)},
    TILE_WATER: {"walkable": False, "driveable": False, "solid": True, "color": (50, 110, 180)},
    TILE_PARK: {"walkable": True, "driveable": False, "solid": False, "color": (60, 170, 50)},
    TILE_DIRT: {"walkable": True, "driveable": False, "solid": False, "color": (130, 100, 70)},
    TILE_HIGHWAY: {"walkable": False, "driveable": True, "solid": False, "color": (50, 50, 55)},
    TILE_BRIDGE: {"walkable": True, "driveable": True, "solid": False, "color": (100, 100, 100)},
    TILE_RAIL: {"walkable": False, "driveable": False, "solid": True, "color": (80, 70, 60)},
    TILE_SAND: {"walkable": True, "driveable": False, "solid": False, "color": (210, 190, 140)},
    TILE_CONCRETE: {"walkable": True, "driveable": False, "solid": False, "color": (170, 170, 175)},
}

# Building types with different colors
BUILDING_TYPES = {
    "residential": {
        "colors": [(150, 140, 130), (160, 150, 140), (140, 130, 120), (170, 160, 150)],
        "height_range": (2, 4),
    },
    "commercial": {
        "colors": [(180, 170, 160), (190, 180, 170), (170, 160, 150), (200, 190, 180)],
        "height_range": (3, 6),
    },
    "industrial": {
        "colors": [(120, 115, 110), (130, 125, 120), (110, 105, 100), (140, 135, 130)],
        "height_range": (1, 3),
    },
    "skyscraper": {
        "colors": [(160, 165, 175), (170, 175, 185), (150, 155, 165), (180, 185, 195)],
        "height_range": (6, 12),
    },
    "government": {
        "colors": [(200, 195, 185), (210, 205, 195), (190, 185, 175), (220, 215, 205)],
        "height_range": (3, 5),
    },
    "shop": {
        "colors": [(200, 150, 150), (150, 200, 150), (150, 150, 200), (200, 200, 150)],
        "height_range": (1, 2),
    },
    "hospital": {
        "colors": [(240, 240, 245), (230, 230, 235), (250, 250, 255), (220, 220, 225)],
        "height_range": (3, 5),
    },
    "police_station": {
        "colors": [(180, 190, 200), (190, 200, 210), (170, 180, 190), (200, 210, 220)],
        "height_range": (2, 3),
    },
    "church": {
        "colors": [(210, 205, 195), (220, 215, 205), (200, 195, 185), (230, 225, 215)],
        "height_range": (2, 4),
    },
}

# District types
DISTRICTS = {
    "downtown": {
        "building_density": 0.85,
        "skyscraper_chance": 0.3,
        "commercial_chance": 0.5,
        "residential_chance": 0.2,
        "park_chance": 0.05,
    },
    "suburbs": {
        "building_density": 0.4,
        "skyscraper_chance": 0.0,
        "commercial_chance": 0.1,
        "residential_chance": 0.7,
        "park_chance": 0.15,
    },
    "industrial": {
        "building_density": 0.7,
        "skyscraper_chance": 0.0,
        "commercial_chance": 0.2,
        "residential_chance": 0.05,
        "park_chance": 0.02,
    },
    "beach": {
        "building_density": 0.3,
        "skyscraper_chance": 0.0,
        "commercial_chance": 0.3,
        "residential_chance": 0.4,
        "park_chance": 0.1,
    },
    "airport": {
        "building_density": 0.2,
        "skyscraper_chance": 0.0,
        "commercial_chance": 0.1,
        "residential_chance": 0.0,
        "park_chance": 0.0,
    },
}

# Tile colors for minimap
MINIMAP_COLORS = {
    TILE_EMPTY: (40, 40, 40),
    TILE_ROAD: (80, 80, 85),
    TILE_SIDEWALK: (130, 130, 135),
    TILE_BUILDING: (150, 140, 130),
    TILE_GRASS: (60, 130, 50),
    TILE_WATER: (40, 90, 160),
    TILE_PARK: (50, 150, 40),
    TILE_DIRT: (110, 90, 60),
    TILE_HIGHWAY: (60, 60, 65),
    TILE_BRIDGE: (90, 90, 90),
    TILE_RAIL: (70, 60, 50),
    TILE_SAND: (190, 170, 120),
    TILE_CONCRETE: (150, 150, 155),
}
