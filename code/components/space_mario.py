import pygame as pg
from .. import constants as c
from ..physics import sat
from .planet_mario import PlanetMario
from .camera import IDENTITY

Vector2 = pg.math.Vector2

OBB = 'OBB (SAT)'
AABB = 'AABB'


def draw_dashed_polygon(surface, color, points, width=2, dash=6):
    n = len(points)
    for i in range(n):
        a, b = Vector2(points[i]), Vector2(points[(i + 1) % n])
        length = a.distance_to(b)
        if length == 0:
            continue
        step = (b - a) / length
        t = 0
        while t < length:
            pg.draw.line(surface, color, a + step * t, a + step * min(t + dash, length), width)
            t += dash * 2


class SpaceMario(PlanetMario):
    def __init__(self, pos, bodies):
        self.bodies = bodies
        self.body = bodies[0]
        self.hitbox_mode = OBB
        PlanetMario.__init__(self, pos)
        self.gravity = c.SPACE_MARIO_GRAVITY
        self.max_walk_speed = c.SPACE_MAX_WALK_SPEED

    def toggle_hitbox(self):
        self.hitbox_mode = AABB if self.hitbox_mode == OBB else OBB

    def update(self, keys, planet_center=None, planet_radius=None):
        self.body = self.choose_body()
        PlanetMario.update(self, keys, planet_center, planet_radius)

    def choose_body(self):
        best = None
        best_dist = float('inf')
        for body in self.bodies:
            d = body.surface_distance(self.pos)
            if d < best_dist:
                best_dist = d
                best = body
        return best

    def get_up(self, planet_center):
        return self.body.up_at(self.pos)

    def hitbox(self):
        obb = self.get_polygon()
        if self.hitbox_mode == AABB:
            min_x, min_y, max_x, max_y = sat.aabb_of(obb)
            return [Vector2(min_x, min_y), Vector2(max_x, min_y),
                    Vector2(max_x, max_y), Vector2(min_x, max_y)]
        return obb

    def resolve_ground(self, planet_center, planet_radius):
        self.on_ground = False
        for body in self.bodies:
            result = sat.sat_polygons(body.points, self.hitbox())
            if result.hit:
                self.push_out(result.mtv, self.get_up(None))

    def draw_hitbox(self, surface, camera=IDENTITY):
        points = camera.points_to_screen(self.hitbox())
        if self.hitbox_mode == AABB:
            draw_dashed_polygon(surface, c.HIT_COLOR, points)
        else:
            pg.draw.polygon(surface, c.HITBOX_COLOR, points, 2)
