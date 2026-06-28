"""
Mission system with story progression and side missions.
"""

import random
import math
from typing import List, Dict, Optional, Tuple
from enum import Enum


class MissionType(Enum):
    STORY = "story"
    SIDE = "side"
    RANDOM = "random"
    DELIVERY = "delivery"
    ASSASSINATION = "assassination"
    STEAL_VEHICLE = "steal_vehicle"
    COLLECTION = "collection"
    RACE = "race"
    SURVIVAL = "survival"


class MissionDifficulty(Enum):
    EASY = 1
    MEDIUM = 2
    HARD = 3
    VERY_HARD = 4


class Objective:
    """A single mission objective."""

    def __init__(self, obj_type: str, description: str, target_x: float = 0,
                 target_y: float = 0, optional: bool = False):
        self.obj_type = obj_type  # "goto", "kill", "collect", "survive", "escape"
        self.description = description
        self.target_x = target_x
        self.target_y = target_y
        self.optional = optional
        self.completed = False
        self.progress = 0
        self.required = 1

    def update(self, progress: int = 1):
        self.progress += progress
        if self.progress >= self.required:
            self.completed = True


class Mission:
    """Represents a mission with objectives, rewards, and narrative."""

    def __init__(self, mission_id: str, name: str, description: str,
                 mission_type: MissionType, difficulty: MissionDifficulty = MissionDifficulty.EASY):
        self.mission_id = mission_id
        self.name = name
        self.description = description
        self.mission_type = mission_type
        self.difficulty = difficulty
        self.objectives: List[Objective] = []
        self.prerequisites: List[str] = []  # mission_ids required before starting
        self.reward_money = 0
        self.reward_respect = 0
        self.reward_weapons: List[str] = []
        self.reward_vehicles: List[str] = []
        self.time_limit = 0  # 0 = unlimited
        self.active = False
        self.completed = False
        self.failed = False
        self.start_time = 0
        self.elapsed_time = 0

    def add_objective(self, objective: Objective):
        self.objectives.append(objective)

    def start(self, current_time: int):
        self.active = True
        self.start_time = current_time
        self.elapsed_time = 0

    def update(self, current_time: int):
        if self.active:
            self.elapsed_time = current_time - self.start_time
            if self.time_limit > 0 and self.elapsed_time > self.time_limit:
                self.failed = True

    @property
    def all_objectives_complete(self) -> bool:
        return all(obj.completed for obj in self.objectives if not obj.optional)

    def update_objective(self, obj_type: str, progress: int = 1, target_x: float = 0, target_y: float = 0):
        for obj in self.objectives:
            if not obj.completed and obj.obj_type == obj_type:
                if target_x == 0 and target_y == 0:
                    obj.update(progress)
                elif abs(obj.target_x - target_x) < 50 and abs(obj.target_y - target_y) < 50:
                    obj.update(progress)
                break


class MissionGenerator:
    """Generates random side missions."""

    DELIVERY_NAMES = [
        "Special Delivery", "Package Run", "Urgent Delivery",
        "Fragile Cargo", "Last Mile", "Express Service"
    ]

    ASSASSINATION_NAMES = [
        "High Profile Target", "Witness Protection", "Clean Up Job",
        "Silent Elimination", "The Snitch", "Remove the Problem"
    ]

    STEAL_VEHICLE_NAMES = [
        "Grand Theft Auto", "Carjacking", "Vehicle Acquisition",
        "Hot Wheels", "Stolen Goods", "Repo Job"
    ]

    COLLECTION_NAMES = [
        "Money Collection", "Debt Collection", "Protection Racket",
        "Shakedown", "Collection Day", "Pay Up"
    ]

    SURVIVAL_NAMES = [
        "Survive the Heat", "On the Run", "Most Wanted",
        "Lockdown", "Code Red", "Hunted"
    ]

    @staticmethod
    def generate_delivery(player_x: float, player_y: float, map_size: int) -> Mission:
        angle = random.uniform(0, 2 * math.pi)
        dist = random.randint(500, 1500)
        target_x = max(100, min(map_size * 32 - 100, player_x + math.cos(angle) * dist))
        target_y = max(100, min(map_size * 32 - 100, player_y + math.sin(angle) * dist))

        mission = Mission(
            f"delivery_{random.randint(1000, 9999)}",
            random.choice(MissionGenerator.DELIVERY_NAMES),
            "Deliver the package to the drop-off point.",
            MissionType.DELIVERY,
            MissionDifficulty.EASY
        )
        mission.add_objective(Objective("goto", "Pick up the package", player_x, player_y))
        mission.add_objective(Objective("goto", "Deliver the package", target_x, target_y))
        mission.reward_money = random.randint(500, 2000)
        mission.time_limit = 120000  # 2 minutes
        return mission

    @staticmethod
    def generate_assassination(player_x: float, player_y: float, map_size: int) -> Mission:
        angle = random.uniform(0, 2 * math.pi)
        dist = random.randint(300, 1000)
        target_x = max(100, min(map_size * 32 - 100, player_x + math.cos(angle) * dist))
        target_y = max(100, min(map_size * 32 - 100, player_y + math.sin(angle) * dist))

        mission = Mission(
            f"assassination_{random.randint(1000, 9999)}",
            random.choice(MissionGenerator.ASSASSINATION_NAMES),
            "Eliminate the target.",
            MissionType.ASSASSINATION,
            MissionDifficulty.MEDIUM
        )
        mission.add_objective(Objective("goto", "Reach the target area", target_x, target_y))
        mission.add_objective(Objective("kill", "Eliminate the target", target_x, target_y))
        mission.reward_money = random.randint(2000, 5000)
        return mission

    @staticmethod
    def generate_steal_vehicle(player_x: float, player_y: float, map_size: int) -> Mission:
        angle = random.uniform(0, 2 * math.pi)
        dist = random.randint(400, 1200)
        target_x = max(100, min(map_size * 32 - 100, player_x + math.cos(angle) * dist))
        target_y = max(100, min(map_size * 32 - 100, player_y + math.sin(angle) * dist))

        vehicle_types = ["sedan", "sports", "motorcycle", "truck"]
        required_vehicle = random.choice(vehicle_types)

        mission = Mission(
            f"steal_vehicle_{random.randint(1000, 9999)}",
            random.choice(MissionGenerator.STEAL_VEHICLE_NAMES),
            f"Steal a {required_vehicle} and bring it back.",
            MissionType.STEAL_VEHICLE,
            MissionDifficulty.MEDIUM
        )
        mission.add_objective(Objective("goto", "Find the vehicle", target_x, target_y))
        mission.add_objective(Objective("collect", "Steal the vehicle", target_x, target_y))
        mission.reward_money = random.randint(1000, 3000)
        mission.reward_vehicles = [required_vehicle]
        return mission

    @staticmethod
    def generate_collection(player_x: float, player_y: float, map_size: int) -> Mission:
        num_collections = random.randint(3, 5)
        mission = Mission(
            f"collection_{random.randint(1000, 9999)}",
            random.choice(MissionGenerator.COLLECTION_NAMES),
            f"Collect money from {num_collections} locations.",
            MissionType.COLLECTION,
            MissionDifficulty.MEDIUM
        )

        for i in range(num_collections):
            angle = random.uniform(0, 2 * math.pi)
            dist = random.randint(200, 800)
            tx = max(100, min(map_size * 32 - 100, player_x + math.cos(angle) * dist))
            ty = max(100, min(map_size * 32 - 100, player_y + math.sin(angle) * dist))
            obj = Objective("collect", f"Collect payment {i+1}/{num_collections}", tx, ty)
            obj.required = 1
            mission.add_objective(obj)

        mission.reward_money = random.randint(3000, 8000)
        return mission

    @staticmethod
    def generate_survival(player_x: float, player_y: float, map_size: int) -> Mission:
        mission = Mission(
            f"survival_{random.randint(1000, 9999)}",
            random.choice(MissionGenerator.SURVIVAL_NAMES),
            "Survive 5-star wanted level for 2 minutes.",
            MissionType.SURVIVAL,
            MissionDifficulty.VERY_HARD
        )
        mission.add_objective(Objective("survive", "Survive!", player_x, player_y))
        mission.time_limit = 120000
        mission.reward_money = random.randint(5000, 15000)
        return mission

    @staticmethod
    def generate_random(player_x: float, player_y: float, map_size: int) -> Mission:
        """Generate a random mission type."""
        generators = [
            MissionGenerator.generate_delivery,
            MissionGenerator.generate_assassination,
            MissionGenerator.generate_steal_vehicle,
            MissionGenerator.generate_collection,
        ]
        return random.choice(generators)(player_x, player_y, map_size)


class MissionDirector:
    """Manages all missions in the game."""

    def __init__(self):
        self.all_missions: Dict[str, Mission] = {}
        self.active_missions: List[Mission] = []
        self.completed_missions: List[str] = []
        self.failed_missions: List[str] = []
        self.story_progress = 0
        self.available_missions: List[str] = []

        self._init_story_missions()

    def _init_story_missions(self):
        """Initialize story missions."""
        # Story mission 1: Tutorial
        m1 = Mission("story_1", "Welcome to the City", "Meet your contact downtown.",
                       MissionType.STORY, MissionDifficulty.EASY)
        m1.add_objective(Objective("goto", "Go to the meeting point", 1600, 1600))
        m1.reward_money = 1000
        m1.reward_weapons = ["pistol"]
        self.all_missions["story_1"] = m1

        # Story mission 2: First job
        m2 = Mission("story_2", "Your First Job", "Deliver a package across town.",
                       MissionType.STORY, MissionDifficulty.EASY)
        m2.prerequisites = ["story_1"]
        m2.add_objective(Objective("goto", "Pick up the package", 1600, 1600))
        m2.add_objective(Objective("goto", "Deliver to the drop-off", 3200, 2400))
        m2.reward_money = 2500
        self.all_missions["story_2"] = m2

        # Story mission 3: Heist prep
        m3 = Mission("story_3", "Heist Preparation", "Steal a getaway car.",
                       MissionType.STORY, MissionDifficulty.MEDIUM)
        m3.prerequisites = ["story_2"]
        m3.add_objective(Objective("goto", "Find the car", 2400, 3200))
        m3.add_objective(Objective("collect", "Steal the car", 2400, 3200))
        m3.add_objective(Objective("goto", "Drive to the safehouse", 1600, 2400))
        m3.reward_money = 5000
        m3.reward_weapons = ["shotgun"]
        self.all_missions["story_3"] = m3

        # Story mission 4: Hit
        m4 = Mission("story_4", "Silence the Witness", "Eliminate the snitch.",
                       MissionType.STORY, MissionDifficulty.MEDIUM)
        m4.prerequisites = ["story_3"]
        m4.add_objective(Objective("goto", "Find the target", 4000, 3200))
        m4.add_objective(Objective("kill", "Eliminate the target", 4000, 3200))
        m4.add_objective(Objective("escape", "Escape the area", 3200, 2400))
        m4.reward_money = 8000
        m4.reward_weapons = ["silenced_pistol"]
        self.all_missions["story_4"] = m4

        # Story mission 5: The Big Score
        m5 = Mission("story_5", "The Big Score", "Rob the bank.",
                       MissionType.STORY, MissionDifficulty.HARD)
        m5.prerequisites = ["story_4"]
        m5.add_objective(Objective("goto", "Meet the crew", 1600, 1600))
        m5.add_objective(Objective("goto", "Get the weapons", 2400, 1600))
        m5.add_objective(Objective("goto", "Hit the bank", 3200, 1600))
        m5.add_objective(Objective("kill", "Clear the guards", 3200, 1600))
        m5.add_objective(Objective("collect", "Grab the cash", 3200, 1600))
        m5.add_objective(Objective("escape", "Escape to the safehouse", 1600, 3200))
        m5.reward_money = 25000
        m5.reward_weapons = ["ak47", "rpg"]
        self.all_missions["story_5"] = m5

        self.available_missions = ["story_1"]

    def update(self, current_time: int):
        """Update all active missions."""
        for mission in self.active_missions:
            mission.update(current_time)

            # Check completion
            if mission.all_objectives_complete:
                self._complete_mission(mission)
            elif mission.failed:
                self._fail_mission(mission)

        # Clean up
        self.active_missions = [m for m in self.active_missions if m.active and not m.failed]

    def _complete_mission(self, mission: Mission):
        """Handle mission completion."""
        mission.active = False
        mission.completed = True
        self.completed_missions.append(mission.mission_id)

        # Unlock next story missions
        for m in self.all_missions.values():
            if m.mission_type == MissionType.STORY:
                if all(preq in self.completed_missions for preq in m.prerequisites):
                    if m.mission_id not in self.available_missions:
                        self.available_missions.append(m.mission_id)

    def _fail_mission(self, mission: Mission):
        """Handle mission failure."""
        mission.active = False
        self.failed_missions.append(mission.mission_id)

    def start_mission(self, mission_id: str, current_time: int) -> bool:
        """Start a mission."""
        if mission_id not in self.all_missions:
            return False
        mission = self.all_missions[mission_id]
        if mission.active or mission.completed:
            return False
        if mission_id not in self.available_missions:
            return False

        mission.start(current_time)
        self.active_missions.append(mission)
        self.available_missions.remove(mission_id)
        return True

    def generate_random_mission(self, player_x: float, player_y: float,
                                map_size: int) -> Mission:
        """Generate and start a random side mission."""
        mission = MissionGenerator.generate_random(player_x, player_y, map_size)
        self.all_missions[mission.mission_id] = mission
        return mission

    def get_active_missions(self) -> List[Mission]:
        return self.active_missions

    def get_available_missions(self) -> List[Mission]:
        return [self.all_missions[mid] for mid in self.available_missions
                if mid in self.all_missions]

    def get_waypoint(self) -> Optional[Tuple[float, float]]:
        """Get waypoint for current active mission objective."""
        for mission in self.active_missions:
            for obj in mission.objectives:
                if not obj.completed:
                    return (obj.target_x, obj.target_y)
        return None
