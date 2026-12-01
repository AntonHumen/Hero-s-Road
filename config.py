import json
import sys

import pygame

TILE_SIZE = 64
TILE_ZOOM = 1.5
VISION_RADIUS = 6
FOG_DIM = 0
REVEAL_MS = 450
START_FULLSCREEN = True
MAP_WIDTH, MAP_HEIGHT = 61, 51
SETTINGS_PATH = "settings.json"
DEFAULT_SETTINGS = {"music": 1.0, "sound": 1.0}


def _clamp(value, default):
    try:
        return min(1.0, max(0.0, float(value)))
    except (ValueError, TypeError):
        return default


def load_settings():
    settings = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        music = data.get("music", data.get("volume", settings["music"]))
        settings["music"] = _clamp(music, settings["music"])
        settings["sound"] = _clamp(data.get("sound", settings["sound"]), settings["sound"])
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return settings


def save_settings(settings):
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f)
    except OSError as e:
        print(f"Не вдалося зберегти налаштування: {e}")


def quit_game():
    pygame.quit()
    sys.exit()
