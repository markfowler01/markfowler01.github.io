"""The hand-drawn pictures in the Absolute ADAS question videos.

Every picture is a list of pen strokes (polylines) in its own little box, so the video can
draw it on line by line, like a whiteboard. Text inside a picture (CCC, STOP, $) and labels
under it are typeset in the handwriting font and fade in when the picture is finished: the
pictures never draw letters with the pen.

  ICONS["car"]()          -> Pic (w, h, strokes, texts, grounded)
  layout(items, W, H)     -> placed strokes and texts in a W x H drawing area
"""
import math
import random

INK = (29, 29, 29)
ACCENT = (206, 69, 26)        # the Absolute ADAS orange (logo #CE451A)
BODY = (214, 214, 214)        # the grey people's shirts
WHITE = (255, 255, 255)


class Pic:
    def __init__(self, w, h, grounded=False):
        self.w, self.h, self.grounded = w, h, grounded
        self.strokes = []     # dict(pts, color, width, fill)
        self.texts = []       # dict(x, y, text, size, color)

    def line(self, *pts, color=INK, width=1.0, fill=None):
        self.strokes.append(dict(pts=[tuple(p) for p in pts], color=color, width=width, fill=fill))
        return self

    def path(self, pts, **kw):
        return self.line(*pts, **kw)

    def text(self, x, y, s, size=40, color=INK, font="hand"):
        self.texts.append(dict(x=x, y=y, text=s, size=size, color=color, font=font))
        return self


# --- shape helpers (all return point lists) ---------------------------------------------------

def ellipse(cx, cy, rx, ry, a0=0, a1=360, n=None):
    n = n or max(12, int(abs(a1 - a0) / 6))
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(cx, cy, r, a0=-90, a1=270):
    return ellipse(cx, cy, r, r, a0, a1)


def bez(p0, p1, p2, p3, n=16):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def rrect(x, y, w, h, r=0):
    if r <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        pts += ellipse(cx, cy, r, r, a0, a0 + 90, 6)
    return pts + [pts[0]]


def rot(pts, ang, cx, cy):
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def join(*parts):
    out = []
    for p in parts:
        out += p if not out or p[0] != out[-1] else p[1:]
    return out


# --- the pictures ------------------------------------------------------------------------------

def person(mood="smile", arm="none", label=None):
    p = Pic(130 if arm in ("right", "left") else 90, 232, grounded=True)
    ox = 20 if arm == "left" else 0
    p.path(circle(ox + 45, 30, 22))
    if mood == "smile":
        p.path(ellipse(ox + 45, 30, 10, 7, 20, 160))
    elif mood == "frown":
        p.path(ellipse(ox + 45, 44, 10, 7, 200, 340))
    else:
        p.line((ox + 37, 38), (ox + 53, 38))
    body = join(bez((ox + 30, 60), (ox + 36, 55), (ox + 54, 55), (ox + 60, 60), 6),
                [(ox + 72, 150), (ox + 18, 150), (ox + 30, 60)])
    p.path(body, fill=BODY)
    p.line((ox + 34, 150), (ox + 32, 228))
    p.line((ox + 56, 150), (ox + 58, 228))
    if arm == "right":
        p.line((ox + 64, 82), (ox + 124, 100))
    elif arm == "left":
        p.line((ox + 26, 82), (ox - 18, 100))
    elif arm == "up":
        p.line((ox + 64, 76), (ox + 88, 26))
    else:
        p.line((ox + 27, 72), (ox + 20, 140))
    return p


def car():
    p = Pic(340, 128, grounded=True)
    body = join([(18, 104), (12, 78)], bez((12, 78), (14, 64), (40, 58), (92, 56), 8),
                bez((92, 56), (112, 30), (130, 18), (172, 16), 10), [(214, 17)],
                bez((214, 17), (240, 22), (252, 44), (262, 56), 8), [(312, 66)],
                bez((312, 66), (330, 70), (332, 84), (330, 104), 6), [(300, 104)])
    p.path(body)
    p.path(ellipse(268, 104, 30, 30, 180, 360, 14))      # front arch
    p.line((238, 104), (110, 104))
    p.path(ellipse(80, 104, 30, 30, 180, 360, 14))       # rear arch
    p.line((50, 104), (18, 104))
    p.path([(110, 54), (128, 30), (170, 26), (170, 54), (110, 54)])
    p.path([(182, 54), (182, 26), (212, 27), (236, 54), (182, 54)])
    for cx in (80, 268):
        p.path(circle(cx, 106, 22))
        p.path(circle(cx, 106, 7))
    return p


def van():
    p = Pic(340, 160, grounded=True)
    p.path([(14, 134), (14, 26), (24, 16), (226, 16), (262, 62), (322, 80), (328, 92), (328, 134)])
    p.path(ellipse(278, 136, 28, 28, 180, 360, 14))
    p.line((250, 134), (104, 134))
    p.path(ellipse(76, 136, 28, 28, 180, 360, 14))
    p.line((48, 134), (14, 134))
    p.path([(232, 26), (256, 58), (232, 58), (232, 26)])
    p.line((150, 30), (150, 120))
    for cx in (76, 278):
        p.path(circle(cx, 138, 20))
        p.path(circle(cx, 138, 6))
    p.path(ellipse(70, 64, 22, 20, 200, 340, 8), color=ACCENT)        # signal waves on the side
    p.path(ellipse(70, 74, 12, 11, 200, 340, 8), color=ACCENT)
    return p


def windshield(crack=False):
    p = Pic(240, 160)
    p.path([(18, 150), (222, 150), (190, 22), (50, 22), (18, 150)])
    p.path(rrect(104, 26, 32, 22, 4))
    p.path(circle(120, 37, 6), color=ACCENT)
    if crack:
        p.line((60, 120), (84, 100), (78, 86), (100, 70), color=ACCENT)
        p.line((84, 100), (110, 112), color=ACCENT)
    else:
        p.line((60, 120), (86, 94), width=0.7)
        p.line((76, 128), (112, 92), width=0.7)
    return p


def camera():
    p = Pic(150, 100)
    p.path(rrect(10, 18, 130, 70, 10))
    p.path(circle(75, 53, 24))
    p.path(circle(75, 53, 9), color=ACCENT)
    p.line((10, 30), (140, 30), width=0.6)
    return p


def radar():
    p = Pic(200, 150)
    p.path(rrect(10, 45, 48, 60, 6))
    p.path(circle(34, 75, 10))
    for r in (40, 70, 100):
        p.path(ellipse(60, 75, r, r, -38, 38, 10), color=ACCENT)
    return p


def target():
    p = Pic(150, 232, grounded=True)
    p.path(rrect(12, 10, 126, 118))
    p.path(circle(75, 69, 30))
    p.line((75, 28), (75, 110))
    p.line((34, 69), (116, 69))
    p.line((75, 128), (75, 226))
    p.line((48, 228), (102, 228))
    return p


def clock():
    p = Pic(130, 130)
    p.path(circle(65, 65, 56))
    p.line((65, 65), (65, 26))
    p.line((65, 65), (94, 76))
    p.path(circle(65, 65, 4))
    return p


def doc(mark=None):
    p = Pic(120, 150)
    p.path(rrect(8, 6, 100, 136, 3))
    for y in (36, 58, 80, 102):
        p.line((26, y), (90 if y < 102 else 66, y))
    if mark == "check":
        p.line((70, 118), (86, 134), (118, 96), color=ACCENT, width=1.3)
    elif mark == "slash":
        p.line((-4, 0), (40, 46), color=ACCENT, width=1.3)
    elif mark == "x":
        p.line((72, 100), (112, 140), color=ACCENT, width=1.3)
        p.line((112, 100), (72, 140), color=ACCENT, width=1.3)
    return p


def laptop(screen=""):
    p = Pic(220, 150, grounded=True)
    p.path(rrect(30, 8, 160, 108, 4))
    p.line((8, 132), (212, 132))
    p.line((30, 116), (8, 132))
    p.line((190, 116), (212, 132))
    if screen:
        p.text(110, 62, screen, 56 if len(screen) <= 5 else max(26, 300 / len(screen)))
    return p


def scantool():
    p = Pic(200, 150)
    p.path(rrect(10, 10, 150, 112, 10))
    p.path(rrect(24, 24, 122, 72, 2))
    p.path([(30, 70), (50, 70), (60, 44), (74, 88), (86, 56), (98, 70), (140, 70)], color=ACCENT)
    p.path(circle(85, 108, 5))
    p.path(bez((160, 66), (190, 66), (190, 120), (176, 146), 10))
    return p


def check():
    return Pic(90, 80).line((6, 44), (32, 70), (84, 8), color=ACCENT, width=1.5)


def xmark():
    p = Pic(80, 80)
    p.line((8, 8), (72, 72), color=ACCENT, width=1.5)
    p.line((72, 8), (8, 72), color=ACCENT, width=1.5)
    return p


def question():
    p = Pic(60, 100)
    p.path(join(ellipse(30, 30, 20, 20, 200, 360, 12), bez((50, 30), (50, 44), (30, 48), (30, 66), 6)), width=1.2)
    p.path(circle(30, 86, 4), width=1.4)
    return p


def stop(pole=True):
    p = Pic(120, 230 if pole else 120, grounded=pole)
    octo = [(60 + 54 * math.cos(math.radians(22.5 + 45 * i)), 58 + 54 * math.sin(math.radians(22.5 + 45 * i))) for i in range(9)]
    p.path(octo, color=INK, fill=ACCENT)
    p.text(60, 58, "STOP", 36, WHITE)
    if pole:
        p.line((60, 112), (60, 226))
    return p


def tape():
    p = Pic(280, 70)
    p.line((10, 48), (270, 48))
    for x in (10, 75, 140, 205, 270):
        p.line((x, 36), (x, 60) if x in (10, 270) else (x, 54))
    p.text(140, 18, "measured", 36)
    return p


def wrench():
    p = Pic(200, 90)
    pts = join(ellipse(40, 45, 30, 30, 40, 320, 18), [(64, 36), (180, 30)],
               ellipse(182, 45, 15, 15, -90, 90, 8), [(180, 60), (64, 54)])
    p.path(rot(pts + [pts[0]], -18, 100, 45))
    return p


def dollar():
    p = Pic(130, 130)
    p.path(circle(65, 65, 56), color=ACCENT)
    p.text(65, 62, "$", 84, ACCENT)
    return p


def bill():
    p = Pic(200, 110)
    p.path(rrect(8, 8, 184, 94, 6))
    p.path(circle(100, 55, 26))
    p.text(100, 52, "$", 48)
    p.line((24, 22), (44, 22), width=0.7)
    p.line((156, 88), (176, 88), width=0.7)
    return p


def shield(mark="check"):
    p = Pic(130, 150)
    p.path(join([(65, 6), (118, 26)], bez((118, 26), (118, 92), (96, 124), (65, 144), 10),
                bez((65, 144), (34, 124), (12, 92), (12, 26), 10), [(65, 6)]))
    if mark == "check":
        p.line((38, 72), (58, 94), (96, 46), color=ACCENT, width=1.3)
    return p


def phone():
    p = Pic(100, 170)
    p.path(rrect(10, 6, 80, 158, 12))
    p.line((40, 20), (60, 20))
    p.path(rrect(20, 30, 60, 108, 2), width=0.7)
    p.path(circle(50, 150, 5))
    return p


def tire():
    p = Pic(150, 150, grounded=True)
    p.path(circle(75, 75, 66))
    p.path(circle(75, 75, 42))
    p.path(circle(75, 75, 12))
    for a in range(0, 360, 30):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.line((75 + 54 * c, 75 + 54 * s), (75 + 64 * c, 75 + 64 * s), width=0.8)
    return p


def gauge():
    p = Pic(150, 110)
    p.path(ellipse(75, 90, 66, 66, 180, 360, 20))
    p.line((9, 90), (141, 90))
    for a in (200, 235, 270, 305, 340):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.line((75 + 52 * c, 90 + 52 * s), (75 + 64 * c, 90 + 64 * s), width=0.8)
    p.line((75, 90), (112, 46), color=ACCENT, width=1.3)
    return p


def alignment():
    p = Pic(240, 170)
    for cx, ang in ((60, -9), (180, 9)):
        p.path(rot(rrect(cx - 22, 20, 44, 130, 14), ang, cx, 85))
    p.line((60, 85), (180, 85), width=0.7)
    p.line((120, 6), (120, 164), width=0.6)
    p.path(ellipse(60, 85, 46, 46, -110, -70, 6), color=ACCENT)
    p.path(ellipse(180, 85, 46, 46, -110, -70, 6), color=ACCENT)
    return p


def road():
    p = Pic(300, 180)
    p.line((30, 176), (128, 8))
    p.line((270, 176), (172, 8))
    for y0, y1 in ((168, 140), (118, 96), (78, 62), (46, 36)):
        f0, f1 = (176 - y0) / 168, (176 - y1) / 168
        p.line((150, y0), (150, y1), width=1.0 - 0.4 * f0)
    for y in (60, 90, 120):
        p.line((214 + y * 0.3, y), (262 + y * 0.3, y), color=ACCENT, width=0.8)
    return p


def calendar():
    p = Pic(160, 160)
    p.path(rrect(10, 20, 140, 130, 6))
    p.line((10, 52), (150, 52))
    p.line((50, 8), (50, 32))
    p.line((110, 8), (110, 32))
    for x in (56, 103):
        p.line((x, 52), (x, 150), width=0.6)
    for y in (85, 118):
        p.line((10, y), (150, y), width=0.6)
    p.path(circle(80, 101, 22), color=ACCENT, width=1.2)
    return p


def bsm():
    p = Pic(260, 280)
    p.path(rrect(60, 20, 92, 230, 30))
    p.path([(72, 86), (140, 86)])
    p.path(join(bez((70, 90), (90, 80), (122, 80), (142, 90), 6)))
    p.line((74, 190), (138, 190))
    p.line((152, 226), (250, 268), color=ACCENT)
    p.line((152, 226), (246, 150), color=ACCENT)
    p.path(ellipse(152, 226, 98, 98, -39, 23, 10), color=ACCENT)
    return p


def magnifier():
    p = Pic(150, 150)
    p.path(circle(58, 58, 44))
    p.line((90, 90), (140, 140), width=1.8)
    return p


def warning():
    p = Pic(140, 124)
    p.path([(70, 8), (132, 116), (8, 116), (70, 8)], color=ACCENT, width=1.3)
    p.line((70, 44), (70, 82), width=1.3)
    p.path(circle(70, 98, 3), width=1.5)
    return p


def dash():
    p = Pic(260, 130)
    p.path(rrect(8, 14, 244, 108, 40))
    for cx in (72, 188):
        p.path(circle(cx, 68, 34))
    p.line((72, 68), (94, 48))
    p.line((188, 68), (164, 52))
    p.path([(130, 50), (146, 78), (114, 78), (130, 50)], color=ACCENT, width=1.1)
    return p


def photo():
    p = Pic(160, 120)
    p.path(rrect(10, 30, 140, 82, 8))
    p.path([(48, 30), (58, 14), (92, 14), (102, 30)])
    p.path(circle(80, 71, 24))
    p.path(circle(80, 71, 9), color=ACCENT)
    return p


def shop():
    p = Pic(300, 210, grounded=True)
    p.path([(14, 206), (14, 70), (150, 12), (286, 70), (286, 206)])
    p.path(rrect(70, 100, 160, 106))
    for y in (126, 152, 178):
        p.line((70, y), (230, y), width=0.6)
    return p


def bumper():
    p = Pic(240, 110)
    p.path(join([(10, 20), (230, 20)], bez((230, 20), (236, 60), (220, 88), (196, 92), 8),
                [(44, 92)], bez((44, 92), (20, 88), (4, 60), (10, 20), 8)))
    p.path(rrect(30, 46, 40, 14, 6), width=0.7)
    p.path(rrect(170, 46, 40, 14, 6), width=0.7)
    return p


def arrow():
    p = Pic(130, 40)
    p.line((6, 20), (118, 20))
    p.line((96, 6), (120, 20), (96, 34))
    return p


def logo():
    """The Absolute ADAS car with its two signal waves, drawn in orange."""
    p = Pic(200, 170)
    p.path(ellipse(100, 70, 70, 50, 212, 328, 10), color=ACCENT, width=1.5)
    p.path(ellipse(100, 74, 44, 30, 214, 326, 8), color=ACCENT, width=1.5)
    p.path(join([(30, 162), (28, 118)], bez((28, 118), (30, 100), (46, 96), (56, 92), 6),
                bez((56, 92), (70, 70), (80, 66), (100, 66), 6), bez((100, 66), (120, 66), (130, 70), (144, 92), 6),
                bez((144, 92), (154, 96), (170, 100), (172, 118), 6), [(170, 162), (30, 162)]),
           color=ACCENT, width=1.3, fill=ACCENT)
    return p


def menu(rows=("Configure",), pick=0, title=None):
    """A software screen drawn by hand: a window with typed menu rows and the one to click
    circled in orange. Text is typeset (the pen never draws letters)."""
    rows = list(rows)
    longest = max([len(r) for r in rows] + [len(title or "")])
    w = max(300, 21 * longest + 90)
    top = 64 if title else 22
    h = top + 66 * len(rows) + 14
    p = Pic(w, h)
    p.path(rrect(6, 6, w - 12, h - 12, 10))
    if title:
        p.line((6, 52), (w - 6, 52))
        p.text(w / 2, 30, title, 30, INK, font="700")
    for i, r in enumerate(rows):
        cy = top + 66 * i + 33
        p.text(w / 2, cy, r, 34, INK, font="500")
        if i == pick:
            p.path(rrect(22, cy - 27, w - 44, 54, 24), color=ACCENT, width=1.3)
    return p


def toggle():
    """The on/off switch, slid to ON."""
    p = Pic(200, 100)
    p.path(rrect(10, 20, 180, 64, 32), fill=ACCENT)
    p.path(circle(154, 52, 24), fill=WHITE)
    p.text(64, 52, "ON", 34, WHITE, font="800")
    return p


def quote(text="Not me."):
    p = Pic(max(120, 22 * len(text)), 60)
    p.text(p.w / 2, 30, f"\u201c{text}\u201d", 44)
    return p


def word(text="or"):
    p = Pic(max(60, 26 * len(text)), 60)
    p.text(p.w / 2, 30, text, 46)
    return p


ICONS = {f.__name__: f for f in (
    person, car, van, windshield, camera, radar, target, clock, doc, laptop, scantool, check, xmark,
    question, stop, tape, wrench, dollar, bill, shield, phone, tire, gauge, alignment, road, calendar,
    bsm, magnifier, warning, dash, photo, shop, bumper, arrow, logo, quote, word, menu, toggle)}


def make(item):
    """One drawing item from a question script: "car", "->", "or", or {"i": "person", ...}."""
    if isinstance(item, str):
        if item in ("->", "=>"):
            return arrow(), None
        if item in ICONS:
            return ICONS[item](), None
        return word(item), None
    item = dict(item)
    name = item.pop("i")
    label = item.pop("label", None)
    return ICONS[name](**item), label


# --- layout ------------------------------------------------------------------------------------

def layout(items, W, H, max_scale=1.7, gap=44, seed=1, label_size=40):
    """Place the pictures in a row (two rows when a narrow frame needs it) inside W x H.

    Returns (strokes, texts): strokes in drawing order with absolute points, a hand-drawn wobble,
    and the index of the picture they belong to; texts with the picture whose last stroke
    reveals them."""
    pics = [make(it) for it in items]
    label_h = label_size * 1.6

    def fit(rows):
        rh = H / len(rows)
        return min(min(max_scale, (W * 0.92) / (sum(p.w for p, _ in r) + gap * (len(r) - 1)),
                       (rh - label_h - 12) / max(p.h for p, _ in r)) for r in rows)
    rows = [pics]
    if len(pics) > 2:
        half = (len(pics) + 1) // 2
        two = [pics[:half], pics[half:]]
        if fit(two) > fit(rows) * 1.35:      # a narrow frame: two rows draw everything bigger
            rows = two
    row_h = H / len(rows)
    out_strokes, out_texts = [], []
    rng = random.Random(seed)
    owner = 0
    for ri, row in enumerate(rows):
        total_w = sum(p.w for p, _ in row) + gap * (len(row) - 1)
        tallest = max(p.h for p, _ in row)
        has_label = any(lbl for _, lbl in row)
        s = min(max_scale, (W * 0.92) / total_w, (row_h - (label_h if has_label else 16) - 12) / tallest)
        base = ri * row_h + (row_h - (label_h if has_label else 0)) / 2 + tallest * s / 2
        x = (W - total_w * s) / 2
        grounded = [(x + sum(p.w + gap for p, _ in row[:i]) * s, p) for i, (p, _) in enumerate(row) if p.grounded]
        if grounded:
            gx0 = grounded[0][0] - 50
            gx1 = grounded[-1][0] + grounded[-1][1].w * s + 50
            gx0, gx1 = min(gx0, x - 30), max(gx1, x + total_w * s + 30)
            out_strokes.append(dict(pts=wobble([(gx0, base), (gx1, base)], rng, s), color=INK, width=s, fill=None, owner=-1))
        for p, label in row:
            top = base - p.h * s if p.grounded else base - tallest * s / 2 - p.h * s / 2
            for st in p.strokes:
                pts = [(x + px * s, top + py * s) for px, py in st["pts"]]
                out_strokes.append(dict(pts=wobble(pts, rng, s), color=st["color"], width=st["width"] * s,
                                        fill=st["fill"], owner=owner))
            for t in p.texts:
                out_texts.append(dict(x=x + t["x"] * s, y=top + t["y"] * s, text=t["text"],
                                      size=t["size"] * s, color=t["color"], owner=owner, font=t.get("font", "hand")))
            if label:
                out_texts.append(dict(x=x + p.w * s / 2, y=base + label_size * 0.85, text=label,
                                      size=label_size, color=INK, owner=owner))
            x += (p.w + gap) * s
            owner += 1
    return out_strokes, out_texts


def wobble(pts, rng, s):
    """Resample a polyline every few pixels and push it gently sideways, so it looks drawn by hand."""
    dense = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 7))
        dense += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    dense.append(pts[-1])
    if len(dense) < 3:
        return dense
    amp = 1.1 * max(0.7, min(s, 1.5))
    length = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(dense, dense[1:]))
    amp *= min(1.0, length / 90)              # short ticks and dashes stay straight
    f1, f2 = rng.uniform(0.6, 1.4), rng.uniform(2.0, 3.5)
    ph1, ph2 = rng.uniform(0, 6.3), rng.uniform(0, 6.3)
    n = len(dense)
    closed = math.hypot(dense[0][0] - dense[-1][0], dense[0][1] - dense[-1][1]) < 1
    out = []
    for i, (x, y) in enumerate(dense):
        a, b = dense[max(0, i - 1)], dense[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        u = i / (n - 1)
        d = amp * (math.sin(6.283 * f1 * u + ph1) + 0.4 * math.sin(6.283 * f2 * u + ph2))
        out.append((x - dy / L * d, y + dx / L * d))
    if closed:
        out[-1] = out[0]
    return out
