"""소행성 장면: 다각형 소행성 + 가장 가까운 면의 법선 방향 중력."""
import pygame as pg
from .. import tools
from .. import constants as c
from .planet import Dot
from . import scene_switch
from ..components.space_background import Starfield, AsteroidView
from ..components.asteroid_mario import AsteroidMario

Vector2 = pg.math.Vector2


class Asteroid(tools._Scene):
    def __init__(self):
        tools._Scene.__init__(self)
        self.font = pg.font.Font(None, 22)
        self.center = Vector2(c.ASTEROID_CENTER)
        self.show_debug = False
        offsets = [(-150, -60), (-40, -140), (110, -110), (170, 10),
                   (90, 130), (-60, 140), (-160, 60)]
        self.points = [self.center + Vector2(o) for o in offsets]
        self.starfield = Starfield(self.center)
        self.asteroid_view = AsteroidView(self.points)
        self.reset()

    def reset(self):
        self.dots = []
        self.mario = AsteroidMario(self.center + Vector2(0, -220), self)

    def startup(self, current_time, persist):
        self.start_time = current_time
        self.persist = persist

    def get_event(self, event):
        if scene_switch.handle_scene_key(self, event, c.ASTEROID):
            return
        if event.type == pg.KEYDOWN and event.key == pg.K_F1:
            self.show_debug = not self.show_debug
        elif event.type == pg.KEYDOWN and event.key == pg.K_r:
            self.reset()
        elif event.type == pg.KEYDOWN and event.key == pg.K_h:
            self.mario.toggle_hitbox()
        if event.type == pg.MOUSEBUTTONDOWN:
            # TODO: 소행성 안쪽 클릭 무시
            self.dots.append(Dot(event.pos))

    def update(self, surface, keys, current_time):
        surface.fill(c.BLACK)

        for dot in self.dots:
            self.apply_surface_gravity(dot)
        self.mario.update(keys)
        self.starfield.update()

        self.starfield.draw(surface)
        self.asteroid_view.draw(surface)
        for dot in self.dots:
            pg.draw.circle(surface, c.DOT_COLOR, dot.pos, c.DOT_RADIUS)
            if self.show_debug:
                normal = self.surface_normal(dot.pos)
                if normal is not None:
                    end = dot.pos - normal * c.ARROW_LENGTH
                    pg.draw.line(surface, c.ARROW_COLOR, dot.pos, end, 2)
        self.mario.draw(surface)
        self.mario.draw_hitbox(surface)
        if self.show_debug:
            self.mario.draw_debug(surface, self.center)

        scene_switch.draw_help(surface, self.font, [
            'ASTEROID   arrows: walk   A/space: jump   click: drop dot',
            'H: hitbox ' + self.mario.hitbox_mode + '   F1: debug   R: reset   '
            '1: 1-1 planet  2: small planet  3: asteroid',
        ])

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

    def apply_surface_gravity(self, dot):
        normal = self.surface_normal(dot.pos)
        if normal is None:
            return
        dot.vel -= normal * c.ASTEROID_GRAVITY
        dot.pos += dot.vel

        a, b = self.nearest_edge(dot.pos)
        height = (dot.pos - a).dot(normal)
        if height <= c.DOT_RADIUS:
            dot.vel = Vector2(0, 0)
            dot.pos += normal * (c.DOT_RADIUS - height)
