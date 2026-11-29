from .. import setup, tools
from .. import constants as c
import pygame as pg
from . import scene_switch
from ..components.planet_mario import PlanetMario
from ..components.space_background import Starfield, PlanetView, LevelPlanetView
from ..components.planet_obstacles import (build_level_1_1, build_small_planet_level,
                                           flag_theta)
from ..components.camera import Camera
from ..physics import sat

Vector2 = pg.math.Vector2


class PlanetScene(tools._Scene):
    name = None
    title = ''

    def __init__(self, center, radius, camera):
        tools._Scene.__init__(self)
        self.center = Vector2(center)
        self.radius = radius
        self.camera = camera
        self.font = pg.font.Font(None, 22)
        self.show_debug = False
        self.reset()

    def reset(self):
        start = self.center + Vector2(0, -(self.radius + c.PM_START_HEIGHT))
        self.mario = PlanetMario(start)
        self.obstacles = self.build_level()

    def build_level(self):
        return []

    def startup(self, current_time, persist):
        self.start_time = current_time
        self.persist = persist
        self.game_info = self.persist

    def get_event(self, event):
        if scene_switch.handle_scene_key(self, event, self.name):
            return
        if event.type == pg.KEYDOWN and event.key == pg.K_F1:
            self.show_debug = not self.show_debug
        elif event.type == pg.KEYDOWN and event.key == pg.K_r:
            self.reset()

    def update_physics(self, keys):
        self.mario.update(keys, self.center, self.radius)
        for obstacle in self.obstacles:
            obstacle.update()
            if obstacle.solid:
                self.resolve_obstacle(self.mario, obstacle)

    def draw_objects(self, surface):
        for obstacle in self.obstacles:
            obstacle.draw(surface, self.center, self.radius, self.camera)
        self.mario.draw(surface, self.camera)
        self.draw_hitboxes(surface)
        if self.show_debug:
            self.mario.draw_debug(surface, self.center, self.camera)

    def draw_help(self, surface):
        scene_switch.draw_help(surface, self.font, [
            self.title + '   arrows: walk   A/space: jump',
            'F1: debug   R: reset   1: 1-1 planet  2: small planet  3: asteroid',
        ])

    def draw_hitboxes(self, surface):
        for obstacle in self.obstacles:
            if obstacle.solid:
                points = obstacle.get_polygon(self.center, self.radius)
                pg.draw.polygon(surface, c.OBSTACLE_HITBOX_COLOR,
                                self.camera.points_to_screen(points), 1)
        self.mario.draw_hitbox(surface, self.camera)

    def resolve_obstacle(self, mario, obstacle):
        result = sat.sat_polygons(mario.get_polygon(),
                                  obstacle.get_polygon(self.center, self.radius))
        if not result.hit:
            return
        push = -result.mtv
        up = mario.get_up(self.center)
        mario.push_out(push, up)
        side = push.normalize().dot(up)

        if obstacle.kind == 'goomba':
            if side > 0.7:
                obstacle.stomp()
                mario.vel += up * 6
            else:
                self.reset()
        elif obstacle.kind == 'question' and side < -0.7:
            obstacle.bump()


class Planet(PlanetScene):
    name = c.PLANET
    title = 'PLANET 1-1'

    def __init__(self):
        self.big_font = pg.font.Font(None, 64)
        center, radius = Vector2(c.PLANET_CENTER), c.PLANET_RADIUS
        self.starfield = Starfield(center, radius + 40, radius + 750, c.PLANET_STAR_COUNT)
        self.planet_view = LevelPlanetView(center, radius)
        self.flag_theta = flag_theta(radius)
        PlanetScene.__init__(self, center, radius, Camera(c.CAMERA_ANCHOR))

    def build_level(self):
        return build_level_1_1(self.radius)

    def reset(self):
        PlanetScene.reset(self)
        self.travelled = 0.0
        self.last_theta = 270.0
        self.cleared = False
        self.update_camera()

    def update(self, surface, keys, current_time):
        surface.fill(c.BLACK)
        self.update_physics(keys)
        self.starfield.update()
        self.update_camera()
        self.check_clear()

        self.starfield.draw(surface, self.camera)
        self.planet_view.draw(surface, self.camera)
        self.draw_objects(surface)
        if self.cleared:
            text = self.big_font.render('COURSE CLEAR!', True, c.WHITE)
            surface.blit(text, text.get_rect(center=(c.SCREEN_WIDTH / 2, 160)))
        self.draw_help(surface)

    def update_camera(self):
        up = self.mario.get_up(self.center)
        self.camera.follow(self.center + up * self.radius, self.mario.angle)

    def check_clear(self):
        up = self.mario.get_up(self.center)
        theta = Vector2(1, 0).angle_to(up) % 360
        step = (theta - self.last_theta + 180) % 360 - 180
        self.travelled += step
        self.last_theta = theta
        if self.travelled >= self.flag_theta - 270:
            self.cleared = True


class SmallPlanet(PlanetScene):
    name = c.SMALL_PLANET
    title = 'SMALL PLANET'

    def __init__(self):
        center = Vector2(c.SMALL_PLANET_CENTER)
        self.starfield = Starfield(center)
        self.planet_view = PlanetView(center, c.SMALL_PLANET_RADIUS)
        PlanetScene.__init__(self, center, c.SMALL_PLANET_RADIUS, Camera())

    def build_level(self):
        return build_small_planet_level()

    def update(self, surface, keys, current_time):
        surface.fill(c.BLACK)
        self.update_physics(keys)
        self.starfield.update()

        self.starfield.draw(surface, self.camera)
        self.planet_view.draw(surface, self.camera)
        self.draw_objects(surface)
        self.draw_help(surface)
