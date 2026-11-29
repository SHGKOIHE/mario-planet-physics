import math
import pygame as pg
from .. import tools
from .. import constants as c
from . import scene_switch
from ..components.space_background import Starfield, PlanetView, AsteroidView
from ..components.space_mario import SpaceMario, OBB, AABB

Vector2 = pg.math.Vector2

OFFSETS = [(-150, -60), (-40, -140), (110, -110), (170, 10),
           (90, 130), (-60, 140), (-160, 60)]


class RoundBody(object):
    def __init__(self, center, radius):
        self.center = Vector2(center)
        self.radius = radius
        sides = c.ROUND_BODY_SIDES
        self.points = [self.center + Vector2(math.cos(2 * math.pi * i / sides),
                                             math.sin(2 * math.pi * i / sides)) * radius
                       for i in range(sides)]
        self.view = PlanetView(center, radius)

    def up_at(self, pos):
        offset = pos - self.center
        return offset.normalize()

    def surface_distance(self, pos):
        return pos.distance_to(self.center) - self.radius


class PolygonBody(object):
    def __init__(self, center, scale):
        self.center = Vector2(center)
        self.points = [self.center + Vector2(o) * scale for o in OFFSETS]
        self.view = AsteroidView(self.points)

    def nearest_edge(self, pos):
        best = None
        best_dist = float('inf')
        n = len(self.points)
        for i in range(n):
            a = self.points[i]
            b = self.points[(i + 1) % n]
            ab = b - a
            t = (pos - a).dot(ab) / ab.dot(ab)
            t = max(0, min(1, t))
            closest = a + ab * t
            d = pos.distance_to(closest)
            if d < best_dist:
                best_dist = d
                best = (a, b)
        return best

    def surface_normal(self, pos):
        edge = self.nearest_edge(pos)
        if edge is None:
            return None
        a, b = edge
        ab = b - a
        normal = Vector2(-ab.y, ab.x).normalize()
        if normal.dot(a - self.center) < 0:
            normal = -normal
        return normal

    def up_at(self, pos):
        return self.surface_normal(pos)

    def surface_distance(self, pos):
        a, b = self.nearest_edge(pos)
        return (pos - a).dot(self.surface_normal(pos))


class Asteroid(tools._Scene):
    def __init__(self):
        tools._Scene.__init__(self)
        self.font = pg.font.Font(None, 22)
        self.label_font = pg.font.Font(None, 30)
        self.bodies = [RoundBody(c.ROUND_BODY_CENTER, c.ROUND_BODY_RADIUS),
                       PolygonBody(c.POLYGON_BODY_CENTER, c.POLYGON_BODY_SCALE)]
        self.starfield = Starfield((c.SCREEN_WIDTH / 2, c.SCREEN_HEIGHT / 2), 60, 560)
        self.hitbox_mode = OBB
        self.reset()

    def reset(self):
        start = self.bodies[0].center + Vector2(0, -(c.ROUND_BODY_RADIUS + c.PM_START_HEIGHT))
        self.mario = SpaceMario(start, self.bodies)
        self.mario.hitbox_mode = self.hitbox_mode

    def startup(self, current_time, persist):
        self.start_time = current_time
        self.persist = persist

    def get_event(self, event):
        if scene_switch.handle_scene_key(self, event, c.ASTEROID):
            return
        if event.type == pg.KEYDOWN and event.key == pg.K_r:
            self.reset()
        elif event.type == pg.KEYDOWN and event.key == pg.K_h:
            self.mario.toggle_hitbox()
            self.hitbox_mode = self.mario.hitbox_mode

    def update(self, surface, keys, current_time):
        surface.fill(c.BLACK)
        self.mario.update(keys)
        self.starfield.update()

        self.starfield.draw(surface)
        for body in self.bodies:
            body.view.draw(surface)
        self.mario.draw(surface)
        self.mario.draw_hitbox(surface)
        self.draw_status(surface)

        scene_switch.draw_help(surface, self.font, [
            'PLANETS   arrows: walk   A/space: jump (jump to the other planet!)',
            'H: hitbox OBB / AABB   R: reset   1: 1-1 planet  2: small planet  3: planets',
        ])

    def draw_status(self, surface):
        mario = self.mario
        color = c.HIT_COLOR if mario.hitbox_mode == AABB else c.HITBOX_COLOR
        title = self.label_font.render('HITBOX: ' + mario.hitbox_mode, True, color)
        surface.blit(title, title.get_rect(center=(c.SCREEN_WIDTH / 2, c.SCREEN_HEIGHT - 60)))
        if mario.on_ground:
            gap = mario.body.surface_distance(mario.pos) - c.PM_HALF_HEIGHT
            text = 'feet above ground: {:.0f}px'.format(max(0, gap))
        else:
            text = 'in the air'
        image = self.font.render(text, True, c.WHITE)
        surface.blit(image, image.get_rect(center=(c.SCREEN_WIDTH / 2, c.SCREEN_HEIGHT - 32)))
