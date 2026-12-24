from pathlib import Path

import pygame
from math import comb


ASSET_DIR = Path(__file__).resolve().parent / "assets"
blip_sounds = []
loaded = {}
debug = False


def load_blip_sounds():
    global blip_sounds
    blip_sounds = [pygame.mixer.Sound(str(ASSET_DIR / f"blip{i}.wav")) for i in range(1, 6)]


def play_blip(i):
    blip_sounds[i].play()


def load_font(size: int) -> None:
    loaded[size] = pygame.font.Font(str(ASSET_DIR / "Rubik-BoldItalic.ttf"), size)


def load_fonts() -> None:
    for size in range(10, 300):
        load_font(size)


def text(surface, position: tuple[int, int], to_render, size: int, color=(255, 255, 255), *, anti_aliased=False, highlight=False, is_centered=False, debugging=False) -> None:
    text_to_render = loaded[size].render(f"{to_render}", anti_aliased, color)

    if is_centered:
        position = list(position)
        position[0] -= text_to_render.get_rect().width / 2
        position[1] -= text_to_render.get_rect().height / 2

    if (debugging and debug) or not debugging:
        if highlight:
            surface_mask = pygame.mask.from_surface(text_to_render).to_surface()
            width = 2

            color_surf = pygame.Surface(surface_mask.get_size())
            color_surf.fill(highlight)
            color_surf.set_colorkey((0, 0, 0))

            color_surf.blit(surface_mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

            surface.blit(color_surf, (int(position[0] - width), int(position[1])))
            surface.blit(color_surf, (int(position[0]), int(position[1] - width)))
            surface.blit(color_surf, (int(position[0] + width), int(position[1])))
            surface.blit(color_surf, (int(position[0]), int(position[1] + width)))

            surface.blit(color_surf, (int(position[0] - width), int(position[1] - width)))
            surface.blit(color_surf, (int(position[0] + width), int(position[1] - width)))
            surface.blit(color_surf, (int(position[0] - width), int(position[1] + width)))
            surface.blit(color_surf, (int(position[0] + width), int(position[1] + width)))

            surface.blit(text_to_render, (int(position[0]), int(position[1])))

        surface.blit(text_to_render, position)


def get_bezier(start_point, end_point, control_points):
    points = [start_point, *control_points, end_point]
    degree = len(points) - 1
    curve = []
    steps = 30

    for step in range(steps + 1):
        t = step / steps
        x = y = 0

        for index, point in enumerate(points):
            weight = comb(degree, index) * (1 - t) ** (degree - index) * t ** index
            x += weight * point[0]
            y += weight * point[1]

        curve.append((x, y))

    return curve
