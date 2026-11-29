"""행성 위를 걷는 마리오.

pos는 몸 중심, up은 행성 중심 -> 마리오 방향 단위 벡터, angle은 이미지 회전 각도(반시계, 도).
"""
import pygame as pg
from .. import tools
from .. import constants as c
from ..practice_code import mario as practice_mario
from ..physics import sat
from ..physics.planet_math import up_to_draw_angle
from .camera import IDENTITY

Vector2 = pg.math.Vector2


class PlanetMario(object):
    def __init__(self, pos):
        self.pos = Vector2(pos)
        self.vel = Vector2(0, 0)
        self.angle = 0.0
        self.on_ground = False
        self.gravity = c.PLANET_GRAVITY
        self.max_walk_speed = c.PM_MAX_WALK_SPEED

        self.move_input = 0        # -1 왼쪽, 0 정지, 1 오른쪽
        self.jump_pressed = False
        self.jump_held = False

        self.facing_right = True
        self.frame_index = 0
        self.walk_timer = 0
        self.load_frames()

    def load_frames(self):
        # [0] 서기  [1~3] 걷기  [4] 점프
        source = practice_mario.Mario()
        self.right_frames = source.right_frames
        self.left_frames = source.left_frames

    def handle_input(self, keys):
        self.move_input = 0
        if keys[tools.keybinding['left']]:
            self.move_input -= 1
        if keys[tools.keybinding['right']]:
            self.move_input += 1
        if self.move_input != 0:
            self.facing_right = self.move_input > 0

        jump_now = keys[tools.keybinding['jump']] or keys[pg.K_SPACE] or keys[pg.K_UP]
        self.jump_pressed = jump_now and not self.jump_held
        self.jump_held = jump_now

    def update(self, keys, planet_center, planet_radius):
        self.handle_input(keys)

        up = self.get_up(planet_center)
        tangent = self.get_tangent(up)

        self.apply_walk(tangent)
        self.apply_jump(up)
        self.apply_gravity(up)
        self.move()
        self.resolve_ground(planet_center, planet_radius)
        self.update_angle(self.get_up(planet_center))

        self.update_animation()

    def get_up(self, planet_center):
        offset = self.pos - planet_center
        return offset.normalize()

    def get_tangent(self, up):
        return Vector2(-up.y, up.x)

    def apply_walk(self, tangent):
        tangent_speed = self.vel.dot(tangent)
        normal_part = self.vel - tangent * tangent_speed

        if self.move_input != 0:
            tangent_speed += self.move_input * c.PM_WALK_ACCEL
        else:
            tangent_speed *= c.PM_FRICTION
        tangent_speed = max(-self.max_walk_speed, min(self.max_walk_speed, tangent_speed))

        self.vel = normal_part + tangent * tangent_speed

    def apply_jump(self, up):
        if self.on_ground and self.jump_pressed:
            self.vel += up * c.PM_JUMP_SPEED
            self.on_ground = False

    def apply_gravity(self, up):
        self.vel -= up * self.gravity

    def move(self):
        self.pos += self.vel

    def resolve_ground(self, planet_center, planet_radius):
        up = self.get_up(planet_center)
        stand_dist = planet_radius + c.PM_HALF_HEIGHT
        if self.pos.distance_to(planet_center) <= stand_dist:
            normal_speed = self.vel.dot(up)
            if normal_speed < 0:
                self.vel -= up * normal_speed
            self.pos = planet_center + up * stand_dist
            self.on_ground = True
        else:
            self.on_ground = False

    def update_angle(self, up):
        self.angle = up_to_draw_angle(up)

    def push_out(self, push, up):
        self.pos += push
        normal = push.normalize()
        speed = self.vel.dot(normal)
        if speed < 0:
            self.vel -= normal * speed
        if normal.dot(up) > 0.7:
            self.on_ground = True

    def get_polygon(self):
        w, h = self.current_image().get_size()
        return sat.to_world(sat.box_local_points(w, h), self.pos, self.angle)

    def update_animation(self):
        if not self.on_ground:
            self.frame_index = 4
        elif self.move_input != 0:
            self.walk_timer += 1
            if self.walk_timer >= c.PM_WALK_FRAME_TIME:
                self.walk_timer = 0
                self.frame_index = self.frame_index + 1 if 1 <= self.frame_index < 3 else 1
        else:
            self.frame_index = 0
            self.walk_timer = 0

    def current_image(self):
        frames = self.right_frames if self.facing_right else self.left_frames
        return frames[self.frame_index]

    def draw(self, surface, camera=IDENTITY):
        image = pg.transform.rotate(self.current_image(), camera.image_angle(self.angle))
        pos = camera.to_screen(self.pos)
        surface.blit(image, image.get_rect(center=(round(pos.x), round(pos.y))))

    def draw_debug(self, surface, planet_center, camera=IDENTITY):
        up = self.get_up(planet_center)
        tangent = self.get_tangent(up)
        pos = camera.to_screen(self.pos)
        pg.draw.line(surface, c.DEBUG_UP_COLOR, pos, camera.to_screen(self.pos + up * 40), 2)
        pg.draw.line(surface, c.DEBUG_TANGENT_COLOR, pos,
                     camera.to_screen(self.pos + tangent * 40), 2)
        feet = camera.to_screen(self.pos - up * c.PM_HALF_HEIGHT)
        pg.draw.circle(surface, c.WHITE, feet, 3)
        pg.draw.polygon(surface, c.AABB_COLOR, camera.points_to_screen(self.get_polygon()), 1)
