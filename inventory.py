import pygame

import ui
from assets import load_image
from character import EmptyItem

SLOT_POSITIONS = [(295, 410), (220, 550), (360, 550), (220, 680), (360, 680)]
SLOT_SIZE = 100
WEAPON_SLOT = 0


class Inventory:

    def __init__(self):
        self.slots = [EmptyItem() for _ in SLOT_POSITIONS]
        self.selected = 0

    @property
    def weapon(self):
        return self.slots[WEAPON_SLOT]

    @staticmethod
    def can_equip(index, item):
        return (item.type == "weapon") == (index == WEAPON_SLOT)

    def equip(self, index, item, hero):
        self.slots[index].remove_effect(hero)
        self.slots[index] = item
        item.apply_effect(hero)
        self.selected = index

    def cycle(self):
        self.selected = (self.selected + 1) % len(self.slots)

    @staticmethod
    def slot_rects(lay=None):
        lay = lay or ui.layout()
        return [pygame.Rect(lay.rect(x, y, SLOT_SIZE, SLOT_SIZE, "left")) for x, y in SLOT_POSITIONS]

    def slot_at(self, pos, item):
        for index, rect in enumerate(self.slot_rects()):
            if rect.collidepoint(pos) and self.can_equip(index, item):
                return index
        return None

    def item_at(self, pos):
        for item, rect in zip(self.slots, self.slot_rects()):
            if not item.is_empty and rect.collidepoint(pos):
                return item
        return None

    def draw(self, surface):
        rects = self.slot_rects()
        size = (rects[0].width, rects[0].height)
        backgrounds = ["weapon_slot"] + [f"{n}slot" for n in range(1, 5)]
        for name, rect in zip(backgrounds, rects):
            surface.blit(load_image(f"photo/slots/{name}.png", size), rect.topleft)
        for index, (item, rect) in enumerate(zip(self.slots, rects)):
            item.draw(surface, rect.topleft, rect.width, selected=(index == self.selected))
