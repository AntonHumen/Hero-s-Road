import random

import pygame

import hud
import level
import menus
import ui
from assets import load_image
from battle import Battle
from character import Enemy, Hero, Item
from config import (FOG_DIM, MAP_HEIGHT, MAP_WIDTH, REVEAL_MS, TILE_SIZE, TILE_ZOOM,
                    VISION_RADIUS, quit_game)
from inventory import Inventory
from mapgen import generate_level

CHEST_CHOICES = 3


def enemy_danger(data):
    return data["hp"] + data["shield"] + 2 * data["attack"]


class Game:
    def __init__(self, items, enemies, seed=None):
        self.item_data = items
        self.enemy_data = enemies

        order = sorted(enemies, key=lambda tile: enemy_danger(enemies[tile]))
        self.level = generate_level(order, width=MAP_WIDTH, height=MAP_HEIGHT, seed=seed)
        self.map = self.level.grid
        self.under = self.level.under

        self.tile_paths = dict(level.TILE_IMAGES)
        self.tile_paths.update({tile: data["image"] for tile, data in enemies.items()})
        self.walkable = level.WALKABLE_TILES | set(enemies)

        spawn_x, spawn_y = self.level.spawn
        self.hero = Hero("photo/hero.png", (spawn_x * TILE_SIZE, spawn_y * TILE_SIZE),
                         tile_size=TILE_SIZE, scale=1)
        self.inventory = Inventory()
        start = next(d for d in items if d["start"])
        self.inventory.equip(0, Item.from_data(start), self.hero)
        self.revealed = {}
        self._fog = None


    def _camera(self, lay):
        tile_px = max(8, round(TILE_SIZE * lay.scale * TILE_ZOOM))
        zoom = tile_px / TILE_SIZE
        vx, vy, vw, vh = lay.viewport
        hero_x, hero_y = self.hero.visual_pos()
        hero_x = (hero_x + self.hero.tile_size / 2) * zoom
        hero_y = (hero_y + self.hero.tile_size / 2) * zoom
        ox = round(vx + vw / 2 - hero_x)
        oy = round(vy + vh / 2 - hero_y)
        return tile_px, ox, oy

    def _tile_surface(self, tile, zoom):
        raw = load_image(self.tile_paths[tile])
        size = (max(1, round(raw.get_width() * zoom)), max(1, round(raw.get_height() * zoom)))
        return load_image(self.tile_paths[tile], size)

    def _fog_surface(self, tile_px, alpha):
        if self._fog is None or self._fog.get_width() != tile_px:
            self._fog = pygame.Surface((tile_px, tile_px))
            self._fog.fill((0, 0, 0))
        self._fog.set_alpha(alpha)
        return self._fog

    def _in_vision(self, x, y, hx, hy):
        return (x - hx) ** 2 + (y - hy) ** 2 <= VISION_RADIUS * VISION_RADIUS

    def _reveal(self, hx, hy, now):
        rows, cols = len(self.map), len(self.map[0])
        for y in range(max(0, hy - VISION_RADIUS), min(rows, hy + VISION_RADIUS + 1)):
            for x in range(max(0, hx - VISION_RADIUS), min(cols, hx + VISION_RADIUS + 1)):
                if self._in_vision(x, y, hx, hy):
                    self.revealed.setdefault((x, y), now)

    def draw_world(self):
        screen = ui.screen()
        lay = ui.layout()
        screen.fill((0, 0, 0))

        tile_px, ox, oy = self._camera(lay)
        zoom = tile_px / TILE_SIZE
        vx, vy, vw, vh = lay.viewport
        cols, rows = len(self.map[0]), len(self.map)

        hx, hy = self.hero.visual_pos()
        tile_x, tile_y = self.hero.tile_pos
        now = pygame.time.get_ticks()
        self._reveal(tile_x, tile_y, now)

        screen.set_clip(pygame.Rect(vx, vy, vw, vh))
        first_col, last_col = max(0, (vx - ox) // tile_px), min(cols - 1, (vx + vw - ox) // tile_px)
        first_row, last_row = max(0, (vy - oy) // tile_px), min(rows - 1, (vy + vh - oy) // tile_px)
        for y in range(first_row, last_row + 1):
            row = self.map[y]
            for x in range(first_col, last_col + 1):
                seen_at = self.revealed.get((x, y))
                if seen_at is None:
                    continue
                pos = (ox + x * tile_px, oy + y * tile_px)
                screen.blit(self._tile_surface(row[x], zoom), pos)
                dark = 255 * (1 - min(1.0, (now - seen_at) / REVEAL_MS))
                if FOG_DIM and not self._in_vision(x, y, tile_x, tile_y):
                    dark = max(dark, FOG_DIM)
                if dark >= 1:
                    screen.blit(self._fog_surface(tile_px, int(dark)), pos)
        hero_pos = (ox + round(hx * zoom), oy + round(hy * zoom))
        self.hero.draw(screen, hero_pos, tile_px)
        screen.set_clip(None)

        hud.draw_hud(screen, self.hero, self.inventory)


    def run(self):
        clock = pygame.time.Clock()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    quit_game()
                ui.handle_global_event(event)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if menus.pause_menu(self.draw_world) == "menu":
                            return "paused"
                    elif event.key == pygame.K_q:
                        self.inventory.cycle()
                    elif pygame.K_1 <= event.key <= pygame.K_4:
                        self.inventory.selected = event.key - pygame.K_0

            self.hero.handle_input(pygame.key.get_pressed(), self.map, self.walkable)
            self.draw_world()

            if not self.hero.moving:
                outcome = self._handle_tile()
                if outcome:
                    return outcome

            pygame.display.flip()
            clock.tick(60)


    def _handle_tile(self):
        x, y = self.hero.tile_pos
        tile = self.map[y][x]
        if tile in self.enemy_data:
            return self._fight(tile, x, y)
        if tile == level.TILE_CHEST:
            self._open_chest(x, y)
        elif tile == level.TILE_HOUSE_FINAL:
            return menus.end_screen("Ви пройшли гру!", (255, 255, 255),
                                    ["Натисніть ESC, щоб вийти"], "audio/zvuk-vyiigryisha.mp3",
                                    background=self.draw_world, title_size=72, click_closes=True)
        return None

    def _fight(self, tile, x, y):
        data = self.enemy_data[tile]
        result = Battle(self.hero, self.inventory, Enemy.from_data(data)).run()
        if result == "defeat":
            return menus.end_screen("Ви програли!", (255, 0, 0),
                                    ["Натисніть ESC, щоб вийти", "Натисніть R, щоб почати заново"],
                                    "audio/opoveschenie-o-proigryishe.mp3", allow_restart=True)
        self.map[y][x] = self.under[(x, y)]
        if not self._enemies_left():
            self._unlock_house()
        return None

    def _enemies_left(self):
        return any(tile in self.enemy_data for row in self.map for tile in row)

    def _unlock_house(self):
        hx, hy = self.level.house
        self.map[hy][hx] = level.TILE_HOUSE_FINAL

    def _open_chest(self, x, y):
        pool = [d for d in self.item_data if d["chest"]]
        choices = [Item.from_data(d) for d in random.sample(pool, k=min(CHEST_CHOICES, len(pool)))]
        menus.chest_menu(self.hero, self.inventory, choices, self.draw_world)
        self.map[y][x] = level.TILE_CHEST_OPEN
