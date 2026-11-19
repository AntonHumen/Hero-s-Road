import os
import sys

import pygame

import menus
import ui
from game import Game
from gamedata import DataError, load_enemies, load_items

os.chdir(os.path.dirname(os.path.abspath(__file__)))


def _enable_dpi_awareness():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main():
    _enable_dpi_awareness()
    pygame.init()
    pygame.display.set_caption("Game")
    ui.create_window()

    try:
        items = load_items()
        enemies = load_enemies()
    except DataError as error:
        print(f"Помилка даних гри: {error}")
        pygame.quit()
        sys.exit(1)

    state = "menu"
    while True:
        if state == "menu":
            if menus.main_menu() == "quit":
                break
            state = "play"
        else:
            state = Game(items, enemies).run()
    pygame.quit()


if __name__ == "__main__":
    main()
