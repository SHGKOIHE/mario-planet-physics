import pygame as pg

Vector2 = pg.math.Vector2


class Camera(object):
    """월드 좌표 -> 화면 좌표. angle만큼 월드를 돌려서 기준 물체가 똑바로 서 보이게 한다."""
    def __init__(self, anchor=(0, 0)):
        self.anchor = Vector2(anchor)   # focus가 그려질 화면 위치
        self.focus = Vector2(anchor)
        self.angle = 0.0

    def follow(self, focus, angle):
        self.focus = Vector2(focus)
        self.angle = angle

    def to_screen(self, point):
        return self.anchor + (Vector2(point) - self.focus).rotate(self.angle)

    def to_world(self, point):
        return self.focus + (Vector2(point) - self.anchor).rotate(-self.angle)

    def points_to_screen(self, points):
        return [self.to_screen(p) for p in points]

    def image_angle(self, world_angle):
        return world_angle - self.angle


IDENTITY = Camera()
