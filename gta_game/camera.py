"""
Camera system with smooth following and effects.
"""

import math
import random
from constants import SCREEN_WIDTH, SCREEN_HEIGHT, WORLD_WIDTH, WORLD_HEIGHT


class Camera:
    """Game camera with smooth following and effects."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.x = 0.0
        self.y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0
        self.zoom = 1.0
        self.target_zoom = 1.0
        self.shake_x = 0.0
        self.shake_y = 0.0
        self.shake_intensity = 0.0
        self.shake_duration = 0.0
        self.shake_timer = 0.0
        self.smoothing = 0.1
        self.look_ahead = (0, 0)

    def follow(self, target_x, target_y, dt=1.0):
        """Follow a target position with smoothing."""
        self.target_x = target_x - self.width / (2 * self.zoom)
        self.target_y = target_y - self.height / (2 * self.zoom)

        # Apply look-ahead offset
        self.target_x += self.look_ahead[0] / self.zoom
        self.target_y += self.look_ahead[1] / self.zoom

        # Smooth interpolation
        t = min(1.0, self.smoothing * dt)
        self.x += (self.target_x - self.x) * t
        self.y += (self.target_y - self.y) * t

        # Smooth zoom
        self.zoom += (self.target_zoom - self.zoom) * t

        # Clamp to world bounds
        max_x = WORLD_WIDTH - self.width / self.zoom
        max_y = WORLD_HEIGHT - self.height / self.zoom
        self.x = max(0, min(max_x, self.x))
        self.y = max(0, min(max_y, self.y))

        self._update_shake(dt)

    def set_zoom(self, zoom):
        """Set target zoom level."""
        self.target_zoom = zoom

    def set_look_ahead(self, dx, dy):
        """Set look-ahead offset based on movement direction."""
        self.look_ahead = (dx * 50, dy * 50)

    def shake(self, intensity, duration):
        """Apply screen shake effect."""
        self.shake_intensity = intensity
        self.shake_duration = duration
        self.shake_timer = 0.0

    def _update_shake(self, dt):
        """Update screen shake."""
        if self.shake_duration > 0:
            self.shake_timer += dt
            progress = self.shake_timer / self.shake_duration
            if progress >= 1.0:
                self.shake_duration = 0
                self.shake_x = 0
                self.shake_y = 0
            else:
                decay = 1.0 - progress
                self.shake_x = random.uniform(-1, 1) * self.shake_intensity * decay
                self.shake_y = random.uniform(-1, 1) * self.shake_intensity * decay
        else:
            self.shake_x = 0
            self.shake_y = 0

    def get_offset(self):
        """Get camera offset including shake."""
        return (self.x + self.shake_x, self.y + self.shake_y)

    def world_to_screen(self, wx, wy):
        """Convert world coordinates to screen coordinates."""
        cam_x, cam_y = self.get_offset()
        return ((wx - cam_x) * self.zoom, (wy - cam_y) * self.zoom)

    def screen_to_world(self, sx, sy):
        """Convert screen coordinates to world coordinates."""
        cam_x, cam_y = self.get_offset()
        return (sx / self.zoom + cam_x, sy / self.zoom + cam_y)

    def get_visible_bounds(self):
        """Get the world-space bounds currently visible."""
        cam_x, cam_y = self.get_offset()
        return (
            cam_x, cam_y,
            cam_x + self.width / self.zoom,
            cam_y + self.height / self.zoom
        )

    def is_visible(self, wx, wy, margin=50):
        """Check if world position is visible on screen."""
        cam_x, cam_y = self.get_offset()
        vw = self.width / self.zoom
        vh = self.height / self.zoom
        return (cam_x - margin <= wx <= cam_x + vw + margin and
                cam_y - margin <= wy <= cam_y + vh + margin)
