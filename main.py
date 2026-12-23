#!/usr/bin/env python3
"""A Cat Secretly Running a Christmas Bakery — original flat-vector picture.
Stdlib only. Deterministic. Writes /output/entry.png (1024x1024)."""
import math, os, random, struct, zlib

SS = 2
W = H = 1024
PW, PH = W * SS, H * SS
buf = bytearray(PW * PH * 3)
rng = random.Random(20261223)

def C(hexs):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16))

def span(y, x0, x1, col, a=255):
    if y < 0 or y >= PH: return
    x0 = max(0, x0); x1 = min(PW - 1, x1)
    if x1 < x0: return
    i = (y * PW + x0) * 3
    n = x1 - x0 + 1
    if a == 255:
        buf[i:i + n * 3] = bytes(col) * n
    else:
        ia = 255 - a
        for k in range(n):
            j = i + k * 3
            buf[j] = (col[0] * a + buf[j] * ia) // 255
            buf[j+1] = (col[1] * a + buf[j+1] * ia) // 255
            buf[j+2] = (col[2] * a + buf[j+2] * ia) // 255

def rect(x, y, w, h, col, a=255):
    for yy in range(int(y*SS), int((y+h)*SS)):
        span(yy, int(x*SS), int((x+w)*SS)-1, col, a)

def rrect(x, y, w, h, r, col, a=255):
    for yy in range(int(y*SS), int((y+h)*SS)):
        cy = yy / SS
        dy = max(y + r - cy, cy - (y + h - r), 0)
        dx = r - math.sqrt(max(0, r*r - dy*dy)) if dy else 0
        span(yy, int((x+dx)*SS), int((x+w-dx)*SS)-1, col, a)

def ellipse(cx, cy, rx, ry, col, a=255):
    for yy in range(int((cy-ry)*SS), int((cy+ry)*SS)+1):
        t = ((yy/SS) - cy) / ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1 - t*t)
        span(yy, int((cx-dx)*SS), int((cx+dx)*SS), col, a)

def circle(cx, cy, r, col, a=255):
    ellipse(cx, cy, r, r, col, a)

def ring(cx, cy, rx, ry, thick, col, a=255):
    for yy in range(int((cy-ry)*SS), int((cy+ry)*SS)+1):
        t = ((yy/SS) - cy) / ry
        if abs(t) > 1: continue
        dx = rx * math.sqrt(1 - t*t)
        irx, iry = rx - thick, ry - thick
        ti = ((yy/SS) - cy) / iry if iry > 0 else 2
        if abs(ti) < 1:
            dxi = irx * math.sqrt(1 - ti*ti)
            span(yy, int((cx-dx)*SS), int((cx-dxi)*SS), col, a)
            span(yy, int((cx+dxi)*SS), int((cx+dx)*SS), col, a)
        else:
            span(yy, int((cx-dx)*SS), int((cx+dx)*SS), col, a)

def poly(pts, col, a=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)*SS), int(max(ys)*SS)+1):
        cy = yy / SS
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
            if (y1 <= cy < y2) or (y2 <= cy < y1):
                xs.append(x1 + (cy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            span(yy, int(xs[i]*SS), int(xs[i+1]*SS), col, a)

def capsule(x1, y1, x2, y2, r, col, a=255):
    lo_x, hi_x = min(x1, x2)-r, max(x1, x2)+r
    lo_y, hi_y = min(y1, y2)-r, max(y1, y2)+r
    dx, dy = x2-x1, y2-y1
    L2 = dx*dx + dy*dy or 1
    for yy in range(int(lo_y*SS), int(hi_y*SS)+1):
        cy = yy / SS
        # x-range of capsule at this y: sample via projection bounds
        xa = xb = None
        xx = lo_x
        # scan in 1px steps at design resolution, fill spans
        run = None
        xi = int(lo_x)
        while xi <= int(hi_x)+1:
            inside = False
            if xi <= int(hi_x):
                t = max(0, min(1, ((xi-x1)*dx + (cy-y1)*dy) / L2))
                px, py = x1 + t*dx, y1 + t*dy
                inside = (xi-px)**2 + (cy-py)**2 <= r*r
            if inside and run is None: run = xi
            if not inside and run is not None:
                span(yy, run*SS, xi*SS-1, col, a); run = None
            xi += 1

def arc(cx, cy, rx, ry, a0, a1, r, col, a=255):
    steps = max(8, int(abs(a1-a0) * 40))
    prev = None
    for i in range(steps+1):
        t = a0 + (a1-a0) * i / steps
        p = (cx + rx*math.cos(t), cy + ry*math.sin(t))
        if prev: capsule(prev[0], prev[1], p[0], p[1], r, col, a)
        prev = p

def bez(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n+1):
        t = i/n; u = 1-t
        pts.append((u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
                    u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1]))
    return pts

def curve(pts, r, col, a=255):
    for i in range(len(pts)-1):
        capsule(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], r, col, a)

# ---------- background ----------
top, bot = C('#1b4636'), C('#2e6349')
for yy in range(PH):
    t = yy / PH
    base = tuple(int(top[i] + (bot[i]-top[i])*t) for i in range(3))
    span(yy, 0, PW-1, base)
# warm radial glow centre
for yy in range(0, PH, 2):
    cy = yy/SS
    for xx in range(0, PW, 2):
        cx = xx/SS
        d2 = ((cx-512)/640)**2 + ((cy-450)/560)**2
        if d2 < 1:
            f = (1-d2)**1.6 * 0.42
            i = (yy*PW+xx)*3
            for k, warm in enumerate((255, 196, 110)):
                v = int(buf[i+k]*(1-f) + warm*f)
                buf[i+k] = v; buf[i+3+k] = v
                j = i + PW*3
                if j+k < len(buf): buf[j+k] = v; buf[j+3+k] = v
# floor
rect(0, 884, 1024, 140, C('#5d3a22'))
for i in range(9):
    rect(0, 884+i*16, 1024, 2, C('#4a2d19'))
for i in range(12):
    rect(i*92+30, 884, 2, 140, C('#54341e'))

# ---------- string lights ----------
bulb_cols = [C('#e84a3c'), C('#f6c453'), C('#57b06a'), C('#f2e3c6')]
for swag, (x0, x1, sag) in enumerate([( -20, 520, 96), (500, 1044, 96)]):
    pts = bez((x0, 18), (x0+(x1-x0)*0.3, 18+sag), (x0+(x1-x0)*0.7, 18+sag), (x1, 18), 40)
    curve(pts, 2.2, C('#12291f'))
    for i in range(1, 10):
        bx, by = pts[i*4]
        col = bulb_cols[(i+swag) % 4]
        circle(bx, by+13, 17, col, 60)
        rect(bx-3, by, 6, 7, C('#2b2b2b'))
        circle(bx, by+15, 8.5, col)
        circle(bx-2.5, by+12, 2.6, C('#ffffff'), 200)

# ---------- clock (just past midnight) ----------
circle(150, 168, 56, C('#7a4a28')); circle(150, 168, 47, C('#f6ecd4'))
for k in range(12):
    t = k*math.pi/6
    capsule(150+38*math.sin(t), 168-38*math.cos(t), 150+43*math.sin(t), 168-43*math.cos(t), 2.4, C('#7a4a28'))
capsule(150, 168, 150, 134, 4.5, C('#33302a'))
capsule(150, 168, 163, 141, 3.2, C('#33302a'))
circle(150, 168, 5, C('#c0392b'))

# ---------- brick oven (left) ----------
rrect(38, 322, 268, 448, 90, C('#8a4632'))
rrect(38, 322, 268, 448, 90, C('#000000'), 0)
for row in range(11):
    y = 356 + row*38
    rect(44, y, 256, 3, C('#743a29'))
    for bx in range(4):
        rect(70+bx*62+(30 if row % 2 else 0), y-36, 3, 36, C('#743a29'))
# arch opening
poly(bez((92, 690), (92, 500), (130, 452), (172, 452), 16) +
     bez((172, 452), (214, 452), (252, 500), (252, 690), 16)[1:], C('#2a140c'))
ellipse(172, 652, 58, 34, C('#e86a1e'), 160)
ellipse(172, 656, 42, 26, C('#f59b23'), 180)
for fx, fh, fc in [(138, 74, '#f2762e'), (172, 104, '#f59b23'), (206, 80, '#f2762e'),
                   (155, 58, '#ffc53d'), (190, 66, '#ffc53d')]:
    poly(bez((fx-17, 682), (fx-14, 682-fh*0.6), (fx+4, 682-fh*0.8), (fx+3, 682-fh), 12) +
         bez((fx+3, 682-fh), (fx+16, 682-fh*0.62), (fx+17, 682-fh*0.3), (fx+17, 682), 12)[1:], C(fc))
capsule(118, 688, 196, 672, 9, C('#4a2d19'))
capsule(226, 688, 150, 670, 9, C('#5d3a22'))
rect(84, 690, 176, 12, C('#3a3a3a'))
for gx in range(7):
    rect(96+gx*24, 664, 4, 30, C('#2b2b2b'))
# mantel + candles + jars
rrect(26, 306, 292, 22, 8, C('#6b3f24'))
for cx_ in (76, 268):
    rect(cx_-9, 262, 18, 44, C('#f2e3c6'))
    ellipse(cx_, 250, 6, 12, C('#ffc53d')); ellipse(cx_, 254, 3, 7, C('#fff3c4'))
    circle(cx_, 252, 22, C('#ffc53d'), 55)
rrect(128, 252, 34, 54, 8, C('#b7d3c8')); rect(128, 244, 34, 12,  C('#8a4632'))
rrect(182, 262, 30, 44, 8, C('#e8b4b8')); rect(182, 254, 30, 12, C('#8a4632'))
# garland on mantel
curve(bez((34, 332), (110, 366), (234, 366), (310, 332), 24), 7, C('#2f6b3e'))
for i in range(9):
    gx = 52 + i*30; gy = 340 + 16*math.sin(i/8*math.pi)
    circle(gx, gy, 5, C('#d93a2b'))

# ---------- snowy window (right) ----------
rrect(726, 168, 248, 372, 100, C('#f2e3c6'))
rrect(742, 184, 216, 340, 88, C('#16283f'))
circle(902, 248, 30, C('#f6ecd4')); circle(890, 240, 26, C('#16283f'))
for _ in range(46):
    sx, sy = rng.uniform(756, 944), rng.uniform(200, 470)
    circle(sx, sy, rng.uniform(2, 4.5), C('#ffffff'), 220)
ellipse(806, 548, 64, 40, C('#e9f1f4')); ellipse(906, 552, 52, 36, C('#dfe9ee'))
for tx, ts in [(786, 1.0), (922, 0.8)]:
    for lv in range(3):
        wdt = (44-lv*11)*ts
        poly([(tx-wdt, 512-lv*34*ts), (tx+wdt, 512-lv*34*ts), (tx, 512-(lv+1)*40*ts)], C('#1e4d38'))
rect(842, 184, 14, 340, C('#f2e3c6'))
rect(742, 344, 216, 14, C('#f2e3c6'))
rrect(714, 528, 272, 24, 8, C('#e6d7b8'))
# wreath on window
ring(850, 272, 52, 52, 20, C('#2f6b3e'))
for k in range(14):
    t = k/14*2*math.pi
    circle(850+44*math.cos(t), 272+44*math.sin(t), 7, C('#3c7f4c'))
    if k % 2 == 0:
        circle(850+52*math.cos(t+0.2), 272+52*math.sin(t+0.2), 5, C('#d93a2b'))
poly([(850, 326), (822, 308), (826, 338)], C('#c0392b'))
poly([(850, 326), (878, 308), (874, 338)], C('#c0392b'))
circle(850, 326, 8, C('#a93226'))
# shelf under window: mince pies + jar
rrect(730, 586, 240, 16, 6, C('#6b3f24'))
for px in (768, 824, 880):
    ellipse(px, 578, 24, 12, C('#b06a35')); ellipse(px, 573, 19, 9, C('#d99a55'))
    capsule(px-10, 571, px+10, 571, 2.6, C('#8a4f24'))
rrect(922, 532, 36, 54, 9, C('#f2c14e')); rect(922, 524, 36, 12, C('#8a4632'))

# ---------- cat body (behind counter) ----------
orange, orange_d, cream = C('#e8873a'), C('#c96a28'), C('#fbe8cf')
ellipse(512, 700, 168, 190, orange)
# neckerchief
poly([(468, 542), (556, 542), (512, 606)], C('#c0392b'))
circle(512, 556, 13, C('#a93226'))
# apron
poly([(428, 586), (596, 586), (628, 790), (396, 790)], C('#f6ecd4'))
poly([(428, 586), (596, 586), (604, 640), (420, 640)], C('#e8d9ba'))
# apron buttons + holly sprig
circle(512, 662, 7, C('#c0392b')); circle(512, 692, 7, C('#c0392b'))
ellipse(492, 648, 15, 8, C('#2f6b3e')); ellipse(532, 648, 15, 8, C('#3c7f4c'))
# left arm to bowl
capsule(404, 610, 322, 668, 34, orange)
for sx, sy in [(372, 626), (348, 644)]:
    capsule(sx-8, sy-14, sx+10, sy+12, 6, orange_d)
# right arm raised, caught
capsule(622, 606, 706, 512, 34, orange)
capsule(664, 556, 690, 574, 6, orange_d)
# raised paw with pads
ellipse(724, 478, 40, 46, orange)
ellipse(724, 492, 17, 14, C('#f2a7a7'))
for tx, ty in [(696, 452), (716, 440), (738, 442), (754, 456)]:
    ellipse(tx, ty, 9, 12, C('#f2a7a7'))

# ---------- cat head ----------
# ears
poly([(392, 330), (372, 208), (478, 272)], orange)
poly([(632, 330), (652, 208), (546, 272)], orange)
poly([(400, 306), (390, 238), (452, 278)], C('#f2a7a7'))
poly([(624, 306), (634, 238), (572, 278)], C('#f2a7a7'))
ellipse(512, 408, 172, 148, orange)
# cheek fluff
poly([(348, 440), (316, 486), (360, 500)], orange)
poly([(676, 440), (708, 486), (664, 500)], orange)
# forehead stripes
for sx in (472, 512, 552):
    capsule(sx, 278, sx, 318, 7, orange_d)
capsule(388, 380, 424, 392, 6, orange_d)
capsule(636, 380, 600, 392, 6, orange_d)
# muzzle
ellipse(512, 478, 92, 58, cream)
ellipse(512, 452, 56, 36, cream)
# eyes wide, looking at viewer
for ex in (448, 576):
    ellipse(ex, 402, 37, 44, C('#ffffff'))
    ellipse(ex, 406, 25, 34, C('#3f7a3a'))
    ellipse(ex, 408, 13, 24, C('#1c1c1c'))
    circle(ex-9, 388, 8, C('#ffffff'))
    circle(ex+10, 424, 4, C('#ffffff'))
    arc(ex, 398, 40, 47, math.pi*1.08, math.pi*1.92, 5, orange_d)
# brows raised (caught!)
arc(448, 344, 34, 18, math.pi*1.15, math.pi*1.85, 5, orange_d)
arc(576, 344, 34, 18, math.pi*1.15, math.pi*1.85, 5, orange_d)
# nose + small o mouth
poly([(494, 452), (530, 452), (512, 472)], C('#e2607a'))
ellipse(512, 496, 13, 16, C('#7a2e35'))
ellipse(512, 503, 8, 8, C('#e2607a'))
# blush + whiskers
ellipse(404, 466, 24, 13, C('#f0a35e'))
ellipse(620, 466, 24, 13, C('#f0a35e'))
for wy, tilt in [(452, -8), (472, 2), (492, 12)]:
    capsule(428, wy, 330, wy+tilt, 3, C('#ffffff'), 230)
    capsule(596, wy, 694, wy+tilt, 3, C('#ffffff'), 230)
# flour dab on cheek + nose (been baking!)
circle(588, 448, 11, C('#ffffff'), 215)
circle(430, 500, 8, C('#ffffff'), 200)

# ---------- chef hat ----------
for hx, hy, hr in [(430, 238, 52), (512, 208, 62), (594, 238, 52), (470, 222, 54), (554, 222, 54)]:
    circle(hx, hy, hr, C('#fdfaf2'))
ellipse(512, 262, 128, 34, C('#f3ead6'))
rrect(398, 252, 228, 52, 16, C('#fdfaf2'))
rect(398, 292, 228, 12, C('#e8d9ba'))
for hx in (448, 512, 576):
    capsule(hx, 262, hx, 292, 3, C('#e0d0ae'))
# holly on hat
ellipse(616, 262, 20, 10, C('#2f6b3e')); ellipse(640, 276, 18, 9, C('#3c7f4c'))
for bx, by in [(622, 282), (636, 290), (614, 294)]:
    circle(bx, by, 7, C('#d93a2b'))

# ---------- counter ----------
rrect(84, 730, 856, 46, 12, C('#9a6538'))
rect(84, 730, 856, 10, C('#b57e47'))
rrect(116, 776, 792, 214, 10, C('#6b3f24'))
for px in (176, 330, 640, 794):
    rrect(px, 806, 118, 140, 8, C('#5d3520'))
    rrect(px+10, 816, 98, 120, 6, C('#65401f'))
# garland swag across counter front
curve(bez((130, 788), (330, 846), (694, 846), (894, 788), 32), 9, C('#2f6b3e'))
for i in range(15):
    gx = 156 + i*51
    gy = 796 + 34*math.sin(i/14*math.pi)
    circle(gx, gy, 6, C('#d93a2b') if i % 2 else C('#f6c453'))

# ---------- on the counter ----------
# mixing bowl left + spoon + paw
capsule(330, 634, 288, 706, 9, C('#8a5a33'))
poly(bez((196, 688), (210, 762), (390, 762), (404, 688), 20), C('#2e7d74'))
ellipse(300, 688, 104, 26, C('#359488'))
ellipse(300, 686, 88, 20, C('#f6e3b8'))
for bx, by, br in [(258, 682, 13), (316, 690, 10), (348, 680, 8)]:
    circle(bx, by, br, C('#eed9a8'))
ellipse(316, 664, 36, 28, orange)  # paw gripping spoon
for tx in (292, 312, 332):
    capsule(tx, 646, tx, 668, 3, orange_d)
# rolling pin
capsule(150, 716, 268, 706, 15, C('#d9a05b'))
capsule(128, 718, 152, 716, 7, C('#8a5a33'))
capsule(266, 706, 290, 704, 7, C('#8a5a33'))
# flour dust + pawprints on counter top
for fx, fy, fr in [(440, 748, 46), (560, 756, 38), (150, 752, 34)]:
    ellipse(fx, fy, fr, 10, C('#ffffff'), 190)
def pawprint(cx, cy, s, col, a=255):
    ellipse(cx, cy, 11*s, 9*s, col, a)
    for tx, ty in [(-13, -11), (-4, -15), (5, -15), (13, -11)]:
        ellipse(cx+tx*s, cy+ty*s, 4.4*s, 5.6*s, col, a)
pawprint(452, 746, 1.0, C('#ffffff'), 235)
pawprint(540, 758, 0.9, C('#ffffff'), 220)
# tray of mince pies centre-right
ellipse(642, 736, 86, 18, C('#8a8f94')); ellipse(642, 732, 86, 18, C('#b9bec4'))
for px, py in [(592, 716), (642, 708), (692, 716), (618, 728), (668, 728)]:
    ellipse(px, py, 27, 15, C('#b06a35')); ellipse(px, py-4, 22, 11, C('#d99a55'))
    capsule(px-11, py-6, px+11, py-6, 3, C('#8a4f24'))
    circle(px, py-9, 4, C('#ffffff'), 220)
# gingerbread house right
rrect(764, 632, 140, 104, 6, C('#a05a2c'))
poly([(748, 640), (834, 566), (920, 640)], C('#8a4a24'))
poly([(748, 640), (834, 566), (920, 640), (904, 640), (834, 582), (764, 640)], C('#fdfaf2'))
for gx, gy in [(800, 612), (834, 596), (868, 612)]:
    circle(gx, gy, 8, C('#d93a2b')); circle(gx, gy, 3.5, C('#ffffff'))
rrect(812, 676, 44, 60, 18, C('#6b3f24'))
circle(846, 708, 4, C('#f6c453'))
for wx in (782, 872):
    rrect(wx, 664, 26, 30, 5, C('#ffd98a'))
    rect(wx+11, 664, 4, 30, C('#8a4a24')); rect(wx, 677, 26, 4, C('#8a4a24'))
curve(bez((764, 736), (810, 722), (858, 750), (904, 736), 16), 5, C('#fdfaf2'))
# gingerbread man leaning on house
circle(742, 690, 17, C('#b06a35'))
capsule(742, 704, 742, 736, 13, C('#b06a35'))
capsule(716, 714, 768, 714, 8, C('#b06a35'))
circle(736, 686, 3, C('#ffffff')); circle(748, 686, 3, C('#ffffff'))
arc(742, 692, 7, 6, 0.2, math.pi-0.2, 2.4, C('#ffffff'))
circle(742, 714, 4, C('#d93a2b')); circle(742, 726, 4, C('#57b06a'))
# mug of cocoa + steam
rrect(428, 684, 52, 46, 9, C('#c0392b'))
arc(486, 706, 16, 15, -math.pi/2, math.pi/2, 6, C('#c0392b'))
ellipse(454, 686, 26, 8, C('#5d3a22'))
circle(446, 684, 7, C('#ffffff')); circle(464, 686, 6, C('#ffffff'))
curve(bez((454, 664), (446, 646), (462, 632), (454, 614), 16), 4, C('#ffffff'), 150)

# ---------- CLOSED sign on counter front ----------
capsule(420, 798, 466, 848, 3, C('#3a3a3a'))
capsule(604, 798, 558, 848, 3, C('#3a3a3a'))
rrect(348, 844, 328, 88, 12, C('#f2e3c6'))
FONT = {
 'C': ["01110","10001","10000","10000","10000","10001","01110"],
 'L': ["10000","10000","10000","10000","10000","10000","11111"],
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'S': ["01111","10000","10000","01110","00001","00001","11110"],
 'E': ["11111","10000","10000","11110","10000","10000","11111"],
 'D': ["11110","10001","10001","10001","10001","10001","11110"],
}
word = "CLOSED"; cell = 8; tw = len(word)*6*cell - cell
x0 = 512 - tw/2; y0 = 888 - 7*cell/2
for li, ch in enumerate(word):
    for ry, row in enumerate(FONT[ch]):
        for rx, bit in enumerate(row):
            if bit == '1':
                rect(x0 + (li*6+rx)*cell, y0 + ry*cell, cell+0.4, cell+0.4, C('#8a2b20'))

# ---------- tail curling round counter side ----------
curve(bez((676, 780), (806, 800), (856, 880), (812, 952), 24), 26, orange)
curve(bez((812, 952), (792, 984), (748, 986), (736, 958), 16), 24, orange)
for tx, ty in [(800, 856), (828, 902), (806, 946)]:
    capsule(tx-16, ty-10, tx+14, ty+12, 7, orange_d)
ellipse(738, 956, 24, 20, cream)

# ---------- flour sack + spill + paw trail ----------
poly([(66, 986), (76, 872), (196, 872), (206, 986)], C('#e8d9ba'))
rrect(70, 848, 132, 34, 12, C('#d9c69c'))
ellipse(136, 852, 52, 14, C('#ffffff'))
pawprint(136, 928, 1.7, C('#b57e47'))
ellipse(252, 984, 62, 16, C('#ffffff'), 230)
pawprint(330, 972, 1.1, C('#ffffff'), 235)
pawprint(404, 986, 1.0, C('#ffffff'), 220)
pawprint(660, 980, 1.05, C('#ffffff'), 200)

# ---------- vignette ----------
for yy in range(0, PH, 2):
    cy = yy/SS
    for xx in range(0, PW, 2):
        cx = xx/SS
        d2 = ((cx-512)/720)**2 + ((cy-512)/720)**2
        if d2 > 0.72:
            f = min(0.34, (d2-0.72)*0.55)
            i = (yy*PW+xx)*3
            for k in range(3):
                v = int(buf[i+k]*(1-f))
                buf[i+k] = v; buf[i+3+k] = v
                j = i + PW*3
                if j+k < len(buf): buf[j+k] = v; buf[j+3+k] = v

# ---------- downscale 2x + PNG encode ----------
out = bytearray(W*H*3)
for y in range(H):
    r0 = (2*y)*PW*3; r1 = (2*y+1)*PW*3; ro = y*W*3
    for x in range(W):
        i0 = r0 + 6*x; i1 = r1 + 6*x; o = ro + 3*x
        out[o]   = (buf[i0]   + buf[i0+3] + buf[i1]   + buf[i1+3]) >> 2
        out[o+1] = (buf[i0+1] + buf[i0+4] + buf[i1+1] + buf[i1+4]) >> 2
        out[o+2] = (buf[i0+2] + buf[i0+5] + buf[i1+2] + buf[i1+5]) >> 2

def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

raw = b"".join(b"\x00" + bytes(out[y*W*3:(y+1)*W*3]) for y in range(H))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(raw, 9))
       + chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", len(png), "bytes")
