import pygame

import hud
import ui
from assets import load_image, load_sound
from button import ImageButton
from config import load_settings, quit_game, save_settings

_overlay_cache = {}


def _menu_button(name, y, width=352):
    return ImageButton(
        x=960 - width // 2, y=y, width=width, height=80, text="",
        image_path=f"photo/{name}.png",
        hover_image_left_path="photo/right_play.png", hover_left_size=(64, 64),
        hover_image_right_path="photo/left_play.png", hover_right_size=(64, 64),
        sound_path="audio/button.wav")


def _menu_background():
    screen = ui.screen()
    screen.blit(ui.fit_image("photo/menu.png", screen.get_size()), (0, 0))


def _overlay(size, alpha):
    surf = _overlay_cache.get(size)
    if surf is None:
        _overlay_cache.clear()
        surf = pygame.Surface(size)
        surf.fill((0, 0, 0))
        _overlay_cache[size] = surf
    surf.set_alpha(alpha)
    return surf


def _blit_centered(surface, image, design_x, design_y):
    cx, cy = ui.layout().pt(design_x, design_y)
    surface.blit(image, (cx - image.get_width() // 2, cy - image.get_height() // 2))


def run_menu(buttons, actions, draw_background, escape=None, draw_extra=None, event_hook=None):
    clock = pygame.time.Clock()
    while True:
        lay = ui.layout()
        for button in buttons:
            button.apply_layout(lay)
            button.check_hover(pygame.mouse.get_pos())

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            ui.handle_global_event(event)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and escape:
                result = escape()
                if result is not None:
                    return result
            if event_hook:
                event_hook(event)
            if event.type == pygame.USEREVENT:
                action = actions.get(getattr(event, "button", None))
                if action:
                    result = action()
                    if result is not None:
                        return result
            for button in buttons:
                button.handle_event(event)

        draw_background()
        if draw_extra:
            draw_extra()
        screen = ui.screen()
        mouse = pygame.mouse.get_pos()
        for button in buttons:
            button.check_hover(mouse)
            button.draw(screen)
        pygame.display.flip()
        clock.tick(60)


def main_menu():
    play = _menu_button("play", 300, 252)
    settings = _menu_button("settings", 450)
    quit_button = _menu_button("quite", 600)

    pygame.mixer.music.set_volume(load_settings()["volume"])
    pygame.mixer.music.load("audio/menu.mp3")
    pygame.mixer.music.play(-1)

    return run_menu(
        [play, settings, quit_button],
        {play: lambda: "play", settings: settings_menu, quit_button: lambda: "quit"},
        _menu_background)


def settings_menu():
    audio = _menu_button("audio", 300, 252)
    back = _menu_button("back", 700, 252)
    run_menu([audio, back], {audio: audio_menu, back: lambda: "back"},
             _menu_background, escape=lambda: "back")


class VolumeSlider:
    DESIGN_TRACK = (1100, 400, 300, 30)
    KNOB_DESIGN_SIZE = 192

    def __init__(self, initial_volume=1.0):
        self.volume = initial_volume
        self.dragging = False
        pygame.mixer.music.set_volume(self.volume)

    def _track(self):
        return pygame.Rect(ui.layout().rect(*self.DESIGN_TRACK))

    def _knob_rect(self):
        track = self._track()
        size = ui.layout().px(self.KNOB_DESIGN_SIZE)
        cx = track.left + round(self.volume * track.width)
        return pygame.Rect(cx - size // 2, track.centery - size // 2, size, size)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self._knob_rect().collidepoint(event.pos):
            self.dragging = True
        elif event.type == pygame.MOUSEBUTTONUP and self.dragging:
            self.dragging = False
            save_settings({"volume": self.volume})
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            track = self._track()
            self.volume = min(1.0, max(0.0, (event.pos[0] - track.left) / track.width))
            pygame.mixer.music.set_volume(self.volume)

    def draw(self, surface):
        track = self._track()
        pygame.draw.rect(surface, (180, 180, 180), track)
        pygame.draw.rect(surface, (255, 255, 255), (track.left, track.top, round(self.volume * track.width), track.height))
        knob = self._knob_rect()
        surface.blit(load_image("photo/audio_pov.png", knob.size), knob.topleft)


def audio_menu():
    slider = VolumeSlider(initial_volume=load_settings()["volume"])
    back = _menu_button("back", 700, 252)

    def draw_extra():
        screen = ui.screen()
        music = pygame.Rect(ui.layout().rect(500, 255, 500, 500))
        screen.blit(load_image("photo/music.png", music.size), music.topleft)
        slider.draw(screen)

    run_menu([back], {back: lambda: "back"}, _menu_background, escape=lambda: "back",
             draw_extra=draw_extra, event_hook=slider.handle_event)


def pause_menu(draw_world):
    def draw_background():
        draw_world()
        screen = ui.screen()
        screen.blit(_overlay(screen.get_size(), 120), (0, 0))
        title = ui.font(hud.PIXEL_FONT, 48).render("Пауза", True, (255, 255, 255))
        cx, cy = ui.layout().pt(960, 150)
        screen.blit(title, (cx - title.get_width() // 2, cy))

    resume = _menu_button("continue", 300)
    settings = _menu_button("settings", 450)
    leave = _menu_button("exit", 600)
    return run_menu([resume, settings, leave],
                    {resume: lambda: "continue", settings: settings_menu, leave: lambda: "menu"},
                    draw_background, escape=lambda: "continue")


def chest_menu(hero, inventory, items, draw_world):
    clock = pygame.time.Clock()
    hover_sound = load_sound("audio/8af5b2bf5d19c00.mp3", 0.2)
    click_sound = load_sound("audio/adad00544f841e9.mp3", 0.1)

    picked = None
    last_hover = None
    while True:
        lay = ui.layout()
        screen = ui.screen()
        panel = pygame.Rect(lay.rect(710, 365, 500, 350))
        size = lay.px(100)
        rects = [pygame.Rect(panel.x + lay.px(80 + i * 120), panel.y + lay.px(80), size, size)
                 for i in range(len(items))]
        mouse = pygame.mouse.get_pos()
        hovered = next((i for i, r in enumerate(rects) if r.collidepoint(mouse)), None)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            ui.handle_global_event(event)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if picked is None:
                    clicked = next((i for i, r in enumerate(rects) if r.collidepoint(event.pos)), None)
                    if clicked is not None:
                        click_sound.play()
                        picked = items[clicked]
                else:
                    slot = inventory.slot_at(event.pos, picked)
                    if slot is not None:
                        inventory.equip(slot, picked, hero)
                        click_sound.play()
                        return
                    picked = None

        if hovered is not None and hovered != last_hover:
            hover_sound.play()
        last_hover = hovered

        draw_world()
        screen = ui.screen()
        pygame.draw.rect(screen, (50, 25, 10), panel)
        pygame.draw.rect(screen, (200, 150, 80), panel, lay.px(3))

        for i, (item, rect) in enumerate(zip(items, rects)):
            slot_name = "item_slot" if item.type == "item" else "weapon_slot"
            screen.blit(load_image(f"photo/slots/{slot_name}.png", rect.size), rect.topleft)
            item.draw(screen, rect.topleft, rect.width)
            if hovered == i:
                margin = lay.px(10)
                border = (rect.width + 2 * margin, rect.height + 2 * margin)
                screen.blit(load_image("photo/slots/selected_slot.png", border),
                            (rect.x - margin, rect.y - margin))

        if hovered is not None:
            hud.draw_item_stats(screen, items[hovered])

        pygame.display.flip()
        clock.tick(60)


def end_screen(title, color, hints, sound_path, background=None,
               title_size=48, allow_restart=False, click_closes=False):
    clock = pygame.time.Clock()
    load_sound(sound_path, 0.5).play()

    alpha = 0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            ui.handle_global_event(event)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "menu"
                if event.key == pygame.K_r and allow_restart:
                    return "restart"
            if event.type == pygame.MOUSEBUTTONDOWN and click_closes:
                return "menu"

        screen = ui.screen()
        if background:
            background()
        else:
            screen.fill((50, 0, 0))
        screen.blit(_overlay(screen.get_size(), alpha), (0, 0))

        if alpha >= 200:
            _blit_centered(screen, ui.font(hud.PIXEL_FONT, title_size).render(title, True, color), 960, 540 - 50)
            hint_font = ui.font(hud.PIXEL_FONT, 24)
            for i, hint in enumerate(hints):
                _blit_centered(screen, hint_font.render(hint, True, (255, 255, 255)), 960, 540 + 10 + i * 40)
        alpha = min(200, alpha + 5)

        pygame.display.flip()
        clock.tick(60)
