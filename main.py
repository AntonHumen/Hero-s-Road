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
    game = None
    while True:
        if state == "menu":
            choice = menus.main_menu(resumable=game is not None)
            if choice == "quit":
                break
            if choice == "play" or game is None:
                game = Game(items, enemies)
            state = "play"
        elif state == "restart":
            game = Game(items, enemies)
            state = "play"
        else:
            outcome = game.run()
            if outcome == "paused":
                state = "menu"
            elif outcome == "menu":
                game = None
                state = "menu"
            else:
                state = outcome
    pygame.quit()


if __name__ == "__main__":
    main()
