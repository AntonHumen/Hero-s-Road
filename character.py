import pygame

from abilities import create_ability
from assets import load_image, load_sound
from stats import Stats


class Hero:
    def __init__(self, image_path, pos, tile_size=64, scale=1.0):
        size = int(tile_size * scale)
        self.image_path = image_path
        self.image = load_image(image_path, (size, size))
        self.rect = self.image.get_rect(topleft=pos)

        self.slide_ms = 140
        self.slide_start = 0
        self.from_pos = pos
        self.moving = False
        self.tile_size = tile_size
        self.move_dir = None

        self.walk_sound = load_sound("audio/hotba.mp3", 0.1)

        self.stats = Stats(hp=10, shield=0, attack=0, speed=0)

    @property
    def tile_pos(self):
        return self.rect.centerx // self.tile_size, self.rect.centery // self.tile_size

    def can_move_to(self, dx, dy, map_data, walkable_tiles):
        tile_x = (self.rect.x + dx) // self.tile_size
        tile_y = (self.rect.y + dy) // self.tile_size
        if 0 <= tile_y < len(map_data) and 0 <= tile_x < len(map_data[0]):
            return map_data[tile_y][tile_x] in walkable_tiles
        return False

    def move(self, dx, dy):
        self.from_pos = (self.rect.x, self.rect.y)
        self.rect.x += dx
        self.rect.y += dy
        self.slide_start = pygame.time.get_ticks()
        self.moving = True
        self.walk_sound.stop()
        self.walk_sound.play()

    def visual_pos(self):
        if not self.moving:
            return float(self.rect.x), float(self.rect.y)
        t = (pygame.time.get_ticks() - self.slide_start) / self.slide_ms
        if t >= 1:
            self.moving = False
            return float(self.rect.x), float(self.rect.y)
        t = t * t * (3 - 2 * t)
        return (self.from_pos[0] + (self.rect.x - self.from_pos[0]) * t,
                self.from_pos[1] + (self.rect.y - self.from_pos[1]) * t)

    def handle_input(self, keys, map_data, walkable_tiles):
        self.visual_pos()
        self.move_dir = None
        if self.moving:
            return
        ts = self.tile_size
        directions = (
            (pygame.K_w, 0, -ts, "up"),
            (pygame.K_s, 0, ts, "down"),
            (pygame.K_a, -ts, 0, "left"),
            (pygame.K_d, ts, 0, "right"),
        )
        for key, dx, dy, name in directions:
            if keys[key] and self.can_move_to(dx, dy, map_data, walkable_tiles):
                self.move(dx, dy)
                self.move_dir = name
                break

    def draw(self, surface, pos, size):
        surface.blit(load_image(self.image_path, (size, size)), pos)


class Enemy:
    def __init__(self, name, hp, shield, attack, speed, image_path,
                 ability=None, description=""):
        self.name = name
        self.stats = Stats(hp, shield, attack, speed)
        self.image_path = image_path
        self.ability = ability if ability is not None else create_ability(None)
        self.description = description

    @classmethod
    def from_data(cls, d):
        return cls(d["name"], d["hp"], d["shield"], d["attack"], d["speed"],
                   d["image"], create_ability(d["ability"]), d["description"])


class Item:
    is_empty = False

    def __init__(self, image_path, border_image_path=None, hp=0, shield=0, attack=0,
                 speed=0, description="", item_type="item", lifesteal=0, item_id=None):
        self.id = item_id
        self.image_path = image_path
        self.border_path = border_image_path
        self.hp_mod = hp
        self.shield_mod = shield
        self.attack_mod = attack
        self.speed_mod = speed
        self.lifesteal = lifesteal
        self.description = description
        self.type = item_type

    @classmethod
    def from_data(cls, d):
        return cls(d["image"], d["border"] or None, hp=d["hp"], shield=d["shield"],
                   attack=d["attack"], speed=d["speed"], description=d["description"],
                   item_type=d["type"], lifesteal=d["lifesteal"], item_id=d["id"])

    def apply_effect(self, target):
        s = target.stats
        s.max_hp += self.hp_mod
        s.hp += self.hp_mod
        s.max_shield += self.shield_mod
        s.shield += self.shield_mod
        s.attack += self.attack_mod
        s.speed += self.speed_mod

    def remove_effect(self, target):
        s = target.stats
        s.max_hp -= self.hp_mod
        s.hp = min(s.hp, s.max_hp)
        s.max_shield -= self.shield_mod
        s.shield = min(s.shield, s.max_shield)
        s.attack -= self.attack_mod
        s.speed -= self.speed_mod

    def draw(self, surface, pos, size, selected=False):
        surface.blit(load_image(self.image_path, (size, size), smooth=True), pos)
        if selected and self.border_path:
            surface.blit(load_image(self.border_path, (size, size), smooth=True), pos)


class EmptyItem:
    is_empty = True
    id = None
    type = "empty"
    description = ""
    hp_mod = shield_mod = attack_mod = speed_mod = lifesteal = 0

    def apply_effect(self, target):
        pass

    def remove_effect(self, target):
        pass

    def draw(self, surface, pos, size, selected=False):
        pass
