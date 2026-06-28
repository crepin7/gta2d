"""
Input handling system with keybindings and gamepad support.
"""

import pygame
from utils import clamp


class InputManager:
    """Manages keyboard, mouse, and gamepad input."""

    def __init__(self):
        self.keys = pygame.key.get_pressed()
        self.mouse_pos = (0, 0)
        self.mouse_buttons = (0, 0, 0)
        self.prev_mouse_buttons = (0, 0, 0)
        self.mouse_wheel = 0

        # Key bindings
        self.bindings = {
            "up": [pygame.K_w],
            "down": [pygame.K_s],
            "left": [pygame.K_a],
            "right": [pygame.K_d],
            "sprint": [pygame.K_LSHIFT, pygame.K_RSHIFT],
            "enter_vehicle": [pygame.K_e],
            "exit_vehicle": [pygame.K_e],
            "shoot": [pygame.K_SPACE],
            "interact": [pygame.K_e, pygame.K_RETURN],
            "confirm": [pygame.K_RETURN, pygame.K_SPACE],
            "reload": [pygame.K_r],
            "weapon_next": [pygame.K_TAB],
            "weapon_1": [pygame.K_1],
            "weapon_2": [pygame.K_2],
            "weapon_3": [pygame.K_3],
            "weapon_4": [pygame.K_4],
            "weapon_5": [pygame.K_5],
            "weapon_6": [pygame.K_6],
            "weapon_7": [pygame.K_7],
            "weapon_8": [pygame.K_8],
            "weapon_9": [pygame.K_9],
            "weapon_0": [pygame.K_0],
            "minimap": [pygame.K_m],
            "phone": [pygame.K_t],
            "inventory": [pygame.K_i],
            "pause": [pygame.K_ESCAPE],
            "menu": [pygame.K_ESCAPE],
            "camera_zoom_in": [pygame.K_PAGEDOWN],
            "camera_zoom_out": [pygame.K_PAGEUP],
            "honk": [pygame.K_h],
            "repair": [pygame.K_f],
            "flip": [pygame.K_f],
        }

        # Track previous key states for each bound key
        self._prev_key_states = {}
        for action, keys in self.bindings.items():
            for key in keys:
                self._prev_key_states[key] = False

        # State
        self._just_pressed = set()
        self._just_released = set()
        self._mouse_just_pressed = set()
        self._mouse_just_released = set()

    def update(self):
        """Update input state."""
        self.keys = pygame.key.get_pressed()
        self.prev_mouse_buttons = self.mouse_buttons
        self.mouse_buttons = pygame.mouse.get_pressed()
        self.mouse_pos = pygame.mouse.get_pos()
        self.mouse_wheel = 0

        # First pass: compute just pressed/released without updating state
        just_pressed = set()
        just_released = set()

        for action, keys in self.bindings.items():
            for key in keys:
                curr = self._key_down(key)
                prev = self._prev_key_states.get(key, False)
                if curr and not prev:
                    just_pressed.add(action)
                elif not curr and prev:
                    just_released.add(action)

        # Second pass: update previous states
        for action, keys in self.bindings.items():
            for key in keys:
                self._prev_key_states[key] = self._key_down(key)

        self._just_pressed = just_pressed
        self._just_released = just_released
        self._mouse_just_pressed = set()
        self._mouse_just_released = set()

    def _key_down(self, key):
        """Check if key is currently pressed."""
        try:
            return bool(self.keys[key])
        except (IndexError, TypeError):
            return False

        for i in range(3):
            if self.mouse_buttons[i] and not self.prev_mouse_buttons[i]:
                self._mouse_just_pressed.add(i)
            elif not self.mouse_buttons[i] and self.prev_mouse_buttons[i]:
                self._mouse_just_released.add(i)

    def is_pressed(self, action):
        """Check if any key for action is currently pressed."""
        for key in self.bindings.get(action, []):
            try:
                if self.keys[key]:
                    return True
            except (IndexError, TypeError):
                pass
        return False

    def is_just_pressed(self, action):
        """Check if action was just pressed this frame."""
        return action in self._just_pressed

    def is_just_released(self, action):
        """Check if action was just released this frame."""
        return action in self._just_released

    def mouse_pressed(self, button=0):
        """Check if mouse button is pressed."""
        return self.mouse_buttons[button]

    def mouse_just_pressed(self, button=0):
        """Check if mouse button was just pressed."""
        return button in self._mouse_just_pressed

    def mouse_just_released(self, button=0):
        """Check if mouse button was just released."""
        return button in self._mouse_just_released

    def get_movement_vector(self):
        """Get normalized movement vector from WASD."""
        dx, dy = 0, 0
        if self.is_pressed("up"):
            dy -= 1
        if self.is_pressed("down"):
            dy += 1
        if self.is_pressed("left"):
            dx -= 1
        if self.is_pressed("right"):
            dx += 1
        # Normalize
        length = (dx * dx + dy * dy) ** 0.5
        if length > 0:
            dx /= length
            dy /= length
        return dx, dy

    def get_aim_angle(self, world_x, world_y):
        """Get angle from world position to mouse."""
        mx, my = self.mouse_pos
        return math.atan2(my - world_y, mx - world_x)

    def handle_event(self, event):
        """Handle pygame events."""
        if event.type == pygame.MOUSEWHEEL:
            self.mouse_wheel = event.y


import math  # for get_aim_angle
