"""행성 표면 장애물과 1-1 배치.

배치는 행성 중심 기준 각도 theta(pygame 기준: 0 = 오른쪽, 90 = 아래, 270 = 위)와
표면에서 띄운 높이 lift로 정한다. 토관·계단은 원작처럼 배경 그림 + 보이지 않는 충돌 상자.
"""
import math
import pygame as pg
from .. import setup
from .. import constants as c
from ..physics import sat
from ..physics.planet_math import up_to_draw_angle
from .camera import IDENTITY

Vector2 = pg.math.Vector2


def cut(sheet_name, rect, colorkey=c.BLACK, scale=c.SIZE_MULTIPLIER):
    sheet = setup.GFX[sheet_name]
    x, y, w, h = rect
    image = pg.Surface((w, h)).convert()
    image.fill(colorkey)
    image.blit(sheet, (0, 0), rect)
    image.set_colorkey(colorkey)
    return pg.transform.scale(image, (int(w * scale), int(h * scale)))


class SurfaceObstacle(object):
    kind = 'obstacle'

    def __init__(self, frames, theta, lift=0, solid=True, size=None):
        self.frames = frames
        self.frame_index = 0
        self.theta = theta
        self.lift = lift
        self.solid = solid
        self.width, self.height = size if size else frames[0].get_size()

    def up(self):
        rad = math.radians(self.theta)
        return Vector2(math.cos(rad), math.sin(rad))

    def center(self, planet_center, planet_radius):
        return Vector2(planet_center) + self.up() * (planet_radius + self.lift + self.height / 2)

    def draw_angle(self):
        return up_to_draw_angle(self.up())

    def get_polygon(self, planet_center, planet_radius):
        local = sat.box_local_points(self.width, self.height)
        return sat.to_world(local, self.center(planet_center, planet_radius), self.draw_angle())

    def update(self):
        pass

    def draw(self, surface, planet_center, planet_radius, camera=IDENTITY):
        if not self.frames:
            return
        pos = camera.to_screen(self.center(planet_center, planet_radius))
        w, h = surface.get_size()
        reach = max(self.width, self.height)
        if not (-reach < pos.x < w + reach and -reach < pos.y < h + reach):
            return
        angle = camera.image_angle(self.draw_angle())
        image = pg.transform.rotate(self.frames[self.frame_index], angle)
        surface.blit(image, image.get_rect(center=(round(pos.x), round(pos.y))))


class Collider(SurfaceObstacle):
    """그림 없이 충돌만 하는 상자 (토관, 계단)."""
    def __init__(self, kind, theta, width, height, lift=0):
        SurfaceObstacle.__init__(self, None, theta, lift, size=(width, height))
        self.kind = kind


class Pipe(SurfaceObstacle):
    kind = 'pipe'
    SPRITES = {'short': (448, 168, 32, 32), 'mid': (608, 152, 32, 48)}

    def __init__(self, theta, size='short'):
        frames = [cut('level_1', self.SPRITES[size], colorkey=c.SKY_COLOR)]
        SurfaceObstacle.__init__(self, frames, theta)


class StepBlock(SurfaceObstacle):
    kind = 'step'

    def __init__(self, theta, level=0):
        frames = [cut('level_1', (2144, 184, 16, 16), colorkey=c.SKY_COLOR)]
        SurfaceObstacle.__init__(self, frames, theta)
        self.lift = level * self.height


class Brick(SurfaceObstacle):
    kind = 'brick'

    def __init__(self, theta, lift):
        frames = [cut('tile_set', (16, 0, 16, 16), scale=c.BRICK_SIZE_MULTIPLIER)]
        SurfaceObstacle.__init__(self, frames, theta, lift)


class QuestionBox(SurfaceObstacle):
    kind = 'question'

    def __init__(self, theta, lift):
        frames = [cut('tile_set', (x, 0, 16, 16), scale=c.BRICK_SIZE_MULTIPLIER)
                  for x in (384, 400, 416)]
        SurfaceObstacle.__init__(self, frames, theta, lift)
        self.used_frame = cut('tile_set', (432, 0, 16, 16), scale=c.BRICK_SIZE_MULTIPLIER)
        self.coin_frames = [cut('item_objects', (x, 113, 8, 14)) for x in (52, 4, 20, 36)]
        self.coin_timer = 0
        self.used = False
        self.timer = 0

    def bump(self):
        if not self.used:
            self.used = True
            self.frames = [self.used_frame]
            self.frame_index = 0
            self.coin_timer = c.COIN_POP_FRAMES
            if 'coin' in setup.SFX:
                setup.SFX['coin'].play()
        elif 'bump' in setup.SFX:
            setup.SFX['bump'].play()

    def update(self):
        if self.coin_timer > 0:
            self.coin_timer -= 1
        if self.used:
            return
        self.timer += 1
        if self.timer % 12 == 0:
            self.frame_index = (self.frame_index + 1) % len(self.frames)

    def draw(self, surface, planet_center, planet_radius, camera=IDENTITY):
        SurfaceObstacle.draw(self, surface, planet_center, planet_radius, camera)
        if self.coin_timer > 0:
            # 블록 위로 튀어올랐다가 떨어지는 코인 (그리기 전용)
            t = c.COIN_POP_FRAMES - self.coin_timer
            rise = self.height * 0.6 + t * 9 - t * t * 0.45
            pos = self.center(planet_center, planet_radius) + self.up() * rise
            frame = self.coin_frames[(t // 4) % len(self.coin_frames)]
            image = pg.transform.rotate(frame, camera.image_angle(self.draw_angle()))
            screen = camera.to_screen(pos)
            surface.blit(image, image.get_rect(center=(round(screen.x), round(screen.y))))


class Goomba(SurfaceObstacle):
    """theta_min ~ theta_max 사이를 왕복한다."""
    kind = 'goomba'

    def __init__(self, theta, theta_min, theta_max, speed, lift=0):
        frames = [cut('smb_enemies_sheet', (0, 4, 16, 16)),
                  cut('smb_enemies_sheet', (30, 4, 16, 16))]
        SurfaceObstacle.__init__(self, frames, theta, lift)
        self.theta_min, self.theta_max = theta_min, theta_max
        self.speed = -speed
        self.squashed = cut('smb_enemies_sheet', (61, 0, 16, 16))
        self.squash_timer = 0
        self.timer = 0
        self.alive = True

    def update(self):
        if not self.alive:
            if self.squash_timer > 0:
                self.squash_timer -= 1
            return
        self.theta += self.speed
        if self.theta > self.theta_max or self.theta < self.theta_min:
            self.speed = -self.speed
            self.theta += self.speed
        self.timer += 1
        if self.timer % 10 == 0:
            self.frame_index = 1 - self.frame_index

    def stomp(self):
        self.alive = False
        self.solid = False
        self.squash_timer = c.GOOMBA_SQUASH_FRAMES
        self.frames = [self.squashed]
        self.frame_index = 0
        if 'stomp' in setup.SFX:
            setup.SFX['stomp'].play()

    def draw(self, surface, planet_center, planet_radius, camera=IDENTITY):
        if self.alive or self.squash_timer > 0:
            SurfaceObstacle.draw(self, surface, planet_center, planet_radius, camera)


class FlagPole(SurfaceObstacle):
    kind = 'flag'

    def __init__(self, theta, lift, height):
        flag = cut('item_objects', (128, 32, 16, 16))
        width = flag.get_width() * 2 + 6
        image = pg.Surface((width, height), pg.SRCALPHA)
        mid = width // 2
        pg.draw.rect(image, c.POLE_COLOR, (mid - 2, 12, 5, height - 12))
        pg.draw.circle(image, c.POLE_COLOR, (mid, 10), 9)
        image.blit(flag, (mid - flag.get_width() - 1, 30))
        SurfaceObstacle.__init__(self, [image], theta, lift, solid=False)


def build_small_planet_level():
    """반지름 150 행성 한 바퀴. 각도 15도 = 표면 약 40px."""
    return [
        Brick(295, lift=75), QuestionBox(310, lift=75), Brick(325, lift=75),
        Pipe(5, 'short'),
        StepBlock(40, 0),
        StepBlock(55, 0), StepBlock(55, 1),
        StepBlock(70, 0), StepBlock(70, 1), StepBlock(70, 2),
        Goomba(110, 95, 150, 0.4),
        Pipe(165, 'mid'),
        QuestionBox(215, lift=75),
        Goomba(235, 225, 255, -0.3),
    ]


# ── 1-1 배치 (원작 level1.py 좌표, px) ──

PIPES = [(1202, 83, 82), (1631, 83, 140), (1973, 83, 170), (2445, 83, 170),
         (6989, 83, 82), (7675, 83, 82)]                       # (x, 폭, 높이)

STEPS = [(5745, 495, 44), (5788, 452, 44), (5831, 409, 44), (5874, 366, 176),
         (6001, 366, 176), (6044, 408, 40), (6087, 452, 40), (6130, 495, 40),
         (6345, 495, 40), (6388, 452, 40), (6431, 409, 40), (6474, 366, 40), (6517, 366, 176),
         (6644, 366, 176), (6687, 408, 40), (6728, 452, 40), (6771, 495, 40),
         (7760, 495, 40), (7803, 452, 40), (7845, 409, 40), (7888, 366, 40),
         (7931, 323, 40), (7974, 280, 40), (8017, 237, 40), (8060, 194, 40), (8103, 194, 360),
         (8488, 495, 40)]                                       # (x, 위쪽 y, 높이)

BRICKS = [(858, 365), (944, 365), (1030, 365), (3299, 365), (3385, 365),
          (3430, 193), (3473, 193), (3516, 193), (3559, 193), (3602, 193), (3645, 193),
          (3688, 193), (3731, 193), (3901, 193), (3944, 193), (3987, 193), (4030, 365),
          (4287, 365), (4330, 365), (5058, 365), (5187, 193), (5230, 193), (5273, 193),
          (5488, 193), (5574, 193), (5617, 193), (5531, 365), (5574, 365),
          (7202, 365), (7245, 365), (7331, 365)]

QUESTIONS = [(685, 365), (901, 365), (987, 365), (943, 193), (3342, 365), (4030, 193),
             (4544, 365), (4672, 365), (4672, 193), (4800, 365), (5531, 193), (7288, 365)]

GOOMBAS = [(1000, 700, 1190, 0), (1850, 1720, 1965, 0),
           (2200, 2065, 2440, 0), (2280, 2065, 2440, 0),
           (3550, 3440, 3770, 345), (3650, 3440, 3770, 345),
           (4500, 4380, 4900, 0), (4570, 4380, 4900, 0),
           (5250, 5100, 5700, 0), (5320, 5100, 5700, 0),
           (7300, 7080, 7660, 0), (7370, 7080, 7660, 0)]           # (x, 왼쪽 끝, 오른쪽 끝, lift)

FLAG = (8508, 43, 390)                                          # (x, lift, 높이)


def build_level_1_1(planet_radius):
    def theta(x):
        return 270 + math.degrees((x - c.LEVEL_START_X) / planet_radius)

    def lift_of(bottom):
        gap = c.GROUND_HEIGHT - bottom
        return gap if gap > 6 else 0     # 원작 좌표의 몇 px 오차는 땅에 붙인다

    block = 16 * c.BRICK_SIZE_MULTIPLIER
    goomba_speed = math.degrees(1.0 / planet_radius)
    level = []
    for x, w, h in PIPES:
        level.append(Collider('pipe', theta(x + w / 2), w, h))
    for x, top, h in STEPS:
        level.append(Collider('step', theta(x + 20), 40, h, lift_of(top + h)))
    for x, y in BRICKS:
        level.append(Brick(theta(x + block / 2), lift_of(y + block)))
    for x, y in QUESTIONS:
        level.append(QuestionBox(theta(x + block / 2), lift_of(y + block)))
    for x, left, right, lift in GOOMBAS:
        level.append(Goomba(theta(x), theta(left), theta(right), goomba_speed, lift))
    x, lift, h = FLAG
    level.append(FlagPole(theta(x), lift, h))
    return level


def flag_theta(planet_radius):
    return 270 + math.degrees((FLAG[0] - c.LEVEL_START_X) / planet_radius)
