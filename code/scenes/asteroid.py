"""소행성 장면: 다각형 소행성 + 가장 가까운 면의 법선 방향 중력."""
import pygame as pg
from .. import tools
from .. import constants as c
from .planet import Dot
from . import scene_switch
from ..components.space_background import Starfield, AsteroidView

Vector2 = pg.math.Vector2


class Asteroid(tools._Scene):
    def __init__(self):
        tools._Scene.__init__(self)
        self.font = pg.font.Font(None, 22)
        self.center = Vector2(c.ASTEROID_CENTER)
        self.show_debug = True
        offsets = [(-150, -60), (-40, -140), (110, -110), (170, 10),
                   (90, 130), (-60, 140), (-160, 60)]
        self.points = [self.center + Vector2(o) for o in offsets]
        self.dots = []

        self.starfield = Starfield(self.center)
        self.asteroid_view = AsteroidView(self.points)

    def startup(self, current_time, persist):
        self.start_time = current_time
        self.persist = persist

    def get_event(self, event):
        if scene_switch.handle_scene_key(self, event, c.ASTEROID):
            return
        if event.type == pg.KEYDOWN and event.key == pg.K_F1:
            self.show_debug = not self.show_debug
        elif event.type == pg.KEYDOWN and event.key == pg.K_r:
            self.dots = []
        if event.type == pg.MOUSEBUTTONDOWN:
            # TODO: 소행성 안쪽 클릭 무시
            self.dots.append(Dot(event.pos))

    def update(self, surface, keys, current_time):
        surface.fill(c.BLACK)

        for dot in self.dots:
            self.apply_surface_gravity(dot)
        self.starfield.update()

        self.starfield.draw(surface)
        self.asteroid_view.draw(surface)
        for dot in self.dots:
            pg.draw.circle(surface, c.DOT_COLOR, dot.pos, c.DOT_RADIUS)
            if self.show_debug:
                normal = self.surface_normal(dot.pos)
                if normal is not None:
                    end = dot.pos - Vector2(normal) * c.ARROW_LENGTH
                    pg.draw.line(surface, c.ARROW_COLOR, dot.pos, end, 2)

        scene_switch.draw_help(surface, self.font, [
            'ASTEROID   click: drop dot',
            'F1: debug   R: reset   1: planet  2: asteroid',
        ])

    def nearest_edge(self, pos):
        # TODO: pos에서 가장 가까운 변의 (시작점, 끝점)
        return None

    def surface_normal(self, pos):
        # TODO: 가장 가까운 면의 바깥쪽 단위 법선, 모르면 None
        return None

    def apply_surface_gravity(self, dot):
        # TODO: 중력 = -법선 * ASTEROID_GRAVITY, 속도/위치 갱신, 면에 닿으면 착지
        pass
