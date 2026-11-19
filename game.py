import random

import pygame

import hud
import level
import menus
import ui
from assets import load_image
from battle import Battle
from character import Enemy, Hero, Item
from config import MAP_HEIGHT, MAP_WIDTH, TILE_SIZE, TILE_ZOOM, quit_game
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


    def _camera(self, lay):
        tile_px = max(8, round(TILE_SIZE * lay.scale * TILE_ZOOM))
        zoom = tile_px / TILE_SIZE
        vx, vy, vw, vh = lay.viewport
        cols, rows = len(self.map[0]), len(self.map)
        hero_x = self.hero.rect.centerx * zoom
        hero_y = self.hero.rect.centery * zoom

        def axis(start, size, map_px, hero_px):
            if map_px <= size:
                return start + (size - map_px) // 2
            ideal = round(start + size / 2 - hero_px)
            return max(start + size - map_px, min(start, ideal))

        return tile_px, axis(vx, vw, cols * tile_px, hero_x), axis(vy, vh, rows * tile_px, hero_y)

    def _tile_surface(self, tile, zoom):
        raw = load_image(self.tile_paths[tile])
        size = (max(1, round(raw.get_width() * zoom)), max(1, round(raw.get_height() * zoom)))
        return load_image(self.tile_paths[tile], size)

    def draw_world(self):
        screen = ui.screen()
        lay = ui.layout()
        screen.fill((0, 0, 0))

        tile_px, ox, oy = self._camera(lay)
        zoom = tile_px / TILE_SIZE
        vx, vy, vw, vh = lay.viewport
        cols, rows = len(self.map[0]), len(self.map)

        screen.set_clip(pygame.Rect(vx, vy, vw, vh))
        first_col, last_col = max(0, (vx - ox) // tile_px), min(cols - 1, (vx + vw - ox) // tile_px)
        first_row, last_row = max(0, (vy - oy) // tile_px), min(rows - 1, (vy + vh - oy) // tile_px)
        for y in range(first_row, last_row + 1):
            row = self.map[y]
            for x in range(first_col, last_col + 1):
                screen.blit(self._tile_surface(row[x], zoom), (ox + x * tile_px, oy + y * tile_px))
        hero_pos = (ox + round(self.hero.rect.x * zoom), oy + round(self.hero.rect.y * zoom))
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
                            return "menu"
                    elif event.key == pygame.K_q:
                        self.inventory.cycle()

            self.hero.handle_input(pygame.key.get_pressed(), self.map, self.walkable)
            self.draw_world()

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
