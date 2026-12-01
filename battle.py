import pygame

import hud
import ui
from abilities import Effect
from assets import load_image, load_sound
from button import ImageButton2
from config import quit_game
from hud import DamagePopup

HERO_POS = (600, 400)
ENEMY_POS = (HERO_POS[0] + 500, HERO_POS[1])
SPRITE_SIZE = 200
STATS_TOP = HERO_POS[1] + 200 + 10
STATS_SPACING = 65
ENEMY_STATS_X = HERO_POS[0] + 640
DESCRIPTION_RECT = (1450, 420, 280, 100)

ACTION_COOLDOWN = 1000
ANIM_DURATION = 300
ANIM_DISTANCE = 20
ENEMY_FADE_SPEED = 5
VICTORY_FADE_SPEED = 3
SHIELD_ANIM_SPEED = 0.5
SPEEDS = (1, 2, 3)
AUTO_EXIT_MS = 700
SPEED_BUTTONS = [(816 + i * 110, 245, 100, 56) for i in range(3)]

POPUP_ANCHOR = {"hero": (HERO_POS[0] + 50, HERO_POS[1]),
                "enemy": (ENEMY_POS[0] + 90, ENEMY_POS[1])}


def approach(current, target, step):
    if current < target:
        return min(current + step, target)
    if current > target:
        return max(current - step, target)
    return current


class Battle:

    def __init__(self, hero, inventory, enemy):
        self.hero = hero
        self.inventory = inventory
        self.enemy = enemy
        self.ability = enemy.ability

        self.hit_sound = load_sound("audio/udar-nojom-po-vozduhu.mp3", 0.3)
        self.victory_sound = load_sound("audio/victory.mp3", 0.3)

        self.pause_button = ImageButton2(
            x=750, y=150, width=252, height=80, text="",
            image_path="photo/pau_con/pause.png",
            hover_image_path="photo/pau_con/pause2.png",
            pressed_image_path="photo/pau_con/pause3.png",
            sound_path="audio/button.wav")
        self.continue_button = ImageButton2(
            x=950, y=150, width=252, height=80, text="",
            image_path="photo/pau_con/continue.png",
            hover_image_path="photo/pau_con/continue2.png",
            pressed_image_path="photo/pau_con/continue3.png",
            sound_path="audio/button.wav")
        self.buttons = [self.pause_button, self.continue_button]
        self.speed = 1
        self.finished_at = None
        self.click_sound = load_sound("audio/button.wav", 0.1)

        self.turn = "hero" if hero.stats.speed >= enemy.stats.speed else "enemy"
        self.paused = True
        self.pause_button.set_pressed(True)
        self.animating = False
        self.anim_start = 0
        self.offset = 0
        self.last_action = pygame.time.get_ticks()

        self.popups = []
        self._popup_levels = {"hero": 0, "enemy": 0}
        self.bonus = 0

        self.enemy_alpha = 255
        self.victory_alpha = 0
        self.victory_sound_played = False
        self.shield_hero = float(hero.stats.shield)
        self.shield_enemy = float(enemy.stats.shield)

        self.running = True
        self.result = "victory"

    @property
    def is_over(self):
        return not self.hero.stats.is_alive() or not self.enemy.stats.is_alive()


    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            lay = ui.layout()
            for button in self.buttons:
                button.apply_layout(lay)
            now = pygame.time.get_ticks()
            self._handle_events(now)
            self._update(now)
            if self.running:
                self._draw()
                pygame.display.flip()
            clock.tick(60)
        return self.result


    def _handle_events(self, now):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game()
            ui.handle_global_event(event)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.is_over:
                if not self.enemy.stats.is_alive():
                    self.hero.stats.restore_shield()
                self.running = False

            if event.type == pygame.KEYDOWN and pygame.K_1 <= event.key <= pygame.K_3:
                self.speed = SPEEDS[event.key - pygame.K_1]
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for value, rect in zip(SPEEDS, self._speed_rects()):
                    if rect.collidepoint(event.pos) and self.speed != value:
                        self.speed = value
                        self.click_sound.play()

            for button in self.buttons:
                button.handle_event(event)

            if event.type == pygame.USEREVENT:
                clicked = getattr(event, "button", None)
                for button in self.buttons:
                    button.set_pressed(button is clicked)
                if clicked is self.pause_button:
                    self.paused = True
                elif clicked is self.continue_button:
                    self.paused = False
                    self.last_action = now
                    self.animating = False

        mouse = pygame.mouse.get_pos()
        for button in self.buttons:
            button.check_hover(mouse)


    def _update(self, now):
        if self.paused:
            self.offset = 0
        else:
            self._update_bonus()
            self._update_turn(now)

        self.shield_hero = approach(self.shield_hero, self.hero.stats.shield, SHIELD_ANIM_SPEED)
        self.shield_enemy = approach(self.shield_enemy, self.enemy.stats.shield, SHIELD_ANIM_SPEED)
        self._update_outcome()

    def _update_bonus(self):
        bonus = self.ability.attack_bonus(self.hero, self.enemy)
        if bonus > self.bonus:
            self._emit(Effect("enemy", "attack", bonus - self.bonus, "buff"), level=2)
        elif bonus < self.bonus:
            self._emit(Effect("enemy", "attack", self.bonus - bonus, "debuff"), level=2)
        self.bonus = bonus

    @staticmethod
    def _speed_rects(lay=None):
        lay = lay or ui.layout()
        return [pygame.Rect(lay.rect(*r)) for r in SPEED_BUTTONS]

    def _update_turn(self, now):
        duration = ANIM_DURATION / self.speed
        cooldown = ACTION_COOLDOWN / self.speed
        if self.animating:
            elapsed = now - self.anim_start
            if elapsed < duration:
                progress = elapsed / duration
                half = progress / 0.5 if progress < 0.5 else 1 - (progress - 0.5) / 0.5
                self.offset = ANIM_DISTANCE * half
            else:
                self.animating = False
                self.offset = 0
                self.hit_sound.play()
                self._resolve_attack(now)
        else:
            self.offset = 0
            if now - self.last_action > cooldown and not self.is_over:
                self.animating = True
                self.anim_start = now

    def _resolve_attack(self, now):
        self._popup_levels = {"hero": 0, "enemy": 0}
        if self.turn == "hero":
            self._hero_attacks()
            self.turn = "enemy"
        else:
            self._enemy_attacks()
            self.turn = "hero"
        self.last_action = now

    def _hero_attacks(self):
        to_shield, to_hp = self.enemy.stats.take_damage(self.hero.stats.attack)
        if to_shield:
            self._emit(Effect("enemy", "shield", to_shield, "damage"))
        if to_hp:
            self._emit(Effect("enemy", "hp", to_hp, "damage"))

        lifesteal = self.inventory.weapon.lifesteal
        if lifesteal:
            healed = self.hero.stats.heal(lifesteal)
            if healed:
                self._emit(Effect("hero", "hp", healed, "heal"))

        for effect in self.ability.on_hero_hit(self.hero, self.enemy):
            self._emit(effect)

    def _enemy_attacks(self):
        damage = self.enemy.stats.attack + self.ability.attack_bonus(self.hero, self.enemy)
        to_shield, to_hp = self.hero.stats.take_damage(damage)
        if to_shield:
            self._emit(Effect("hero", "shield", to_shield, "damage"))
        if to_hp:
            self._emit(Effect("hero", "hp", to_hp, "damage"))

    def _emit(self, effect, level=None):
        if level is None:
            level = self._popup_levels[effect.target]
            self._popup_levels[effect.target] += 1
        x, y = POPUP_ANCHOR[effect.target]
        self.popups.append(DamagePopup(effect.amount, effect.stat, (x, y - 100 - 30 * level), effect.kind))

    def _update_outcome(self):
        if not self.enemy.stats.is_alive():
            self.enemy_alpha = max(0, self.enemy_alpha - ENEMY_FADE_SPEED * self.speed)
            if self.enemy_alpha == 0:
                self.hero.stats.restore_shield()
                if self.victory_alpha < 255:
                    if not self.victory_sound_played:
                        self.victory_sound.play()
                        self.victory_sound_played = True
                    self.victory_alpha = min(255, self.victory_alpha + VICTORY_FADE_SPEED * self.speed)
                elif self.finished_at is None:
                    self.finished_at = pygame.time.get_ticks()
                elif pygame.time.get_ticks() - self.finished_at >= AUTO_EXIT_MS:
                    self.running = False
        if not self.hero.stats.is_alive():
            self.result = "defeat"
            self.running = False


    def _draw(self):
        lay = ui.layout()
        screen = ui.screen()
        screen.fill((30, 30, 30))
        ui.draw_frame(screen, lay)

        sprite_size = (lay.px(SPRITE_SIZE), lay.px(SPRITE_SIZE))
        hero_x, hero_y = lay.pt(*HERO_POS)
        enemy_x, enemy_y = lay.pt(*ENEMY_POS)
        shift = round(self.offset * lay.scale)
        hero_x += shift if self.turn == "hero" and self.animating else 0
        enemy_x -= shift if self.turn == "enemy" and self.animating else 0

        screen.blit(load_image("photo/hero.png", sprite_size), (hero_x, hero_y))
        sprite = load_image(self.enemy.image_path, sprite_size)
        if self.enemy_alpha < 255:
            sprite = sprite.copy()
            sprite.set_alpha(self.enemy_alpha)
        screen.blit(sprite, (enemy_x, enemy_y))

        self._draw_stats(lay, screen)
        hud.draw_wrapped_text(screen, self.enemy.description, ui.font(hud.PIXEL_FONT, 32), (180, 180, 180),
                              pygame.Rect(lay.rect(*DESCRIPTION_RECT, "right")), lay.px(32))

        if self.victory_alpha > 0:
            text = hud.hud_font().render("Victory!", True, (0, 255, 0))
            text.set_alpha(self.victory_alpha)
            cx, cy = lay.pt(960, 540 - 100)
            screen.blit(text, (cx - text.get_width() // 2, cy - text.get_height() // 2))

        for popup in self.popups[:]:
            if popup.update():
                popup.draw(screen)
            else:
                self.popups.remove(popup)

        for button in self.buttons:
            button.draw(screen)
        self._draw_speed_buttons(lay, screen)

        self.inventory.draw(screen)
        hud.draw_item_stats(screen, self.inventory.item_at(pygame.mouse.get_pos()))

    def _draw_speed_buttons(self, lay, screen):
        mouse = pygame.mouse.get_pos()
        for value, rect in zip(SPEEDS, self._speed_rects(lay)):
            state = ""
            if value == self.speed:
                state += "_active"
            if rect.collidepoint(mouse):
                state += "_hover"
            sprite = load_image(f"photo/pau_con/speed{value}{state}.png", rect.size)
            screen.blit(sprite, rect.topleft)

    def _draw_stats(self, lay, screen):
        font = hud.hud_font()
        pad = lay.px(10)
        hero, enemy = self.hero.stats, self.enemy.stats
        hero_rows = (("hp", hero.hp), ("attack", hero.attack),
                     ("shield", int(self.shield_hero)), ("speed", hero.speed))
        enemy_rows = (("hp", enemy.hp), ("attack", enemy.attack + self.bonus),
                      ("shield", int(self.shield_enemy)), ("speed", enemy.speed))

        hx, hy = lay.pt(HERO_POS[0], STATS_TOP)
        ex, ey = lay.pt(ENEMY_STATS_X, STATS_TOP)
        for i, (stat, value) in enumerate(hero_rows):
            hud.draw_icon_with_value(screen, hud.design_icon(stat), value,
                                     (hx, hy + lay.px(i * STATS_SPACING)), font, padding=pad)
        for i, (stat, value) in enumerate(enemy_rows):
            hud.draw_icon_with_value_mirrored(screen, hud.design_icon(stat), value,
                                              (ex, ey + lay.px(i * STATS_SPACING)), font, padding=pad)
