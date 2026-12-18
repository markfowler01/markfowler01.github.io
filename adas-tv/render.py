"""Turn a timed question script into the wide video, the tall Short and the thumbnail.

The look copies the two explainers Mark already posted (Dec 15): white page, "AbsoluteADAS" and
"Same day. Done right." across the top, a small orange eyebrow, a hand-drawn picture that draws
itself, one big headline with an orange phrase, and the narration as captions on a dark bar.
"""
import functools
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

import draw as D

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
FPS = 30
SS = 2                      # the pictures are drawn at 2x and scaled down, for smooth lines
BAR = (32, 40, 43)
GREY = (96, 104, 108)

FORMATS = {
    "wide": dict(size=(1920, 1080), margin=64, head_y=52, head_size=32, rule_y=92, brow_y=134, brow_size=22,
                 area=(160, 168, 1600, 540), title_y=826, title_size=66, title_w=1700, title_lines=2,
                 bar=(910, 1080), cap_size=33, cap_w=1640, cap_lines=2, label=40),
    "tall": dict(size=(1080, 1920), margin=60, head_y=170, head_size=40, rule_y=222, brow_y=276, brow_size=28,
                 area=(50, 310, 980, 820), title_y=1240, title_size=78, title_w=960, title_lines=3,
                 bar=(1380, 1620), cap_size=40, cap_w=950, cap_lines=3, label=46),
}


@functools.lru_cache(maxsize=None)
def font(kind, size):
    size = max(8, int(round(size)))
    if kind == "hand":
        f = ImageFont.truetype(os.path.join(FONTS, "Caveat.ttf"), size)
        f.set_variation_by_name("Bold")
        return f
    if kind == "serif":
        f = ImageFont.truetype(os.path.join(FONTS, "PlayfairDisplay.ttf"), size)
        f.set_variation_by_axes([700])
        return f
    f = ImageFont.truetype(os.path.join(FONTS, "Inter.ttf"), size)
    f.set_variation_by_axes([min(32, max(14, size / 2)), int(kind)])   # kind = weight, e.g. "800"
    return f


# --- text helpers -------------------------------------------------------------------------------

def parts(text):
    """'Who pays for *the calibration?*' -> [(word, orange?), ...] with the spaces kept."""
    out, orange = [], False
    for i, chunk in enumerate(text.split("*")):
        orange = i % 2 == 1
        for w in chunk.split(" "):
            if w:
                out.append((w, orange))
    return out


def wrap_words(words, f, max_w):
    lines, cur = [], []
    for w in words:
        trial = cur + [w]
        if cur and text_w(" ".join(x for x, _ in trial), f) > max_w:
            lines.append(cur)
            cur = [w]
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def text_w(s, f):
    return f.getlength(s)


def headline_img(text, fm, scale=1.0):
    """The big headline as a transparent image, wrapped and centred, orange words in orange."""
    size = fm["title_size"] * scale
    while True:
        f = font("800", size)
        lines = wrap_words(parts(text), f, fm["title_w"])
        if len(lines) <= fm["title_lines"] or size < 30:
            break
        size *= 0.92
    lh = size * 1.16
    w, h = fm["title_w"] + 40, int(lh * len(lines) + size * 0.4)
    im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    space = text_w(" ", f)
    for i, line in enumerate(lines):
        lw = sum(text_w(x, f) for x, _ in line) + space * (len(line) - 1)
        x = (w - lw) / 2
        for word, orange in line:
            d.text((x, i * lh + size * 0.1), word, font=f, fill=D.ACCENT if orange else D.INK)
            x += text_w(word, f) + space
    return im


def caption_chunks(text, fm):
    """Split the narration into caption screens that fit the bar (2 lines wide, 3 tall)."""
    f = font("400", fm["cap_size"])
    words = text.split()
    chunks, cur = [], []
    for w in words:
        trial = cur + [w]
        if cur and len(wrap_words([(x, False) for x in trial], f, fm["cap_w"])) > fm["cap_lines"]:
            chunks.append(" ".join(cur))
            cur = [w]
        else:
            cur = trial
            if w.endswith((".", "?", "!")) and len(" ".join(cur)) > 60:
                chunks.append(" ".join(cur))
                cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


@functools.lru_cache(maxsize=256)
def caption_img(text, fmt):
    fm = FORMATS[fmt]
    f = font("400", fm["cap_size"])
    lines = [" ".join(x for x, _ in ln) for ln in wrap_words([(x, False) for x in text.split()], f, fm["cap_w"])]
    lh = fm["cap_size"] * 1.32
    w, h = fm["size"][0], int(lh * len(lines) + 10)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        d.text(((w - text_w(ln, f)) / 2, i * lh), ln, font=f, fill=(244, 244, 244))
    return im


def with_alpha(im, a):
    if a >= 0.999:
        return im
    out = im.copy()
    out.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return out


# --- the page under every scene ------------------------------------------------------------------

def page(fmt, eyebrow):
    fm = FORMATS[fmt]
    W, H = fm["size"]
    im = Image.new("RGB", (W, H), D.WHITE)
    d = ImageDraw.Draw(im)
    m, y = fm["margin"], fm["head_y"]
    fb = font("800", fm["head_size"])
    d.text((m, y), "Absolute", font=fb, fill=D.INK, anchor="lm")
    d.text((m + text_w("Absolute", fb), y), "ADAS", font=fb, fill=D.ACCENT, anchor="lm")
    fs = font("serif", fm["head_size"])
    d.text((W - m, y), "Same day. Done right.", font=fs, fill=D.INK, anchor="rm")
    d.line((m, fm["rule_y"], W - m, fm["rule_y"]), fill=D.INK, width=2)
    if eyebrow:
        fe = font("600", fm["brow_size"])
        s = eyebrow.upper()
        sp = fm["brow_size"] * 0.16
        total = sum(text_w(c, fe) for c in s) + sp * (len(s) - 1)
        x = (W - total) / 2
        for c in s:
            d.text((x, fm["brow_y"]), c, font=fe, fill=D.ACCENT, anchor="lm")
            x += text_w(c, fe) + sp
    d.rectangle((0, fm["bar"][0], W, fm["bar"][1]), fill=BAR)
    return im


# --- one scene, frame by frame --------------------------------------------------------------------

class Scene:
    def __init__(self, sc, fmt, seed):
        fm = FORMATS[fmt]
        self.fmt, self.fm, self.sc = fmt, fm, sc
        ax, ay, aw, ah = fm["area"]
        self.area = (ax, ay, aw, ah)
        self.base = page(fmt, sc.get("eyebrow", ""))
        self.cta = sc.get("cta")
        if self.cta:
            self.strokes, self.texts, self.logo = cta_layout(fmt, aw, ah)
        else:
            self.strokes, self.texts = D.layout(sc["draw"], aw, ah, seed=seed, label_size=fm["label"],
                                                max_scale=1.7 if fmt == "wide" else 2.0)
        self.total = sum(seg_len(s["pts"]) for s in self.strokes) or 1
        ends, run = {}, 0.0
        for s in self.strokes:
            run += seg_len(s["pts"])
            ends[s["owner"]] = run
        for t in self.texts:
            t["at"] = ends.get(t["owner"], t.get("at_len", 0.0))
        self.title = headline_img(sc["head"], fm)
        self.dur = sc["dur"]
        self.draw_len = 0.9 if self.cta else min(2.6, max(1.2, 0.5 * self.dur))
        self.ink = Image.new("RGBA", (aw * SS, ah * SS), (255, 255, 255, 0))
        self.fill = Image.new("RGBA", (aw * SS, ah * SS), (255, 255, 255, 0))
        self.done_len = 0.0
        self.small = None
        self.caps = []
        t0, speak = sc.get("lead", 0.15), sc["speech"]
        chunks = caption_chunks(sc["say"], fm)
        total_chars = sum(len(c) for c in chunks) or 1
        for c in chunks:
            span = speak * len(c) / total_chars
            self.caps.append((t0, t0 + span, c))
            t0 += span

    def drawn_at(self, t):
        x = min(1.0, max(0.0, (t - 0.1) / self.draw_len))
        return self.total * (1 - (1 - x) ** 2)     # ease out: fast start, gentle finish

    def advance(self, length):
        """Ink every stroke up to `length` (cumulative), adding only what is new since last time."""
        if length <= self.done_len + 0.01:
            return False
        dink, dfill = ImageDraw.Draw(self.ink), ImageDraw.Draw(self.fill)
        run = 0.0
        for s in self.strokes:
            L = seg_len(s["pts"])
            a, b = run, run + L
            run = b
            if b <= self.done_len or a >= length:
                continue
            lo, hi = max(0.0, self.done_len - a), min(L, length - a)
            pts = cut(s["pts"], lo, hi)
            w = max(2, int(round(3.7 * s["width"] * SS)))
            P = [(x * SS, y * SS) for x, y in pts]
            if len(P) > 1:
                dink.line(P, fill=s["color"] + (255,), width=w, joint="curve")
            r = w / 2
            for x, y in P:
                dink.ellipse((x - r, y - r, x + r, y + r), fill=s["color"] + (255,))
            if s.get("fill") and hi >= L - 0.01:
                full = [(x * SS, y * SS) for x, y in s["pts"]]
                dfill.polygon(full, fill=s["fill"] + (255,))
        self.done_len = length
        self.small = None
        return True

    def picture(self):
        if self.small is None:
            aw, ah = self.area[2], self.area[3]
            f = self.fill.resize((aw, ah), Image.LANCZOS)
            i = self.ink.resize((aw, ah), Image.LANCZOS)
            f.alpha_composite(i)
            self.small = f
        return self.small

    def state(self, t):
        length = round(self.drawn_at(t), 1)
        texts = tuple(round(min(1.0, max(0.0, (t - self.reveal_time(x)) / 0.3)), 1) for x in self.texts)
        if self.cta:
            texts += (round(min(1.0, max(0.0, (t - 0.05) / 0.35)), 2),)
        ta = round(min(1.0, max(0.0, (t - 0.3) / 0.4)), 2)
        cap = next((c for a, b, c in self.caps if a <= t < b + 0.35), "")
        return (length, texts, ta, cap)

    def reveal_time(self, x):
        # when the drawn length passes the text's owner, invert the easing
        if self.total <= 1:
            return 0.1 + x.get("delay", 0)
        frac = min(1.0, x["at"] / self.total)
        return 0.1 + self.draw_len * (1 - (1 - frac) ** 0.5) + x.get("delay", 0)

    def frame(self, t):
        length, texts, ta, cap = self.state(t)
        self.advance(length)
        im = self.base.copy()
        ax, ay, aw, ah = self.area
        pic = self.picture()
        im.paste(pic, (ax, ay), pic)
        if self.cta:
            img, lx, ly = self.logo
            la = min(1.0, max(0.0, (t - 0.05) / 0.35))
            if la > 0:
                li = with_alpha(img, round(la, 2))
                im.paste(li, (int(ax + lx), int(ay + ly)), li)
        for x, a in zip(self.texts, texts):
            if a > 0:
                ti = text_img(x["text"], x.get("font", "hand"), x["size"], x["color"])
                ti = with_alpha(ti, a)
                im.paste(ti, (int(ax + x["x"] - ti.width / 2), int(ay + x["y"] - ti.height / 2)), ti)
        if ta > 0:
            tt = with_alpha(self.title, ta)
            W = self.fm["size"][0]
            y = self.fm["title_y"] - self.title.height / 2 + (1 - ta) * 16
            im.paste(tt, (int((W - tt.width) / 2), int(y)), tt)
        if cap:
            ci = caption_img(cap, self.fmt)
            b0, b1 = self.fm["bar"]
            im.paste(ci, (0, int((b0 + b1) / 2 - ci.height / 2 + 4)), ci)
        return im


@functools.lru_cache(maxsize=512)
def text_img(text, kind, size, color):
    f = font(kind, size)
    l, t, r, b = f.getbbox(text)
    im = Image.new("RGBA", (int(r - l + 12), int(b - t + 12)), (255, 255, 255, 0))
    ImageDraw.Draw(im).text((6 - l, 6 - t), text, font=f, fill=color)
    return im


@functools.lru_cache(maxsize=4)
def logo_img(height):
    im = Image.open(os.path.join(HERE, "logo.png")).convert("RGBA")
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * height / im.height), int(height)), Image.LANCZOS)


def cta_layout(fmt, aw, ah):
    """The closing card: the orange car logo, the name, the phone number, family owned."""
    wide = fmt == "wide"
    name_size = ah * 0.16 if wide else aw * 0.115
    fname = font("900", name_size)
    name_w = text_w("AbsoluteADAS", fname)
    logo = logo_img(int(name_size * 1.25))
    if wide:
        gx = (aw - (logo.width + 30 + name_w)) / 2
        ly = ah * 0.06
        name_x, name_y = gx + logo.width + 30, ly + logo.height * 0.58
    else:
        gx = (aw - logo.width) / 2
        ly = ah * 0.04
        name_x, name_y = (aw - name_w) / 2, ly + logo.height + name_size * 0.75
    uy = name_y + name_size * 0.66
    strokes = [dict(pts=D.wobble([(name_x, uy), (name_x + name_w, uy + 4)], __import__("random").Random(3), 1.4),
                    color=D.ACCENT, width=1.6, fill=None, owner=0)]
    step = ah * (0.15 if wide else 0.11)
    texts = [
        dict(x=name_x + text_w("Absolute", fname) / 2, y=name_y, text="Absolute", font="900", size=name_size,
             color=D.INK, owner=-2, delay=0.2),
        dict(x=name_x + text_w("Absolute", fname) + text_w("ADAS", fname) / 2, y=name_y, text="ADAS", font="900",
             size=name_size, color=D.ACCENT, owner=-2, delay=0.2),
        dict(x=aw / 2, y=uy + step * 1.05, text="1-844-FIX-ADAS", font="900",
             size=name_size * 0.82, color=D.ACCENT, owner=0, delay=0.1),
        dict(x=aw / 2, y=uy + step * 1.95, text="1-844-349-2327 \u00b7 absoluteadas.com", font="500",
             size=name_size * 0.38, color=D.INK, owner=0, delay=0.3),
        dict(x=aw / 2, y=uy + step * 2.7, text="Family owned \u00b7 Mobile \u00b7 Washington and Idaho",
             font="hand", size=name_size * 0.5, color=GREY, owner=0, delay=0.55),
    ]
    return strokes, texts, (logo, gx, ly)


def seg_len(pts):
    return sum(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 for (x0, y0), (x1, y1) in zip(pts, pts[1:]))


def cut(pts, lo, hi):
    """The part of a polyline between arc lengths lo and hi."""
    out, run = [], 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        a, b = run, run + L
        run = b
        if b < lo or a > hi or L == 0:
            continue
        t0, t1 = max(0.0, (lo - a) / L), min(1.0, (hi - a) / L)
        p0 = (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0)
        p1 = (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)
        if not out:
            out.append(p0)
        out.append(p1)
    return out or pts[:1]


# --- the whole video ----------------------------------------------------------------------------

def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def render(scenes, fmt, audio_wav, out_mp4, seed=7):
    """scenes: dicts with head, eyebrow, say, draw (or cta), dur, speech, lead."""
    W, H = FORMATS[fmt]["size"]
    cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", audio_wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2", "-shortest",
           "-movflags", "+faststart", out_mp4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i, sc in enumerate(scenes):
            S = Scene(sc, fmt, seed + i)
            n = int(round(sc["dur"] * FPS))
            last_key, last = None, None
            for k in range(n):
                t = k / FPS
                key = S.state(t)
                if key != last_key:
                    last = S.frame(t).tobytes()
                    last_key = key
                proc.stdin.write(last)
        proc.stdin.close()
    finally:
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg failed making {out_mp4}")


def still(sc, fmt, seed=7):
    """The finished picture of one scene (everything drawn, headline and caption showing)."""
    S = Scene(dict(sc, dur=max(sc.get("dur", 6), 6), speech=sc.get("speech", 4)), fmt, seed)
    return S.frame(S.dur - 0.5)


def thumbnail(question, first_scene, out_jpg, seed=7):
    """1280x720: the question in big type on the left, the first scene's picture on the right."""
    W, H = 1280, 720
    im = Image.new("RGB", (W, H), D.WHITE)
    d = ImageDraw.Draw(im)
    fb = font("800", 34)
    d.text((48, 50), "Absolute", font=fb, fill=D.INK, anchor="lm")
    d.text((48 + text_w("Absolute", fb), 50), "ADAS", font=fb, fill=D.ACCENT, anchor="lm")
    d.line((48, 86, W - 48, 86), fill=D.INK, width=2)
    # the picture, drawn complete, on the right
    aw, ah = 600, 520
    strokes, texts = D.layout(first_scene["draw"], aw, ah, seed=seed, label_size=40, max_scale=2.4, gap=30)
    big = Image.new("RGBA", (aw * SS, ah * SS), (255, 255, 255, 0))
    dd = ImageDraw.Draw(big)
    for s in strokes:
        if s.get("fill"):
            dd.polygon([(x * SS, y * SS) for x, y in s["pts"]], fill=s["fill"] + (255,))
    for s in strokes:
        w = max(2, int(round(3.9 * s["width"] * SS)))
        P = [(x * SS, y * SS) for x, y in s["pts"]]
        dd.line(P, fill=s["color"] + (255,), width=w, joint="curve")
        for x, y in (P[0], P[-1]):
            dd.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=s["color"] + (255,))
    pic = big.resize((aw, ah), Image.LANCZOS)
    for x in texts:
        ti = text_img(x["text"], x.get("font", "hand"), x["size"], x["color"])
        pic.alpha_composite(ti, (int(x["x"] - ti.width / 2), int(x["y"] - ti.height / 2)))
    im.paste(pic, (W - aw - 20, 118), pic)
    # the question
    size = 92
    while True:
        f = font("900", size)
        lines = wrap_words(parts(question), f, 640)
        if len(lines) <= 4 or size < 50:
            break
        size -= 4
    lh = size * 1.08
    y0 = 150 + (470 - lh * len(lines)) / 2
    space = text_w(" ", f)
    for i, line in enumerate(lines):
        x = 52
        for wd, orange in line:
            d.text((x, y0 + i * lh), wd, font=f, fill=D.ACCENT if orange else D.INK)
            x += text_w(wd, f) + space
    d.rectangle((0, 650, W, H), fill=BAR)
    fs = font("serif", 34)
    d.text((W / 2, 685), "Same day. Done right.", font=fs, fill=(244, 244, 244), anchor="mm")
    im.save(out_jpg, quality=90)
