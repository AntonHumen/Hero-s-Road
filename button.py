import pygame


class _BaseButton:

    def __init__(self, x, y, width, height, text, image_path, sound_path=None):
        self.x, self.y, self.width, self.height = x, y, width, height
        self.text = text
        self._base = pygame.image.load(image_path)
        self._size = None
        self.image = None
        self.rect = pygame.Rect(x, y, width, height)
        self._rescale(width, height)

        self.sound = None
        if sound_path:
            self.sound = pygame.mixer.Sound(sound_path)
            self.sound.set_volume(0.1)

        self.is_hovered = False
        self._font = None

    def _rescale(self, w, h):
        if self._size != (w, h):
            self._size = (w, h)
            self.image = pygame.transform.scale(self._base, (w, h))
            self._on_rescale(w, h)

    def _on_rescale(self, w, h):
        pass

    def apply_layout(self, lay):
        x, y = lay.pt(self.x, self.y)
        w, h = lay.px(self.width), lay.px(self.height)
        self.rect = pygame.Rect(x, y, w, h)
        self._rescale(w, h)
        self._arrow_scale = lay.scale

    def check_hover(self, mouse_pos):
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def _draw_text(self, screen):
        if not self.text:
            return
        if self._font is None:
            self._font = pygame.font.Font(None, 36)
        surface = self._font.render(self.text, True, (255, 255, 255))
        screen.blit(surface, surface.get_rect(center=self.rect.center))

    def _click(self):
        if self.sound:
            self.sound.play()
        pygame.event.post(pygame.event.Event(pygame.USEREVENT, button=self))


class ImageButton(_BaseButton):

    def __init__(self, x, y, width, height, text, image_path,
                 hover_image_left_path=None, hover_image_right_path=None,
                 hover_left_size=None, hover_right_size=None, sound_path=None):
        self._arrows = {}
        self._arrow_cache = {}
        self._arrow_scale = 1.0
        super().__init__(x, y, width, height, text, image_path, sound_path)
        for side, path, size in (("left", hover_image_left_path, hover_left_size),
                                 ("right", hover_image_right_path, hover_right_size)):
            if path:
                self._arrows[side] = (pygame.image.load(path), size)

    def _arrow(self, side):
        base, size = self._arrows[side]
        w, h = size if size else base.get_size()
        key = (side, max(1, round(w * self._arrow_scale)), max(1, round(h * self._arrow_scale)))
        if key not in self._arrow_cache:
            self._arrow_cache[key] = pygame.transform.scale(base, key[1:])
        return self._arrow_cache[key]

    def draw(self, screen):
        screen.blit(self.image, self.rect.topleft)
        self._draw_text(screen)
        if not self.is_hovered:
            return
        gap = max(2, round(10 * self._arrow_scale))
        if "left" in self._arrows:
            img = self._arrow("left")
            screen.blit(img, (self.rect.left - img.get_width() - gap,
                              self.rect.centery - img.get_height() // 2))
        if "right" in self._arrows:
            img = self._arrow("right")
            screen.blit(img, (self.rect.right + gap, self.rect.centery - img.get_height() // 2))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            self._click()


class ImageButton2(_BaseButton):

    def __init__(self, x, y, width, height, text, image_path,
                 hover_image_path=None, pressed_image_path=None, sound_path=None):
        self._hover_base = pygame.image.load(hover_image_path) if hover_image_path else None
        self._pressed_base = pygame.image.load(pressed_image_path) if pressed_image_path else None
        self.hover_image = None
        self.pressed_image = None
        self.is_pressed = False
        super().__init__(x, y, width, height, text, image_path, sound_path)

    def _on_rescale(self, w, h):
        if self._hover_base:
            self.hover_image = pygame.transform.scale(self._hover_base, (w, h))
        if self._pressed_base:
            self.pressed_image = pygame.transform.scale(self._pressed_base, (w, h))

    def draw(self, screen):
        if self.is_pressed and self.pressed_image:
            current = self.pressed_image
        elif self.is_hovered and self.hover_image:
            current = self.hover_image
        else:
            current = self.image
        screen.blit(current, self.rect.topleft)
        self._draw_text(screen)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            self.is_pressed = True
            self._click()

    def set_pressed(self, state):
        self.is_pressed = state
