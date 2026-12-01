import math

import pygame

import hud
import ui
from assets import load_image, load_sound, set_sfx_volume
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


PREV_KEYS = (pygame.K_w, pygame.K_UP, pygame.K_a, pygame.K_LEFT)
NEXT_KEYS = (pygame.K_s, pygame.K_DOWN, pygame.K_d, pygame.K_RIGHT)
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


def run_menu(buttons, actions, draw_background, escape=None, draw_extra=None, event_hook=None):
    clock = pygame.time.Clock()
    selected = 0
    keyboard = False
    while True:
        lay = ui.layout()
        for button in buttons:
            button.apply_layout(lay)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            ui.handle_global_event(event)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE and escape:
                    result = escape()
                    if result is not None:
                        return result
                elif event.key in PREV_KEYS:
                    selected, keyboard = (selected - 1) % len(buttons), True
                elif event.key in NEXT_KEYS:
                    selected, keyboard = (selected + 1) % len(buttons), True
                elif event.key in ENTER_KEYS:
                    chosen = buttons[selected]
                    if chosen.sound:
                        chosen.sound.play()
                    action = actions.get(chosen)
                    if action:
                        result = action()
                        if result is not None:
                            return result
            if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                keyboard = False
                for button in buttons:
                    button.check_hover(event.pos)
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

        mouse = pygame.mouse.get_pos()
        for i, button in enumerate(buttons):
            if keyboard:
                button.is_hovered = i == selected
            else:
                button.check_hover(mouse)
                if button.is_hovered:
                    selected = i

        draw_background()
        if draw_extra:
            draw_extra()
        screen = ui.screen()
        for button in buttons:
            button.draw(screen)
        pygame.display.flip()
        clock.tick(60)


def apply_audio(settings):
    pygame.mixer.music.set_volume(settings["music"])
    set_sfx_volume(settings["sound"])


def main_menu(resumable=False):
    if resumable:
        resume = _menu_button("continue", 250)
        play = _menu_button("play", 400, 252)
        settings = _menu_button("settings", 550)
        quit_button = _menu_button("quite", 700)
        buttons = [resume, play, settings, quit_button]
        actions = {resume: lambda: "continue", play: lambda: "play",
                   settings: settings_menu, quit_button: lambda: "quit"}
    else:
        play = _menu_button("play", 300, 252)
        settings = _menu_button("settings", 450)
        quit_button = _menu_button("quite", 600)
        buttons = [play, settings, quit_button]
        actions = {play: lambda: "play", settings: settings_menu, quit_button: lambda: "quit"}

    apply_audio(load_settings())
    pygame.mixer.music.load("audio/menu.mp3")
    pygame.mixer.music.play(-1)

    return run_menu(buttons, actions, _menu_background)


def settings_menu():
    audio = _menu_button("audio", 300, 252)
    back = _menu_button("back", 700, 252)
    run_menu([audio, back], {audio: audio_menu, back: lambda: "back"},
             _menu_background, escape=lambda: "back")


class VolumeSlider:
    KNOB_DESIGN_SIZE = 192

    def __init__(self, key, label, settings, design_y, on_release=None):
        self.key = key
        self.label = label
        self.settings = settings
        self.design_y = design_y
        self.on_release = on_release
        self.dragging = False

    @property
    def volume(self):
        return self.settings[self.key]

    def _track(self):
        return pygame.Rect(ui.layout().rect(1100, self.design_y, 300, 30))

    def _hit_area(self):
        lay = ui.layout()
        return self._track().inflate(lay.px(50), lay.px(70))

    def _knob_rect(self):
        track = self._track()
        size = ui.layout().px(self.KNOB_DESIGN_SIZE)
        cx = track.left + round(self.volume * track.width)
        return pygame.Rect(cx - size // 2, track.centery - size // 2, size, size)

    def _set_from_x(self, x):
        track = self._track()
        self.settings[self.key] = min(1.0, max(0.0, (x - track.left) / track.width))
        apply_audio(self.settings)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self._hit_area().collidepoint(event.pos):
            self.dragging = True
            self._set_from_x(event.pos[0])
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_x(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.dragging:
            self.dragging = False
            save_settings(self.settings)
            if self.on_release:
                self.on_release()

    def draw(self, surface):
        lay = ui.layout()
        track = self._track()
        pygame.draw.rect(surface, (180, 180, 180), track)
        pygame.draw.rect(surface, (255, 255, 255),
                         (track.left, track.top, round(self.volume * track.width), track.height))
        knob = self._knob_rect()
        surface.blit(load_image("photo/audio_pov.png", knob.size), knob.topleft)

        label_font = ui.font(hud.PIXEL_FONT, 44)
        text = label_font.render(self.label, True, (255, 255, 255))
        lx, ly = lay.pt(560, self.design_y + 15)
        surface.blit(text, (lx, ly - text.get_height() // 2))
        percent = ui.font(hud.PIXEL_FONT, 30).render(f"{round(self.volume * 100)}%", True, (255, 255, 255))
        px, py = lay.pt(1450, self.design_y + 15)
        surface.blit(percent, (px, py - percent.get_height() // 2))


def audio_menu():
    settings = load_settings()
    click = load_sound("audio/button.wav", 0.3)
    sliders = [
        VolumeSlider("music", "MUSIC", settings, 330),
        VolumeSlider("sound", "SOUND", settings, 480, on_release=click.play),
    ]
    back = _menu_button("back", 700, 252)

    def draw_extra():
        screen = ui.screen()
        for slider in sliders:
            slider.draw(screen)

    def hook(event):
        for slider in sliders:
            slider.handle_event(event)

    run_menu([back], {back: lambda: "back"}, _menu_background, escape=lambda: "back",
             draw_extra=draw_extra, event_hook=hook)
    save_settings(settings)


def _ease_out(t):
    return 1 - (1 - t) ** 3


def pause_menu(draw_world):
    started = pygame.time.get_ticks()
    title_font_size = 72

    def draw_background():
        draw_world()
        screen = ui.screen()
        ease = _ease_out(min(1.0, (pygame.time.get_ticks() - started) / 300))
        screen.blit(_overlay(screen.get_size(), int(160 * ease)), (0, 0))
        font = ui.font(hud.PIXEL_FONT, title_font_size)
        cx, cy = ui.layout().pt(960, 150 - round((1 - ease) * 40))
        shadow = font.render("ПАУЗА", True, (0, 0, 0))
        title = font.render("ПАУЗА", True, (255, 255, 255))
        offset = ui.layout().px(4)
        screen.blit(shadow, (cx - shadow.get_width() // 2 + offset, cy + offset))
        screen.blit(title, (cx - title.get_width() // 2, cy))

    resume = _menu_button("continue", 300)
    settings = _menu_button("settings", 450)
    leave = _menu_button("exit", 600)
    return run_menu([resume, settings, leave],
                    {resume: lambda: "continue", settings: settings_menu, leave: lambda: "menu"},
                    draw_background, escape=lambda: "continue")


DIGIT_KEYS = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3, pygame.K_4: 4,
              pygame.K_KP1: 1, pygame.K_KP2: 2, pygame.K_KP3: 3, pygame.K_KP4: 4}
WEAPON_KEYS = (pygame.K_0, pygame.K_KP0, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
OPEN_MS, CLOSE_MS = 380, 240


def chest_menu(hero, inventory, items, draw_world):
    clock = pygame.time.Clock()
    hover_sound = load_sound("audio/8af5b2bf5d19c00.mp3", 0.2)
    click_sound = load_sound("audio/adad00544f841e9.mp3", 0.1)
    gold, white, gray = (240, 200, 100), (255, 255, 255), (190, 170, 140)

    picked = None
    last_hover = None
    opened_at = pygame.time.get_ticks()
    closing_at = None

    while True:
        lay = ui.layout()
        screen = ui.screen()
        now = pygame.time.get_ticks()
        panel = pygame.Rect(lay.rect(660, 330, 600, 420))
        size = lay.px(110)
        gap = lay.px(150)
        start_x = panel.centerx - ((len(items) - 1) * gap + size) // 2
        rects = [pygame.Rect(start_x + i * gap, panel.y + lay.px(130), size, size) for i in range(len(items))]

        if closing_at is None:
            vis = _ease_out(min(1.0, (now - opened_at) / OPEN_MS))
        else:
            vis = 1 - min(1.0, (now - closing_at) / CLOSE_MS)
            if vis <= 0:
                return
        interactive = closing_at is None and now - opened_at >= OPEN_MS

        mouse = pygame.mouse.get_pos()
        hovered = next((i for i, r in enumerate(rects) if r.collidepoint(mouse)), None) if interactive else None
        target_item = picked if picked is not None else (items[hovered] if hovered is not None else None)

        def equip(index, item):
            nonlocal closing_at
            inventory.equip(index, item, hero)
            click_sound.play()
            closing_at = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            ui.handle_global_event(event)
            if not interactive:
                continue
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    closing_at = pygame.time.get_ticks()
                elif target_item is not None and event.key in DIGIT_KEYS and target_item.type != "weapon":
                    equip(DIGIT_KEYS[event.key], target_item)
                elif target_item is not None and event.key in WEAPON_KEYS and target_item.type == "weapon":
                    equip(0, target_item)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if picked is None:
                    clicked = next((i for i, r in enumerate(rects) if r.collidepoint(event.pos)), None)
                    if clicked is not None:
                        click_sound.play()
                        picked = items[clicked]
                else:
                    slot = inventory.slot_at(event.pos, picked)
                    if slot is not None:
                        equip(slot, picked)
                    else:
                        picked = None

        if hovered is not None and hovered != last_hover:
            hover_sound.play()
        last_hover = hovered

        draw_world()
        screen.blit(_overlay(screen.get_size(), int(110 * vis)), (0, 0))

        canvas = pygame.Surface(panel.size, pygame.SRCALPHA)
        radius = lay.px(12)
        pygame.draw.rect(canvas, (50, 25, 10, 245), canvas.get_rect(), border_radius=radius)
        pygame.draw.rect(canvas, (200, 150, 80), canvas.get_rect(), lay.px(3), border_radius=radius)

        title = ui.font(hud.PIXEL_FONT, 40).render("СКРИНЯ", True, gold)
        canvas.blit(title, ((panel.width - title.get_width()) // 2, lay.px(28)))

        for i, (item, rect) in enumerate(zip(items, rects)):
            appear = _ease_out(min(1.0, max(0.0, (now - opened_at - 120 - i * 110) / 260)))
            local = rect.move(-panel.x, -panel.y + round((1 - appear) * lay.px(30)))
            slot_name = "item_slot" if item.type == "item" else "weapon_slot"
            canvas.blit(load_image(f"photo/slots/{slot_name}.png", local.size), local.topleft)
            item.draw(canvas, local.topleft, local.width)
            if hovered == i or (picked is not None and items[i] is picked):
                margin = lay.px(10)
                border = (local.width + 2 * margin, local.height + 2 * margin)
                canvas.blit(load_image("photo/slots/selected_slot.png", border),
                            (local.x - margin, local.y - margin))

        if target_item is None:
            hint = "Наведіть на предмет і натисніть 1-4, або клацніть його"
        elif target_item.type == "weapon":
            hint = "Зброя: ENTER, 0 або клік по слоту зброї"
        else:
            hint = "Натисніть 1-4 або клацніть слот інвентаря"
        hint_text = ui.font(hud.PIXEL_FONT, 20).render(hint, True, gray)
        canvas.blit(hint_text, ((panel.width - hint_text.get_width()) // 2, panel.height - lay.px(56)))

        if vis < 1:
            scale = 0.55 + 0.45 * vis
            scaled = pygame.transform.smoothscale(
                canvas, (max(1, int(panel.width * scale)), max(1, int(panel.height * scale))))
            scaled.set_alpha(int(255 * vis))
            screen.blit(scaled, scaled.get_rect(center=panel.center))
        else:
            screen.blit(canvas, panel.topleft)

        if interactive:
            if picked is not None:
                pulse = round(lay.px(2) * (1 + math.sin(pygame.time.get_ticks() / 150)))
                for index, slot_rect in enumerate(inventory.slot_rects()):
                    if inventory.can_equip(index, picked):
                        pygame.draw.rect(screen, gold, slot_rect.inflate(lay.px(8), lay.px(8)),
                                         lay.px(3) + pulse, border_radius=lay.px(6))
            if target_item is not None:
                hud.draw_item_stats(screen, target_item)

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
