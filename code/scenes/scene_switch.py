"""숫자 키로 장면 이동 (1: 1-1 행성, 2: 작은 행성, 3: 소행성)."""
import pygame as pg
from .. import constants as c

SCENE_KEYS = {
    pg.K_1: c.PLANET,
    pg.K_2: c.SMALL_PLANET,
    pg.K_3: c.ASTEROID,
}


def handle_scene_key(scene, event, current_name):
    if event.type == pg.KEYDOWN and event.key in SCENE_KEYS:
        target = SCENE_KEYS[event.key]
        if target != current_name:
            scene.next = target
            scene.done = True
        return True
    return False


def draw_help(surface, font, lines):
    for i, text in enumerate(lines):
        image = font.render(text, True, c.WHITE)
        surface.blit(image, (10, 10 + i * 20))
