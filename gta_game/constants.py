"""
Game constants and configuration.
"""

import pygame

# --- Display ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "GTA 2D - Open World"
GAME_TITLE = "GTA 2D"

# --- World ---
TILE_SIZE = 32
MAP_SIZE = 120  # 120x120 tile world
WORLD_WIDTH = MAP_SIZE * TILE_SIZE
WORLD_HEIGHT = MAP_SIZE * TILE_SIZE
CHUNK_SIZE = 16

# --- Player ---
PLAYER_SPEED = 3.5
PLAYER_SPRINT_MULT = 1.6
PLAYER_MAX_HEALTH = 100
PLAYER_MAX_ARMOR = 100
PLAYER_RADIUS = 12
PLAYER_START_MONEY = 5000
PLAYER_RESPAWN_TIME = 5000  # ms

# --- Vehicles ---
VEHICLE_TYPES = {
    "sedan": {"max_speed": 6, "acceleration": 0.15, "turn": 0.045, "health": 100, "seats": 4, "color": (200, 50, 50)},
    "sports": {"max_speed": 10, "acceleration": 0.25, "turn": 0.055, "health": 80, "seats": 2, "color": (255, 200, 50)},
    "truck": {"max_speed": 4.5, "acceleration": 0.08, "turn": 0.03, "health": 200, "seats": 2, "color": (100, 100, 150)},
    "motorcycle": {"max_speed": 9, "acceleration": 0.3, "turn": 0.07, "health": 50, "seats": 1, "color": (50, 50, 50)},
    "police": {"max_speed": 7.5, "acceleration": 0.2, "turn": 0.05, "health": 120, "seats": 4, "color": (30, 30, 180)},
    "taxi": {"max_speed": 5.5, "acceleration": 0.12, "turn": 0.04, "health": 90, "seats": 4, "color": (240, 200, 30)},
    "ambulance": {"max_speed": 5.5, "acceleration": 0.12, "turn": 0.04, "health": 110, "seats": 3, "color": (240, 240, 240)},
    "fire": {"max_speed": 5, "acceleration": 0.1, "turn": 0.035, "health": 130, "seats": 2, "color": (200, 40, 40)},
}
VEHICLE_RADIUS = 18

# --- NPCs ---
NPC_SPEED = 1.5
NPC_RADIUS = 10
NPC_AGGRO_RANGE = 120
NPC_FLEE_RANGE = 60

# --- Police ---
POLICE_VEHICLE_SPEED = 7.5
POLICE_SIGHT_RANGE = 280
POLICE_SHOOT_RANGE = 220
POLICE_FIRE_RATE = 600  # ms
POLICE_HEALTH = 60
SWAT_HEALTH = 100
FBI_HEALTH = 150

# --- Wanted System ---
WANTED_LEVELS = {
    1: {"police": 1, "respawn": 30000, "threshold": 100},
    2: {"police": 2, "respawn": 25000, "threshold": 500},
    3: {"police": 4, "respawn": 20000, "threshold": 1500, "swat": False},
    4: {"police": 6, "respawn": 15000, "threshold": 5000, "swat": True},
    5: {"police": 10, "respawn": 10000, "threshold": 15000, "swat": True, "fbi": True},
    6: {"police": 15, "respawn": 5000, "threshold": 50000, "swat": True, "fbi": True, "tank": True},
}

# --- Weapons ---
WEAPONS = {
    "fists": {
        "damage": 5, "rate": 400, "range": 25, "ammo": float('inf'), "name": "Fists",
        "spread": 0, "projectiles": 1, "type": "melee", "color": (200, 180, 150)
    },
    "pistol": {
        "damage": 15, "rate": 350, "range": 400, "ammo": 200, "name": "Pistol",
        "spread": 0.03, "projectiles": 1, "type": "gun", "color": (255, 230, 100)
    },
    "silenced_pistol": {
        "damage": 12, "rate": 400, "range": 350, "ammo": 100, "name": "Silenced Pistol",
        "spread": 0.04, "projectiles": 1, "type": "gun", "silenced": True, "color": (200, 200, 200)
    },
    "shotgun": {
        "damage": 8, "rate": 800, "range": 200, "ammo": 80, "name": "Shotgun",
        "spread": 0.15, "projectiles": 6, "type": "gun", "color": (255, 150, 50)
    },
    "pump_shotgun": {
        "damage": 12, "rate": 900, "range": 180, "ammo": 60, "name": "Pump Shotgun",
        "spread": 0.12, "projectiles": 8, "type": "gun", "color": (255, 100, 50)
    },
    "uzi": {
        "damage": 10, "rate": 80, "range": 250, "ammo": 300, "name": "Uzi",
        "spread": 0.08, "projectiles": 1, "type": "gun", "color": (220, 220, 80)
    },
    "mp5": {
        "damage": 12, "rate": 100, "range": 280, "ammo": 300, "name": "MP5",
        "spread": 0.07, "projectiles": 1, "type": "gun", "color": (200, 200, 100)
    },
    "ak47": {
        "damage": 18, "rate": 120, "range": 350, "ammo": 250, "name": "AK-47",
        "spread": 0.05, "projectiles": 1, "type": "gun", "color": (180, 120, 60)
    },
    "m4": {
        "damage": 20, "rate": 110, "range": 400, "ammo": 250, "name": "M4",
        "spread": 0.04, "projectiles": 1, "type": "gun", "color": (140, 140, 140)
    },
    "rifle": {
        "damage": 50, "rate": 1200, "range": 700, "ammo": 40, "name": "Sniper Rifle",
        "spread": 0.01, "projectiles": 1, "type": "gun", "color": (100, 80, 60)
    },
    "rpg": {
        "damage": 100, "rate": 2500, "range": 600, "ammo": 10, "name": "RPG",
        "spread": 0.02, "projectiles": 1, "type": "rocket", "explosion_radius": 60, "color": (80, 80, 80)
    },
    "smg": {
        "damage": 9, "rate": 70, "range": 220, "ammo": 400, "name": "SMG",
        "spread": 0.09, "projectiles": 1, "type": "gun", "color": (240, 180, 60)
    },
    "grenade": {
        "damage": 80, "rate": 1500, "range": 300, "ammo": 10, "name": "Grenade",
        "spread": 0, "projectiles": 1, "type": "throwable", "explosion_radius": 80, "color": (50, 80, 50), "fuse": 2000
    },
    "molotov": {
        "damage": 30, "rate": 1500, "range": 250, "ammo": 10, "name": "Molotov",
        "spread": 0, "projectiles": 1, "type": "throwable", "explosion_radius": 60, "color": (200, 100, 30), "fuse": 1500, "fire": True
    },
    "minigun": {
        "damage": 14, "rate": 50, "range": 350, "ammo": 1000, "name": "Minigun",
        "spread": 0.1, "projectiles": 1, "type": "gun", "color": (180, 60, 60)
    },
    "sawed_off": {
        "damage": 15, "rate": 600, "range": 150, "ammo": 40, "name": "Sawed-Off",
        "spread": 0.2, "projectiles": 10, "type": "gun", "color": (180, 180, 180)
    },
    "taser": {
        "damage": 5, "rate": 1000, "range": 100, "ammo": 30, "name": "Taser",
        "spread": 0, "projectiles": 1, "type": "stun", "stun_time": 2000, "color": (100, 200, 255)
    },
}

# Pickups
PICKUP_TYPES = {
    "health": {"color": (255, 60, 60), "value": 25},
    "armor": {"color": (80, 160, 255), "value": 25},
    "ammo": {"color": (255, 200, 60), "value": 50},
    "money": {"color": (60, 200, 60), "value": 100},
}

# --- Time ---
DAY_LENGTH = 180000  # 3 minutes real-time = 1 game day
TIME_SPEED = 1

# --- Colors ---
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (220, 50, 50)
GREEN = (50, 200, 50)
BLUE = (50, 120, 220)
YELLOW = (250, 220, 50)
ORANGE = (250, 160, 40)
PURPLE = (180, 60, 220)
CYAN = (60, 200, 220)
PINK = (220, 80, 180)
DARK_RED = (140, 20, 20)
DARK_GREEN = (20, 100, 20)
DARK_BLUE = (20, 40, 120)
GRAY = (120, 120, 120)
DARK_GRAY = (60, 60, 60)
LIGHT_GRAY = (180, 180, 180)

# Palettes
PALETTE = {
    "ui_primary": (240, 200, 60),
    "ui_secondary": (60, 60, 60),
    "ui_danger": (220, 60, 60),
    "ui_success": (60, 200, 80),
    "ui_bg": (20, 20, 25, 220),
    "ui_text": WHITE,
    "ui_accent": CYAN,
}

# Defaults
DEFAULT_FONT_SIZE = 18
SMALL_FONT_SIZE = 14
LARGE_FONT_SIZE = 36
TITLE_FONT_SIZE = 72

# Particles
MAX_PARTICLES = 500
MAX_BLOOD_SPLATS = 100
