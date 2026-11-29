"""배경 별과 행성/소행성 그리기."""
import math
import random
import pygame as pg
from .. import constants as c

Vector2 = pg.math.Vector2


class Starfield(object):
    def __init__(self, center, count=c.STAR_COUNT, seed=7):
        self.center = Vector2(center)
        rng = random.Random(seed)
        self.stars = []
        for _ in range(count):
            dist = rng.uniform(c.STAR_MIN_DIST, c.STAR_MAX_DIST)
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

    def draw(self, surface):
        w, h = surface.get_size()
        for dist, angle, size, bright, twinkle in self.stars:
            rad = math.radians(angle)
            x = self.center.x + dist * math.cos(rad)
            y = self.center.y + dist * math.sin(rad)
            if -4 <= x <= w + 4 and -4 <= y <= h + 4:
                b = int(bright * (0.75 + 0.25 * math.sin(self.tick * 0.05 + twinkle)))
                pg.draw.circle(surface, (b, b, min(255, b + 20)), (x, y), size)


class PlanetView(object):
    def __init__(self, center, radius):
        self.center = Vector2(center)
        self.radius = radius
        self.spin = 0.0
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

    def draw(self, surface):
        rect = self.glow.get_rect(center=(round(self.center.x), round(self.center.y)))
        surface.blit(self.glow, rect)
        pg.draw.circle(surface, c.PLANET_COLOR, self.center, self.radius)
        for angle, ratio, size in self.craters:
            rad = math.radians(angle + self.spin)
            pos = (self.center.x + self.radius * ratio * math.cos(rad),
                   self.center.y + self.radius * ratio * math.sin(rad))
            pg.draw.circle(surface, c.CRATER_COLOR, pos, size)
        pg.draw.circle(surface, c.PLANET_OUTLINE_COLOR, self.center, self.radius, 3)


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
