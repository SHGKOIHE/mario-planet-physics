"""SAT(분리축 정리) 충돌 판정. 화면 좌표(y 아래), 각도는 도 단위."""
import pygame as pg

Vector2 = pg.math.Vector2


class SatResult(object):
    """hit: 충돌 여부
    mtv: 충돌 시 b를 이만큼 옮기면 a에서 떨어지는 벡터, 아니면 None
    sep_axis: 충돌이 아닐 때 찾은 분리축, 충돌이면 None
    """
    def __init__(self, hit=False, mtv=None, sep_axis=None):
        self.hit = hit
        self.mtv = mtv
        self.sep_axis = sep_axis


def box_local_points(width, height):
    hw, hh = width / 2, height / 2
    return [Vector2(-hw, -hh), Vector2(hw, -hh), Vector2(hw, hh), Vector2(-hw, hh)]


def to_world(local_points, pos, angle):
    # Vector2.rotate는 화면에서 시계방향이라 이미지 회전과 맞추려고 -angle
    pos = Vector2(pos)
    return [pos + p.rotate(-angle) for p in local_points]


def get_axes(points):
    axes = []
    n = len(points)
    for i in range(n):
        edge = points[(i + 1) % n] - points[i]
        normal = Vector2(-edge.y, edge.x)
        axes.append(normal.normalize())
    return axes


def project(points, axis):
    values = [p.dot(axis) for p in points]
    return min(values), max(values)


def overlap(a_min, a_max, b_min, b_max):
    return min(a_max, b_max) - max(a_min, b_min)


def sat_polygons(points_a, points_b):
    axes = get_axes(points_a) + get_axes(points_b)

    min_overlap = float('inf')
    min_axis = None

    for axis in axes:
        a_min, a_max = project(points_a, axis)
        b_min, b_max = project(points_b, axis)
        depth = overlap(a_min, a_max, b_min, b_max)

        if depth <= 0:
            return SatResult(hit=False, sep_axis=axis)

        if depth < min_overlap:
            min_overlap = depth
            min_axis = axis

    center_a = sum(points_a, Vector2()) / len(points_a)
    center_b = sum(points_b, Vector2()) / len(points_b)
    if min_axis.dot(center_b - center_a) < 0:
        min_axis = -min_axis

    return SatResult(hit=True, mtv=min_axis * min_overlap)


def aabb_of(points):
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


def aabb_overlap(box_a, box_b):
    a_min_x, a_min_y, a_max_x, a_max_y = box_a
    b_min_x, b_min_y, b_max_x, b_max_y = box_b
    return (overlap(a_min_x, a_max_x, b_min_x, b_max_x) > 0 and
            overlap(a_min_y, a_max_y, b_min_y, b_max_y) > 0)
