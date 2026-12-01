from functools import lru_cache

import pygame


@lru_cache(maxsize=512)
def load_image(path, size=None, smooth=False):
    image = pygame.image.load(path).convert_alpha()
    if size is not None:
        scale = pygame.transform.smoothscale if smooth else pygame.transform.scale
        image = scale(image, size)
    return image


@lru_cache(maxsize=128)
def load_font(path, size):
    return pygame.font.Font(path, size)


_sounds = {}
_sfx = {"volume": 1.0}


def load_sound(path, volume=1.0):
    key = (path, volume)
    if key not in _sounds:
        sound = pygame.mixer.Sound(path)
        sound.set_volume(volume * _sfx["volume"])
        _sounds[key] = (sound, volume)
    return _sounds[key][0]


def set_sfx_volume(value):
    _sfx["volume"] = value
    for sound, base in _sounds.values():
        sound.set_volume(base * value)
