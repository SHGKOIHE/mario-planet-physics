import math
import pygame as pg

Vector2 = pg.math.Vector2


def up_to_draw_angle(up):
    # pygame.transform.rotate 기준(반시계 +)으로, 머리가 위(0, -1)일 때 0도
    return math.degrees(math.atan2(-up.x, -up.y))
