"""
UI components for GTA 2D top-down crime game.
Contains HUD, Minimap, PauseMenu, ShopMenu, PauseSplash, PhoneMenu.
All positions responsive to SCREEN_WIDTH / SCREEN_HEIGHT.
"""

import math
import random

import pygame

from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    BLACK, WHITE, RED, GREEN, BLUE, YELLOW, CYAN,
    DARK_GREEN, DARK_BLUE, GRAY, DARK_GRAY, LIGHT_GRAY,
    PALETTE, DEFAULT_FONT_SIZE, SMALL_FONT_SIZE, LARGE_FONT_SIZE,
    TITLE_FONT_SIZE, WEAPONS,
)

_font_cache = {}


def _font(size):
    if size not in _font_cache:
        _font_cache[size] = pygame.font.SysFont("arial", size, bold=True)
    return _font_cache[size]


def _lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def _lerp_color(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(_lerp(a, b, t)) for a, b in zip(c1, c2))


def _health_color(ratio):
    if ratio > 0.5:
        return _lerp_color(YELLOW, GREEN, (ratio - 0.5) * 2)
    return _lerp_color(RED, YELLOW, ratio * 2)


def _t(s, size, color):
    return _font(size).render(str(s), True, color)


def _bc(surface, txt, cx, cy):
    surface.blit(txt, txt.get_rect(center=(cx, cy)))


def _panel(surface, x, y, w, h, alpha=200):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((15, 15, 20, alpha))
    pygame.draw.rect(s, PALETTE["ui_primary"], (0, 0, w, h), 2, border_radius=8)
    surface.blit(s, (x, y))


def _overlay(surface, alpha=160):
    o = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    o.fill((0, 0, 0, alpha))
    surface.blit(o, (0, 0))


def _bar(surface, x, y, w, h, ratio, color, bg=DARK_GRAY, radius=5):
    ratio = max(0, min(1, ratio))
    pygame.draw.rect(surface, bg, (x, y, w, h), border_radius=radius)
    pygame.draw.rect(surface, color, (x, y, int(w * ratio), h), border_radius=radius)


def _star(surface, cx, cy, r, color):
    pts = []
    for i in range(10):
        angle = math.radians(i * 36 - 90)
        radius = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    pygame.draw.polygon(surface, color, pts)


class HUD:
    """Main heads-up display."""

    def __init__(self):
        self.pickups = []
        self.objective = ""
        self.objective_t = 0
        self.district = ""
        self.district_t = 0
        self.money = 0
        self.money_display = 0
        self.money_change = 0
        self.money_change_t = 0
        self.health = 100
        self.health_display = 100
        self.armor = 0
        self.armor_display = 0
        self.wanted = 0
        self.wanted_display = 0.0
        self.wanted_glow = 0
        self.wanted_shake = 0
        self.weapons = []
        self.current_weapon = None
        self.ammo = 0
        self.max_ammo = 0
        self.reloading = False
        self.reload_t = 0
        self.reload_dur = 0
        self.in_vehicle = False
        self.speed = 0
        self.vehicle_health = 0
        self.vehicle_max_health = 100

    def add_pickup(self, text, color=WHITE):
        self.pickups.append({
            "text": text, "color": color, "t": 0, "vy": -0.6,
            "x": SCREEN_WIDTH * 0.5 + random.uniform(-40, 40),
            "y": SCREEN_HEIGHT * 0.6,
        })

    def set_objective(self, text):
        self.objective = text
        self.objective_t = 4.0

    def set_district(self, name):
        self.district = name
        self.district_t = 3.5

    def update(self, game_state):
        dt = 1/60  # Fixed dt for HUD
        self.health = game_state.player.health
        self.armor = game_state.player.armor
        self.wanted = game_state.player.wanted.level
        self.money = game_state.player.money
        self.health_display = _lerp(self.health_display, self.health, dt * 6)
        self.armor_display = _lerp(self.armor_display, self.armor, dt * 6)
        self.wanted_display = _lerp(self.wanted_display, self.wanted, dt * 4)
        self.money_display = _lerp(self.money_display, self.money, dt * 10)
        for attr in ("money_change_t", "objective_t", "district_t"):
            v = getattr(self, attr)
            if v > 0:
                setattr(self, attr, v - dt)
        self.wanted_glow = max(0, self.wanted_glow - dt * 2)
        self.wanted_shake = max(0, self.wanted_shake - dt * 5)
        for p in self.pickups:
            p["t"] += dt
            p["y"] += p["vy"]
        self.pickups = [p for p in self.pickups if p["t"] < 2.5]

    def draw(self, surface, game_state=None):
        sx = random.uniform(-1, 1) * self.wanted_shake * 6
        sy = random.uniform(-1, 1) * self.wanted_shake * 6
        # wanted stars
        x = SCREEN_WIDTH // 2 + sx
        y = 18 + sy
        size, gap, total = 22, 6, 6
        start_x = x - (total * (size + gap)) // 2
        glow = self.wanted_glow
        for i in range(total):
            cx = start_x + i * (size + gap) + size // 2
            cy = y + size // 2
            filled = i < int(round(self.wanted_display))
            partial = 0.0
            if i == int(math.floor(self.wanted_display)):
                partial = self.wanted_display - math.floor(self.wanted_display)
            if filled:
                col = YELLOW
                if glow > 0 and i == int(round(self.wanted)) - 1:
                    col = _lerp_color(YELLOW, WHITE, glow)
                _star(surface, cx, cy, size // 2, col)
            elif partial > 0:
                _star(surface, cx, cy, size // 2, DARK_GRAY)
                # Draw partial star using a clip region
                clip_rect = pygame.Rect(cx - size // 2, cy - size // 2, int(size * partial), size)
                surface.set_clip(clip_rect)
                _star(surface, cx, cy, size // 2, YELLOW)
                surface.set_clip(None)
            else:
                _star(surface, cx, cy, size // 2, DARK_GRAY)
        # health + armor
        hx = 20 + sx
        hy = SCREEN_HEIGHT - 70 + sy
        hw = int(SCREEN_WIDTH * 0.18)
        hh = 22
        if self.armor_display > 0:
            ay = hy - 18
            _panel(surface, hx - 4, ay - 2, hw + 8, 16, alpha=180)
            _bar(surface, hx, ay, hw, 12, self.armor_display / 100, CYAN, radius=4)
        _panel(surface, hx - 4, hy - 2, hw + 8, hh + 4, alpha=180)
        _bar(surface, hx, hy, hw, hh, self.health_display / 100,
             _health_color(self.health_display / 100))
        surface.blit(_t(f"{max(0, int(self.health))}", SMALL_FONT_SIZE, WHITE),
                     (hx + hw + 8, hy - 2))
        # money
        mx = 20 + sx
        my = SCREEN_HEIGHT - 110 + sy
        surface.blit(_t(f"${int(self.money_display):,}", LARGE_FONT_SIZE,
                        PALETTE["ui_primary"]), (mx, my))
        if self.money_change_t > 0 and self.money_change != 0:
            col = GREEN if self.money_change > 0 else RED
            sign = "+" if self.money_change > 0 else ""
            surface.blit(_t(f"{sign}${abs(int(self.money_change))}",
                            DEFAULT_FONT_SIZE, col), (mx, my - 22))
        # weapon wheel
        if self.weapons:
            wx, wy, wsize = SCREEN_WIDTH - 150, SCREEN_HEIGHT - 70, 54
            for i, w in enumerate(self.weapons[:6]):
                wpx = wx + (i % 3) * (wsize + 6)
                wpy = wy + (i // 3) * (wsize + 6)
                active = w == self.current_weapon
                _panel(surface, wpx, wpy, wsize, wsize,
                       alpha=160 if not active else 220)
                pygame.draw.rect(surface,
                                 PALETTE["ui_primary"] if active else DARK_GRAY,
                                 (wpx, wpy, wsize, wsize), 2, border_radius=6)
                name = WEAPONS.get(w, {}).get("name", w)
                abbr = "".join(n[0] for n in name.split()[:2])
                _bc(surface, _t(abbr, SMALL_FONT_SIZE, WHITE),
                    wpx + wsize // 2, wpy + wsize // 2)
        # ammo
        if self.current_weapon:
            ax, ay = SCREEN_WIDTH - 150, SCREEN_HEIGHT - 90
            if self.reloading:
                ratio = self.reload_t / max(1, self.reload_dur)
                _panel(surface, ax, ay, 170, 14, alpha=180)
                pygame.draw.rect(surface, YELLOW,
                                 (ax + 2, ay + 2, int(166 * ratio), 10),
                                 border_radius=3)
                surface.blit(_t("RELOADING", SMALL_FONT_SIZE, YELLOW),
                             (ax, ay - 18))
            else:
                m = self.max_ammo
                surface.blit(_t(f"{self.ammo} / {m if m != float('inf') else '∞'}",
                                LARGE_FONT_SIZE, WHITE), (ax, ay))
        # speedometer
        if self.in_vehicle:
            cx, cy, r = SCREEN_WIDTH - 110, SCREEN_HEIGHT - 180, 70
            _panel(surface, cx - r - 10, cy - r - 10, r * 2 + 20, r * 2 + 40,
                   alpha=180)
            start, end = math.radians(135), math.radians(405)
            pygame.draw.arc(surface, DARK_GRAY,
                            (cx - r, cy - r, r * 2, r * 2), start, end, 6)
            speed_ratio = max(0, min(1, self.speed / 10))
            arc_end = start + (end - start) * speed_ratio
            pygame.draw.arc(surface,
                            PALETTE["ui_primary"] if speed_ratio < 0.8 else RED,
                            (cx - r, cy - r, r * 2, r * 2), start, arc_end, 6)
            angle = start + (end - start) * speed_ratio - math.pi / 2
            nx, ny = cx + math.cos(angle) * (r - 10), cy + math.sin(angle) * (r - 10)
            pygame.draw.line(surface, RED, (cx, cy), (nx, ny), 3)
            _bc(surface, _t(f"{int(self.speed * 20)}", DEFAULT_FONT_SIZE, WHITE),
                cx, cy + 14)
            if self.vehicle_max_health > 0:
                hr = self.vehicle_health / self.vehicle_max_health
                _bar(surface, cx - r, cy + r + 14, r * 2, 6, hr,
                     _health_color(hr), radius=3)
        # district
        if self.district_t > 0:
            alpha = min(255, int(self.district_t * 170))
            txt = _t(self.district.upper(), LARGE_FONT_SIZE, PALETTE["ui_primary"])
            txt.set_alpha(alpha)
            _bc(surface, txt, SCREEN_WIDTH // 2, 80)
        # objective
        if self.objective_t > 0:
            alpha = min(255, int(self.objective_t * 170))
            txt = _t(self.objective, DEFAULT_FONT_SIZE, WHITE)
            txt.set_alpha(alpha)
            bg = pygame.Surface((txt.get_width() + 20, txt.get_height() + 10),
                                pygame.SRCALPHA)
            bg.fill((15, 15, 20, int(alpha * 0.8)))
            _bc(surface, bg, SCREEN_WIDTH // 2, 50)
            _bc(surface, txt, SCREEN_WIDTH // 2, 50)
        # pickups
        for p in self.pickups:
            alpha = max(0, min(255, int((1 - p["t"] / 2.5) * 255)))
            txt = _t(p["text"], DEFAULT_FONT_SIZE, p["color"])
            txt.set_alpha(alpha)
            surface.blit(txt, (int(p["x"]), int(p["y"])))


class Minimap:
    """Circular minimap that rotates so player is always up."""

    def __init__(self, radius=110):
        self.radius = radius
        self.x = radius + 20
        self.y = radius + 80
        self.zoom = 0.05
        self.min_zoom = 0.02
        self.max_zoom = 0.12
        self.waypoint = None
        self.districts = []

    def world_to_map(self, px, py, player_pos, angle):
        dx = (px - player_pos[0]) * self.zoom
        dy = (py - player_pos[1]) * self.zoom
        cos_a, sin_a = math.cos(-angle), math.sin(-angle)
        return dx * cos_a - dy * sin_a, dx * sin_a + dy * cos_a

    def set_waypoint(self, pos):
        self.waypoint = pos

    def zoom_in(self):
        self.zoom = min(self.max_zoom, self.zoom * 1.2)

    def zoom_out(self):
        self.zoom = max(self.min_zoom, self.zoom / 1.2)

    def draw(self, surface, game_state=None):
        if game_state is None:
            return
        player_pos = (game_state.player.x, game_state.player.y)
        player_angle = game_state.player.direction
        r = self.radius
        cx, cy = r, r
        mask = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(mask, (0, 0, 0, 180), (cx, cy), r)
        # Player as dot in center
        pygame.draw.circle(mask, (255, 50, 50), (cx, cy), 4)
        # Police as blue dots
        for cop in game_state.cops:
            if cop.alive:
                rx = (cop.x - player_pos[0]) * 0.05
                ry = (cop.y - player_pos[1]) * 0.05
                if rx * rx + ry * ry < r * r:
                    pygame.draw.circle(mask, BLUE, (int(cx + rx), int(cy + ry)), 3)
        # Border
        pygame.draw.circle(mask, PALETTE["ui_primary"], (cx, cy), r, 3)
        surface.blit(mask, (self.x - r, self.y - r))
        _bc(surface, _t("N", SMALL_FONT_SIZE, PALETTE["ui_primary"]),
            self.x, self.y - r - 10)


class PauseMenu:
    """Pause overlay with resume, settings, quit."""

    def __init__(self):
        self.active = False
        self.options = ["Resume", "Settings", "Quit"]
        self.index = 0
        self.volume = 0.7
        self.screen_shake = True
        self.show_fps = False
        self.stats = {"kills": 0, "money_earned": 0, "time_played": 0}
        self.mode = "main"

    def toggle(self):
        self.active = not self.active
        self.mode = "main"
        self.index = 0

    def update(self, input_manager):
        """Update from InputManager. Returns action string or None."""
        if not self.active:
            return None
        if self.mode == "main":
            if input_manager.is_just_pressed("up"):
                self.index = (self.index - 1) % len(self.options)
            elif input_manager.is_just_pressed("down"):
                self.index = (self.index + 1) % len(self.options)
            elif input_manager.is_just_pressed("confirm"):
                choice = self.options[self.index]
                if choice == "Resume":
                    self.active = False
                    return "resume"
                if choice == "Settings":
                    self.mode = "settings"
                    self.index = 0
                elif choice == "Quit":
                    return "quit"
        elif self.mode == "settings":
            if input_manager.is_just_pressed("up"):
                self.index = (self.index - 1) % 4
            elif input_manager.is_just_pressed("down"):
                self.index = (self.index + 1) % 4
            elif input_manager.is_just_pressed("left"):
                self._adjust(-1)
            elif input_manager.is_just_pressed("right"):
                self._adjust(1)
            elif input_manager.is_just_pressed("menu"):
                self.mode = "main"
                self.index = 0
        return None

    def handle_key(self, key):
        if not self.active:
            return None
        if self.mode == "main":
            if key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % len(self.options)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % len(self.options)
            elif key in (pygame.K_RETURN, pygame.K_SPACE):
                choice = self.options[self.index]
                if choice == "Resume":
                    self.active = False
                    return "resume"
                if choice == "Settings":
                    self.mode = "settings"
                    self.index = 0
                elif choice == "Quit":
                    return "quit"
        elif self.mode == "settings":
            if key in (pygame.K_UP, pygame.K_w):
                self.index = (self.index - 1) % 4
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.index = (self.index + 1) % 4
            elif key in (pygame.K_LEFT, pygame.K_a):
                self._adjust(-1)
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self._adjust(1)
            elif key == pygame.K_ESCAPE:
                self.mode = "main"
                self.index = 0
        return None

    def _adjust(self, direction):
        if self.index == 0:
            self.volume = max(0, min(1, self.volume + direction * 0.1))
        elif self.index == 1:
            self.screen_shake = not self.screen_shake
        elif self.index == 2:
            self.show_fps = not self.show_fps

    def draw(self, surface, fps=0):
        if not self.active:
            return
        _overlay(surface)
        _bc(surface, _t("PAUSED", TITLE_FONT_SIZE, PALETTE["ui_primary"]),
            SCREEN_WIDTH // 2, 120)
        if self.mode == "main":
            for i, opt in enumerate(self.options):
                col = PALETTE["ui_primary"] if i == self.index else WHITE
                _bc(surface, _t(opt, LARGE_FONT_SIZE, col),
                    SCREEN_WIDTH // 2, 260 + i * 60)
            sy = 260 + len(self.options) * 60 + 20
            for k, v in self.stats.items():
                s = _t(f"{k.replace('_', ' ').title()}: {v}",
                       SMALL_FONT_SIZE, LIGHT_GRAY)
                _bc(surface, s, SCREEN_WIDTH // 2, sy)
                sy += 22
        elif self.mode == "settings":
            settings = [
                ("Volume", f"{int(self.volume * 100)}%"),
                ("Screen Shake", "On" if self.screen_shake else "Off"),
                ("Show FPS", "On" if self.show_fps else "Off"),
                ("Back", ""),
            ]
            for i, (name, val) in enumerate(settings):
                col = PALETTE["ui_primary"] if i == self.index else WHITE
                _bc(surface, _t(f"{name}  {val}", LARGE_FONT_SIZE, col),
                    SCREEN_WIDTH // 2, 260 + i * 60)
        if self.show_fps:
            surface.blit(_t(f"FPS: {fps}", SMALL_FONT_SIZE, GREEN),
                         (SCREEN_WIDTH - 90, 10))


class ShopMenu:
    """Weapon shop with grid, categories, ammo buying."""

    CATEGORIES = ["Melee", "Pistols", "SMGs", "Rifles", "Shotguns", "Heavy",
                  "Throwables"]
    CAT_MAP = {"melee": "Melee", "gun": "Pistols", "rocket": "Heavy",
               "throwable": "Throwables", "stun": "Melee"}
    PRICES = {
        "pistol": 500, "silenced_pistol": 1200, "shotgun": 2000,
        "pump_shotgun": 3500, "uzi": 2500, "mp5": 4000, "ak47": 6000,
        "m4": 8000, "rifle": 10000, "rpg": 15000, "smg": 2200,
        "grenade": 800, "molotov": 600, "minigun": 20000, "sawed_off": 1800,
        "taser": 1500,
    }
    AMMO_PRICE = 50

    def __init__(self):
        self.active = False
        self.cat_index = 0
        self.index = 0
        self.money = 0
        self.owned = set()
        self.ammo = {}
        self.confirm = None
        self.message = ""
        self.message_t = 0

    def toggle(self):
        self.active = not self.active
        self.index = 0
        self.confirm = None

    def current_weapons(self):
        cat = self.CATEGORIES[self.cat_index]
        return [k for k, w in WEAPONS.items()
                if k != "fists" and self.CAT_MAP.get(w.get("type", "gun"),
                                                     "Pistols") == cat]

    def handle_key(self, key):
        if not self.active:
            return None
        weapons = self.current_weapons()
        cols = 3
        if self.confirm:
            if key in (pygame.K_y, pygame.K_RETURN):
                return self._purchase(self.confirm)
            if key in (pygame.K_n, pygame.K_ESCAPE):
                self.confirm = None
            return None
        if key in (pygame.K_LEFT, pygame.K_a):
            self.index = (self.index - 1) % max(1, len(weapons))
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self.index = (self.index + 1) % max(1, len(weapons))
        elif key in (pygame.K_UP, pygame.K_w):
            self.index = (self.index - cols) % max(1, len(weapons))
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + cols) % max(1, len(weapons))
        elif key == pygame.K_TAB:
            self.cat_index = (self.cat_index + 1) % len(self.CATEGORIES)
            self.index = 0
        elif key == pygame.K_b and weapons:
            w = weapons[self.index]
            if w not in self.owned:
                self.confirm = w
            elif self.money >= self.AMMO_PRICE:
                self.money -= self.AMMO_PRICE
                self.ammo[w] = self.ammo.get(w, 0) + 50
                self._msg(f"+50 ammo for {WEAPONS[w]['name']}")
            else:
                self._msg("Not enough money")
        elif key == pygame.K_ESCAPE:
            self.active = False
        return None

    def _msg(self, text):
        self.message = text
        self.message_t = 2.0

    def _purchase(self, key):
        price = self.PRICES.get(key, 99999)
        if self.money >= price:
            self.money -= price
            self.owned.add(key)
            self.ammo[key] = WEAPONS[key].get("ammo", 0) // 2
            self._msg(f"Bought {WEAPONS[key]['name']}")
        else:
            self._msg("Not enough money")
        self.confirm = None
        return ("buy", key)

    def update(self, dt):
        if self.message_t > 0:
            self.message_t -= dt

    def draw(self, surface):
        if not self.active:
            return
        _overlay(surface, 200)
        _bc(surface, _t("AMMUNATION", TITLE_FONT_SIZE, PALETTE["ui_primary"]),
            SCREEN_WIDTH // 2, 50)
        surface.blit(_t(f"${int(self.money):,}", LARGE_FONT_SIZE, GREEN),
                     (SCREEN_WIDTH - 250, 40))
        cat_y = 110
        for i, cat in enumerate(self.CATEGORIES):
            col = PALETTE["ui_primary"] if i == self.cat_index else WHITE
            surface.blit(_t(cat, DEFAULT_FONT_SIZE, col),
                         (60 + i * (SCREEN_WIDTH - 120) // len(self.CATEGORIES),
                          cat_y))
        weapons = self.current_weapons()
        cols, cell_w, cell_h = 3, 200, 120
        start_x = (SCREEN_WIDTH - cols * cell_w) // 2 + cell_w // 2
        start_y = 180
        for i, w in enumerate(weapons):
            cx = start_x + (i % cols) * cell_w
            cy = start_y + (i // cols) * cell_h
            rect = pygame.Rect(cx - cell_w // 2 + 6, cy - cell_h // 2,
                               cell_w - 12, cell_h)
            owned = w in self.owned
            sel = i == self.index
            pygame.draw.rect(surface, DARK_GRAY if not sel else (40, 40, 50),
                             rect, border_radius=8)
            border = PALETTE["ui_primary"] if sel else (GRAY if not owned else DARK_GREEN)
            pygame.draw.rect(surface, border, rect, 2, border_radius=8)
            _bc(surface, _t(WEAPONS[w]["name"], DEFAULT_FONT_SIZE, WHITE),
                cx, cy - 20)
            price = self.PRICES.get(w, 0)
            pcol = GREEN if owned else (YELLOW if self.money >= price else RED)
            _bc(surface, _t("OWNED" if owned else f"${price}",
                            DEFAULT_FONT_SIZE, pcol), cx, cy + 10)
            _bc(surface, _t(f"DMG {WEAPONS[w]['damage']}", SMALL_FONT_SIZE,
                            LIGHT_GRAY), cx, cy + 34)
        hint = _t("TAB: category  B: buy/ammo  arrows: navigate  ESC: leave",
                  SMALL_FONT_SIZE, LIGHT_GRAY)
        _bc(surface, hint, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 30)
        if self.confirm:
            w = self.confirm
            dlg = pygame.Surface((420, 160), pygame.SRCALPHA)
            dlg.fill((10, 10, 15, 230))
            pygame.draw.rect(dlg, PALETTE["ui_primary"],
                             (0, 0, 420, 160), 2, border_radius=10)
            q = _t(f"Buy {WEAPONS[w]['name']} for ${self.PRICES.get(w, 0)}?",
                   DEFAULT_FONT_SIZE, WHITE)
            _bc(dlg, q, 210, 50)
            yn = _t("Y: Yes    N: No", DEFAULT_FONT_SIZE, YELLOW)
            _bc(dlg, yn, 210, 110)
            _bc(surface, dlg, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        if self.message_t > 0:
            alpha = min(255, int(self.message_t * 170))
            mtxt = _t(self.message, LARGE_FONT_SIZE, PALETTE["ui_success"])
            mtxt.set_alpha(alpha)
            _bc(surface, mtxt, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 80)


class PauseSplash:
    """Title / welcome screen."""

    def __init__(self):
        self.active = True
        self.options = ["New Game", "Continue", "Settings", "Credits"]
        self.index = 0
        self.t = 0
        self.city_points = self._make_city()

    def _make_city(self):
        return [(x, SCREEN_HEIGHT - random.randint(40, 200))
                for x in range(0, SCREEN_WIDTH, 30)]

    def handle_key(self, key):
        if key in (pygame.K_UP, pygame.K_w):
            self.index = (self.index - 1) % len(self.options)
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + 1) % len(self.options)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            return self.options[self.index].lower().replace(" ", "_")
        return None

    def update(self, input_manager=None):
        self.t += 1/60
        if random.random() < 0.05:
            self.city_points = self._make_city()
        # Handle input
        if input_manager:
            if input_manager.is_just_pressed("up"):
                self.index = (self.index - 1) % len(self.options)
            elif input_manager.is_just_pressed("down"):
                self.index = (self.index + 1) % len(self.options)
            elif input_manager.is_just_pressed("interact") or input_manager.is_just_pressed("menu"):
                return self.options[self.index].lower().replace(" ", "_")
        return None

    def draw(self, surface):
        surface.fill(BLACK)
        for x, y in self.city_points:
            h = SCREEN_HEIGHT - y
            flicker = random.randint(-10, 10) if random.random() < 0.3 else 0
            pygame.draw.rect(surface, DARK_GRAY, (x, y, 28, h))
            if random.random() < 0.4:
                pygame.draw.rect(surface, YELLOW,
                                 (x + 4, y + 10 + flicker, 4, 4))
        glow = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        glow.fill((0, 0, 0, 120))
        surface.blit(glow, (0, 0))
        pulse = 1.0 + 0.05 * math.sin(self.t * 3)
        _bc(surface, _t("GTA 2D", int(TITLE_FONT_SIZE * pulse),
                        PALETTE["ui_primary"]), SCREEN_WIDTH // 2, 140)
        _bc(surface, _t("OPEN WORLD CRIME", DEFAULT_FONT_SIZE, LIGHT_GRAY),
            SCREEN_WIDTH // 2, 200)
        for i, opt in enumerate(self.options):
            col = PALETTE["ui_primary"] if i == self.index else WHITE
            _bc(surface, _t(opt, LARGE_FONT_SIZE, col),
                SCREEN_WIDTH // 2, 320 + i * 60)


class PhoneMenu:
    """In-game smartphone."""

    def __init__(self):
        self.active = False
        self.tab = "missions"
        self.index = 0
        self.missions = []
        self.contacts = [
            {"name": "Taxi", "action": "Call Taxi"},
            {"name": "Backup", "action": "Call Backup"},
            {"name": "Lawyer", "action": "Call Lawyer"},
        ]
        self.balance = 0
        self.deposit_amt = 1000

    def toggle(self):
        self.active = not self.active
        self.index = 0

    def handle_key(self, key):
        if not self.active:
            return None
        items = self._current_items()
        if key in (pygame.K_LEFT, pygame.K_a):
            tabs = self._tabs()
            self.tab = tabs[(tabs.index(self.tab) - 1) % 4]
            self.index = 0
        elif key in (pygame.K_RIGHT, pygame.K_d):
            tabs = self._tabs()
            self.tab = tabs[(tabs.index(self.tab) + 1) % 4]
            self.index = 0
        elif key in (pygame.K_UP, pygame.K_w):
            self.index = (self.index - 1) % max(1, len(items))
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + 1) % max(1, len(items))
        elif key in (pygame.K_RETURN, pygame.K_SPACE) and items:
            return (self.tab, self.index)
        elif key == pygame.K_ESCAPE:
            self.active = False
        return None

    def _tabs(self):
        return ["missions", "contacts", "bank", "settings"]

    def _current_items(self):
        if self.tab == "missions":
            return self.missions
        if self.tab == "contacts":
            return self.contacts
        if self.tab == "bank":
            return ["Deposit", "Withdraw"]
        return ["Volume", "Brightness"]

    def draw(self, surface):
        if not self.active:
            return
        pw, ph = 420, 600
        px = (SCREEN_WIDTH - pw) // 2
        py = (SCREEN_HEIGHT - ph) // 2
        phone = pygame.Surface((pw, ph), pygame.SRCALPHA)
        phone.fill((10, 10, 15, 235))
        pygame.draw.rect(phone, PALETTE["ui_primary"], (0, 0, pw, ph), 3,
                         border_radius=20)
        tabs = self._tabs()
        tab_names = ["Missions", "Contacts", "Bank", "Settings"]
        for i, name in enumerate(tab_names):
            col = PALETTE["ui_primary"] if tabs[i] == self.tab else WHITE
            phone.blit(_t(name, SMALL_FONT_SIZE, col),
                       (20 + i * (pw - 40) // 4, 20))
        items = self._current_items()
        y = 70
        if self.tab == "bank":
            phone.blit(_t(f"Balance: ${self.balance:,}", DEFAULT_FONT_SIZE,
                           GREEN), (20, y))
            y += 40
        for i, item in enumerate(items):
            col = PALETTE["ui_primary"] if i == self.index else WHITE
            label = item if isinstance(item, str) else item.get(
                "name", item.get("action", ""))
            phone.blit(_t(f"> {label}" if i == self.index else label,
                           DEFAULT_FONT_SIZE, col), (20, y))
            y += 34
        surface.blit(phone, (px, py))
