from .. import setup, tools
from .. import constants as c
import pygame as pg
from . import scene_switch
from ..components.planet_mario import PlanetMario
from ..components.space_background import Starfield, PlanetView
from ..components.planet_obstacles import build_planet_level
from ..physics import sat

Vector2 = pg.math.Vector2


class Dot(object):
    def __init__(self, pos):
        self.pos = Vector2(pos)
        self.vel = Vector2(0, 0)


class Planet(tools._Scene):
    def __init__(self):
        tools._Scene.__init__(self)
        self.dots = []
        self.center = Vector2(c.PLANET_CENTER)
        self.font = pg.font.Font(None, 22)
        self.show_debug = False

        self.starfield = Starfield(self.center)
        self.planet_view = PlanetView(self.center, c.PLANET_RADIUS)
        self.mario = self.spawn_mario()
        self.obstacles = build_planet_level()

    def spawn_mario(self):
        start = self.center + Vector2(0, -(c.PLANET_RADIUS + c.PM_START_HEIGHT))
        return PlanetMario(start)

    def startup(self, current_time, persist):
        self.start_time = current_time
        self.persist = persist
        self.game_info = self.persist

    def get_event(self, event):
        if scene_switch.handle_scene_key(self, event, c.PLANET):
            return
        if event.type == pg.KEYDOWN and event.key == pg.K_F1:
            self.show_debug = not self.show_debug
        elif event.type == pg.KEYDOWN and event.key == pg.K_r:
            self.mario = self.spawn_mario()
            self.obstacles = build_planet_level()
            self.dots = []
        if event.type == pg.MOUSEBUTTONDOWN:
            # TODO: 행성 안쪽 클릭 무시
            self.dots.append(Dot(event.pos))

    def update(self, surface, keys, current_time):
        surface.fill(c.BLACK)

        for dot in self.dots:
            self.apply_gravity(dot)
        self.mario.update(keys, self.center, c.PLANET_RADIUS)
        for obstacle in self.obstacles:
            obstacle.update()
            if obstacle.solid:
                self.resolve_obstacle(self.mario, obstacle)
        self.starfield.update()

        self.starfield.draw(surface)
        self.planet_view.draw(surface)
        for obstacle in self.obstacles:
            obstacle.draw(surface, self.center, c.PLANET_RADIUS)
            if self.show_debug and obstacle.solid:
                pg.draw.polygon(surface, c.AABB_COLOR,
                                obstacle.get_polygon(self.center, c.PLANET_RADIUS), 1)
        for dot in self.dots:
            pg.draw.circle(surface, c.DOT_COLOR, dot.pos, c.DOT_RADIUS)
            if self.show_debug:
                self.draw_gravity_arrow(surface, dot)
        self.mario.draw(surface)
        if self.show_debug:
            self.mario.draw_debug(surface, self.center)
            pg.draw.polygon(surface, c.AABB_COLOR, self.mario.get_polygon(), 1)

        scene_switch.draw_help(surface, self.font, [
            'PLANET   arrows: walk   A/space: jump   click: drop dot',
            'R: reset   1: planet  2: asteroid',
        ])

    def apply_gravity(self, dot):
        to_center = self.center - dot.pos
        direction = to_center.normalize()
        dot.vel += direction * c.PLANET_GRAVITY
        dot.pos += dot.vel

        surface_dist = c.PLANET_RADIUS + c.DOT_RADIUS
        if dot.pos.distance_to(self.center) <= surface_dist:
            dot.vel = Vector2(0, 0)
            dot.pos = self.center - direction * surface_dist

    def resolve_obstacle(self, mario, obstacle):
        # TODO: sat.sat_polygons(mario.get_polygon(), obstacle.get_polygon(...))로 충돌 처리
        pass

    def draw_gravity_arrow(self, surface, dot):
        to_center = self.center - dot.pos
        if to_center.length() == 0:
            return
        end = dot.pos + to_center.normalize() * c.ARROW_LENGTH
        pg.draw.line(surface, c.ARROW_COLOR, dot.pos, end, 2)
