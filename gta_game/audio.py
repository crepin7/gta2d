"""
Audio system with procedural sound generation and music.
"""

import pygame
import math
import random
import numpy as np
from typing import Dict, List, Optional


class ProceduralAudio:
    """Generate sounds procedurally using numpy."""

    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.sounds = {}
        self.music_playing = False
        self.music_channel = None
        self.master_volume = 0.5
        self.sfx_volume = 0.7
        self.music_volume = 0.4
        self.enabled = True

        try:
            pygame.mixer.init(frequency=sample_rate, size=-16, channels=2, buffer=512)
            self._generate_all_sounds()
        except Exception as e:
            print(f"Audio init failed: {e}")
            self.enabled = False

    def _generate_tone(self, freq, duration, volume=0.5, wave_type="sine", decay=True):
        """Generate a tone as a pygame Sound."""
        if not self.enabled:
            return None
        n_samples = int(self.sample_rate * duration)
        t = np.linspace(0, duration, n_samples, dtype=np.float32)

        if wave_type == "sine":
            wave = np.sin(2 * np.pi * freq * t)
        elif wave_type == "square":
            wave = np.sign(np.sin(2 * np.pi * freq * t))
        elif wave_type == "sawtooth":
            wave = 2 * (t * freq - np.floor(t * freq + 0.5))
        elif wave_type == "triangle":
            wave = 2 * np.abs(2 * (t * freq - np.floor(t * freq + 0.5))) - 1
        elif wave_type == "noise":
            wave = np.random.uniform(-1, 1, n_samples).astype(np.float32)
        else:
            wave = np.sin(2 * np.pi * freq * t)

        if decay:
            envelope = np.exp(-3 * t / duration)
            wave *= envelope

        wave *= volume
        # Convert to 16-bit stereo
        stereo = np.column_stack((wave, wave))
        audio = (stereo * 32767).astype(np.int16)
        sound = pygame.sndarray.make_sound(audio)
        return sound

    def _generate_all_sounds(self):
        """Generate all game sounds."""
        self.sounds = {
            # Weapons
            "pistol": self._generate_tone(800, 0.1, 0.3, "square", True),
            "shotgun": self._generate_tone(150, 0.2, 0.5, "noise", True),
            "smg": self._generate_tone(600, 0.05, 0.25, "square", True),
            "rifle": self._generate_tone(1200, 0.15, 0.35, "sawtooth", True),
            "rpg": self._generate_tone(80, 0.4, 0.5, "noise", True),
            "silenced": self._generate_tone(400, 0.08, 0.15, "sine", True),
            "taser": self._generate_tone(2000, 0.3, 0.2, "square", True),
            "draw_weapon": self._generate_tone(300, 0.05, 0.15, "sine", True),
            "reload": self._generate_tone(500, 0.1, 0.1, "square", True),
            "empty_mag": self._generate_tone(100, 0.05, 0.1, "square", True),

            # Vehicles
            "car_start": self._generate_tone(80, 0.5, 0.3, "sawtooth", True),
            "car_idle": self._generate_tone(60, 0.1, 0.1, "sawtooth", False),
            "car_honk": self._generate_tone(440, 0.3, 0.4, "square", False),
            "engine_rev": self._generate_tone(120, 0.3, 0.3, "sawtooth", True),
            "tire_screech": self._generate_tone(1800, 0.3, 0.2, "noise", True),
            "car_crash": self._generate_tone(100, 0.4, 0.5, "noise", True),
            "motorcycle": self._generate_tone(150, 0.2, 0.3, "sawtooth", True),

            # Explosions
            "explosion_small": self._generate_tone(60, 0.5, 0.6, "noise", True),
            "explosion_large": self._generate_tone(40, 0.8, 0.7, "noise", True),
            "grenade_bounce": self._generate_tone(200, 0.1, 0.2, "sine", True),

            # UI
            "ui_select": self._generate_tone(800, 0.05, 0.2, "sine", True),
            "ui_confirm": self._generate_tone(1000, 0.08, 0.25, "sine", True),
            "ui_deny": self._generate_tone(200, 0.15, 0.2, "square", True),
            "ui_pickup": self._generate_tone(1200, 0.1, 0.3, "sine", True),
            "ui_notification": self._generate_tone(600, 0.15, 0.25, "triangle", True),
            "ui_wanted": self._generate_tone(440, 0.2, 0.3, "square", True),
            "ui_mission_complete": self._generate_tone(880, 0.4, 0.35, "sine", True),

            # World
            "footstep": self._generate_tone(100, 0.05, 0.05, "noise", True),
            "door_open": self._generate_tone(200, 0.15, 0.15, "sine", True),
            "glass_break": self._generate_tone(3000, 0.1, 0.2, "noise", True),
            "splash": self._generate_tone(400, 0.2, 0.15, "noise", True),
            "pickup_health": self._generate_tone(660, 0.15, 0.25, "sine", True),
            "pickup_money": self._generate_tone(990, 0.15, 0.3, "sine", True),

            # Damage
            "hit_marker": self._generate_tone(1500, 0.05, 0.2, "sine", True),
            "player_hurt": self._generate_tone(200, 0.15, 0.25, "sawtooth", True),
            "npc_death": self._generate_tone(150, 0.3, 0.2, "sawtooth", True),
            "headshot": self._generate_tone(2000, 0.08, 0.25, "sine", True),

            # Police
            "police_radio": self._generate_tone(350, 0.1, 0.15, "square", True),
            "siren": self._generate_tone(700, 0.5, 0.3, "sine", False),
        }

    def play(self, name, volume=1.0, loops=0):
        """Play a sound effect."""
        if not self.enabled or name not in self.sounds:
            return
        sound = self.sounds[name]
        if sound is None:
            return
        channel = sound.play(loops=loops)
        if channel:
            channel.set_volume(self.master_volume * self.sfx_volume * volume)

    def stop(self, name):
        """Stop a sound."""
        if not self.enabled or name not in self.sounds:
            return
        self.sounds[name].stop()

    def play_weapon_sound(self, weapon_type, silenced=False):
        """Play appropriate weapon sound."""
        if silenced:
            self.play("silenced", 0.7)
        elif weapon_type in self.sounds:
            self.play(weapon_type, 0.8)
        else:
            self.play("pistol", 0.7)

    def play_vehicle_sound(self, vehicle_type, action):
        """Play vehicle sound."""
        if action == "start":
            self.play("car_start", 0.6)
        elif action == "honk":
            self.play("car_honk", 0.7)
        elif action == "crash":
            self.play("car_crash", 0.8)
        elif action == "screech":
            self.play("tire_screech", 0.5)

    def play_ui_sound(self, action):
        """Play UI sound."""
        sound_map = {
            "select": "ui_select",
            "confirm": "ui_confirm",
            "deny": "ui_deny",
            "pickup": "ui_pickup",
            "notification": "ui_notification",
            "wanted": "ui_wanted",
            "mission_complete": "ui_mission_complete",
        }
        if action in sound_map:
            self.play(sound_map[action], 0.6)

    def set_master_volume(self, volume):
        self.master_volume = max(0, min(1, volume))

    def set_sfx_volume(self, volume):
        self.sfx_volume = max(0, min(1, volume))

    def set_music_volume(self, volume):
        self.music_volume = max(0, min(1, volume))


class MusicManager:
    """Manages background music with procedural generation."""

    def __init__(self, audio_system):
        self.audio = audio_system
        self.current_track = None
        self.tracks = {}
        self.enabled = True
        self._generate_tracks()

    def _generate_tracks(self):
        """Generate ambient music tracks."""
        # We'll use simple procedural music via pygame
        pass

    def play(self, track_name):
        """Play a music track."""
        self.current_track = track_name

    def stop(self):
        """Stop music."""
        self.current_track = None

    def update(self, game_state):
        """Update music based on game state."""
        pass
