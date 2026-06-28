"""
GTA 2D - Open World Crime Game
================================

A GTA-style 2D top-down open-world game built with Pygame.

Features:
- Procedurally generated city with districts
- Player with weapons, inventory, and stats
- Vehicles with realistic physics
- NPCs with daily routines
- Police with escalating wanted system
- Missions with story progression
- Day/night cycle
- Particle effects and screen shake
- Save/load system
- Full HUD with minimap

Author: PyGTA Team
License: MIT
Version: 1.0.0
"""

import sys
import os
import math
import pygame

# Add game directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, GAME_TITLE,
    BLACK, WHITE, RED, GREEN, BLUE, YELLOW, ORANGE, PURPLE, CYAN,
    PALETTE, DEFAULT_FONT_SIZE, SMALL_FONT_SIZE, LARGE_FONT_SIZE, TITLE_FONT_SIZE
)
from game_state import GameState
from input import InputManager
from ui import HUD, Minimap, PauseMenu, ShopMenu, PauseSplash, PhoneMenu
from save_system import SaveManager


class GameApp:
    """Main game application."""

    def __init__(self):
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)

        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        # Systems
        self.input = InputManager()
        self.hud = None
        self.minimap = None
        self.pause_menu = None
        self.shop_menu = None
        self.phone_menu = None
        self.splash = None
        self.save_manager = SaveManager()

        # Game state
        self.game_state: GameState = None
        self.in_game = False
        self.show_splash = True

        # Fonts
        self.font = pygame.font.Font(None, DEFAULT_FONT_SIZE)
        self.small_font = pygame.font.Font(None, SMALL_FONT_SIZE)
        self.large_font = pygame.font.Font(None, LARGE_FONT_SIZE)
        self.title_font = pygame.font.Font(None, TITLE_FONT_SIZE)

        # FPS tracking
        self.fps = 0
        self.fps_timer = 0
        self.fps_count = 0
        self.show_fps = False

    def run(self):
        """Main game loop."""
        while self.running:
            dt_ms = self.clock.tick(FPS)

            # Events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                self.input.handle_event(event)

            # Update
            self.input.update()
            self._update(dt_ms)

            # Draw
            self._draw()

            # FPS
            self.fps_count += 1
            self.fps_timer += dt_ms
            if self.fps_timer >= 1000:
                self.fps = self.fps_count
                self.fps_count = 0
                self.fps_timer = 0

            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def _update(self, dt_ms: float):
        """Update game state."""
        if self.show_splash:
            self._update_splash()
        elif self.in_game and self.game_state:
            if self.game_state.paused:
                self._update_pause_menu()
            else:
                self.running = self.game_state.update(dt_ms, self.input)
                self._update_hud()
        else:
            self._update_splash()

    def _update_splash(self):
        """Update title screen."""
        if self.splash is None:
            self.splash = PauseSplash()

        action = self.splash.update(self.input)
        if action == "new_game":
            self._new_game()
        elif action == "continue":
            self._load_game(1)
        elif action == "quit":
            self.running = False

    def _update_pause_menu(self):
        """Update pause menu."""
        if self.pause_menu is None:
            self.pause_menu = PauseMenu()

        action = self.pause_menu.update(self.input)
        if action == "resume":
            self.game_state.paused = False
            self.pause_menu = None
        elif action == "settings":
            pass
        elif action == "save":
            self.save_manager.save_game(1, self.game_state.get_save_data())
            self.game_state.notification_queue.append("Game Saved!")
            self.game_state.notification_timer = 2000
            self.pause_menu = None
        elif action == "load":
            self._load_game(1)
            self.pause_menu = None
        elif action == "quit":
            self.in_game = False
            self.show_splash = True
            self.pause_menu = None

    def _update_hud(self):
        """Update HUD elements."""
        if self.hud is None:
            self.hud = HUD()
        if self.minimap is None:
            self.minimap = Minimap()

        self.hud.update(self.game_state)

    def _new_game(self):
        """Start a new game."""
        seed = random.randint(0, 999999)
        self.game_state = GameState(seed=seed)
        self.in_game = True
        self.show_splash = False
        self.hud = None
        self.minimap = None
        self.pause_menu = None

    def _load_game(self, slot: int):
        """Load a saved game."""
        save = self.save_manager.load_game(slot)
        if save:
            self.game_state = GameState(seed=save.map_seed)
            self.game_state.load_save_data(save)
            self.in_game = True
            self.show_splash = False
            self.hud = None
            self.minimap = None

    def _draw(self):
        """Draw everything."""
        self.screen.fill(BLACK)

        if self.show_splash:
            if self.splash:
                self.splash.draw(self.screen)
        elif self.in_game and self.game_state:
            self.game_state.draw(self.screen)

            # HUD overlay
            if self.hud and not self.game_state.paused:
                self.hud.draw(self.screen, self.game_state)
            if self.minimap and not self.game_state.paused:
                self.minimap.draw(self.screen, self.game_state)

            # Pause menu
            if self.game_state.paused and self.pause_menu:
                self.pause_menu.draw(self.screen)

            # FPS counter
            if self.show_fps:
                fps_text = self.small_font.render(f"FPS: {self.fps}", True, GREEN)
                self.screen.blit(fps_text, (10, SCREEN_HEIGHT - 25))

        # Pause key
        if self.in_game and self.game_state and not self.game_state.paused:
            if self.input.is_just_pressed("pause"):
                self.game_state.paused = True
                self.pause_menu = PauseMenu()
        elif self.game_state and self.game_state.paused:
            if self.input.is_just_pressed("pause"):
                self.game_state.paused = False
                self.pause_menu = None


import random


def main():
    """Entry point."""
    app = GameApp()
    app.run()


if __name__ == "__main__":
    main()
