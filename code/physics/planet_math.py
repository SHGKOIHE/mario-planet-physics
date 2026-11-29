import math
import pygame as pg

Vector2 = pg.math.Vector2


def up_to_draw_angle(up):
    return math.degrees(math.atan2(-up.x, -up.y))
