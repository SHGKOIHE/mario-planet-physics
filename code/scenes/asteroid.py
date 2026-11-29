"""소행성 장면: 다각형 소행성 + 가장 가까운 면의 법선 방향 중력.
같은 소행성 두 개에 마리오를 하나씩 올려 OBB(SAT)와 AABB 히트박스를 나란히 비교한다."""
import pygame as pg
from .. import tools
from .. import constants as c
from .planet import Dot
from . import scene_switch
from ..components.space_background import Starfield, AsteroidView
from ..components.asteroid_mario import AsteroidMario, OBB, AABB

Vector2 = pg.math.Vector2

OFFSETS = [(-150, -60), (-40, -140), (110, -110), (170, 10),
           (90, 130), (-60, 140), (-160, 60)]


class AsteroidBody(object):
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


class Asteroid(tools._Scene):
    def __init__(self):
        tools._Scene.__init__(self)
        self.font = pg.font.Font(None, 22)
        self.label_font = pg.font.Font(None, 30)
        self.show_debug = False
        self.bodies = [AsteroidBody(center, c.ASTEROID_SCALE) for center in c.ASTEROID_CENTERS]
        self.starfield = Starfield((c.SCREEN_WIDTH / 2, c.SCREEN_HEIGHT / 2), 60, 560)
        self.reset()

    def reset(self):
        self.dots = []
        self.marios = []
        for body, mode in zip(self.bodies, (OBB, AABB)):
            mario = AsteroidMario(body.center + Vector2(0, -c.ASTEROID_SPAWN_HEIGHT), body)
            mario.hitbox_mode = mode
            self.marios.append(mario)

    def body_at(self, pos):
        return min(self.bodies, key=lambda body: body.center.distance_to(pos))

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
        if event.type == pg.MOUSEBUTTONDOWN:
            # TODO: 소행성 안쪽 클릭 무시
            self.dots.append((self.body_at(event.pos), Dot(event.pos)))

    def update(self, surface, keys, current_time):
        surface.fill(c.BLACK)

        for body, dot in self.dots:
            body.apply_surface_gravity(dot)
        for mario in self.marios:
            mario.update(keys)
        self.starfield.update()

        self.starfield.draw(surface)
        for body in self.bodies:
            body.view.draw(surface)
        for body, dot in self.dots:
            pg.draw.circle(surface, c.DOT_COLOR, dot.pos, c.DOT_RADIUS)
            if self.show_debug:
                normal = body.surface_normal(dot.pos)
                if normal is not None:
                    pg.draw.line(surface, c.ARROW_COLOR, dot.pos,
                                 dot.pos - normal * c.ARROW_LENGTH, 2)
        for body, mario in zip(self.bodies, self.marios):
            mario.draw(surface)
            mario.draw_hitbox(surface)
            if self.show_debug:
                mario.draw_debug(surface, body.center)
            self.draw_label(surface, body, mario)

        scene_switch.draw_help(surface, self.font, [
            'ASTEROID   arrows: walk   A/space: jump   click: drop dot',
            'F1: debug   R: reset   1: 1-1 planet  2: small planet  3: asteroid',
        ])

    def draw_label(self, surface, body, mario):
        color = c.HIT_COLOR if mario.hitbox_mode == AABB else c.AABB_COLOR
        title = self.label_font.render(mario.hitbox_mode, True, color)
        surface.blit(title, title.get_rect(center=(body.center.x, c.SCREEN_HEIGHT - 70)))
        normal = body.surface_normal(mario.pos)
        edge = body.nearest_edge(mario.pos)
        if normal is not None and mario.on_ground:
            gap = (mario.pos - edge[0]).dot(normal) - c.PM_HALF_HEIGHT
            text = 'feet above ground: {:.0f}px'.format(max(0, gap))
        else:
            text = 'in the air'
        image = self.font.render(text, True, c.WHITE)
        surface.blit(image, image.get_rect(center=(body.center.x, c.SCREEN_HEIGHT - 45)))
