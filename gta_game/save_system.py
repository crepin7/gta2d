"""
Save/load system for game state persistence.
"""

import json
import os
import time
from typing import Dict, Any, Optional
from pathlib import Path


SAVE_DIR = Path.home() / ".gta2d" / "saves"
MAX_SAVES = 10


class SaveData:
    """Represents a save game state."""

    def __init__(self):
        self.version = "1.0.0"
        self.timestamp = 0
        self.play_time = 0.0

        # Player state
        self.player_x = 0.0
        self.player_y = 0.0
        self.player_health = 100
        self.player_armor = 0
        self.player_money = 5000
        self.player_direction = 0.0
        self.player_weapons = ["fists"]
        self.player_current_weapon = 0
        self.player_ammo = {"fists": float('inf')}

        # Wanted level
        self.wanted_level = 0
        self.wanted_points = 0

        # Stats
        self.kills = 0
        self.deaths = 0
        self.police_killed = 0
        self.civilians_killed = 0
        self.vehicles_destroyed = 0
        self.missions_completed = 0

        # Story progress
        self.story_progress = 0
        self.completed_missions = []

        # Map seed
        self.map_seed = 42

        # Settings
        self.settings = {
            "master_volume": 0.5,
            "sfx_volume": 0.7,
            "music_volume": 0.4,
            "screen_shake": True,
            "show_fps": False,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "timestamp": self.timestamp,
            "play_time": self.play_time,
            "player_x": self.player_x,
            "player_y": self.player_y,
            "player_health": self.player_health,
            "player_armor": self.player_armor,
            "player_money": self.player_money,
            "player_direction": self.player_direction,
            "player_weapons": self.player_weapons,
            "player_current_weapon": self.player_current_weapon,
            "player_ammo": self.player_ammo,
            "wanted_level": self.wanted_level,
            "wanted_points": self.wanted_points,
            "kills": self.kills,
            "deaths": self.deaths,
            "police_killed": self.police_killed,
            "civilians_killed": self.civilians_killed,
            "vehicles_destroyed": self.vehicles_destroyed,
            "missions_completed": self.missions_completed,
            "story_progress": self.story_progress,
            "completed_missions": self.completed_missions,
            "map_seed": self.map_seed,
            "settings": self.settings,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SaveData':
        save = cls()
        save.version = data.get("version", "1.0.0")
        save.timestamp = data.get("timestamp", 0)
        save.play_time = data.get("play_time", 0.0)
        save.player_x = data.get("player_x", 0.0)
        save.player_y = data.get("player_y", 0.0)
        save.player_health = data.get("player_health", 100)
        save.player_armor = data.get("player_armor", 0)
        save.player_money = data.get("player_money", 5000)
        save.player_direction = data.get("player_direction", 0.0)
        save.player_weapons = data.get("player_weapons", ["fists"])
        save.player_current_weapon = data.get("player_current_weapon", 0)
        save.player_ammo = data.get("player_ammo", {"fists": float('inf')})
        save.wanted_level = data.get("wanted_level", 0)
        save.wanted_points = data.get("wanted_points", 0)
        save.kills = data.get("kills", 0)
        save.deaths = data.get("deaths", 0)
        save.police_killed = data.get("police_killed", 0)
        save.civilians_killed = data.get("civilians_killed", 0)
        save.vehicles_destroyed = data.get("vehicles_destroyed", 0)
        save.missions_completed = data.get("missions_completed", 0)
        save.story_progress = data.get("story_progress", 0)
        save.completed_missions = data.get("completed_missions", [])
        save.map_seed = data.get("map_seed", 42)
        save.settings = data.get("settings", {})
        return save


class SaveManager:
    """Manages save game files."""

    def __init__(self):
        self.save_dir = SAVE_DIR
        self.save_dir.mkdir(parents=True, exist_ok=True)

    def _get_save_path(self, slot: int) -> Path:
        return self.save_dir / f"save_{slot:02d}.json"

    def save_exists(self, slot: int) -> bool:
        return self._get_save_path(slot).exists()

    def get_save_info(self, slot: int) -> Optional[Dict[str, Any]]:
        path = self._get_save_path(slot)
        if not path.exists():
            return None
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            return {
                "slot": slot,
                "timestamp": data.get("timestamp", 0),
                "play_time": data.get("play_time", 0),
                "money": data.get("player_money", 0),
                "kills": data.get("kills", 0),
                "missions": data.get("missions_completed", 0),
            }
        except:
            return None

    def save_game(self, slot: int, save_data: SaveData) -> bool:
        try:
            save_data.timestamp = int(time.time())
            path = self._get_save_path(slot)
            with open(path, 'w') as f:
                json.dump(save_data.to_dict(), f, indent=2)
            return True
        except Exception as e:
            print(f"Save failed: {e}")
            return False

    def load_game(self, slot: int) -> Optional[SaveData]:
        path = self._get_save_path(slot)
        if not path.exists():
            return None
        try:
            with open(path, 'r') as f:
                data = json.load(f)
            return SaveData.from_dict(data)
        except Exception as e:
            print(f"Load failed: {e}")
            return None

    def delete_save(self, slot: int) -> bool:
        path = self._get_save_path(slot)
        if path.exists():
            try:
                path.unlink()
                return True
            except:
                return False
        return False

    def get_all_saves(self) -> list:
        saves = []
        for slot in range(1, MAX_SAVES + 1):
            info = self.get_save_info(slot)
            if info:
                saves.append(info)
        return saves

    def get_save_count(self) -> int:
        return sum(1 for slot in range(1, MAX_SAVES + 1) if self.save_exists(slot))
