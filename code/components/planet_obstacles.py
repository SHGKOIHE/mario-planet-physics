"""행성 표면에 배치하는 기존 마리오 장애물들: 토관, 계단 블록, 벽돌, ? 블록, 굼바.

- 이미지는 기존 스프라이트 시트에서 잘라 쓴다 (level_1.png, tile_set.png, smb_enemies_sheet.png).
- 배치는 '행성 중심 기준 각도(theta, pygame 기준: 0=오른쪽, 90=아래, 270=위)'와
  '표면에서 띄운 높이(lift)'로 정한다.
"""
import math
import pygame as pg
from .. import setup
from .. import constants as c
from ..physics import sat
from ..physics.planet_math import up_to_draw_angle

Vector2 = pg.math.Vector2

SKY_COLORKEY = (107, 140, 255)  # level_1.png 하늘색 → 투명 처리


def cut(sheet_name, rect, colorkey=c.BLACK, scale=c.SIZE_MULTIPLIER):
    """스프라이트 시트에서 rect 영역을 잘라 scale배 확대한 이미지."""
    sheet = setup.GFX[sheet_name]
    x, y, w, h = rect
    image = pg.Surface((w, h)).convert()
    image.fill(colorkey)
    image.blit(sheet, (0, 0), rect)
    image.set_colorkey(colorkey)
    return pg.transform.scale(image, (int(w * scale), int(h * scale)))


class SurfaceObstacle(object):
    """행성 표면 위의 고정 장애물 하나."""
    kind = 'obstacle'

    def __init__(self, frames, theta, lift=0, solid=True):
        self.frames = frames            # 똑바로 선(머리가 위) 이미지 목록
        self.frame_index = 0
        self.theta = theta              # 배치 각도 (도)
        self.lift = lift                # 표면에서 띄운 높이 (px)
        self.solid = solid
        self.width, self.height = frames[0].get_size()

    def up(self):
        rad = math.radians(self.theta)
        return Vector2(math.cos(rad), math.sin(rad))

    def center(self, planet_center, planet_radius):
        """표면에서 lift만큼 띄운 곳에 '바닥면'이 오도록 한 물체 중심."""
        return Vector2(planet_center) + self.up() * (planet_radius + self.lift + self.height / 2)

    def draw_angle(self):
        return up_to_draw_angle(self.up())

    def get_polygon(self, planet_center, planet_radius):
        local = sat.box_local_points(self.width, self.height)
        return sat.to_world(local, self.center(planet_center, planet_radius), self.draw_angle())

    def update(self):
        pass

    def draw(self, surface, planet_center, planet_radius):
        image = pg.transform.rotate(self.frames[self.frame_index], self.draw_angle())
        pos = self.center(planet_center, planet_radius)
        surface.blit(image, image.get_rect(center=(round(pos.x), round(pos.y))))


class Pipe(SurfaceObstacle):
    kind = 'pipe'
    SPRITES = {'short': (448, 168, 32, 32), 'mid': (608, 152, 32, 48)}

    def __init__(self, theta, size='short'):
        frames = [cut('level_1', self.SPRITES[size], colorkey=SKY_COLORKEY)]
        SurfaceObstacle.__init__(self, frames, theta)


class StepBlock(SurfaceObstacle):
    """계단 블록. lift로 쌓는다 (블록 높이 40px 단위)."""
    kind = 'step'

    def __init__(self, theta, level=0):
        frames = [cut('level_1', (2144, 184, 16, 16), colorkey=SKY_COLORKEY)]
        SurfaceObstacle.__init__(self, frames, theta)
        self.lift = level * self.height


class Brick(SurfaceObstacle):
    kind = 'brick'

    def __init__(self, theta, lift):
        SurfaceObstacle.__init__(self, [cut('tile_set', (16, 0, 16, 16))], theta, lift)


class QuestionBox(SurfaceObstacle):
    """? 블록: 4프레임 반짝임. bump()를 부르면 빈 블록으로 바뀐다 (호출은 충돌 로직에서)."""
    kind = 'question'

    def __init__(self, theta, lift):
        frames = [cut('tile_set', (x, 0, 16, 16)) for x in (384, 400, 416)]
        SurfaceObstacle.__init__(self, frames, theta, lift)
        self.used_frame = cut('tile_set', (432, 0, 16, 16))
        self.used = False
        self.timer = 0

    def bump(self):
        if not self.used:
            self.used = True
            self.frames = [self.used_frame]
            self.frame_index = 0
            if 'coin' in setup.SFX:
                setup.SFX['coin'].play()

    def update(self):
        if self.used:
            return
        self.timer += 1
        if self.timer % 12 == 0:
            self.frame_index = (self.frame_index + 1) % len(self.frames)


class Goomba(SurfaceObstacle):
    """굼바: 표면을 따라 theta_min ~ theta_max 사이를 왕복 (각도만 바꾸는 단순 순찰)."""
    kind = 'goomba'

    def __init__(self, theta, theta_min, theta_max, speed=0.4):
        frames = [cut('smb_enemies_sheet', (0, 4, 16, 16)),
                  cut('smb_enemies_sheet', (30, 4, 16, 16))]
        SurfaceObstacle.__init__(self, frames, theta)
        self.theta_min, self.theta_max = theta_min, theta_max
        self.speed = speed
        self.timer = 0
        self.alive = True

    def update(self):
        if not self.alive:
            return
        self.theta += self.speed
        if self.theta > self.theta_max or self.theta < self.theta_min:
            self.speed = -self.speed
            self.theta += self.speed
        self.timer += 1
        if self.timer % 10 == 0:
            self.frame_index = 1 - self.frame_index

    def stomp(self):
        """밟혔을 때 (호출은 충돌 로직에서)."""
        self.alive = False
        self.solid = False
        if 'stomp' in setup.SFX:
            setup.SFX['stomp'].play()

    def draw(self, surface, planet_center, planet_radius):
        if self.alive:
            SurfaceObstacle.draw(self, surface, planet_center, planet_radius)


def build_planet_level():
    """행성 한 바퀴 레벨 배치. 마리오는 theta=270(꼭대기)에서 시작, 오른쪽(시계방향)으로 진행.
    각도 15° ≈ 표면 40px (반지름 150 기준)."""
    return [
        # 꼭대기 근처: 떠 있는 벽돌 / ? 블록 줄
        Brick(295, lift=75), QuestionBox(310, lift=75), Brick(325, lift=75),
        # 오른쪽 면: 짧은 토관
        Pipe(5, 'short'),
        # 오른쪽 아래: 계단 (1칸, 2칸, 3칸)
        StepBlock(40, 0),
        StepBlock(55, 0), StepBlock(55, 1),
        StepBlock(70, 0), StepBlock(70, 1), StepBlock(70, 2),
        # 바닥: 굼바 순찰
        Goomba(110, 95, 150),
        # 왼쪽 아래: 중간 토관
        Pipe(165, 'mid'),
        # 왼쪽 면: ? 블록
        QuestionBox(215, lift=75),
        Goomba(235, 225, 255, speed=-0.3),
    ]
