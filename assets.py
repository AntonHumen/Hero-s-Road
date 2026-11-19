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


@lru_cache(maxsize=None)
def load_sound(path, volume=1.0):
    sound = pygame.mixer.Sound(path)
    sound.set_volume(volume)
    return sound
