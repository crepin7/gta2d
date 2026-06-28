# GTA 2D - Open World Crime Game

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://python.org)
[![Pygame](https://img.shields.io/badge/Pygame-2.0%2B-green)](https://pygame.org)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)
[![Stars](https://img.shields.io/github/stars/youruser/gta2d?style=social)](https://github.com/youruser/gta2d)

A **GTA-style 2D top-down open-world crime game** built with Python and Pygame. Explore a procedurally generated city, steal cars, complete missions, evade the police, and build your criminal empire.

![GTA 2D Gameplay](screenshot.png)

## Features

### Open World
- **Procedurally generated city** with distinct districts: Downtown, Suburbs, Industrial, Beach, Airport
- **Day/night cycle** with dynamic lighting and window glow
- **Dynamic weather** system
- **5000+ destructible structures** across the map

### Gameplay
- **17 weapons**: Fists, Pistol, Silenced Pistol, Shotgun, Pump Shotgun, Uzi, MP5, AK-47, M4, Sniper Rifle, RPG, SMG, Grenade, Molotov, Minigun, Sawed-Off, Taser
- **8 vehicle types**: Sedan, Sports car, Truck, Motorcycle, Police car, Taxi, Ambulance, Fire truck
- **Realistic vehicle physics**: Acceleration, drifting, damage model
- **6-star wanted system**: Escalating police response from patrol cars to SWAT to FBI

### NPCs & AI
- **Civilians** with daily routines, flee from danger
- **Police AI**: Patrol, investigate, chase, call backup, shoot with accuracy falloff
- **SWAT teams** with heavy armor and rifles
- **FBI agents** with sniper-level accuracy

### Missions
- **Story campaign**: 5 connected missions with narrative
- **Side missions**: Deliveries, assassinations, vehicle thefts, collections, survival
- **Dynamic mission generation**: Infinite replayability

### Economy
- **Shops**: Buy weapons, ammo, armor
- **Pickups**: Health, armor, money, ammo scattered across the map
- **Money system**: Earn from missions, spend on gear

### Effects & Polish
- **Particle system**: Muzzle flash, blood splatter, explosions, tire smoke, fire
- **Screen shake** on explosions and damage
- **Floating damage numbers** and pickup notifications
- **Procedural audio**: All sounds generated in real-time (no asset files needed)
- **Ambient music** system

### UI/HUD
- **Full HUD**: Health, armor, money, wanted stars, ammo, weapon wheel
- **Circular minimap** with rotation, police tracking, waypoints
- **Phone menu**: Missions, contacts, bank, settings
- **Shop interface**: Buy weapons and ammo
- **Save/load system**: 10 save slots with persistent progress

## Controls

| Action | Keys |
|--------|------|
| Move | WASD / Arrow Keys |
| Aim | Mouse |
| Shoot | Left Click / Space |
| Enter/Exit Vehicle | E |
| Sprint | Shift |
| Honk (in vehicle) | H |
| Switch Weapon | 1-9, Tab, Scroll |
| Minimap | M |
| Phone | T |
| Pause | ESC |
| Save (at safehouse) | F |

## Installation

```bash
# Clone the repository
git clone https://github.com/youruser/gta2d.git
cd gta2d

# Install dependencies
pip install pygame numpy

# Run the game
python main.py
```

## Requirements

- Python 3.8+
- Pygame 2.0+
- NumPy (for audio generation)

## Architecture

```
gta2d/
├── main.py              # Entry point, game loop
├── game_state.py        # Core game logic and world simulation
├── constants.py         # All game settings and data tables
├── utils.py             # Math helpers, collision detection
├── input.py             # Input manager with keybindings
├── camera.py            # Camera with smooth follow and effects
├── audio.py             # Procedural sound generation
├── effects.py           # Particles, screen shake, floating text
├── ui.py                # HUD, minimap, menus, shop
├── missions.py          # Mission system and story progression
├── save_system.py       # Save/load game state
├── entities/
│   ├── entity.py        # Base entity class
│   ├── player.py        # Player, weapons, inventory, wanted level
│   ├── vehicle.py      # Vehicle physics and damage
│   └── npc.py           # Civilians, police, SWAT, FBI
└── world/
    ├── map_data.py      # Tile types and properties
    └── map_generator.py # Procedural city generation
```

## Performance

- **30-45 FPS** on modern hardware
- **Tile caching** for fast map rendering
- **Spatial culling** - only draw visible entities
- **Object pooling** for particles and bullets

## Roadmap

- [ ] Multiplayer mode (co-op and PvP)
- [ ] More vehicles (boats, helicopters, tanks)
- [ ] Property/business ownership
- [ ] Vehicle customization
- [ ] More weapons and attachments
- [ ] Dynamic events (carjackings, robberies)
- [ ] Radio stations with streaming music
- [ ] Mod support and level editor

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Inspired by Rockstar Games' Grand Theft Auto series
- Built with [Pygame](https://pygame.org)
- All audio procedurally generated with NumPy

---

**If you enjoy this game, please star the repository!**
