import pygame

from assets import load_font, load_image
from config import START_FULLSCREEN
from layout import DESIGN_H, DESIGN_W, Layout

LINE_COLOR = (255, 255, 255)
PANEL_COLOR = (15, 15, 20, 215)

_state = {"fullscreen": False, "windowed": (1280, 720), "size": None, "layout": None}
_shade_cache = {}
_fit_cache = {}


def screen():
    return pygame.display.get_surface()


def layout():
    size = screen().get_size()
    if _state["size"] != size:
        _state["size"] = size
        _state["layout"] = Layout(*size)
    return _state["layout"]


def font(path, design_size):
    return load_font(path, max(8, layout().px(design_size)))


def icon(path, design_size, smooth=False):
    n = layout().px(design_size)
    return load_image(path, (n, n), smooth)


def create_window(fullscreen=None):
    if fullscreen is None:
        fullscreen = START_FULLSCREEN
    try:
        desktop_w, desktop_h = pygame.display.get_desktop_sizes()[0]
    except (AttributeError, IndexError, pygame.error):
        desktop_w, desktop_h = DESIGN_W, DESIGN_H
    width = max(640, min(DESIGN_W, desktop_w - 80))
    height = max(360, min(DESIGN_H, desktop_h - 120))
    _state["windowed"] = (width, height)
    _state["fullscreen"] = bool(fullscreen)
    if fullscreen:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    return pygame.display.set_mode((width, height), pygame.RESIZABLE)


def toggle_fullscreen():
    if _state["fullscreen"]:
        pygame.display.set_mode(_state["windowed"], pygame.RESIZABLE)
    else:
        _state["windowed"] = screen().get_size()
        pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    _state["fullscreen"] = not _state["fullscreen"]


def handle_global_event(event):
    if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
        toggle_fullscreen()


def fit_image(path, size):
    cached = _fit_cache.get(path)
    if cached is None or cached[0] != size:
        _fit_cache[path] = (size, load_image.__wrapped__(path, size))
    return _fit_cache[path][1]


def _shade(size):
    surf = _shade_cache.get(size)
    if surf is None:
        _shade_cache.clear()
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill(PANEL_COLOR)
        _shade_cache[size] = surf
    return surf


def draw_frame(surface=None, lay=None, panel=True):
    surface = surface or screen()
    lay = lay or layout()
    fx, fy, fw, fh = lay.frame
    radius = lay.px(6)

    if panel:
        px, py, pw, ph = lay.panel
        surface.blit(_shade((pw, ph)), (px, py))

    pygame.draw.rect(surface, LINE_COLOR, (fx, fy, fw, fh), lay.line, border_radius=radius)

    if panel:
        px, py, pw, ph = lay.panel
        pygame.draw.line(surface, LINE_COLOR, (px + pw, fy), (px + pw, fy + fh - 1), lay.line)
        y = lay.divider_y
        pygame.draw.line(surface, LINE_COLOR, (px, y), (px + pw, y), max(1, lay.line - 1))
