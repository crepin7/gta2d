"""
Game state management - handles all game logic and world simulation.
"""

import math
import random
import pygame
from typing import List, Dict, Optional, Tuple
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TILE_SIZE, MAP_SIZE, WORLD_WIDTH, WORLD_HEIGHT,
    PLAYER_SPEED, PLAYER_SPRINT_MULT, PLAYER_MAX_HEALTH, PLAYER_MAX_ARMOR,
    PLAYER_RADIUS, PLAYER_START_MONEY, PLAYER_RESPAWN_TIME,
    VEHICLE_TYPES, VEHICLE_RADIUS,
    NPC_SPEED, NPC_RADIUS, NPC_AGGRO_RANGE, NPC_FLEE_RANGE,
    POLICE_VEHICLE_SPEED, POLICE_SIGHT_RANGE, POLICE_SHOOT_RANGE, POLICE_FIRE_RATE,
    POLICE_HEALTH, SWAT_HEALTH, FBI_HEALTH,
    WANTED_LEVELS, WEAPONS, PICKUP_TYPES,
    DAY_LENGTH, TIME_SPEED,
    BLACK, WHITE, RED, GREEN, BLUE, YELLOW, ORANGE, PURPLE, CYAN, PINK,
    DARK_RED, DARK_GREEN, DARK_BLUE, GRAY, DARK_GRAY, LIGHT_GRAY,
    PALETTE, DEFAULT_FONT_SIZE, SMALL_FONT_SIZE, LARGE_FONT_SIZE, TITLE_FONT_SIZE,
    MAX_PARTICLES, MAX_BLOOD_SPLATS
)
from world.map_generator import MapGenerator
from world.map_data import (
    TILE_EMPTY, TILE_ROAD, TILE_SIDEWALK, TILE_BUILDING, TILE_GRASS,
    TILE_WATER, TILE_PARK, TILE_DIRT, TILE_HIGHWAY, TILE_BRIDGE, TILE_RAIL,
    TILE_SAND, TILE_CONCRETE, MINIMAP_COLORS, TILE_PROPERTIES
)
from entities.player import Player, Bullet
from entities.vehicle import Vehicle
from entities.npc import NPC, Cop, RegularCop, SWATCop, FBICop, PedestrianDirector
from camera import Camera
from effects import Effects, FloatingText
from audio import ProceduralAudio
from missions import Mission, MissionType, MissionDifficulty, MissionDirector
from save_system import SaveData, SaveManager


class GameTime:
    """Manages in-game time with day/night cycle."""

    def __init__(self):
        self.time_of_day = 0.3  # 0-1, 0.25=morning, 0.5=noon, 0.75=evening
        self.day_count = 0
        self.last_day_time = 0

    def update(self, dt_ms: float):
        self.time_of_day += dt_ms / DAY_LENGTH
        if self.time_of_day >= 1.0:
            self.time_of_day -= 1.0
            self.day_count += 1

    @property
    def hour(self) -> int:
        return int(self.time_of_day * 24)

    @property
    def minute(self) -> int:
        return int((self.time_of_day * 24 * 60) % 60)

    @property
    def is_night(self) -> bool:
        return self.time_of_day < 0.2 or self.time_of_day > 0.8

    @property
    def is_dawn(self) -> bool:
        return 0.18 < self.time_of_day < 0.28

    @property
    def is_dusk(self) -> bool:
        return 0.72 < self.time_of_day < 0.82

    @property
    def brightness(self) -> float:
        return 0.4 + 0.6 * max(0, (1 - abs(self.time_of_day - 0.5) * 2))

    def get_sky_color(self) -> Tuple[int, int, int]:
        b = int(20 + 210 * self.brightness)
        return (b // 2, b // 2 + 10, b)

    def format_time(self) -> str:
        return f"{self.hour:02d}:{self.minute:02d}"


class Pickup:
    """Collectible pickup item."""

    def __init__(self, x: float, y: float, pickup_type: str):
        self.x = x
        self.y = y
        self.pickup_type = pickup_type
        self.color = PICKUP_TYPES[pickup_type]["color"]
        self.value = PICKUP_TYPES[pickup_type]["value"]
        self.radius = 10
        self.alive = True
        self.bob_offset = random.uniform(0, 2 * math.pi)
        self.created_time = pygame.time.get_ticks()

    def update(self, dt: float):
        self.bob_offset += dt * 0.005

    def draw(self, surface, camera):
        sx, sy = camera.world_to_screen(self.x, self.y)
        zoom = camera.zoom
        bob = math.sin(self.bob_offset) * 2 * zoom

        # Glow
        glow_radius = int((self.radius + 4) * zoom)
        glow_surf = pygame.Surface((glow_radius * 2, glow_radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*self.color, 60), (glow_radius, glow_radius), glow_radius)
        surface.blit(glow_surf, (int(sx - glow_radius), int(sy - glow_radius + bob)))

        # Item
        pygame.draw.circle(surface, self.color, (int(sx), int(sy + bob)), int(self.radius * zoom))
        pygame.draw.circle(surface, WHITE, (int(sx), int(sy + bob)), int(self.radius * zoom), 1)

        # Icon
        if self.pickup_type == "health":
            # Cross
            pygame.draw.rect(surface, WHITE, (int(sx - 3 * zoom), int(sy - 1 * zoom + bob), int(6 * zoom), int(2 * zoom)))
            pygame.draw.rect(surface, WHITE, (int(sx - 1 * zoom), int(sy - 3 * zoom + bob), int(2 * zoom), int(6 * zoom)))
        elif self.pickup_type == "money":
            # Dollar sign
            font = pygame.font.Font(None, int(12 * zoom))
            txt = font.render("$", True, WHITE)
            surface.blit(txt, (int(sx - txt.get_width() // 2), int(sy - txt.get_height() // 2 + bob)))


class GameState:
    """Main game state manager."""

    def __init__(self, seed=None):
        # Core systems
        self.game_time = GameTime()
        self.camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.effects = Effects()
        self.floating_texts: List[FloatingText] = []
        self.audio = ProceduralAudio()

        # World
        self.map_gen = MapGenerator(seed=seed)
        self.game_map = self.map_gen.generate()
        self.map_seed = self.map_gen.seed

        # Player
        spawn = self.map_gen.get_spawn_point()
        self.player = Player(spawn[0], spawn[1])

        # Entities
        self.vehicles: List[Vehicle] = []
        self.npcs: List[NPC] = []
        self.cops: List[Cop] = []
        self.bullets: List[Bullet] = []
        self.pickups: List[Pickup] = []

        # Directors
        self.ped_director = PedestrianDirector()
        self.mission_director = MissionDirector()

        # Stats
        self.stats = {
            "kills": 0,
            "deaths": 0,
            "police_killed": 0,
            "civilians_killed": 0,
            "vehicles_destroyed": 0,
            "money_earned": 0,
            "shots_fired": 0,
            "distance_traveled": 0.0,
        }

        # State
        self.paused = False
        self.game_over = False
        self.current_district = ""
        self.district_timer = 0
        self.notification_queue = []
        self.notification_timer = 0

        # Spawn initial entities
        self._spawn_initial_entities()

    def _spawn_initial_entities(self):
        """Spawn initial vehicles, NPCs, and pickups."""
        road_tiles = []
        walkable_tiles = []
        for y in range(MAP_SIZE):
            for x in range(MAP_SIZE):
                tile = self.game_map[y][x]
                if tile in (TILE_ROAD, TILE_HIGHWAY):
                    road_tiles.append((x, y))
                if self.map_gen.is_walkable(x, y):
                    walkable_tiles.append((x, y))

        random.shuffle(road_tiles)
        random.shuffle(walkable_tiles)
        vehicle_types = list(VEHICLE_TYPES.keys())

        num_vehicles = min(30, len(road_tiles) // 6)
        for i in range(num_vehicles):
            if i < len(road_tiles):
                tx, ty = road_tiles[i]
                wx, wy = tx * TILE_SIZE + TILE_SIZE // 2, ty * TILE_SIZE + TILE_SIZE // 2
                vtype = random.choice(vehicle_types)
                self.vehicles.append(Vehicle(wx, wy, vtype))

        num_npcs = min(40, len(walkable_tiles) // 5)
        for i in range(num_npcs):
            if i < len(walkable_tiles):
                tx, ty = walkable_tiles[i]
                wx, wy = tx * TILE_SIZE + TILE_SIZE // 2, ty * TILE_SIZE + TILE_SIZE // 2
                self.npcs.append(NPC(wx, wy))

        for _ in range(15):
            if walkable_tiles:
                tx, ty = random.choice(walkable_tiles)
                wx, wy = tx * TILE_SIZE + TILE_SIZE // 2, ty * TILE_SIZE + TILE_SIZE // 2
                pickup_type = random.choice(list(PICKUP_TYPES.keys()))
                self.pickups.append(Pickup(wx, wy, pickup_type))

    def update(self, dt_ms: float, input_manager) -> bool:
        """Update game state. Returns False if game should quit."""
        if self.paused:
            return True

        current_time = pygame.time.get_ticks()
        self.game_time.update(dt_ms)

        # Update player
        self._update_player(dt_ms, input_manager, current_time)

        # Update wanted level
        self.player.wanted.update(current_time)
        self._update_wanted_response(current_time)

        # Update vehicles
        for vehicle in self.vehicles:
            vehicle.update(self.game_map, dt_ms / 16.0)

        # Update NPCs
        for npc in self.npcs:
            npc.update(dt_ms / 16.0, self.map_gen)

        # Update cops
        for cop in self.cops:
            bullet = cop.update(dt_ms / 16.0, self.map_gen, current_time)
            if bullet:
                self.bullets.append(bullet)

        # Update bullets
        for bullet in self.bullets:
            bullet.update(self.map_gen, dt_ms)

        # Bullet collisions
        self._handle_bullet_collisions(current_time)

        # Update pickups
        for pickup in self.pickups:
            pickup.update(dt_ms)
        self._check_pickup_collisions()

        # Update effects
        self.effects.update(dt_ms)
        self.floating_texts = [ft for ft in self.floating_texts if ft.alive]
        for ft in self.floating_texts:
            ft.update(dt_ms)

        # Update missions
        self.mission_director.update(current_time)
        self._update_missions(current_time)

        # Update camera
        cam_target_x = self.player.x
        cam_target_y = self.player.y
        if self.player.vehicle:
            cam_target_x = self.player.vehicle.x
            cam_target_y = self.player.vehicle.y
        self.camera.follow(cam_target_x, cam_target_y, dt_ms / 16.0)

        # Respawn NPCs (less frequently)
        if len(self.npcs) < 35 and random.random() < 0.05:
            self._spawn_npc()

        # Respawn vehicles
        if len(self.vehicles) < 25 and random.random() < 0.03:
            self._spawn_vehicle()

        # Respawn pickups
        if len(self.pickups) < 12 and random.random() < 0.02:
            self._spawn_pickup()

        # Clean up dead
        self.npcs = [n for n in self.npcs if n.alive]
        self.cops = [c for c in self.cops if c.alive]
        self.vehicles = [v for v in self.vehicles if v.alive]
        self.bullets = [b for b in self.bullets if b.alive]
        self.pickups = [p for p in self.pickups if p.alive]

        # District detection
        self._update_district()

        # Notifications
        self.notification_timer = max(0, self.notification_timer - dt_ms)
        if self.notification_timer <= 0 and self.notification_queue:
            self.notification_queue.pop(0)
            self.notification_timer = 3000

        # Game over check
        if not self.player.alive:
            self.game_over = True

        return True

    def _update_player(self, dt_ms: float, input_manager, current_time: int):
        """Update player from input."""
        # Movement
        dx, dy = input_manager.get_movement_vector()
        self.player.move_dx = dx
        self.player.move_dy = dy
        self.player.sprinting = input_manager.is_pressed("sprint")

        # Aim direction
        if not self.player.in_vehicle:
            mx, my = input_manager.mouse_pos
            world_mx, world_my = self.camera.screen_to_world(mx, my)
            self.player.direction = math.atan2(world_my - self.player.y, world_mx - self.player.x)

        # Shooting
        if input_manager.mouse_pressed(0) and not self.player.in_vehicle:
            mx, my = input_manager.mouse_pos
            world_mx, world_my = self.camera.screen_to_world(mx, my)
            new_bullets = self.player.shoot(world_mx, world_my, current_time)
            if new_bullets:
                self.bullets.extend(new_bullets)
                self.stats["shots_fired"] += 1
                weapon = self.player.inventory.current_weapon
                silenced = WEAPONS.get(weapon, {}).get("silenced", False)
                self.audio.play_weapon_sound(weapon, silenced)
                self.effects.muzzle_flash(self.player.x, self.player.y, self.player.direction)

        # Enter/exit vehicle
        if input_manager.is_just_pressed("enter_vehicle") or input_manager.is_just_pressed("exit_vehicle"):
            if self.player.in_vehicle:
                self.player.exit_vehicle()
                self.audio.play("ui_confirm", 0.5)
            else:
                # Find nearby vehicle
                for vehicle in self.vehicles:
                    if self.player.distance_to(vehicle) < 50:
                        if self.player.enter_vehicle(vehicle):
                            self.audio.play_vehicle_sound(vehicle.vehicle_type, "start")
                            self.floating_texts.append(FloatingText(
                                self.player.x, self.player.y - 30,
                                f"{vehicle.vehicle_type.upper()}", CYAN, 1500
                            ))
                        break

        # Weapon switch
        if input_manager.is_just_pressed("weapon_next"):
            self.player.inventory.next_weapon()
            self.audio.play("draw_weapon", 0.5)

        for i in range(10):
            if input_manager.is_just_pressed(f"weapon_{i}" if i > 0 else "weapon_0"):
                self.player.inventory.set_weapon(i - 1 if i > 0 else 0)
                self.audio.play("draw_weapon", 0.5)

        # Vehicle controls
        if self.player.in_vehicle and self.player.vehicle:
            v = self.player.vehicle
            if input_manager.is_pressed("up"):
                v.accelerate()
            if input_manager.is_pressed("down"):
                v.brake()
            if input_manager.is_pressed("left"):
                v.turn_left()
            if input_manager.is_pressed("right"):
                v.turn_right()
            if input_manager.is_just_pressed("honk"):
                self.audio.play_vehicle_sound(v.vehicle_type, "honk")
            if input_manager.is_pressed("shoot"):
                # Drive-by shooting
                mx, my = input_manager.mouse_pos
                world_mx, world_my = self.camera.screen_to_world(mx, my)
                new_bullets = self.player.shoot(world_mx, world_my, current_time)
                if new_bullets:
                    self.bullets.extend(new_bullets)

        # Update player entity
        self.player.update(dt_ms / 16.0, self.game_map, current_time)

    def _update_wanted_response(self, current_time: int):
        """Spawn police based on wanted level."""
        wanted = self.player.wanted.level
        if wanted <= 0:
            return

        if wanted in WANTED_LEVELS:
            data = WANTED_LEVELS[wanted]
            num_cops = data.get("police", 0)
            has_swat = data.get("swat", False)
            has_fbi = data.get("fbi", False)

            # Count active cops
            active_cops = len([c for c in self.cops if c.alive])
            if active_cops < num_cops:
                # Spawn cop
                self._spawn_cop(current_time)

    def _spawn_cop(self, current_time: int):
        """Spawn a cop at distance from player."""
        angle = random.uniform(0, 2 * math.pi)
        dist = random.randint(400, 700)
        px = self.player.x + math.cos(angle) * dist
        py = self.player.y + math.sin(angle) * dist
        px = max(100, min(WORLD_WIDTH - 100, px))
        py = max(100, min(WORLD_HEIGHT - 100, py))

        wanted = self.player.wanted.level
        if wanted >= 5:
            cop = FBICop(px, py)
        elif wanted >= 4:
            cop = SWATCop(px, py)
        else:
            cop = RegularCop(px, py)

        self.cops.append(cop)

    def _handle_bullet_collisions(self, current_time: int):
        """Handle bullet-entity collisions."""
        for bullet in self.bullets:
            if not bullet.alive:
                continue

            # Player bullets
            if bullet.shooter == self.player:
                # Hit NPCs
                for npc in self.npcs:
                    if npc.alive and bullet.distance_to(npc) < npc.radius + bullet.radius:
                        npc.take_damage(bullet.damage)
                        bullet.alive = False
                        self.effects.blood_splat(bullet.x, bullet.y)
                        self.floating_texts.append(FloatingText(
                            npc.x, npc.y - 20, f"-{int(bullet.damage)}", RED, 800
                        ))
                        if not npc.alive:
                            self.stats["kills"] += 1
                            self.stats["civilians_killed"] += 1
                            self.player.wanted.add_wanted(1, current_time)
                            self.player.give_money(-500)
                            # Drop pickup
                            if random.random() < 0.3:
                                self.pickups.append(Pickup(npc.x, npc.y, "money"))
                        break

                # Hit cops
                for cop in self.cops:
                    if cop.alive and bullet.distance_to(cop) < cop.radius + bullet.radius:
                        cop.take_damage(bullet.damage)
                        bullet.alive = False
                        self.effects.blood_splat(bullet.x, bullet.y)
                        self.floating_texts.append(FloatingText(
                            cop.x, cop.y - 20, f"-{int(bullet.damage)}", RED, 800
                        ))
                        if not cop.alive:
                            self.stats["kills"] += 1
                            self.stats["police_killed"] += 1
                            self.player.wanted.add_wanted(2, current_time)
                            self.player.give_money(-1000)
                        break

                # Hit vehicles
                for vehicle in self.vehicles:
                    if vehicle.alive and bullet.distance_to(vehicle) < vehicle.radius + bullet.radius:
                        vehicle.take_damage(bullet.damage)
                        bullet.alive = False
                        self.effects.bullet_spark(bullet.x, bullet.y, bullet.angle)
                        if not vehicle.alive:
                            self.stats["vehicles_destroyed"] += 1
                            self.player.wanted.add_wanted(1, current_time)
                            self.effects.explosion(vehicle.x, vehicle.y, 1.5)
                            self.camera.shake(8, 300)
                        break

            # Cop bullets hit player
            else:
                if bullet.distance_to(self.player) < self.player.radius + bullet.radius:
                    self.player.take_damage(bullet.damage)
                    bullet.alive = False
                    self.effects.blood_splat(bullet.x, bullet.y)
                    self.audio.play("player_hurt", 0.6)
                    self.camera.shake(4, 150)

    def _check_pickup_collisions(self):
        """Check player-pickup collisions."""
        for pickup in self.pickups:
            if pickup.alive and self.player.distance_to(pickup) < self.player.radius + pickup.radius:
                pickup.alive = False
                self._apply_pickup(pickup)

    def _apply_pickup(self, pickup: Pickup):
        """Apply pickup effect."""
        if pickup.pickup_type == "health":
            self.player.heal(pickup.value)
            self.floating_texts.append(FloatingText(
                self.player.x, self.player.y - 30,
                f"+{pickup.value} HP", GREEN, 1500
            ))
        elif pickup.pickup_type == "armor":
            self.player.heal_armor(pickup.value)
            self.floating_texts.append(FloatingText(
                self.player.x, self.player.y - 30,
                f"+{pickup.value} ARMOR", CYAN, 1500
            ))
        elif pickup.pickup_type == "money":
            self.player.give_money(pickup.value)
            self.floating_texts.append(FloatingText(
                self.player.x, self.player.y - 30,
                f"+${pickup.value}", YELLOW, 1500
            ))
        elif pickup.pickup_type == "ammo":
            weapon = self.player.inventory.current_weapon
            self.player.inventory.add_ammo(weapon, pickup.value)
            self.floating_texts.append(FloatingText(
                self.player.x, self.player.y - 30,
                f"+{pickup.value} AMMO", ORANGE, 1500
            ))

        self.audio.play("ui_pickup", 0.6)
        self.stats["money_earned"] += pickup.value if pickup.pickup_type == "money" else 0

    def _spawn_npc(self):
        """Spawn a new NPC."""
        for _ in range(10):
            x = random.randint(2, MAP_SIZE - 3)
            y = random.randint(2, MAP_SIZE - 3)
            if self.map_gen.is_walkable(x, y):
                wx, wy = x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2
                if abs(wx - self.player.x) > 400 or abs(wy - self.player.y) > 400:
                    self.npcs.append(NPC(wx, wy))
                    return

    def _spawn_vehicle(self):
        """Spawn a new vehicle on a road."""
        for _ in range(20):
            x = random.randint(2, MAP_SIZE - 3)
            y = random.randint(2, MAP_SIZE - 3)
            if self.game_map[y][x] in (TILE_ROAD, TILE_HIGHWAY):
                wx, wy = x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2
                if abs(wx - self.player.x) > 500 or abs(wy - self.player.y) > 500:
                    vtype = random.choice(list(VEHICLE_TYPES.keys()))
                    self.vehicles.append(Vehicle(wx, wy, vtype))
                    return

    def _spawn_pickup(self):
        """Spawn a new pickup."""
        for _ in range(10):
            x = random.randint(2, MAP_SIZE - 3)
            y = random.randint(2, MAP_SIZE - 3)
            if self.map_gen.is_walkable(x, y):
                wx, wy = x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2
                pickup_type = random.choice(list(PICKUP_TYPES.keys()))
                self.pickups.append(Pickup(wx, wy, pickup_type))
                return

    def _update_missions(self, current_time: int):
        """Update mission objectives."""
        for mission in self.mission_director.active_missions:
            for obj in mission.objectives:
                if obj.completed:
                    continue
                if obj.obj_type == "goto":
                    if abs(self.player.x - obj.target_x) < 50 and abs(self.player.y - obj.target_y) < 50:
                        obj.completed = True
                        self.audio.play("ui_confirm", 0.5)
                        self.floating_texts.append(FloatingText(
                            self.player.x, self.player.y - 40,
                            "Objective Complete!", GREEN, 2000
                        ))

    def _update_district(self):
        """Update current district display."""
        tx = int(self.player.x // TILE_SIZE)
        ty = int(self.player.y // TILE_SIZE)
        district = self.map_gen.get_district(tx, ty)
        if district != self.current_district:
            self.current_district = district
            self.district_timer = 3000
            self.notification_queue.append(f"Entering: {district.replace('_', ' ').title()}")
            self.notification_timer = 3000

    def draw(self, surface: pygame.Surface):
        """Draw the entire game."""
        # Sky
        surface.fill(self.game_time.get_sky_color())

        # Map
        self._draw_map(surface)

        # Pickups
        for pickup in self.pickups:
            if pickup.alive and self.camera.is_visible(pickup.x, pickup.y):
                pickup.draw(surface, self.camera)

        # Vehicles
        for vehicle in self.vehicles:
            if vehicle.alive and self.camera.is_visible(vehicle.x, vehicle.y):
                vehicle.draw(surface, self.camera)

        # NPCs
        for npc in self.npcs:
            if npc.alive and self.camera.is_visible(npc.x, npc.y):
                npc.draw(surface, self.camera)

        # Cops
        for cop in self.cops:
            if cop.alive and self.camera.is_visible(cop.x, cop.y):
                cop.draw(surface, self.camera)

        # Player
        if self.player.alive and not self.player.in_vehicle:
            self.player.draw(surface, self.camera)

        # Bullets
        for bullet in self.bullets:
            if bullet.alive:
                bullet.draw(surface, self.camera)

        # Effects
        self.effects.draw(surface, self.camera)

        # Floating texts
        for ft in self.floating_texts:
            ft.draw(surface, self.camera)

        # Night overlay
        if self.game_time.is_night:
            self._draw_night_overlay(surface)

    def _init_map_cache(self):
        """Pre-render map tiles to a cache surface."""
        # Create tile cache surfaces for each tile type
        self.tile_surfaces = {}
        for tile_type, props in TILE_PROPERTIES.items():
            surf = pygame.Surface((TILE_SIZE, TILE_SIZE))
            surf.fill(props["color"])
            if tile_type == TILE_ROAD:
                pygame.draw.rect(surf, (200, 200, 100), (TILE_SIZE // 2 - 1, 4, 2, TILE_SIZE - 8))
            elif tile_type == TILE_BUILDING:
                pygame.draw.rect(surf, (0, 0, 0), (0, 0, TILE_SIZE, TILE_SIZE), 1)
            elif tile_type == TILE_PARK:
                pygame.draw.circle(surf, (30, 100, 30), (TILE_SIZE // 2, TILE_SIZE // 2), TILE_SIZE // 4)
            self.tile_surfaces[tile_type] = surf

    def _draw_map(self, surface: pygame.Surface):
        """Draw visible map tiles using cached surfaces."""
        if not hasattr(self, 'tile_surfaces'):
            self._init_map_cache()

        cam_x, cam_y, cam_w, cam_h = self.camera.get_visible_bounds()
        start_x = max(0, int(cam_x // TILE_SIZE) - 1)
        start_y = max(0, int(cam_y // TILE_SIZE) - 1)
        end_x = min(MAP_SIZE, int((cam_x + cam_w) // TILE_SIZE) + 2)
        end_y = min(MAP_SIZE, int((cam_y + cam_h) // TILE_SIZE) + 2)

        for y in range(start_y, end_y):
            for x in range(start_x, end_x):
                tile = self.game_map[y][x]
                sx = int(x * TILE_SIZE - cam_x)
                sy = int(y * TILE_SIZE - cam_y)
                if tile in self.tile_surfaces:
                    surface.blit(self.tile_surfaces[tile], (sx, sy))

    def _draw_night_overlay(self, surface: pygame.Surface):
        """Draw night darkness overlay."""
        if self.game_time.is_night:
            tod = self.game_time.time_of_day
            alpha = 0
            if tod < 0.15:
                alpha = int(150 * (1 - tod / 0.15))
            elif tod > 0.85:
                alpha = int(150 * ((tod - 0.85) / 0.15))
            if alpha > 0:
                night = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                night.fill((0, 0, 30, min(150, alpha)))
                surface.blit(night, (0, 0))

    def get_save_data(self) -> SaveData:
        """Get current game state as save data."""
        save = SaveData()
        save.player_x = self.player.x
        save.player_y = self.player.y
        save.player_health = self.player.health
        save.player_armor = self.player.armor
        save.player_money = self.player.money
        save.player_direction = self.player.direction
        save.player_weapons = self.player.inventory.weapons
        save.player_current_weapon = self.player.inventory.current_weapon_idx
        save.player_ammo = dict(self.player.inventory.ammo)
        save.wanted_level = self.player.wanted.level
        save.wanted_points = self.player.wanted.points
        save.kills = self.stats["kills"]
        save.deaths = self.stats["deaths"]
        save.police_killed = self.stats["police_killed"]
        save.civilians_killed = self.stats["civilians_killed"]
        save.vehicles_destroyed = self.stats["vehicles_destroyed"]
        save.missions_completed = len(self.mission_director.completed_missions)
        save.story_progress = self.mission_director.story_progress
        save.completed_missions = self.mission_director.completed_missions
        save.map_seed = self.map_seed
        return save

    def load_save_data(self, save: SaveData):
        """Load game state from save data."""
        self.player.x = save.player_x
        self.player.y = save.player_y
        self.player.health = save.player_health
        self.player.armor = save.player_armor
        self.player.money = save.player_money
        self.player.direction = save.player_direction
        self.player.inventory.weapons = save.player_weapons
        self.player.inventory.current_weapon_idx = save.player_current_weapon
        self.player.inventory.ammo = save.player_ammo
        self.player.wanted.level = save.wanted_level
        self.player.wanted.points = save.wanted_points
        self.stats["kills"] = save.kills
        self.stats["deaths"] = save.deaths
        self.stats["police_killed"] = save.police_killed
        self.stats["civilians_killed"] = save.civilians_killed
        self.stats["vehicles_destroyed"] = save.vehicles_destroyed
        self.mission_director.completed_missions = save.completed_missions
        self.mission_director.story_progress = save.story_progress
