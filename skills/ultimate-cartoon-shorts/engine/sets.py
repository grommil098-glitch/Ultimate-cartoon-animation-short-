"""Reusable sets. Each set draws its static background and returns an info dict:
floor (feet y for s=1 characters), lights (for night()), ambient, bulbs (add_light after night)."""
import math, os, random, re
import skia
from .kit import *

AMBIENT = dict(night='#4C5CA0', dusk='#9C7FA6', day='#F2EEE8')
_r = random.Random(7)
STARS = [(_r.uniform(-300, W + 300), _r.uniform(-200, 760), _r.choice((1.6, 2.0, 2.6, 3.2)), _r.uniform(0, 6)) for _ in range(130)]
SPECK = [(_r.uniform(-200, W + 200), _r.uniform(-100, H + 100), _r.uniform(1.5, 4.5), _r.uniform(40, 110)) for _ in range(300)]


def sky(c, time, h=860, x0=-2000, x1=W + 2000):
    top, bot = dict(night=('#0A1136', '#24338A'), dusk=('#3A2A6A', '#F09A6A'), day=('#5FB2EE', '#CDEBFA'))[time]
    c.drawRect(skia.Rect(x0, -1500, x1, H + 1500), sp(linear(0, 0, 0, h, [hx(top), hx(bot)])))


def stars(c):
    for (sx, sy, r, ph) in STARS: c.drawCircle(sx, sy, r, fp('#E8ECFF', 150 + 90 * math.sin(ph)))


def moon(c, x, y, r=50):
    for k, a in ((3.0, 16), (2.2, 22), (1.55, 30)): c.drawCircle(x, y, r * k, fp('#C9D4FF', a))
    c.drawCircle(x, y, r, fp('#F3EDD3')); c.drawCircle(x - r * .3, y - r * .25, r * .16, fp('#D9D2B4')); c.drawCircle(x + r * .25, y + r * .3, r * .22, fp('#DDD6B8'))


def sun(c, x, y, r=60):
    for k, a in ((3.2, 20), (2.2, 34), (1.5, 60)): c.drawCircle(x, y, r * k, fp('#FFF3B0', a))
    circ(c, x, y, r, '#FFE27A', LW * .8)


def cloud(c, x, y, s, v='#2C3B80', a=255):
    p = skia.Path()
    for dx, dy, r in ((-70, 8, 34), (-30, -14, 46), (22, -6, 40), (64, 10, 30)): p.addCircle(x + dx * s, y + dy * s, r * s)
    p.addRect(skia.Rect(x - 100 * s, y + 8 * s, x + 92 * s, y + 40 * s)); c.drawPath(p, fp(v, a))


def block(c, x, w, h, base, seed, time, lit=.4, lw=LW, body=None, roof=None):
    r = random.Random(seed); top = base - h
    pal = dict(night=('#1C2658', '#131A42', '#263272'), dusk=('#5A4070', '#3E2C55', '#6E5288'), day=('#D9C6A5', '#9E6B4A', '#8FB5D0'))[time]
    body = body or [pal[0], '#C7B08F', '#B8C4CF', '#D7A98A'][seed % 4] if time == 'day' else body or pal[0]
    rect(c, x, top, x + w, base + 600, body, lw)
    poly(c, [(x - 8, top), (x + 16, top - 40), (x + w - 16, top - 40), (x + w + 8, top)], roof or pal[1], lw)
    cols = max(2, int((w - 30) // 46)); rows = int((h - 30) // 62); gap = (w - cols * 22) / (cols + 1)
    for j in range(rows):
        for i in range(cols):
            wx, wy = x + gap + i * (22 + gap), top + 26 + j * 62; on = r.random() < lit and time != 'day'
            rect(c, wx, wy, wx + 22, wy + 36, '#F2D88C' if on else pal[2], lw * .5)
            if on: c.drawRect(skia.Rect(wx - 8, wy - 8, wx + 30, wy + 44), fp('#FFD98A', 34, blur=7))


def far_city(c, base, time, seed=3):
    v = dict(night='#1A2560', dusk='#5C4A7E', day='#9DB8D2')[time]; r = random.Random(seed); x = -400
    while x < W + 400:
        w = r.uniform(90, 200); h = r.uniform(120, 260)
        c.drawRect(skia.Rect(x, base - h, x + w, base + 300), fp(v)); c.drawRect(skia.Rect(x + 10, base - h - 26, x + w - 10, base - h), fp(v))
        if time != 'day':
            for j in range(int(h // 50)):
                for i in range(int(w // 40)):
                    if r.random() < .3: c.drawRect(skia.Rect(x + 12 + i * 40, base - h + 16 + j * 50, x + 24 + i * 40, base - h + 36 + j * 50), fp('#E9CF86', 200))
        x += w + r.uniform(-6, 10)


def city_view(c, x0, y0, x1, y1, time, seed=5):
    c.save(); c.clipRect(skia.Rect(x0, y0, x1, y1))
    sky(c, time, y1, x0, x1)
    if time == 'night': stars(c); moon(c, x0 + 100, y0 + 84, 30)
    elif time == 'day': sun(c, x1 - 120, y0 + 100, 40); cloud(c, x0 + 230, y0 + 150, .7, '#FFFFFF', 230)
    blur_begin(c, 1.6); c.save(); c.translate(x0, y0 + 160); c.scale(.5, .5); far_city(c, 800, time, seed); c.restore(); c.restore()
    w = x1 - x0
    for k, (fx, fw, fh) in enumerate(((.0, .23, .28), (.26, .2, .4), (.62, .22, .33), (.86, .2, .46))):
        block(c, x0 + fx * w, fw * w, fh * (y1 - y0), y1, seed * 10 + k, time, lw=LW * .7)
    for k in (0, 1):
        px = x0 + 100 + k * 150
        c.drawPath(skia.Path.Polygon([(px, y0), (px + 60 - k * 30, y0), (px - 190 + 60 - k * 30, y1), (px - 190, y1)], True), fp('#FFFFFF', 15))
    c.restore()


def window(c, x0, y0, x1, y1, time, frame='#3B2416', seed=5, curtains='#93222B'):
    city_view(c, x0, y0, x1, y1, time, seed)
    for (a, b, cc, d) in ((x0 - 22, y0 - 22, x1 + 22, y0), (x0 - 22, y1, x1 + 22, y1 + 22), (x0 - 22, y0, x0, y1), (x1, y0, x1 + 22, y1)):
        rect(c, a, b, cc, d, frame, LW * .8)
    mx = (x0 + x1) / 2; my = y0 + (y1 - y0) * .38
    line(c, mx, y0, mx, y1, 14, INK); line(c, mx, y0, mx, y1, 7, frame); line(c, x0, my, x1, my, 14, INK); line(c, x0, my, x1, my, 7, frame)
    rect(c, x0 - 44, y1 + 22, x1 + 44, y1 + 48, shade(frame, 1.3), LW * .8)
    if curtains:
        line(c, x0 - 110, y0 - 36, x1 + 110, y0 - 36, 12, INK); line(c, x0 - 110, y0 - 36, x1 + 110, y0 - 36, 6, '#C9A04A')
        for (cx0, cx1) in ((x0 - 96, x0 - 14), (x1 + 14, x1 + 96)):
            poly(c, [(cx0, y0 - 36), (cx1, y0 - 36), (cx1 + 8, y1 + 60), (cx0 - 10, y1 + 60)], curtains, LW)
            for k in (1, 2, 3): c.drawLine(cx0 + k * (cx1 - cx0) / 4, y0 - 30, cx0 - 6 + k * (cx1 - cx0 + 14) / 4, y1 + 54, ink(4, shade(curtains, .75)))
    p = skia.Path(); p.addRect(skia.Rect(x0, y0, x1, y1)); return p


# ---------------------------------------------------------------- small set dressing
def wall_clock(c, x, y, r=62):
    circ(c, x, y, r, '#F4EFE2', LW); line(c, x, y, x, y - r * .68, LW * .8); line(c, x, y, x + r * .45, y + r * .2, LW * .8); c.drawCircle(x, y, 5, fp(INK))


def calendar(c, x, y, top='MAY', big='12'):
    rect(c, x, y, x + 140, y + 170, '#F7F3E8', LW); rect(c, x, y, x + 140, y + 48, '#C8242C', LW)
    label(c, top, x + 70, y + 38, fit_size(top, 38, 120), CREAM, align='center', skew=-0.1); label(c, big, x + 70, y + 130, fit_size(big, 64, 120), INK, align='center', skew=-0.1)


def frame_pic(c, x, y, w=170, h=210):
    rect(c, x, y, x + w, y + h, '#C39A45', LW); rect(c, x + 18, y + 18, x + w - 18, y + h - 18, '#EFE6CE', LW * .6)
    poly(c, [(x + 26, y + h - 28), (x + 60, y + h - 100), (x + 86, y + h - 60), (x + 114, y + h - 120), (x + w - 26, y + h - 28)], '#9DB7A6', LW * .5)
    c.drawCircle(x + w - 58, y + 54, 13, fp('#E9B44C'))


def banker_lamp(c, x, y):
    oval(c, x - 58, y - 16, x + 58, y + 6, '#D0A548', LW * .8); line(c, x, y - 8, x, y - 118, 12, INK); line(c, x, y - 8, x, y - 118, 6, '#E3BC5C')
    sh = skia.Path(); sh.moveTo(x - 116, y - 112); sh.cubicTo(x - 96, y - 196, x + 96, y - 196, x + 116, y - 112); sh.close(); shape(c, sh, '#2FA25E', LW)
    hl = skia.Path(); hl.moveTo(x - 82, y - 138); hl.quadTo(x - 50, y - 172, x - 4, y - 174); c.drawPath(hl, ink(7, '#8FE0AE'))
    oval(c, x - 104, y - 122, x + 104, y - 100, '#FFF3B8', LW * .7)
    for i in range(6):
        a = math.radians(60 + i * 12); c.drawLine(x + 70 * math.cos(a), y - 96, x + 150 * math.cos(a), y - 96 + 84 * math.sin(a), ink(2.4, '#FFF6D0', 110))


def old_phone(c, x, y):
    oval(c, x - 44, y - 16, x + 44, y + 6, '#1E1E26', LW * .8); line(c, x, y - 8, x, y - 110, 16, INK); line(c, x, y - 8, x, y - 110, 8, '#2C2C38')
    circ(c, x + 4, y - 122, 20, '#2C2C38', LW * .8); circ(c, x + 12, y - 122, 9, '#14141A', LW * .5)
    line(c, x - 6, y - 76, x - 38, y - 86, LW * .8); rect(c, x - 62, y - 128, x - 36, y - 50, '#2C2C38', LW * .8, r=10)


def monitor(c, x, y, glow='#7FD0FF'):
    rect(c, x - 20, y - 70, x + 20, y, '#3A3A46', LW * .8); rect(c, x - 70, y - 10, x + 70, y + 4, '#3A3A46', LW * .8)
    rect(c, x - 170, y - 260, x + 170, y - 60, '#2A2A34', LW, r=10); rect(c, x - 150, y - 244, x + 150, y - 78, glow, LW * .6, r=4)
    for i in range(5): c.drawRect(skia.Rect(x - 130, y - 220 + i * 28, x - 130 + (180 - i * 23) % 240 + 40, y - 208 + i * 28), fp('#FFFFFF', 150))


def plant(c, x, y, s=1.0):
    poly(c, [(x - 46 * s, y - 90 * s), (x + 46 * s, y - 90 * s), (x + 34 * s, y), (x - 34 * s, y)], '#B5653A', LW)
    for a_ in (-70, -35, 0, 30, 60):
        fr = skia.Path(); fr.moveTo(x, y - 90 * s); fr.quadTo(x + a_ * 1.2 * s, y - 250 * s, x + a_ * 2.6 * s, y - (280 - abs(a_)) * s)
        c.drawPath(fr, ink(24 * s, INK)); c.drawPath(fr, ink(13 * s, '#3E9A56'))


def rug(c, x0, y0, x1, y1, v='#7E2A30'):
    oval(c, x0, y0, x1, y1, v, LW * .8); c.drawOval(skia.Rect(x0 + 40, y0 + 14, x1 - 40, y1 - 14), ink(6, '#C39A45'))


def street_lamp(c, x, y_base, y_top):
    line(c, x, y_base, x, y_top, 22, INK); line(c, x, y_base, x, y_top, 11, '#2B2D3C'); rect(c, x - 22, y_base - 26, x + 22, y_base + 4, '#2B2D3C', LW * .8)
    poly(c, [(x - 40, y_top + 4), (x + 40, y_top + 4), (x + 26, y_top - 72), (x - 26, y_top - 72)], '#FFF0B4', LW)
    poly(c, [(x - 48, y_top - 72), (x + 48, y_top - 72), (x, y_top - 112)], '#2B2D3C', LW); line(c, x - 40, y_top + 4, x + 40, y_top + 4, LW)


# ---------------------------------------------------------------- sets
WALLS = dict(green=('#2F5449', '#2A4C42'), blue=('#2E3E66', '#283759'), plum=('#4A2F52', '#412948'), teal=('#22545A', '#1E4A50'),
             sand=('#C9A97A', '#B9986A'), grey=('#4A4E5A', '#41454F'), cream=('#E8DCC0', '#DACDAE'), brick=('#8A4A3A', '#7A3F31'))


def set_office(c, o):
    time = o.get('time', 'night'); wall, stripe = WALLS.get(o.get('wall', 'green'), WALLS['green'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 820), fp(wall))
    for i in range(-14, 48): c.drawLine(i * 62, -600, i * 62, 650, ink(10, stripe))
    c.drawRect(skia.Rect(-900, 650, W + 900, 820), fp('#4E3020'))
    for i in range(-5, 16): rect(c, i * 190 + 24, 676, i * 190 + 170, 796, '#462A1B', LW * .6)
    line(c, -900, 650, W + 900, 650, LW); c.drawRect(skia.Rect(-900, 820, W + 900, H + 600), fp('#6A4429'))
    for i in range(1, 9): c.drawLine(-900, 820 + i * i * 6.5, W + 900, 820 + i * i * 6.5, ink(3, '#553520'))
    line(c, -900, 820, W + 900, 820, LW)
    win = window(c, 150, 96, 800, 640, time, seed=o.get('seed', 5))
    frame_pic(c, 990, 190); wall_clock(c, 1330, 250); calendar(c, 1500, 170, *(o.get('calendar', 'MAY 12').split(' ', 1) + ['12'])[:2])
    rect(c, 1430, 560, 1610, 800, '#7A2228', LW, r=26)
    c.drawOval(skia.Rect(1160, 1030, 1900, 1090), fp((0, 0, 0), 70, blur=14)); rect(c, 1230, 800, 1850, 1062, '#6E4426', LW)
    for (dx0, dx1) in ((1262, 1520), (1560, 1818)):
        rect(c, dx0, 836, dx1, 930, '#7C4E2C', LW * .7); circ(c, (dx0 + dx1) / 2, 883, 9, '#D0A548', LW * .6)
        rect(c, dx0, 956, dx1, 1040, '#7C4E2C', LW * .7); circ(c, (dx0 + dx1) / 2, 998, 9, '#D0A548', LW * .6)
    rect(c, 1196, 770, 1884, 802, '#8E5C36', LW); c.drawRect(skia.Rect(1250, 773, 1830, 782), fp('#2F6B45'))
    banker_lamp(c, 1740, 770)
    if o.get('era', 'modern') == 'old': old_phone(c, 1320, 770)
    else: monitor(c, 1440, 770)
    for k in range(3): rect(c, 1260 + k * 5, 752 - k * 6, 1380 + k * 5, 764 - k * 6, '#F7F3E8', LW * .6)
    plant(c, 60, 1000, .9); rug(c, 560, 930, 1360, 1070)
    spill = skia.Path.Polygon([(190, 700), (760, 700), (1040, 1090), (330, 1090)], True)
    return dict(floor=1024, ambient=AMBIENT[time],
                lights=[('pool', 1740, 720, 600, .95), ('pool', 1000, 560, 430, .92), ('oval', 1000, 1000, 380, 110, .7), ('path', win, .82, 10), ('path', spill, .36, 34)],
                bulbs=[(1740, 690, 430, '#FFD98A', 70), (1740, 664, 120, '#FFF3C8', 150)], spots=[(520, 1024), (1000, 1024), (1300, 1024)])


def set_home(c, o):
    time = o.get('time', 'night'); wall, stripe = WALLS.get(o.get('wall', 'plum'), WALLS['plum'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 840), fp(wall))
    for i in range(-14, 48):
        for j in range(-6, 14): c.drawCircle(i * 70 + (j % 2) * 35, j * 70, 7, fp(stripe))
    c.drawRect(skia.Rect(-900, 760, W + 900, 840), fp(shade(wall, .7))); line(c, -900, 760, W + 900, 760, LW)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp('#8A5A36'))
    for i in range(-10, 40): c.drawLine(i * 120, 840, i * 120 - 260, H + 300, ink(3, '#764C2C'))
    line(c, -900, 840, W + 900, 840, LW)
    win = window(c, 1180, 130, 1700, 600, time, frame='#E8E0D0', seed=o.get('seed', 8), curtains='#3F7A8C')
    # bookshelf
    rect(c, 120, 200, 520, 820, '#6A4428', LW)
    r = random.Random(3)
    for k in range(4):
        y = 230 + k * 150; rect(c, 140, y + 128, 500, y + 142, '#5A3824', LW * .6); x = 152
        while x < 480:
            w = r.uniform(22, 40); h = r.uniform(80, 120); rect(c, x, y + 128 - h, x + w, y + 128, r.choice(['#C8242C', '#2F6B9A', '#D0A548', '#3E9A56', '#E8E0D0', '#7A4A8A']), LW * .5); x += w + 4
    # sofa
    c.drawOval(skia.Rect(620, 1020, 1300, 1080), fp((0, 0, 0), 70, blur=14))
    rect(c, 640, 760, 1280, 900, '#C2563A', LW, r=30); rect(c, 610, 840, 700, 1040, '#C2563A', LW, r=26); rect(c, 1220, 840, 1310, 1040, '#C2563A', LW, r=26)
    rect(c, 690, 880, 1230, 1000, '#D8694A', LW, r=20); line(c, 960, 885, 960, 995, LW * .7)
    # floor lamp
    line(c, 1500, 1040, 1500, 640, 14, INK); line(c, 1500, 1040, 1500, 640, 7, '#D0A548'); oval(c, 1440, 1030, 1560, 1052, '#2B2D3C', LW * .7)
    poly(c, [(1430, 640), (1570, 640), (1540, 540), (1460, 540)], '#FFF0C8', LW)
    plant(c, 1800, 1010, 1.0); rug(c, 520, 980, 1420, 1120, '#3F6E8C')
    return dict(floor=1030, ambient=AMBIENT[time],
                lights=[('pool', 1500, 640, 640, .95), ('pool', 960, 640, 520, .8), ('path', win, .8, 10), ('oval', 960, 1030, 520, 120, .6)],
                bulbs=[(1500, 600, 360, '#FFD98A', 80)], spots=[(800, 1030), (1120, 1030), (1450, 1030)])


def set_bedroom(c, o):
    """A real bedroom (V12.1): bed, bedside lamp, poster, desk and a window. The same flat/inked 2D style as `home`."""
    time = o.get('time', 'night'); wall, stripe = WALLS.get(o.get('wall', 'blue'), WALLS['blue'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 840), fp(wall))
    for i in range(-14, 48):
        for j in range(-6, 14): c.drawCircle(i * 70 + (j % 2) * 35, j * 70, 7, fp(stripe))
    c.drawRect(skia.Rect(-900, 760, W + 900, 840), fp(shade(wall, .7))); line(c, -900, 760, W + 900, 760, LW)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp('#9A6A42'))
    for i in range(-10, 40): c.drawLine(i * 120, 840, i * 120 - 260, H + 300, ink(3, '#835632'))
    line(c, -900, 840, W + 900, 840, LW)
    win = window(c, 1180, 130, 1700, 600, time, frame='#E8E0D0', seed=o.get('seed', 8), curtains='#C2563A')
    # poster and pennant above the bed
    rect(c, 330, 190, 540, 400, '#F2D8A0', LW); poly(c, [(360, 370), (435, 250), (510, 370)], '#3E9A56', LW * .7); circ(c, 480, 245, 24, '#D0A548', LW * .6)
    poly(c, [(600, 230), (760, 270), (600, 310)], '#C8242C', LW * .8)
    # bed (left): headboard, mattress, blanket, pillow, legs
    c.drawOval(skia.Rect(80, 1000, 900, 1060), fp((0, 0, 0), 70, blur=14))
    rect(c, 100, 500, 190, 940, '#7A4A2E', LW, r=14)
    rect(c, 150, 760, 840, 960, '#E8E0D0', LW, r=24)
    rect(c, 330, 770, 840, 960, '#3F6E8C', LW, r=24); line(c, 330, 850, 840, 850, LW * .6, '#2E5470')
    oval(c, 190, 700, 340, 790, '#FFFFFF', LW)
    rect(c, 790, 940, 830, 1010, '#7A4A2E', LW * .8); rect(c, 140, 940, 180, 1010, '#7A4A2E', LW * .8)
    # bedside table + lamp
    rect(c, 880, 820, 1010, 1000, '#6A4428', LW); line(c, 880, 900, 1010, 900, LW * .7); circ(c, 945, 860, 6, '#D0A548', 0)
    rect(c, 930, 770, 960, 820, '#2B2D3C', LW * .7); poly(c, [(900, 770), (990, 770), (972, 700), (918, 700)], '#FFF0C8', LW)
    # desk with books (right, under the window)
    rect(c, 1240, 700, 1740, 730, '#6A4428', LW); line(c, 1270, 730, 1270, 1000, 14, INK); line(c, 1710, 730, 1710, 1000, 14, INK)
    for k, (bw, bc) in enumerate(((60, '#C8242C'), (50, '#2F6B9A'), (56, '#D0A548'))): rect(c, 1290 + k * 62, 650, 1290 + k * 62 + bw, 700, bc, LW * .6)
    plant(c, 1830, 1010, .9); rug(c, 900, 1000, 1700, 1130, '#7E2A30')
    return dict(floor=1030, ambient=AMBIENT[time],
                lights=[('pool', 945, 720, 560, .95), ('pool', 1450, 640, 600, .7), ('path', win, .8, 10), ('oval', 960, 1030, 520, 120, .6)],
                bulbs=[(945, 735, 320, '#FFD98A', 80)], spots=[(800, 1030), (1100, 1030), (1450, 1030)])


def set_bedroom_window(c, o):
    """Bedroom composition with a clearly visible school building through the window."""
    info = set_bedroom(c, o)  # V12.1: a real bedroom, not the living-room set
    # Repaint only the window glass area so the exterior matches the narrated view.
    rect(c, 1192, 142, 1688, 588, '#8FC6E3', 0)
    # Distant neighborhood silhouettes and a recognisable school facade.
    for x, w, h, color in ((1208, 82, 185, '#8B9EAD'), (1600, 68, 145, '#9AA9B3')):
        rect(c, x, 390 - h, x + w, 390, color, 0)
        for yy in range(390 - h + 24, 370, 42):
            for xx in range(x + 14, x + w - 8, 30): rect(c, xx, yy, xx + 12, yy + 18, '#D7E8EE', 0)
    rect(c, 1280, 275, 1575, 488, '#E7D5B8', LW * .55)
    poly(c, [(1260, 278), (1428, 180), (1595, 278)], '#A95C48', LW * .55)
    rect(c, 1365, 326, 1490, 406, '#8EBFD3', LW * .45)
    for xx in (1392, 1460):
        rect(c, xx, 345, xx + 34, 385, '#D6EEF5', LW * .35)
    rect(c, 1308, 225, 1545, 268, '#477A68', LW * .45, r=5)
    label(c, 'SCHOOL', 1426, 257, 29, '#FFFFFF', align='center', skew=0)
    # Trees at the edge of the schoolyard provide visible foreground depth.
    for tx in (1250, 1618):
        rect(c, tx - 8, 382, tx + 8, 500, '#76513A', 0)
        circ(c, tx, 350, 52, '#5F9169', LW * .45)
    # Restore the heavy wooden frame on top of the view.
    rect(c, 1178, 128, 1702, 150, '#E8E0D0', LW * .65)
    rect(c, 1178, 580, 1702, 604, '#E8E0D0', LW * .65)
    rect(c, 1178, 128, 1202, 604, '#E8E0D0', LW * .65)
    rect(c, 1678, 128, 1702, 604, '#E8E0D0', LW * .65)
    line(c, 1440, 138, 1440, 592, LW * .75, '#E8E0D0')
    return info


def set_street(c, o):
    time = o.get('time', 'night'); sky(c, time, 760)
    if time == 'night': stars(c); moon(c, 1500, 150, 36); cloud(c, 700, 220, 1.0)
    elif time == 'day': sun(c, 1560, 160); cloud(c, 500, 210, 1.2, '#FFFFFF', 235); cloud(c, 1200, 300, .9, '#FFFFFF', 220)
    else: cloud(c, 700, 260, 1.1, '#E58A7A')
    blur_begin(c, 2.0); far_city(c, 660, time, 8); c.restore()
    for (x, w, h, sd) in ((-90, 300, 500, 21), (210, 240, 410, 22), (1660, 250, 400, 24), (1900, 260, 470, 25)):
        block(c, x, w, h, 760, sd, time, lit=.34)
    shop = o.get('shop', 'STORE'); awn = o.get('awning', '#C8242C')
    rect(c, 1090, 470, 1660, 760, '#4A3550' if time != 'day' else '#B9876A', LW)
    rect(c, 1140, 560, 1380, 720, '#F6DE96' if time != 'day' else '#BFE3F2', LW); line(c, 1260, 560, 1260, 720, LW * .7)
    rect(c, 1440, 540, 1580, 760, '#6A4428', LW); circ(c, 1558, 660, 7, '#D0A548', LW * .5)
    aw = poly(c, [(1070, 470), (1680, 470), (1710, 540), (1040, 540)], awn, LW)
    c.save(); c.clipPath(aw, doAntiAlias=True)
    for i in range(0, 14, 2): c.drawPath(skia.Path.Polygon([(1070 + i * 46, 470), (1116 + i * 46, 470), (1092 + i * 48, 540), (1044 + i * 48, 540)], True), fp('#F4EFE2'))
    c.restore(); c.drawPath(aw, ink(LW)); label(c, shop, 1375, 452, fit_size(shop, 60, 520), '#F6DE96', align='center', stroke=8, skew=-0.1)
    pav, road = ('#444B70', '#30365A') if time != 'day' else ('#B8B2A8', '#8C8A90')
    c.drawRect(skia.Rect(-900, 760, W + 900, 840), fp(pav)); line(c, -900, 760, W + 900, 760, LW); line(c, -900, 840, W + 900, 840, LW)
    c.drawRect(skia.Rect(-900, 840, W + 900, H + 600), fp(road)); r = random.Random(4)
    for row in range(7):
        yy = 856 + row * 36 + row * row * 1.5; wd = 84 + row * 8
        for kx in range(-6, 32):
            xx = kx * (wd + 10) + (row % 2) * wd / 2 - 100
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(xx, yy, xx + wd, yy + 24 + row * 2), 10, 10), fp(shade(road, 1.12) if r.random() < .7 else shade(road, 1.25)))
    street_lamp(c, 560, 842, 330); cone = cone_path(560, 300, 80, 760, 780, lean=110)
    return dict(floor=1000, ambient=dict(night='#5A69B6', dusk=AMBIENT['dusk'], day=AMBIENT['day'])[time],
                lights=[('path', cone, .92, 24), ('oval', 690, 1000, 520, 120, .85), ('pool', 1260, 640, 380, .9), ('pool', 960, 560, 420, .5)],
                bulbs=[(560, 290, 130, '#FFF0B4', 170), (1260, 640, 360, '#FFD98A', 44)], cone=cone, spots=[(400, 1000), (860, 1000), (1300, 1000)])



def set_classroom(c, o):
    """Clearly identifiable school classroom; no cafe/home storefront elements."""
    time = o.get('time', 'day')
    wall, stripe = ('#DCE8DF', '#C4D5C9') if time == 'day' else ('#40566A', '#33485A')
    c.drawRect(skia.Rect(-900, -600, W + 900, 900), fp(wall))
    # Upper wall panels and classroom windows.
    for x in (70, 1450):
        rect(c, x, 120, x + 390, 570, '#8A6548', LW, r=8)
        rect(c, x + 18, 138, x + 372, 552, '#B8DDE8' if time == 'day' else '#263D67', LW * .55)
        line(c, x + 195, 138, x + 195, 552, LW * .65)
        line(c, x + 18, 345, x + 372, 345, LW * .65)
    # Main chalkboard and chalk tray.
    rect(c, 475, 135, 1370, 650, '#795238', LW, r=10)
    rect(c, 500, 160, 1345, 620, '#28533F' if time != 'day' else '#2F634A', LW * .65, r=4)
    line(c, 530, 600, 1315, 600, 9, '#C6D6AE')
    label(c, 'CLASSROOM', 920, 310, 88, '#F3EEDB', align='center', stroke=4, skew=-.02)
    # Small chalk marks and a clock make it read as a real classroom.
    line(c, 610, 430, 790, 430, 5, '#E9E8D7'); line(c, 610, 465, 900, 465, 5, '#E9E8D7')
    wall_clock(c, 1585, 230)
    rect(c, 1450, 620, 1740, 790, '#A9C4AE', LW, r=8)
    label(c, 'NOTICE', 1595, 700, 42, '#344B3D', align='center', stroke=2, skew=0)
    # Back row of student desks, behind the characters.
    for x in (330, 760, 1190, 1630):
        rect(c, x - 120, 760, x + 120, 815, '#B9824D', LW, r=8)
        line(c, x - 90, 815, x - 105, 940, 11, '#66452E')
        line(c, x + 90, 815, x + 105, 940, 11, '#66452E')
        rect(c, x - 95, 830, x + 95, 880, '#567A9A', LW * .7, r=8)
    # Teacher desk at one side with a stack of books.
    rect(c, 1380, 820, 1770, 900, '#80552F', LW, r=8)
    rect(c, 1430, 780, 1500, 820, '#C8423A', LW * .5)
    rect(c, 1505, 770, 1570, 820, '#E4C55D', LW * .5)
    # Floor and tile seams.
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#B99B76' if time == 'day' else '#665B58'))
    for i in range(-8, 28): c.drawLine(i * 145, 900, i * 145 - 120, H + 500, ink(3, '#907657'))
    for y in (980, 1080, 1180): c.drawLine(-900, y, W + 900, y, ink(2, '#907657'))
    line(c, -900, 900, W + 900, 900, LW)
    return dict(floor=1030, ambient=AMBIENT[time],
                lights=[('pool', 920, 500, 1100, .65), ('oval', 960, 1020, 700, 100, .35)],
                bulbs=[], spots=[(420, 1030), (960, 1030), (1500, 1030)])


def set_school_exterior(c, o):
    """School building exterior with unmistakable school sign, gate and flagpole."""
    time = o.get('time', 'day')
    sky(c, time, 840)
    if time == 'night': stars(c); moon(c, 1600, 155, 34)
    elif time == 'day': sun(c, 1580, 155, 62)
    else: cloud(c, 520, 210, 1.0, '#E58A7A')
    # Main school building.
    rect(c, 250, 260, 1680, 850, '#D9C9A5', LW, r=10)
    poly(c, [(205, 280), (960, 80), (1725, 280)], '#566A80', LW)
    rect(c, 700, 325, 1220, 475, '#7B5134', LW, r=8)
    rect(c, 725, 345, 1195, 455, '#2F563F', LW * .6, r=4)
    label(c, 'SCHOOL', 960, 420, 105, '#F7F0D8', align='center', stroke=5, skew=0)
    # Repeated classroom windows.
    for y in (540, 690):
        for x in (340, 590, 1270, 1520):
            rect(c, x, y, x + 155, y + 105, '#76533B', LW * .8, r=4)
            rect(c, x + 12, y + 12, x + 143, y + 93, '#9ED1E2' if time == 'day' else '#31466B', LW * .45)
            line(c, x + 77, y + 12, x + 77, y + 93, LW * .5)
            line(c, x + 12, y + 53, x + 143, y + 53, LW * .5)
    # Entrance doors and steps.
    rect(c, 850, 610, 1070, 850, '#69442F', LW, r=5)
    rect(c, 865, 625, 952, 835, '#B7D9DF', LW * .5)
    rect(c, 968, 625, 1055, 835, '#B7D9DF', LW * .5)
    for x in (940, 980): circ(c, x, 735, 7, '#E7C26C', LW * .4)
    rect(c, 800, 850, 1120, 885, '#A58C71', LW * .6)
    rect(c, 760, 885, 1160, 918, '#8F7964', LW * .6)
    # Flagpole, school flag and front gate.
    line(c, 1820, 880, 1820, 205, 13, '#5A514B')
    poly(c, [(1826, 220), (1970, 260), (1826, 315)], '#C8423A', LW * .6)
    for x in range(-100, 2050, 150):
        line(c, x, 820, x, 1010, 9, '#4C535B')
    line(c, -100, 840, 2050, 840, 12, '#4C535B')
    line(c, -100, 935, 2050, 935, 12, '#4C535B')
    # Foreground path and grass.
    c.drawRect(skia.Rect(-900, 1010, W + 900, H + 600), fp('#66834E'))
    poly(c, [(720, 1010), (1200, 1010), (1510, H + 500), (420, H + 500)], '#B9A88D', LW * .6)
    plant(c, 110, 1010, 1.15); plant(c, 1900, 1010, 1.15)
    return dict(floor=1000, ambient=AMBIENT[time],
                lights=[('pool', 960, 600, 1100, .35)], bulbs=[], spots=[(460, 1000), (960, 1000), (1460, 1000)])

def set_skyline(c, o):
    time = o.get('time', 'night'); sky(c, time, 900)
    if time == 'night': stars(c); moon(c, 1570, 190)
    elif time == 'day': sun(c, 1560, 180, 70)
    for (x, y, s_) in ((380, 250, 1.5), (1250, 360, 1.1), (1760, 470, .9)):
        cloud(c, x, y, s_, dict(night='#2C3B80', dusk='#E58A7A', day='#FFFFFF')[time], 230)
    blur_begin(c, 2.2); far_city(c, 800, time, o.get('seed', 3)); c.restore()
    for (x, w, h, sd) in ((-60, 250, 300, 1), (190, 210, 380, 2), (400, 250, 250, 3), (650, 170, 460, 9), (840, 230, 560, 6), (1090, 190, 420, 7),
                          (1330, 190, 260, 8), (1500, 240, 330, 4), (1740, 230, 400, 5)):
        block(c, x, w, h, 866, sd, time)
    water = dict(night=('#16215A', '#0A1034'), dusk=('#6A4A7A', '#3A2A55'), day=('#7FB8DA', '#4F8FB8'))[time]
    c.drawRect(skia.Rect(-900, 866, W + 900, H + 500), sp(linear(0, 866, 0, 1080, [hx(water[0]), hx(water[1])]))); c.drawLine(-900, 866, W + 900, 866, ink(LW))
    for i in range(30):
        yy = 884 + i * 7.5 + (i % 3) * 2; xx = (i * 211) % (W + 500) - 250
        c.drawLine(xx, yy, xx + 50 + (i % 4) * 26, yy, ink(3.5, '#F2D88C' if time != 'day' else '#FFFFFF', 120 - i * 2))
    return dict(floor=1000, ambient=AMBIENT[time] if time != 'night' else '#6A78C0',
                lights=[('pool', 960, 600, 900, .55)], bulbs=[], spots=[(960, 1000)])


def set_board(c, o):
    time = o.get('time', 'day'); wall, stripe = WALLS.get(o.get('wall', 'cream'), WALLS['cream'])
    c.drawRect(skia.Rect(-900, -600, W + 900, 900), fp(wall))
    for i in range(-14, 48): c.drawLine(i * 62, -600, i * 62, 900, ink(8, stripe))
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#7A5236')); line(c, -900, 900, W + 900, 900, LW)
    kind = o.get('board', 'chalk'); bc = '#2F5A46' if kind == 'chalk' else '#F8F8F2'
    rect(c, 240, 110, 1680, 800, '#8E5C36', LW, r=8); rect(c, 270, 140, 1650, 770, bc, LW * .7)
    if kind == 'chalk':
        r = random.Random(2)
        for _ in range(40): c.drawCircle(r.uniform(290, 1630), r.uniform(160, 750), r.uniform(20, 70), fp('#FFFFFF', 6))
    rect(c, 300, 800, 1620, 824, '#A87A50', LW * .7)
    return dict(floor=1060, ambient=AMBIENT[time], lights=[('pool', 960, 460, 1100, .9)], bulbs=[], board=(270, 140, 1650, 770),
                chalk=(kind == 'chalk'), spots=[(160, 1060), (1780, 1060)])


def set_table(c, o):
    paper = o.get('paper', '#F6EED4'); felt = o.get('felt', '#2F6B45')
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 520, 1300, [hx(paper), hx(shade(paper, .94)), hx(shade(paper, .84))], [0, .6, 1])))
    for (sx, sy, r, a) in SPECK: c.drawCircle(sx, sy, r, fp('#9A8F6E', a))
    for (ya, yb) in ((-700, 64), (1016, H + 700)): c.drawRect(skia.Rect(-900, ya, W + 900, yb), fp(felt))
    for yy in (64, 1016): line(c, -900, yy, W + 900, yy, LW)
    return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_void(c, o):
    v = o.get('color', '#F3E6C8'); c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 520, 1400, [hx(shade(v, 1.08)), hx(v), hx(shade(v, .8))], [0, .55, 1])))
    for (sx, sy, r, a) in SPECK[::2]: c.drawCircle(sx, sy, r, fp(shade(v, .7), a * .6))
    if o.get('floor', True):
        c.drawRect(skia.Rect(-900, 1010, W + 900, H + 700), fp(shade(v, .82))); line(c, -900, 1010, W + 900, 1010, LW)
    return dict(floor=1010, ambient=None, lights=[], bulbs=[], spots=[(560, 1010), (960, 1010), (1360, 1010)])


def set_black(c, o):
    c.drawRect(skia.Rect(-W, -H, 2 * W, 2 * H), fp(o.get('color', '#000000'))); return dict(floor=None, ambient=None, lights=[], bulbs=[])


def set_map(c, o):
    c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), fp('#0E1840'))
    for i in range(-8, 30): c.drawLine(i * 120, -700, i * 120, H + 700, ink(2, '#1A2658')); c.drawLine(-900, i * 120, W + 900, i * 120, ink(2, '#1A2658'))
    r = random.Random(o.get('seed', 1))

    def blob(cx, cy, rx, ry, n=14, jag=.22):
        p = skia.Path(); pts = []
        for i in range(n):
            a = i * 2 * math.pi / n; k = 1 + r.uniform(-jag, jag); pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
        p.moveTo((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]; p.quadTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        p.close(); return p
    for (cx, cy, rx, ry) in ((380, 640, 620, 520), (1560, 560, 560, 480), (1000, 120, 300, 140)):
        land = blob(cx, cy, rx, ry); c.drawPath(land, fp('#2A3A80')); c.drawPath(land, ink(LW))
        c.save(); c.clipPath(land, doAntiAlias=True)
        for i in range(-6, 26): c.drawLine(i * 120, -700, i * 120, H + 700, ink(2, '#34468E'))
        c.restore()
    for _ in range(4):
        x, y = r.uniform(700, 1250), r.uniform(700, 1000); isl = blob(x, y, r.uniform(30, 70), r.uniform(20, 45), 8); shape(c, isl, '#2A3A80', LW * .7)
    for k in range(18):  # waves
        x, y = r.uniform(820, 1150), r.uniform(250, 1000); w = skia.Path(); w.moveTo(x, y); w.quadTo(x + 14, y - 10, x + 28, y); w.quadTo(x + 42, y + 10, x + 56, y); c.drawPath(w, ink(3, '#2C3C86'))
    return dict(floor=None, ambient=None, lights=[], bulbs=[])



def set_space_station(c, o):
    """Spacecraft interior with an Earth viewport and layered control panels."""
    time = o.get('time', 'night')
    c.drawRect(skia.Rect(-900, -700, W + 900, 900), sp(linear(0, -500, 0, 900, [hx('#101A3D'), hx('#293B62')])) )
    # Rear bulkhead panels establish a real enclosed cabin.
    for x in (-150, 380, 910, 1440):
        rect(c, x, -80, x + 390, 730, '#46566B', LW, r=26)
        rect(c, x + 26, -52, x + 364, 700, '#34475C', LW * .55, r=20)
        for yy in (80, 255, 430):
            line(c, x + 40, yy, x + 350, yy, 5, '#71879B', 180)
    # Large central window with Earth.
    circ(c, 960, 280, 300, '#18243A', LW * 2)
    circ(c, 960, 280, 270, '#0C2A57', LW)
    c.drawCircle(960, 280, 250, sp(radial(850, 170, 370, [hx('#8DD7F3'), hx('#2C75B7'), hx('#183C78')], [0, .62, 1])))
    # Earth curve and land shapes.
    poly(c, [(720, 200), (780, 130), (840, 160), (890, 110), (950, 165), (1010, 145), (1080, 215), (1160, 210), (1210, 310), (1160, 380), (1050, 360), (970, 420), (850, 382), (790, 320)], '#4B9A70', LW * .6)
    for i in range(10): c.drawLine(760 + i * 42, 390 + 6 * math.sin(i), 900 + i * 32, 405 + 4 * math.cos(i), ink(3, '#D1F4FF', 120))
    for i in range(60):
        x = (i * 173) % 1880; y = (i * 91) % 640
        c.drawCircle(x, y, 2 + (i % 3), fp('#E9F2FF', 180))
    # Console banks in foreground, with glowing screens and buttons.
    rect(c, 120, 760, 1800, 930, '#263A50', LW, r=34)
    for x in (230, 640, 1050, 1460):
        rect(c, x, 635, x + 290, 795, '#18283B', LW, r=14)
        rect(c, x + 18, 654, x + 272, 770, '#4BA6C7', LW * .6, r=8)
        for j in range(4): line(c, x + 36, 680 + j * 20, x + 240, 680 + j * 20, 3, '#D7F6FF', 180)
        for j in range(3): circ(c, x + 54 + j * 56, 835, 13, ('#E8B84A', '#C8423A', '#5FCB72')[j], LW * .45)
    c.drawRect(skia.Rect(-900, 930, W + 900, H + 600), fp('#18283B'))
    line(c, -900, 930, W + 900, 930, LW)
    return dict(floor=1020, ambient='#7184B7' if time == 'night' else AMBIENT[time],
                lights=[('pool', 960, 300, 520, .38), ('pool', 980, 820, 800, .38)],
                bulbs=[(520, 720, 260, '#7EDBFF', 70), (1390, 720, 260, '#7EDBFF', 70)], spots=[(420, 1020), (960, 1020), (1500, 1020)])


def set_farm(c, o):
    """Rural farmyard with barn, crops, fence, distant hills and foreground depth."""
    time = o.get('time', 'day'); sky(c, time, 800)
    if time == 'day': sun(c, 1600, 140, 58)
    cloud(c, 400, 220, 1.0, '#FFFFFF' if time == 'day' else '#D9D6E8', 220)
    # Distant hills and tree line.
    poly(c, [(-100, 650), (220, 430), (530, 630), (850, 390), (1220, 625), (1570, 420), (2030, 650), (2030, 1000), (-100, 1000)], '#7EAA71', LW * .6)
    poly(c, [(-100, 760), (320, 590), (640, 760), (1030, 560), (1400, 770), (1800, 600), (2030, 750), (2030, 1100), (-100, 1100)], '#5F8C54', LW * .6)
    # Barn centered in the portrait-safe middle.
    rect(c, 570, 370, 1350, 930, '#B85C42', LW, r=12)
    poly(c, [(510, 390), (960, 105), (1410, 390)], '#6C3D37', LW)
    rect(c, 790, 600, 1130, 930, '#68402F', LW, r=8)
    line(c, 800, 610, 1120, 920, 12, '#E4C9A3'); line(c, 1120, 610, 800, 920, 12, '#E4C9A3')
    for x in (650, 1270):
        rect(c, x, 500, x + 90, 640, '#8BC4D7', LW * .8, r=8)
        line(c, x + 45, 500, x + 45, 640, 5, '#65402F')
    label(c, o.get('sign', 'FARM'), 960, 485, 56, '#FFF0D5', align='center', stroke=3, skew=0)
    # Fence creates a foreground/midground layer.
    for x in range(-100, 2100, 150): line(c, x, 820, x, 1035, 12, '#805536')
    line(c, -100, 860, 2100, 860, 12, '#805536'); line(c, -100, 970, 2100, 970, 12, '#805536')
    # Soil rows and crop tufts.
    c.drawRect(skia.Rect(-900, 1035, W + 900, H + 500), fp('#8C633E'))
    for i in range(9):
        y = 1060 + i * 27
        c.drawLine(-300, y, 2200, y + 10, ink(3, '#6E4A32', 150))
    for x in range(130, 1830, 170):
        for j in range(3):
            xx = x + j * 18; line(c, xx, 1020, xx - 10, 970, 8, '#4F8C48'); line(c, xx, 1020, xx + 12, 968, 8, '#67A64E')
    return dict(floor=1030, ambient=AMBIENT[time], lights=[('pool', 960, 620, 1200, .25)], bulbs=[], spots=[(420, 1030), (960, 1030), (1500, 1030)])


def set_hospital(c, o):
    """Clearly legible hospital treatment room; no generic office fallback."""
    time = o.get('time', 'day')
    wall = '#DDEBE8' if time == 'day' else '#526A76'
    c.drawRect(skia.Rect(-900, -700, W + 900, 910), fp(wall))
    # Wall panels and a hospital cross sign.
    for x in (-80, 450, 980, 1510):
        rect(c, x, -100, x + 420, 700, '#EAF1E9' if time == 'day' else '#718994', LW * .6, r=10)
    rect(c, 1470, 85, 1780, 245, '#F7FAF4', LW, r=16)
    rect(c, 1600, 105, 1648, 225, '#C84242', 0); rect(c, 1560, 142, 1688, 190, '#C84242', 0)
    # Curtain partition.
    line(c, 260, 220, 260, 890, 12, '#9AAAB0'); line(c, 100, 220, 620, 220, 12, '#9AAAB0')
    for x in range(110, 620, 72): poly(c, [(x, 225), (x + 70, 225), (x + 48, 870), (x - 18, 870)], '#BFD8D8', LW * .5)
    # Bed and equipment.
    rect(c, 480, 720, 1510, 820, '#C4D2D5', LW, r=16)
    rect(c, 540, 650, 1460, 725, '#F9F8F0', LW, r=18)
    rect(c, 560, 625, 820, 700, '#D5E6E6', LW * .6, r=18)
    for x in (600, 1380):
        line(c, x, 820, x, 1040, 13, '#596873'); circ(c, x, 1040, 17, '#313943', LW * .5)
    line(c, 490, 720, 490, 1030, 16, '#66737B'); line(c, 490, 720, 1500, 720, 14, '#66737B')
    # Monitor and bedside cabinet.
    rect(c, 1440, 340, 1760, 630, '#7C8A91', LW, r=14)
    rect(c, 1470, 370, 1730, 565, '#1E3749', LW * .5, r=6)
    path = skia.Path(); path.moveTo(1485, 480); path.cubicTo(1520, 405, 1550, 540, 1590, 470); path.cubicTo(1630, 390, 1670, 540, 1710, 440); c.drawPath(path, ink(7, '#5ED1A3'))
    rect(c, 1600, 820, 1840, 1000, '#8C684D', LW, r=10)
    # Clean tiled floor with perspective seams.
    c.drawRect(skia.Rect(-900, 910, W + 900, H + 600), fp('#A9B7B4'))
    for x in range(-600, 2600, 220): c.drawLine(960, 910, x, H + 400, ink(2.5, '#81908C'))
    for y in (1000, 1120, 1240): c.drawLine(-900, y, W + 900, y, ink(2, '#81908C'))
    return dict(floor=1030, ambient=AMBIENT[time], lights=[('pool', 970, 650, 1050, .35)], bulbs=[(1600, 350, 250, '#B6F1DE', 38)], spots=[(500, 1030), (960, 1030), (1450, 1030)])


def set_supermarket(c, o):
    """Grocery aisle with shelves, legible aisle sign and foreground checkout."""
    time = o.get('time', 'day')
    c.drawRect(skia.Rect(-900, -700, W + 900, 900), fp('#E7E8DF'))
    # Ceiling beams / fluorescent lights.
    for x in range(-100, 2200, 300): line(c, x, -100, x + 50, 620, 7, '#B7B9B2')
    for x in (420, 960, 1500):
        rect(c, x - 140, 50, x + 140, 105, '#FFFDF0', LW * .5, r=12)
        c.drawRect(skia.Rect(x - 130, 60, x + 130, 96), fp('#FFFFFF', 220, blur=16))
    # Aisle sign.
    rect(c, 730, 150, 1190, 275, '#38744F', LW, r=12)
    label(c, o.get('aisle', 'GROCERY'), 960, 235, 58, '#FFFFFF', align='center', skew=0)
    # Tall product shelves on both sides of the central aisle.
    for x0, x1 in ((80, 590), (1330, 1840)):
        rect(c, x0, 300, x1, 860, '#8B674A', LW, r=10)
        for y in (430, 580, 730):
            rect(c, x0 + 18, y, x1 - 18, y + 16, '#D7C2A2', LW * .5)
            for k in range(6):
                xx = x0 + 35 + k * 74
                rect(c, xx, y - 90, xx + 54, y, ['#D75A48', '#E5BD50', '#6FA7C6', '#75A86B', '#BE83A8', '#D69B5C'][k], LW * .45, r=5)
    # Perspective floor and central checkout.
    c.drawRect(skia.Rect(-900, 870, W + 900, H + 500), fp('#C4B8A0'))
    for x in range(-500, 2600, 200): c.drawLine(960, 870, x, H + 400, ink(2.5, '#9A907E'))
    rect(c, 650, 805, 1270, 930, '#547C68', LW, r=14)
    rect(c, 780, 770, 1130, 825, '#D6DAD4', LW * .6, r=8)
    rect(c, 1040, 690, 1210, 805, '#303C45', LW, r=8); rect(c, 1060, 710, 1190, 780, '#9CDAE9', LW * .5)
    return dict(floor=1030, ambient=AMBIENT[time], lights=[('pool', 960, 470, 1200, .28)], bulbs=[(960, 82, 350, '#FFF4D1', 45)], spots=[(500, 1030), (960, 1030), (1450, 1030)])


def set_shopping_mall(c, o):
    """V13.5: indoor shopping mall: skylit atrium, three shop fronts with awnings, upper balcony with glass rail, escalator, tiled floor, bench and planters.
    Optional o['stores'] = three short shop-sign words (default STORE / FASHION / GIFTS: neutral, so no product is implied)."""
    time = o.get('time', 'day'); stores = list(o.get('stores') or ['STORE', 'FASHION', 'GIFTS'])[:3]
    while len(stores) < 3: stores.append('SHOP')
    c.drawRect(skia.Rect(-900, -700, W + 900, 900), fp('#EFE8DA' if time == 'day' else '#6E6A7C'))
    # Skylight with daylight panels and roof ribs.
    for x in range(-100, 2100, 260):
        poly(c, [(x, -100), (x + 220, -100), (x + 190, 90), (x + 30, 90)], '#CFE8F5' if time == 'day' else '#394B7A', LW * .6)
    line(c, -100, 90, 2100, 90, 10, '#8E8A7E')
    # Upper-floor balcony with glass rail and a row of upper shop doors.
    rect(c, -100, 250, 2100, 330, '#D9D0BD', LW, r=0)
    for x in range(-60, 2000, 120): line(c, x, 262, x, 330, 5, '#9A9484')
    line(c, -100, 262, 2100, 262, 9, '#8E8A7E')
    for x in (140, 560, 1000, 1440, 1780): rect(c, x, 130, x + 170, 250, '#B8C7CE', LW * .7, r=6)
    # Three shop fronts on the ground floor (awning + sign + window + door).
    fronts = [(60, 640, '#C8523E'), (700, 1260, '#3E7FA8'), (1320, 1880, '#E0A93E')]
    for (x0, x1, awn), name in zip(fronts, stores):
        rect(c, x0, 380, x1, 880, '#F6F1E6', LW, r=6)
        rect(c, x0 + 30, 520, x1 - 30, 800, '#BFE0EA' if time == 'day' else '#3E5C78', LW * .8, r=6)
        rect(c, x0 + (x1 - x0) // 2 - 50, 560, x0 + (x1 - x0) // 2 + 50, 880, '#9DC6D2' if time == 'day' else '#2F4A64', LW * .8, r=4)
        for k in range(8):
            ax = x0 + k * (x1 - x0) / 8
            poly(c, [(ax, 385), (ax + (x1 - x0) / 8, 385), (ax + (x1 - x0) / 8 + 6, 500), (ax + 6, 500)], awn if k % 2 == 0 else '#FFF6E8', LW * .6)
        rect(c, x0 + 70, 405, x1 - 70, 470, '#2E3440', LW, r=8)
        label(c, name, (x0 + x1) / 2, 452, fit_size(name, 44, (x1 - x0) - 160), '#FFFFFF', align='center', skew=0)
    # Escalator in the gap between the first and second shop fronts: diagonal body, steps, handrails.
    poly(c, [(640, 890), (700, 890), (700, 332), (660, 332)], '#C9CFD3', LW)
    for k in range(9): line(c, 642 + k * 4, 880 - k * 60, 698, 880 - k * 60, 4, '#7E8A90')
    line(c, 640, 880, 700, 330, 8, '#3A4A55')
    # Planters and a bench in the foreground band.
    for px in (110, 1810): plant(c, px, 960, 1.15)
    rect(c, 1520, 900, 1760, 930, '#8B674A', LW, r=6); rect(c, 1520, 930, 1760, 1000, '#6F5240', LW * .7, r=4)
    line(c, 1540, 1000, 1540, 1030, 10); line(c, 1740, 1000, 1740, 1030, 10)
    # Polished tiled floor with perspective seams and a soft reflection band.
    c.drawRect(skia.Rect(-900, 890, W + 900, H + 600), fp('#DAD3C4' if time == 'day' else '#58566A'))
    for x in range(-700, 2700, 240): c.drawLine(960, 890, x, H + 400, ink(2.5, '#B6AE9C'))
    for y in (960, 1050, 1160): c.drawLine(-900, y, W + 900, y, ink(2, '#B6AE9C'))
    c.drawRect(skia.Rect(-900, 892, W + 900, 940), fp('#FFFFFF', 60, blur=10))
    return dict(floor=1030, ambient=AMBIENT[time], lights=[('pool', 960, 560, 1300, .3)], bulbs=[(300, 120, 300, '#FFF4D1', 40), (960, 120, 340, '#FFF4D1', 45), (1620, 120, 300, '#FFF4D1', 40)], spots=[(500, 1030), (960, 1030), (1450, 1030)])


def set_restaurant(c, o):
    """V13.5: restaurant interior: warm wall with wainscot, framed pictures, pendant lamps, open-kitchen pass with a bell, menu board, set tables with chairs, wood floor.
    Optional o['sign'] = short board word (default MENU)."""
    time = o.get('time', 'day')
    c.drawRect(skia.Rect(-900, -700, W + 900, 900), fp('#C9946B' if time == 'day' else '#6B4A3F'))
    c.drawRect(skia.Rect(-900, 560, W + 900, 900), fp('#7C4B33'))   # wainscot
    for x in range(-100, 2100, 140): line(c, x, 560, x, 900, 4, '#5E3724')
    line(c, -900, 560, W + 900, 560, 9, '#4A2C1E')
    # Window with curtains on the left, framed pictures on the right.
    window(c, 90, 150, 420, 520, time, frame='#3B2416', curtains='#93222B')
    for x, y in ((1480, 150), (1700, 190)): frame_pic(c, x, y, 150, 190)
    # Open kitchen pass with counter, bell and menu board.
    rect(c, 560, 250, 1360, 520, '#2E2A30', LW, r=10); rect(c, 590, 280, 1330, 490, '#F2D7A0' if time == 'day' else '#B9965B', LW * .7, r=8)
    for x in (700, 960, 1220): line(c, x, 280, x, 330, 6, '#B8B8B8'); circ(c, x, 345, 26, '#CFCFCF', LW * .6)
    rect(c, 540, 500, 1380, 560, '#8B674A', LW, r=8); circ(c, 1280, 490, 16, '#D9B84A', LW * .6)
    rect(c, 1070, 110, 1370, 230, '#2B3A33', LW, r=10); label(c, o.get('sign', 'MENU'), 1220, 192, fit_size(o.get('sign', 'MENU'), 60, 260), '#FFF6DC', align='center', skew=0)
    # Pendant lamps.
    for x in (330, 960, 1590):
        line(c, x, -100, x, 70, 6, '#2A2A30')
        poly(c, [(x - 70, 160), (x + 70, 160), (x + 38, 70), (x - 38, 70)], '#E4B454', LW); oval(c, x - 70, 150, x + 70, 178, '#FFF2B8', LW * .7)
    # Set tables with chairs, plates and candles in the mid-ground.
    for tx in (300, 960, 1620):
        rect(c, tx - 190, 800, tx + 190, 830, '#F2ECE0', LW, r=8); line(c, tx, 830, tx, 910, 16); oval(c, tx - 80, 900, tx + 80, 925, '#3A3A40', LW * .7)
        for cx_, d in ((tx - 230, -1), (tx + 230, 1)):
            rect(c, cx_ - 40, 760, cx_ + 40, 900, '#6B3E2A', LW * .8, r=8); rect(c, cx_ - 40, 700, cx_ + 40, 770, '#6B3E2A', LW * .8, r=8)
        for k in (-120, 120): oval(c, tx + k - 40, 780, tx + k + 40, 800, '#FFFFFF', LW * .6)
        rect(c, tx - 8, 760, tx + 8, 800, '#F2D7A0', LW * .6); c.drawCircle(tx, 750, 9, fp('#FFB347'))
    # Wood-plank floor with perspective lines.
    c.drawRect(skia.Rect(-900, 900, W + 900, H + 600), fp('#8A5A3C' if time == 'day' else '#4A3328'))
    for x in range(-700, 2700, 170): c.drawLine(960, 900, x, H + 400, ink(2.5, '#5E3C28'))
    for y in (980, 1070, 1180): c.drawLine(-900, y, W + 900, y, ink(2, '#5E3C28'))
    return dict(floor=1030, ambient=AMBIENT[time], lights=[('pool', 960, 520, 1200, .32)], bulbs=[(330, 130, 260, '#FFD98A', 42), (960, 130, 300, '#FFD98A', 46), (1590, 130, 260, '#FFD98A', 42)], spots=[(500, 1030), (960, 1030), (1450, 1030)])


SETS = dict(office=set_office, home=set_home, bedroom=set_bedroom, bedroom_window=set_bedroom_window, street=set_street, skyline=set_skyline, board=set_board, table=set_table,
            classroom=set_classroom, school=set_classroom, school_exterior=set_school_exterior,
            space_station=set_space_station, space=set_space_station, orbital_station=set_space_station,
            farm=set_farm, barn=set_farm, hospital=set_hospital, clinic=set_hospital,
            supermarket=set_supermarket, grocery_store=set_supermarket,
            shopping_mall=set_shopping_mall, mall=set_shopping_mall, restaurant=set_restaurant,
            void=set_void, black=set_black, map=set_map)


# ---- project-local sets (V13.5 "set request"): <project>/sets_custom.py is loaded automatically ------------------------------
CUSTOM_SET_DESC, CUSTOM_SET_ALIASES, _LOADED_SETS = {}, {}, set()


def set_background(name, desc="", aliases=()):
    """Decorator for a project-local set:  @set_background("temple_steps", desc="...", aliases=("temple",))
    The function is fn(c, o) like the built-in sets: draw the whole 1920x1080 background (extend 900 px past every edge), return
    dict(floor=1030, ambient=AMBIENT[o.get('time','day')], lights=[...], bulbs=[...], spots=[(500,1030),(960,1030),(1450,1030)])."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name): raise ValueError(f"set name '{name}' must be lowercase snake_case")

    def deco(fn):
        if name in SETS and name not in CUSTOM_SET_DESC: raise ValueError(f"set '{name}' already exists in the engine; choose a different name or reuse it")
        SETS[name] = fn; CUSTOM_SET_DESC[name] = desc or name
        for a in aliases:
            if a in SETS and a not in CUSTOM_SET_ALIASES: raise ValueError(f"alias '{a}' is already an engine set")
            SETS[a] = fn; CUSTOM_SET_ALIASES[a] = name
        return fn
    return deco


def load_project_sets(P):
    f = os.path.join(P, "sets_custom.py")
    if not os.path.exists(f) or f in _LOADED_SETS: return
    import importlib.util
    spec = importlib.util.spec_from_file_location("project_sets_custom", f); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); _LOADED_SETS.add(f)
