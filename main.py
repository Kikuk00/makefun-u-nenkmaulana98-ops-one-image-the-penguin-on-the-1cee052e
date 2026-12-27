#!/usr/bin/env python3
"""Penguin Night Shift at the Tiny Lighthouse - procedural, stdlib only."""
import zlib, struct, math, os, random

W = H = 1024
SS = 2                      # supersample factor for smooth edges
S = W * SS
px = bytearray(S * S * 3)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else int(v)
def mix(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

def put(x, y, c, a=1.0):
    if 0 <= x < S and 0 <= y < S:
        i = (y * S + x) * 3
        if a >= 1.0:
            px[i], px[i+1], px[i+2] = clamp(c[0]), clamp(c[1]), clamp(c[2])
        else:
            px[i]   = clamp(px[i]   * (1-a) + c[0] * a)
            px[i+1] = clamp(px[i+1] * (1-a) + c[1] * a)
            px[i+2] = clamp(px[i+2] * (1-a) + c[2] * a)

def span(y, x0, x1, c, a=1.0):
    # fill every supersampled row this logical row covers (else colours halve)
    y0 = int(round(y * SS)); x0 = int(round(x0 * SS)); x1 = int(round(x1 * SS))
    x0 = max(0, x0); x1 = min(S - 1, x1)
    if x1 < x0: return
    for y in range(y0, min(S, y0 + SS)):
        if y < 0: continue
        if a >= 1.0:
            row = bytes((clamp(c[0]), clamp(c[1]), clamp(c[2]))) * (x1 - x0 + 1)
            i = (y * S + x0) * 3
            px[i:i + len(row)] = row
        else:
            for x in range(x0, x1 + 1): put(x, y, c, a)

def ellipse(cx, cy, rx, ry, c, a=1.0, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry)
    for yy in range(int((cy - R) * SS), int((cy + R) * SS) + 1):
        y = yy / SS
        for xx in range(int((cx - R) * SS), int((cx + R) * SS) + 1):
            x = xx / SS
            dx, dy = x - cx, y - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0: put(xx, yy, c, a)

def poly(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS; nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i+1], c, a)

def line(x1, y1, x2, y2, w, c, a=1.0):
    d = math.hypot(x2 - x1, y2 - y1); steps = max(2, int(d * SS))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2-x1)*t, y1 + (y2-y1)*t, w/2, w/2, c, a)

def rrect(x0, y0, x1, y1, r, c, a=1.0):
    poly([(x0+r,y0),(x1-r,y0),(x1,y0+r),(x1,y1-r),(x1-r,y1),(x0+r,y1),(x0,y1-r),(x0,y0+r)], c, a)
    for cx, cy in [(x0+r,y0+r),(x1-r,y0+r),(x0+r,y1-r),(x1-r,y1-r)]:
        ellipse(cx, cy, r, r, c, a)

def arc(cx, cy, rx, ry, a0, a1, w, c, alpha=1.0):
    steps = 90
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev: line(prev[0], prev[1], p[0], p[1], w, c, alpha)
        prev = p

# ---------- sky ----------
top, mid, hor = (10,16,52), (24,42,96), (46,92,128)
for y in range(H):
    t = y / 700.0
    c = mix(top, mid, t*1.6) if t < 0.62 else mix(mid, hor, (t-0.62)/0.38)
    if y > 700: c = mix((18,58,96), (8,28,62), (y-700)/324)
    for yy in range(y*SS, (y+1)*SS):
        row = bytes((clamp(c[0]), clamp(c[1]), clamp(c[2]))) * S
        px[yy*S*3:(yy+1)*S*3] = row

rng = random.Random(7)
for _ in range(240):
    x, y = rng.uniform(8, 1016), rng.uniform(8, 640)
    r = rng.choice([1.2, 1.6, 2.2, 3.0]); b = rng.uniform(0.35, 1.0)
    ellipse(x, y, r, r, (255,246,214), b)
    if r > 2.5:
        line(x-9, y, x+9, y, 1.6, (255,246,214), 0.35)
        line(x, y-9, x, y+9, 1.6, (255,246,214), 0.35)

# moon (crescent, sleepy)
ellipse(102, 112, 54, 54, (255,238,190))
ellipse(102, 112, 54, 54, (255,246,214), 0.25)
ellipse(130, 98, 47, 47, (14,24,66))
ellipse(82, 122, 6, 4, (70,60,40))           # closed eye
arc(76, 138, 14, 9, 0.2, 2.6, 3.5, (90,72,44))
ellipse(66, 146, 11, 7, (255,170,150), 0.55)

# ---------- sea ----------
for i in range(46):
    y = 712 + i * 7 + rng.uniform(-2, 2)
    x = rng.uniform(-40, 900); ln = rng.uniform(50, 190)
    arc(x + ln/2, y, ln/2, 7, math.pi*1.08, math.pi*1.92, 3.2, (120,190,220), rng.uniform(0.14, 0.4))

# ---------- light beam (behind boats, over sea) ----------
poly([(560,268),(1024,398),(1024,690),(560,318)], (255,190,90), 0.30)
poly([(560,282),(1024,470),(1024,620),(560,306)], (255,210,120), 0.32)
poly([(560,292),(1024,520),(1024,575),(560,300)], (255,238,180), 0.30)
# sparkle path on water
for i in range(60):
    t = rng.random(); x = 600 + t*400; y = 720 + t*250 + rng.uniform(-16,16)
    ln = 14 + t*70
    line(x-ln/2, y, x+ln/2, y, 3.5, (255,220,140), rng.uniform(0.25,0.7))

# ---------- rock island ----------
poly([(150,1024),(205,845),(300,760),(470,735),(610,790),(665,900),(690,1024)], (38,48,74))
poly([(205,845),(300,760),(470,735),(610,790),(560,860),(330,880),(240,905)], (58,72,102))
poly([(300,760),(470,735),(610,790),(520,812),(360,806)], (235,242,250))   # snow cap
for (x,y,rx,ry) in [(280,900,70,26),(520,930,90,30),(390,965,110,34)]:
    ellipse(x,y,rx,ry,(28,38,62),0.6)
arc(430, 880, 300, 60, 0.15, math.pi-0.15, 7, (200,230,245), 0.5)          # foam

# ---------- lighthouse tower (tiny!) ----------
# tapered body with stripes, clipped by trapezoid spans
def tower_x(y):
    t = (y - 350) / 430.0
    return 385 - 34*t, 525 + 34*t
stripes = [(252,246,232),(228,72,66)]
for y in range(350, 782):
    x0, x1 = tower_x(y)
    band = int((y - 350) // 72) % 2
    c = stripes[band]
    shade = 0.82 + 0.18 * 0  # flat; shading added below
    span(y, x0, x1, c)
# side shading + warm rim from lamp
for y in range(350, 782, 2):
    x0, x1 = tower_x(y)
    span(y, x0, x0+26, (30,30,60), 0.28)
    span(y, x1-20, x1, (255,190,110), 0.30)
# door + windows
rrect(425, 668, 485, 782, 26, (84,48,36))
ellipse(455, 690, 30, 30, (84,48,36))
ellipse(468, 728, 5, 5, (255,205,110))
for (wx, wy) in [(438,470),(452,590)]:
    rrect(wx, wy, wx+38, wy+52, 16, (60,40,50))
    rrect(wx+6, wy+6, wx+32, wy+46, 12, (255,196,96))
    line(wx+19, wy+6, wx+19, wy+46, 4, (60,40,50))
    ellipse(wx+19, wy+26, 34, 34, (255,200,110), 0.18)

# gallery platform + railing
rrect(318, 330, 592, 356, 10, (44,52,84))
rrect(318, 330, 592, 342, 8, (240,246,252))
for x in range(330, 586, 32):
    line(x, 330, x, 296, 5, (30,38,66))
line(322, 298, 588, 298, 6, (30,38,66))

# ---------- lamp room ----------
ellipse(512, 268, 150, 130, (255,205,110), 0.20)      # halo
ellipse(512, 268, 95, 85, (255,220,140), 0.25)
rrect(448, 214, 576, 332, 12, (52,44,66))
rrect(460, 226, 564, 320, 10, (255,214,120))
rrect(460, 226, 564, 320, 10, (255,236,180), 0.55)
ellipse(512, 272, 34, 44, (255,248,214))              # lamp bulb
ellipse(512, 272, 20, 30, (255,255,240))
line(512, 226, 512, 320, 7, (52,44,66))
line(460, 272, 564, 272, 6, (52,44,66))
poly([(432,220),(512,140),(592,220)], (196,52,58))    # roof
poly([(512,140),(592,220),(540,220)], (160,38,48))
ellipse(512, 140, 12, 12, (255,205,110))
for x in range(452, 580, 24):                          # icicles
    poly([(x,220),(x+9,220),(x+4,244)], (220,240,252), 0.9)

# ---------- THE PENGUIN (bigger than the lamp room - the gag) ----------
# feet on gallery
ellipse(300, 338, 34, 13, (244,150,52))
ellipse(392, 338, 34, 13, (244,150,52))
# body, leaning toward lamp
ellipse(345, 238, 108, 124, (26,34,62), 1.0, rot=-0.10)
ellipse(322, 220, 78, 104, (52,68,112), 0.55, rot=-0.10)   # moonlit back
ellipse(368, 284, 50, 72, (250,246,236), 1.0, rot=-0.08)   # belly (narrow: dark sides show)
ellipse(382, 304, 32, 48, (255,240,214), 0.85, rot=-0.08)  # warm belly glow
# face patch: two white eye patches on a dark head (penguin, not owl)
ellipse(372, 172, 54, 50, (250,246,236))
ellipse(336, 156, 27, 32, (250,246,236))
ellipse(408, 156, 27, 32, (250,246,236))
ellipse(372, 128, 40, 20, (26,34,62))                      # dark crown between patches
# sleepy eyes: heavy lids, tiny peek
ellipse(346, 162, 13, 14, (26,28,44))
ellipse(400, 162, 13, 14, (26,28,44))
ellipse(350, 157, 4, 4, (255,255,255))
ellipse(404, 157, 4, 4, (255,255,255))
poly([(330,140),(362,146),(362,164),(330,158)], (250,246,236))   # lids
poly([(384,146),(416,140),(416,158),(384,164)], (250,246,236))
arc(346, 158, 16, 10, math.pi*1.05, math.pi*1.95, 5, (34,42,70))
arc(400, 158, 16, 10, math.pi*1.05, math.pi*1.95, 5, (34,42,70))
# rosy cheeks + beak (small yawn)
ellipse(318, 196, 17, 11, (255,158,146), 0.75)
ellipse(428, 196, 17, 11, (255,158,146), 0.75)
poly([(356,182),(392,182),(374,206)], (244,150,52))
ellipse(374, 200, 11, 13, (150,60,50))               # yawn mouth
ellipse(374, 206, 7, 6, (230,120,120))
# nightcap drooping left with pompom
poly([(318,128),(430,118),(398,74),(300,66),(238,96),(212,150)], (64,110,190))
poly([(300,66),(398,74),(430,118),(360,112)], (84,134,214))
rrect(306, 112, 438, 142, 14, (240,246,252))
for x in range(322, 430, 26):
    ellipse(x, 127, 7, 7, (255,214,120))
line(238, 96, 206, 158, 30, (64,110,190))
ellipse(202, 172, 24, 24, (250,246,236))
ellipse(202, 172, 24, 24, (255,214,150), 0.3)
# scarf: wrap + trailing tail in the wind
rrect(292, 214, 452, 248, 17, (214,64,64))
for x in range(312, 445, 34):
    line(x, 216, x-6, 246, 10, (245,240,228), 0.85)
poly([(300,240),(210,268),(150,250),(196,300),(292,282)], (196,52,58))
poly([(210,268),(150,250),(196,300)], (214,64,64))
for i in range(4):
    line(158+i*12, 256+i*11, 140+i*12, 282+i*11, 5, (245,240,228))
# right flipper cranking the lamp (duty!)
ellipse(452, 286, 58, 24, (34,42,70), 1.0, rot=0.5)
ellipse(498, 314, 20, 16, (34,42,70))
# crank wheel on lamp room side
arc(492, 318, 26, 26, 0, math.pi*2, 8, (120,80,50))
line(492, 318, 516, 300, 8, (120,80,50))
ellipse(518, 298, 10, 10, (244,150,52))
# left flipper holding cocoa mug
ellipse(262, 300, 52, 23, (34,42,70), 1.0, rot=-0.55)
rrect(196, 296, 252, 348, 10, (52,150,160))
rrect(196, 296, 252, 312, 8, (110,205,210))
ellipse(224, 302, 24, 8, (120,72,44))
arc(256, 322, 16, 15, -1.2, 1.2, 8, (52,150,160))
ellipse(224, 330, 13, 11, (250,246,236))             # heart-ish dot
for sx in (210, 232):                                 # steam curls
    arc(sx, 272, 10, 20, math.pi*0.1, math.pi*1.5, 5, (235,244,252), 0.8)

# alarm clock hanging from railing (night shift!)
line(560, 298, 560, 356, 4, (200,210,225))
ellipse(560, 392, 38, 38, (214,64,64))
ellipse(560, 392, 30, 30, (250,246,236))
line(560, 392, 560, 372, 5, (40,44,66))
line(560, 392, 576, 400, 5, (40,44,66))
ellipse(532, 360, 13, 10, (255,205,110))
ellipse(588, 360, 13, 10, (255,205,110))

# ---------- sleepy boats ----------
def boat(cx, cy, s, hull, sail):
    # hull
    poly([(cx-95*s,cy),(cx+95*s,cy),(cx+62*s,cy+46*s),(cx-58*s,cy+46*s)], hull)
    poly([(cx-95*s,cy),(cx+95*s,cy),(cx+86*s,cy+16*s),(cx-86*s,cy+16*s)], mix(hull,(255,255,255),0.25))
    ellipse(cx, cy+52*s, 78*s, 10*s, (10,30,58), 0.55)
    # mast + droopy sail
    line(cx, cy, cx, cy-150*s, 8*s, (96,64,44))
    poly([(cx+6*s,cy-146*s),(cx+6*s,cy-14*s),(cx+76*s,cy-14*s)], sail)
    poly([(cx-6*s,cy-132*s),(cx-6*s,cy-14*s),(cx-62*s,cy-14*s)], mix(sail,(40,50,90),0.22))
    # sleepy closed eye on sail + smile
    arc(cx+34*s, cy-72*s, 17*s, 11*s, math.pi*0.08, math.pi*0.92, 5*s, (70,60,80))
    arc(cx+34*s, cy-40*s, 13*s, 9*s, math.pi*0.15, math.pi*0.85, 4*s, (70,60,80))
    ellipse(cx+14*s, cy-52*s, 9*s, 6*s, (255,158,146), 0.7)
    ellipse(cx+56*s, cy-52*s, 9*s, 6*s, (255,158,146), 0.7)
    # nightcap on mast top
    poly([(cx-16*s,cy-146*s),(cx+18*s,cy-146*s),(cx+34*s,cy-178*s),(cx+52*s,cy-160*s)], (64,110,190))
    ellipse(cx+54*s, cy-158*s, 10*s, 10*s, (250,246,236))
    # warm lantern at stern
    line(cx-84*s, cy-2*s, cx-84*s, cy-40*s, 5*s, (96,64,44))
    ellipse(cx-84*s, cy-50*s, 26*s, 26*s, (255,205,110), 0.28)
    rrect(cx-94*s, cy-62*s, cx-74*s, cy-38*s, 5*s, (70,52,44))
    ellipse(cx-84*s, cy-50*s, 7*s, 9*s, (255,224,150))
    # portholes
    for dx in (-38, 0, 38):
        ellipse(cx+dx*s, cy+26*s, 8*s, 8*s, (255,214,130))

boat(790, 800, 1.0, (150,72,58), (250,240,220))
boat(952, 905, 0.72, (58,110,140), (240,232,214))
boat(648, 918, 0.55, (120,90,150), (250,240,220))

# foreground waves + foam dots
for i in range(26):
    y = 880 + rng.uniform(0, 130); x = rng.uniform(0, 980); ln = rng.uniform(60, 170)
    arc(x+ln/2, y, ln/2, 9, math.pi*1.1, math.pi*1.9, 4, (150,205,230), rng.uniform(0.2,0.5))
# vignette
for y in range(0, H, 4):
    for x in range(0, W, 4):
        d = math.hypot(x-512, y-500) / 720.0
        if d > 0.72:
            a = min(0.34, (d-0.72)*0.9)
            for yy in range(y*SS, min(S,(y+4)*SS)):
                for xx in range(x*SS, min(S,(x+4)*SS)):
                    put(xx, yy, (4,8,28), a)

# ---------- downsample + write PNG ----------
out = bytearray(W * H * 3)
for y in range(H):
    for x in range(W):
        r = g = b = 0
        for dy in range(SS):
            base = ((y*SS+dy) * S + x*SS) * 3
            for dx in range(SS):
                i = base + dx*3
                r += px[i]; g += px[i+1]; b += px[i+2]
        o = (y*W+x)*3; n = SS*SS
        out[o], out[o+1], out[o+2] = r//n, g//n, b//n

raw = bytearray()
for y in range(H):
    raw.append(0); raw += out[y*W*3:(y+1)*W*3]
def chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f: f.write(png)
print("wrote", len(png), "bytes")
