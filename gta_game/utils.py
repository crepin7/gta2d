"""
Utility functions and helpers.
"""

import math
import random
from typing import Tuple, List, Optional, Any


def clamp(value, min_val, max_val):
    """Clamp a value between min and max."""
    return max(min_val, min(max_val, value))


def lerp(a, b, t):
    """Linear interpolation between a and b."""
    return a + (b - a) * t


def distance(x1, y1, x2, y2):
    """Euclidean distance between two points."""
    return math.hypot(x2 - x1, y2 - y1)


def angle_between(x1, y1, x2, y2):
    """Angle from (x1,y1) to (x2,y2) in radians."""
    return math.atan2(y2 - y1, x2 - x1)


def normalize_angle(angle):
    """Normalize angle to [-pi, pi]."""
    while angle > math.pi:
        angle -= 2 * math.pi
    while angle < -math.pi:
        angle += 2 * math.pi
    return angle


def point_in_rect(px, py, rx, ry, rw, rh):
    """Check if point (px,py) is inside rectangle."""
    return rx <= px <= rx + rw and ry <= py <= ry + rh


def circle_rect_collision(cx, cy, cr, rx, ry, rw, rh):
    """Check if circle collides with rectangle."""
    closest_x = clamp(cx, rx, rx + rw)
    closest_y = clamp(cy, ry, ry + rh)
    dx = cx - closest_x
    dy = cy - closest_y
    return (dx * dx + dy * dy) < (cr * cr)


def line_line_intersection(x1, y1, x2, y2, x3, y3, x4, y4):
    """Find intersection point of two line segments. Returns None if no intersection."""
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 0.0001:
        return None
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom
    if 0 <= t <= 1 and 0 <= u <= 1:
        px = x1 + t * (x2 - x1)
        py = y1 + t * (y2 - y1)
        return (px, py)
    return None


def line_rect_intersection(x1, y1, x2, y2, rx, ry, rw, rh):
    """Find intersection of line segment with rectangle. Returns (t, point) or None."""
    edges = [
        (rx, ry, rx + rw, ry),
        (rx + rw, ry, rx + rw, ry + rh),
        (rx + rw, ry + rh, rx, ry + rh),
        (rx, ry + rh, rx, ry),
    ]
    closest = None
    for edge in edges:
        pt = line_line_intersection(x1, y1, x2, y2, *edge)
        if pt is not None:
            t = math.hypot(pt[0] - x1, pt[1] - y1) / math.hypot(x2 - x1, y2 - y1)
            if closest is None or t < closest[0]:
                closest = (t, pt)
    return closest


def cast_ray(x1, y1, angle, max_dist, game_map, tile_size, is_solid_func, max_steps=100):
    """Cast a ray and return distance to first solid tile."""
    dx = math.cos(angle)
    dy = math.sin(angle)
    step_size = tile_size / 2

    for i in range(max_steps):
        dist = i * step_size
        if dist > max_dist:
            return max_dist
        px = x1 + dx * dist
        py = y1 + dy * dist
        tx = int(px / tile_size)
        ty = int(py / tile_size)
        if is_solid_func(game_map, tx, ty):
            return dist
    return max_dist


def random_float(min_val, max_val):
    """Random float between min and max."""
    return random.uniform(min_val, max_val)


def random_int(min_val, max_val):
    """Random integer between min and max (inclusive)."""
    return random.randint(min_val, max_val)


def random_choice_weighted(choices, weights):
    """Random choice with weights."""
    return random.choices(choices, weights=weights, k=1)[0]


def tuple_add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def tuple_sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def tuple_mul(a, s):
    return (a[0] * s, a[1] * s)


def brightest(color, factor):
    """Make a color brighter by factor."""
    return tuple(min(255, int(c * factor)) for c in color)


def darkest(color, factor):
    """Make a color darker by factor."""
    return tuple(max(0, int(c * factor)) for c in color)


def blend_colors(c1, c2, t):
    """Blend two colors by t (0 = c1, 1 = c2)."""
    return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(min(len(c1), len(c2))))


def hsl_to_rgb(h, s, l):
    """Convert HSL to RGB. h in [0,360], s,l in [0,1]."""
    h = h % 360
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = l - c / 2
    if h < 60:
        r, g, b = c, x, 0
    elif h < 120:
        r, g, b = x, c, 0
    elif h < 180:
        r, g, b = 0, c, x
    elif h < 240:
        r, g, b = 0, x, c
    elif h < 300:
        r, g, b = x, 0, c
    else:
        r, g, b = c, 0, x
    return (int((r + m) * 255), int((g + m) * 255), int((b + m) * 255))


def generate_id():
    """Generate a unique ID string."""
    return f"{random.randint(0, 999999):06d}"


def format_money(amount):
    """Format money as $1,234,567."""
    sign = "-" if amount < 0 else ""
    abs_amount = abs(amount)
    return f"{sign}${abs_amount:,}"


def format_time(ms):
    """Format milliseconds as mm:ss."""
    total_seconds = ms // 1000
    minutes = total_seconds // 60
    seconds = total_seconds % 60
    return f"{minutes:02d}:{seconds:02d}"


def wrap_text(text, font, max_width):
    """Word-wrap text to fit within max_width."""
    words = text.split(' ')
    lines = []
    current_line = ""
    for word in words:
        test_line = current_line + (" " if current_line else "") + word
        if font.size(test_line)[0] <= max_width:
            current_line = test_line
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    return lines


def point_distance_to_line(px, py, x1, y1, x2, y2):
    """Distance from point to line segment."""
    A = px - x1
    B = py - y1
    C = x2 - x1
    D = y2 - y1
    dot = A * C + B * D
    len_sq = C * C + D * D
    param = -1
    if len_sq != 0:
        param = dot / len_sq
    if param < 0:
        xx, yy = x1, y1
    elif param > 1:
        xx, yy = x2, y2
    else:
        xx = x1 + param * C
        yy = y1 + param * D
    return math.hypot(px - xx, py - yy)


def is_point_inside_polygon(x, y, polygon):
    """Check if point is inside polygon using ray casting."""
    n = len(polygon)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside
