"""배경 별과 행성/소행성 그리기."""
import math
import random
import pygame as pg
from .. import setup
from .. import constants as c
from ..physics.planet_math import up_to_draw_angle
from .camera import IDENTITY

Vector2 = pg.math.Vector2


class Starfield(object):
    def __init__(self, center, min_dist=c.STAR_MIN_DIST, max_dist=c.STAR_MAX_DIST,
                 count=c.STAR_COUNT, seed=7):
        self.center = Vector2(center)
        rng = random.Random(seed)
        self.stars = []
        for _ in range(count):
            dist = rng.uniform(min_dist, max_dist)
            angle = rng.uniform(0, 360)
            size = rng.choice([1, 1, 1, 2, 2, 3])
            bright = rng.randint(120, 255)
            twinkle = rng.uniform(0, 2 * math.pi)
            self.stars.append([dist, angle, size, bright, twinkle])
        self.tick = 0

    def update(self):
        self.tick += 1
        for star in self.stars:
            star[1] = (star[1] + c.STAR_ROTATE_SPEED) % 360

    def draw(self, surface, camera=IDENTITY):
        w, h = surface.get_size()
        for dist, angle, size, bright, twinkle in self.stars:
            rad = math.radians(angle)
            world = (self.center.x + dist * math.cos(rad), self.center.y + dist * math.sin(rad))
            x, y = camera.to_screen(world)
            if -4 <= x <= w + 4 and -4 <= y <= h + 4:
                b = int(bright * (0.75 + 0.25 * math.sin(self.tick * 0.05 + twinkle)))
                pg.draw.circle(surface, (b, b, min(255, b + 20)), (x, y), size)


class PlanetView(object):
    def __init__(self, center, radius):
        self.center = Vector2(center)
        self.radius = radius
        self.glow = self._make_glow()
        rng = random.Random(3)
        self.craters = [(rng.uniform(0, 360), rng.uniform(0.2, 0.8), rng.randint(8, 20))
                        for _ in range(9)]

    def _make_glow(self):
        size = (self.radius + c.ATMOSPHERE_WIDTH) * 2
        glow = pg.Surface((size, size), pg.SRCALPHA)
        mid = size // 2
        r, g, b = c.ATMOSPHERE_COLOR
        for i in range(c.ATMOSPHERE_WIDTH, 0, -1):
            alpha = int(70 * (1 - i / c.ATMOSPHERE_WIDTH))
            pg.draw.circle(glow, (r, g, b, alpha), (mid, mid), self.radius + i)
        return glow

    def draw(self, surface, camera=IDENTITY):
        center = camera.to_screen(self.center)
        surface.blit(self.glow, self.glow.get_rect(center=(round(center.x), round(center.y))))
        pg.draw.circle(surface, c.PLANET_COLOR, center, self.radius)
        for angle, ratio, size in self.craters:
            rad = math.radians(angle)
            pos = (center.x + self.radius * ratio * math.cos(rad),
                   center.y + self.radius * ratio * math.sin(rad))
            pg.draw.circle(surface, c.CRATER_COLOR, pos, size)
        pg.draw.circle(surface, c.PLANET_OUTLINE_COLOR, center, self.radius, 3)


class LevelPlanetView(object):
    """1-1 배경 아래쪽 띠를 행성 둘레에 감아서 그린다.
    띠를 CHUNK 폭 조각으로 나눠 시작할 때 한 번 휘어 두고, 매 프레임 조각을 돌려서 붙인다."""
    BAND_TOP = 68           # level_1.png에서 잘라 쓸 띠의 위쪽 (구름 아래, 가장 높은 계단 위)
    GROUND_Y = 200          # 원본 png에서 땅 윗면 y
    PITS = [(1104, 32), (1376, 48), (2448, 32)]    # 메울 구멍 (원본 x, 폭)
    CHUNK = 240
    SLICE = 4

    def __init__(self, center, radius):
        self.center = Vector2(center)
        self.radius = radius
        band = self._make_band()
        self.length = band.get_width()
        scale = c.BACKGROUND_MULTIPLER
        self.above = (self.GROUND_Y - self.BAND_TOP) * scale    # 땅 위로 올라간 높이
        self.below = band.get_height() - self.above
        self.chunks = []
        for x in range(0, self.length, self.CHUNK):
            width = min(self.CHUNK, self.length - x)
            self.chunks.append(self._bend_chunk(band, x, width))
        self.sky = self._make_sky()

    def _make_band(self):
        sheet = setup.GFX['level_1']
        w, h = sheet.get_size()
        band = sheet.subsurface((0, self.BAND_TOP, w, h - self.BAND_TOP)).copy()
        ground_top = self.GROUND_Y - self.BAND_TOP
        for x, width in self.PITS:
            band.blit(band, (x, ground_top), (x - 64, ground_top, width, h - self.GROUND_Y))
        band.set_colorkey(c.SKY_COLOR)
        band = band.convert_alpha()
        size = (int(w * c.BACKGROUND_MULTIPLER), int(band.get_height() * c.BACKGROUND_MULTIPLER))
        return pg.transform.scale(band, size)

    def _bend_chunk(self, band, start, width):
        """조각 가운데가 행성 꼭대기에 오도록 휜 이미지와, 행성 중심 -> 이미지 중심 벡터."""
        mid = start + width / 2
        mid_radius = self.radius + (self.above - self.below) / 2
        pieces = []
        for x in range(start, start + width, self.SLICE):
            piece = band.subsurface((x, 0, min(self.SLICE + 2, self.length - x), band.get_height()))
            phi = (x + self.SLICE / 2 - mid) / self.radius
            up = Vector2(math.sin(phi), -math.cos(phi))
            image = pg.transform.rotate(piece, up_to_draw_angle(up))
            pieces.append((image, up * mid_radius))
        left = min(p.x - img.get_width() / 2 for img, p in pieces)
        right = max(p.x + img.get_width() / 2 for img, p in pieces)
        top = min(p.y - img.get_height() / 2 for img, p in pieces)
        bottom = max(p.y + img.get_height() / 2 for img, p in pieces)
        image = pg.Surface((int(right - left) + 2, int(bottom - top) + 2), pg.SRCALPHA)
        for img, p in pieces:
            image.blit(img, img.get_rect(center=(p.x - left, p.y - top)))
        offset = Vector2((left + right) / 2, (top + bottom) / 2)
        return image, offset, mid

    def _make_sky(self):
        """행성을 감싼 하늘색 대기. 화면 크기 이미지에 매 프레임 그린다."""
        return pg.Surface(c.SCREEN_SIZE, pg.SRCALPHA)

    def theta_of(self, x):
        """띠 위의 x(px) -> 행성 중심 기준 각도(도, pygame 기준 270 = 꼭대기)."""
        return 270 + math.degrees((x - c.LEVEL_START_X) / self.radius)

    def draw(self, surface, camera):
        center = camera.to_screen(self.center)
        self.sky.fill((0, 0, 0, 0))
        r, g, b = c.SKY_COLOR
        steps = 24
        for i in range(steps, 0, -1):
            alpha = int(255 * (1 - i / steps) ** 1.6)
            pg.draw.circle(self.sky, (r, g, b, alpha), center, self.radius + i * 22)
        surface.blit(self.sky, (0, 0))
        pg.draw.circle(surface, c.PLANET_INNER_COLOR, center, self.radius)

        w, h = surface.get_size()
        for image, offset, mid in self.chunks:
            theta = math.radians(self.theta_of(mid))
            up = Vector2(math.cos(theta), math.sin(theta))
            angle = up_to_draw_angle(up)
            pos = camera.to_screen(self.center + offset.rotate(-angle))
            reach = max(image.get_size())
            if -reach < pos.x < w + reach and -reach < pos.y < h + reach:
                rotated = pg.transform.rotate(image, camera.image_angle(angle))
                surface.blit(rotated, rotated.get_rect(center=(round(pos.x), round(pos.y))))


class AsteroidView(object):
    def __init__(self, points):
        self.points = [Vector2(p) for p in points]
        self.center = sum(self.points, Vector2()) / len(self.points)
        self.glow, self.glow_pos = self._make_glow()
        rng = random.Random(5)
        self.craters = [(rng.uniform(0, 360), rng.uniform(0, 70), rng.randint(8, 18))
                        for _ in range(7)]

    def _make_glow(self):
        width = c.ATMOSPHERE_WIDTH
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        left, top = min(xs) - width, min(ys) - width
        size = (int(max(xs) - left + width) + 1, int(max(ys) - top + width) + 1)
        glow = pg.Surface(size, pg.SRCALPHA)
        r, g, b = c.ATMOSPHERE_COLOR
        for i in range(width, 0, -1):
            alpha = int(70 * (1 - i / width))
            grown = [p + (p - self.center).normalize() * i - Vector2(left, top)
                     for p in self.points]
            pg.draw.polygon(glow, (r, g, b, alpha), grown)
        return glow, (left, top)

    def draw(self, surface):
        surface.blit(self.glow, self.glow_pos)
        pg.draw.polygon(surface, c.ASTEROID_COLOR, self.points)
        for angle, dist, size in self.craters:
            rad = math.radians(angle)
            pos = (self.center.x + dist * math.cos(rad), self.center.y + dist * math.sin(rad))
            pg.draw.circle(surface, c.ASTEROID_CRATER_COLOR, pos, size)
        pg.draw.polygon(surface, c.ASTEROID_OUTLINE_COLOR, self.points, 3)
