"""다각형 소행성 위의 마리오. 걷기·점프·중력은 PlanetMario 그대로 쓰고,
머리 방향은 가장 가까운 면의 법선, 땅 판정은 히트박스와 소행성의 SAT 충돌로 한다."""
import pygame as pg
from .. import constants as c
from ..physics import sat
from .planet_mario import PlanetMario
from .camera import IDENTITY

Vector2 = pg.math.Vector2

OBB = 'OBB (SAT)'
AABB = 'AABB'


class AsteroidMario(PlanetMario):
    def __init__(self, pos, asteroid):
        self.asteroid = asteroid
        self.hitbox_mode = OBB
        PlanetMario.__init__(self, pos)
        self.gravity = c.ASTEROID_MARIO_GRAVITY
        self.max_walk_speed = c.ASTEROID_MAX_WALK_SPEED

    def update(self, keys, planet_center=None, planet_radius=None):
        PlanetMario.update(self, keys, planet_center, planet_radius)

    def get_up(self, planet_center):
        normal = self.asteroid.surface_normal(self.pos)
        return normal if normal is not None else Vector2(0, -1)

    def toggle_hitbox(self):
        self.hitbox_mode = AABB if self.hitbox_mode == OBB else OBB

    def hitbox(self):
        obb = self.get_polygon()
        if self.hitbox_mode == AABB:
            box = sat.aabb_of(obb)
            if box is not None:
                min_x, min_y, max_x, max_y = box
                return [Vector2(min_x, min_y), Vector2(max_x, min_y),
                        Vector2(max_x, max_y), Vector2(min_x, max_y)]
        return obb

    def resolve_ground(self, planet_center, planet_radius):
        self.on_ground = False
        result = sat.sat_polygons(self.asteroid.points, self.hitbox())
        if result.hit:
            self.push_out(result.mtv, self.get_up(None))

    def draw_hitbox(self, surface, camera=IDENTITY):
        color = c.HIT_COLOR if self.hitbox_mode == AABB else c.AABB_COLOR
        pg.draw.polygon(surface, color, camera.points_to_screen(self.hitbox()), 2)
