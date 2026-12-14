"""Cartoon of Murray's fire-and-firefighters analogy for Turing patterns.

A rectangular grass field. Fires light up at random places and spread slowly outward; every
fire after the first is lit by an ember flying from the nearest fire already burning. Once its
flames are visible, the firefighters dash there (hose trailing from a hydrant on
the right) and sprays a ring of wet grass around it, faster than the fire grows: the fire
reaches the ring and dies out.
The crew works in teams of --team firefighters (two teams of three by default, each on its own
fire; --team 0 sends the whole crew to every fire): a team takes places around its fire and each
firefighter wets an equal arc of the ring. What is left: separate burnt patches, each inside its wet ring,
on green grass.
Frames are drawn at 2x and downsampled; piped into ffmpeg as raw RGB.
Run with --help for the options; the defaults reproduce assets/fuoco_pompieri.webm.
"""
import argparse, math, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ap = argparse.ArgumentParser(
    description='Render the fire-and-firefighters animation as a WebM (or MP4) video '
                '(or as PNG previews with --preview).',
    formatter_class=argparse.ArgumentDefaultsHelpFormatter)
ap.add_argument('output', help='output video file (.webm for VP9, .mp4 for H.264); with --preview, the prefix of the PNG files')
ap.add_argument('--preview', type=float, nargs='+', metavar='T',
                help='instead of a video, save PNG frames at these times in seconds (PREFIX_T.png)')
ap.add_argument('--fps', type=int, default=30, help='video frame rate')
ap.add_argument('--every', type=float, default=0.8, help='seconds between ignitions, from the second fire on')
ap.add_argument('--max-fires', type=int, default=14, help='maximum number of fires; fewer are used if they do not fit apart on the field')
ap.add_argument('--first', type=float, default=0.5, help='time of the first (spontaneous) ignition, in seconds')
ap.add_argument('--second', type=float, default=1.3, help='time of the second ignition, in seconds')
ap.add_argument('--flight', type=float, default=0.6, help='seconds an ember flies from a burning fire to the next spot')
ap.add_argument('--fire-speed', type=float, default=20.0, help='radial growth speed of a fire, in pixels per second')
ap.add_argument('--man-speed', type=float, default=1200.0, help='running speed of the firefighters, in pixels per second')
ap.add_argument('--react', type=float, default=0.5, help='seconds after an ignition before a firefighter leaves (flames visible first)')
ap.add_argument('--spray', type=float, default=0.6, help='seconds a firefighter takes to wet his arc of the ring')
ap.add_argument('--ring-radius', type=float, default=80.0, help='radius of the wet ring around each fire, in pixels')
ap.add_argument('--ring-width', type=float, default=16.0, help='width of the wet ring, in pixels')
ap.add_argument('--fade', type=float, default=1.0, help='seconds the flames take to die once they meet the ring')
ap.add_argument('--team', type=int, default=3, help='firefighters sent to each fire, each wetting an equal arc of the ring; 0 sends the whole crew')
ap.add_argument('--min-firefighters', type=int, default=6, help='smallest crew; more are added until every fire is ringed in time')
args = ap.parse_args()

OUT = args.output
PREVIEW = args.preview or []
W, H, S, FPS = 1280, 800, 2, args.fps
BG = (244, 241, 232)
FX0, FX1, FY0, FY1 = 60, 1010, 70, 730   # grass field (1x units)

# ---------------- timeline ----------------
EVERY = args.every                  # s between ignitions
MAX_FIRES = args.max_fires          # as many as fit apart on the field, up to this
FIRST = args.first                  # first ignition (spontaneous)
SECOND = args.second                # second ignition; then one every EVERY seconds
FLIGHT = args.flight                # s an ember flies from a burning fire to the next spot
V_FIRE = args.fire_speed            # px/s, radial growth (slow)
V_MAN = args.man_speed              # px/s (fast)
REACT = args.react                  # firefighters leave once the flames are visible
SPRAY = args.spray                  # s to wet the whole ring
R_RING, RING_W = args.ring_radius, args.ring_width   # wet ring radius and width
CAP = (R_RING - RING_W / 2 - 3) / 1.12   # fire radius where it meets the ring (boundary wobble <= 12 %)
T_CAP = CAP / V_FIRE                # s from ignition to reaching the ring
FADE = args.fade                    # s for the flames to die once blocked

def place_fires(seed, n):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        for _ in range(3000):
            c = (rng.uniform(FX0 + R_RING + 45, FX1 - R_RING - 45), rng.uniform(FY0 + R_RING + 45, FY1 - R_RING - 25))
            if all(math.dist(c, f['c']) > 2 * R_RING + 40 for f in out):
                break
        else:
            return None
        out.append({'c': c, 't': FIRST if i == 0 else SECOND + EVERY * (i - 1), 'ph': rng.uniform(0, 6.28), 'ph2': rng.uniform(0, 6.28)})
    return out

fires = None
for N_FIRES in range(MAX_FIRES, 0, -1):          # random positions, retried until all fires fit apart
    for seed in range(11, 300):
        if (fires := place_fires(seed, N_FIRES)):
            break
    if fires:
        break

# every fire after the first is lit by an ember flying from the nearest fire already burning
for i, f in enumerate(fires):
    if i == 0:
        continue
    dep = f['t'] - FLIGHT
    burning = [j for j in range(i) if fires[j]['t'] + 0.15 <= dep]
    if not burning:
        sys.exit(f'fire {i}: no fire is burning when its ember must leave; increase --second or reduce --flight')
    f['from'] = min(burning, key=lambda j: math.dist(fires[j]['c'], f['c']))

def hydrants(n):
    ys = np.linspace(FY0 + 50, FY1 - 40, n)
    return [(1140 + (40 if k % 2 else 0), float(y)) for k, y in enumerate(ys)]

def schedule(n_men):
    hyd = hydrants(n_men)
    men = [{'pos': (h[0] - 30, h[1] + 12), 'free': 0.0, 'legs': [], 'home': (h[0] - 30, h[1] + 12), 'hyd': h} for h in hyd]
    jobs = {}
    team = n_men if TEAM == 0 else min(TEAM, n_men)
    span = 2 * math.pi / team
    for i, f in enumerate(fires):
        go = f['t'] + REACT
        # fixed teams take the fires in turn: team 0 the first fire, team 1 the second, ...
        n_teams = n_men // team
        crew = men[(i % n_teams) * team:(i % n_teams + 1) * team]
        if any(m['free'] > go for m in crew):
            return None
        crew = sorted(crew, key=lambda m: math.dist(m['pos'], f['c']))
        # arcs of the ring: the first one faces the nearest firefighter, the others follow around
        base = math.atan2(crew[0]['pos'][1] - f['c'][1], crew[0]['pos'][0] - f['c'][0]) - span / 2
        arcs = [base + span * k for k in range(team)]
        # give each firefighter the arc whose middle is closest to the side he comes from
        segs = []
        left = list(range(team))
        for m in crew:
            ang = math.atan2(m['pos'][1] - f['c'][1], m['pos'][0] - f['c'][0])
            k = min(left, key=lambda k: abs(math.remainder(ang - (arcs[k] + span / 2), 2 * math.pi)))
            left.remove(k)
            mid = arcs[k] + span / 2
            sp = (f['c'][0] + (R_RING + 26) * math.cos(mid), f['c'][1] + (R_RING + 26) * math.sin(mid) + 12)
            arr = go + math.dist(m['pos'], sp) / V_MAN
            if arr + SPRAY >= f['t'] + T_CAP - 0.2:
                return None
            m['legs'].append(('run', go, arr, m['pos'], sp))
            m['legs'].append(('spray', arr, arr + SPRAY, sp, sp, i, arcs[k], span))
            segs.append((arr, arr + SPRAY, arcs[k], span))
            m['pos'], m['free'] = sp, arr + SPRAY
        jobs[i] = segs
    return men, hyd, jobs

TEAM = max(0, args.team)
for N_MEN in range(max(args.min_firefighters, TEAM, 1), max(args.min_firefighters, TEAM, 1) + 30):                      # as few firefighters as can ring every fire in time
    if (res := schedule(N_MEN)):
        break
if not res:
    sys.exit('no crew size can ring every fire in time; try a slower --fire-speed, a larger --ring-radius or a shorter --react')
men, HYDRANTS, jobs = res
for i, f in enumerate(fires):
    f['segs'] = jobs[i]
K = 1.6 if N_MEN <= 5 else (1.4 if N_MEN <= 7 else (1.2 if N_MEN <= 12 else 1.05))
T_LAST_OUT = fires[-1]['t'] + T_CAP + FADE
for m in men:
    if m['pos'] != m['home']:
        m['legs'].append(('run', T_LAST_OUT, T_LAST_OUT + math.dist(m['pos'], m['home']) / V_MAN, m['pos'], m['home']))
DUR = T_LAST_OUT + 1.2 + 1.8
print(f'{N_FIRES} fires every {EVERY}s, {N_MEN} firefighters in teams of {N_MEN if TEAM == 0 else min(TEAM, N_MEN)}, fire meets ring after {T_CAP:.2f}s, duration {DUR:.1f}s', file=sys.stderr)

# ---------------- static layers (2x) ----------------
W2, H2 = W * S, H * S
Y2, X2 = np.mgrid[0:H2, 0:W2].astype(np.float32)
X1, Y1 = X2 / S, Y2 / S
inside = (X1 >= FX0) & (X1 <= FX1) & (Y1 >= FY0) & (Y1 <= FY1)

def textured(base, var, n_blades, blade_cols, seed, stubs=False):
    g = np.zeros((H2, W2, 3), np.float32)
    lf = (np.sin(X1 / 47) * np.cos(Y1 / 61) + np.sin((X1 + Y1) / 83)) * 0.5
    for c in range(3):
        g[..., c] = base[c] + var * lf
    img = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    rr = random.Random(seed)
    for _ in range(n_blades):
        x, y = rr.uniform(FX0, FX1) * S, rr.uniform(FY0, FY1) * S
        col = rr.choice(blade_cols)
        if stubs:
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=col)
        else:
            h = rr.uniform(7, 12) * S / 2
            for k in (-1, 0, 1):
                d.line([x, y, x + k * h * 0.45, y - h], fill=col, width=2)
    return np.asarray(img).astype(np.float32)

grass = textured((112, 172, 72), 14, 14000, [(74, 132, 46), (88, 150, 52), (150, 200, 92), (130, 188, 80)], 1)
burnt = textured((60, 52, 48), 8, 6000, [(96, 90, 86), (40, 34, 31), (120, 112, 104), (75, 62, 55)], 2, stubs=True)

bg = Image.new('RGB', (W2, H2), BG)
sh = Image.new('L', (W2, H2), 0)
ImageDraw.Draw(sh).rectangle([(FX0 + 8) * S, (FY0 + 14) * S, (FX1 + 12) * S, (FY1 + 16) * S], fill=70)
sh = sh.filter(ImageFilter.GaussianBlur(14 * S))
bg = Image.composite(Image.new('RGB', (W2, H2), (150, 140, 120)), bg, sh)
bg_np = np.asarray(bg).astype(np.float32)

rim = Image.new('RGBA', (W2, H2), (0, 0, 0, 0))
ImageDraw.Draw(rim).rectangle([FX0 * S, FY0 * S, FX1 * S, FY1 * S], outline=(120, 96, 60, 255), width=3 * S)

# ---------------- helpers ----------------
def man_state(m, t):
    """(x, y, facing, running, fire index or None, angle the jet hits on the ring)"""
    pos, facing = m['home'], -1
    for leg in m['legs']:
        kind, a, b, p, q = leg[:5]
        if t < a:
            return (*pos, facing, False, None, 0)
        if t <= b:
            if kind == 'run':
                u = (t - a) / max(b - a, 1e-6)
                u = u * u * (3 - 2 * u)
                f = -1 if q[0] < p[0] else 1
                return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, f, True, None, 0)
            c = fires[leg[5]]['c']
            return (*p, -1 if c[0] < p[0] else 1, False, leg[5], leg[6] + leg[7] * (t - a) / (b - a))
        pos = q
        if kind == 'spray':
            c = fires[leg[5]]['c']
            facing = -1 if c[0] < p[0] else 1
        else:
            facing = -1 if q[0] < p[0] else 1
    return (*pos, facing, False, None, 0)

def fire_radius(f, t):
    """growth radius (before wobble) and flame intensity 0..1"""
    age = t - f['t']
    if age < 0:
        return 0.0, 0.0
    r = min(V_FIRE * age, CAP)
    inten = min(1.0, age / 0.4)
    if age > T_CAP:
        inten *= max(0.0, 1 - (age - T_CAP) / FADE)
    return r, inten

def wobble(f, th, t):
    return 1 + 0.07 * np.sin(5 * th + f['ph'] + 0.8 * t) + 0.05 * np.sin(9 * th - f['ph2'] - 1.3 * t)

def flame_poly(x, y, h, w, sway):
    pts = []
    n = 14
    for k in range(n + 1):  # right side, base to tip
        u = k / n
        hw = (w / 2) * (1 - u) ** 0.85 * (0.75 + 0.25 * math.sin(math.pi * u))
        pts.append((x + hw + sway * u * u, y - h * u))
    for k in range(n, -1, -1):
        u = k / n
        hw = (w / 2) * (1 - u) ** 0.85 * (0.75 + 0.25 * math.sin(math.pi * u))
        pts.append((x - hw + sway * u * u, y - h * u))
    for k in range(1, 10):  # round bottom
        a = math.pi * k / 10
        pts.append((x - (w / 2) * 0.75 * math.cos(a), y + (w / 2) * 0.55 * math.sin(a)))
    return [(px * S, py * S) for px, py in pts]

def draw_flame(d, x, y, h, w, sway):
    d.polygon(flame_poly(x, y, h, w, sway), fill=(226, 74, 28), outline=(130, 36, 12), width=2 * S)
    d.polygon(flame_poly(x, y + 1, h * 0.7, w * 0.66, sway * 0.8), fill=(250, 150, 30))
    d.polygon(flame_poly(x, y + 2, h * 0.42, w * 0.38, sway * 0.6), fill=(255, 228, 90))

def draw_man(d, x, y, facing, running, t, phase):
    P = lambda dx, dy: ((x + dx * K) * S, (y + dy * K) * S)
    w = lambda v: max(1, int(v * K * S))
    d.ellipse([*P(-9, -3), *P(9, 3)], fill=(0, 0, 0, 70))
    sw = 5 * math.sin(t * 28 + phase) if running else 0
    for k in (-1, 1):
        d.line([*P(0, -13), *P(k * sw + k * 1.5, 0)], fill=(30, 40, 70), width=w(4))
    if running:
        for k in range(3):
            yy = -24 + k * 7
            d.line([*P(-facing * 14, yy), *P(-facing * 26, yy)], fill=(255, 255, 255, 200), width=w(2))
    d.rounded_rectangle([*P(-7, -28), *P(7, -12)], radius=w(3), fill=(40, 58, 96))
    d.line([*P(-7, -18), *P(7, -18)], fill=(250, 214, 60), width=w(2))
    d.line([*P(0, -24), *P(facing * 13, -21)], fill=(40, 58, 96), width=w(4))
    a, b = sorted([facing * 12, facing * 18])
    d.rectangle([*P(a, -23), *P(b, -19)], fill=(150, 150, 150))
    d.ellipse([*P(-6, -41), *P(6, -29)], fill=(246, 204, 164))
    d.pieslice([*P(-8, -45), *P(8, -31)], 180, 360, fill=(210, 36, 28))
    d.line([*P(-facing * 2, -38), *P(-facing * 12, -36)], fill=(210, 36, 28), width=w(3))
    d.ellipse([*P(facing * 2.5 - 1.2, -36.5), *P(facing * 2.5 + 1.2, -34)], fill=(30, 30, 30))

def bezier(p0, p1, p2, n=24):
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u * u * p2[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u * u * p2[1]) for u in (k / n for k in range(n + 1))]

def draw_hydrant(d, x, y):
    s = S
    d.ellipse([(x - 12) * s, (y + 8) * s, (x + 12) * s, (y + 14) * s], fill=(0, 0, 0, 60))
    d.rounded_rectangle([(x - 8) * s, (y - 14) * s, (x + 8) * s, (y + 11) * s], radius=3 * s, fill=(200, 40, 30), outline=(120, 20, 15), width=s * 2)
    d.pieslice([(x - 8) * s, (y - 22) * s, (x + 8) * s, (y - 6) * s], 180, 360, fill=(200, 40, 30), outline=(120, 20, 15), width=s * 2)
    d.rectangle([(x - 13) * s, (y - 6) * s, (x + 13) * s, (y - 1) * s], fill=(170, 30, 22))

def codec_args(out):
    """ffmpeg encoder options chosen by the output extension: VP9 for .webm, H.264 otherwise."""
    if out.lower().endswith('.webm'):
        return ['-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '30', '-deadline', 'good', '-cpu-used', '2', '-row-mt', '1', '-pix_fmt', 'yuv420p']
    return ['-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']

# ---------------- frames ----------------
ff = None
if not PREVIEW:
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           *codec_args(OUT), OUT], stdin=subprocess.PIPE)
times = list(PREVIEW) if PREVIEW else [k / FPS for k in range(int(DUR * FPS) + 1)]
BOX = R_RING + RING_W
for t in times:
    img = grass.copy()
    for f in fires:
        if t < f['t']:
            continue
        cx, cy = f['c']
        x0, x1, y0, y1 = int((cx - BOX) * S), int((cx + BOX) * S), int((cy - BOX) * S), int((cy + BOX) * S)
        dx, dy = X1[y0:y1, x0:x1] - cx, Y1[y0:y1, x0:x1] - cy
        dd = np.sqrt(dx * dx + dy * dy)
        th = np.arctan2(dy, dx)
        r, inten = fire_radius(f, t)
        rb = r * wobble(f, th, min(t, f['t'] + T_CAP))
        sub = img[y0:y1, x0:x1]
        burn = dd < rb
        sub[burn] = burnt[y0:y1, x0:x1][burn]
        # embers near the burning edge
        edge = np.clip(1 - (rb - dd) / 22.0, 0, 1) * burn * inten
        em = np.stack([255 - 90 * (1 - edge), 140 - 90 * (1 - edge), 40 - 15 * (1 - edge)], -1)
        sub[:] = sub * (1 - edge[..., None]) + em * edge[..., None]
        # wet ring, swept by the jet
        started = [sg for sg in f.get('segs', []) if t >= sg[0]]
        if started:
            band = np.abs(dd - R_RING) < RING_W / 2
            ring = np.zeros_like(band)
            for a, b, a0, span in started:
                p = min(1.0, (t - a) / (b - a))
                rel = np.mod(th - a0, 2 * np.pi)
                ring |= (rel <= span * p + 0.06) | (rel >= 2 * np.pi - 0.06)
            ring &= band
            soft = np.clip(1 - np.abs(dd - R_RING) / (RING_W / 2), 0, 1) ** 0.5
            b = max(sg[1] for sg in f['segs'])
            alpha = (0.45 if t < b else max(0.3, 0.45 - 0.1 * (t - b))) * soft * ring
            sub[:] = sub * (1 - alpha[..., None]) + np.array([80, 160, 215], np.float32) * alpha[..., None]
    frame = np.where(inside[..., None], img, bg_np)
    im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert('RGBA')
    im.alpha_composite(rim)
    ov = Image.new('RGBA', (W2, H2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for hx, hy in HYDRANTS:
        draw_hydrant(d, hx, hy)
    states = [man_state(m, t) for m in men]
    for m, st in zip(men, states):  # hoses
        x, y, fc = st[:3]
        hx, hy = m['hyd']
        mid_ = ((hx + x) / 2, (hy + y) / 2 + 40)
        d.line([(px * S, py * S) for px, py in bezier((hx, hy - 4), mid_, (x - fc * 3 * K, y - 16 * K))], fill=(236, 196, 70), width=3 * S, joint='curve')
    flames = []
    for fi, f in enumerate(fires):
        r, inten = fire_radius(f, t)
        if inten <= 0.02:
            continue
        cx, cy = f['c']
        n = max(1, int(2 * math.pi * r / 24))
        for k in range(n):
            th = 2 * math.pi * k / n + f['ph']
            rr_ = r * float(wobble(f, np.array(th), min(t, f['t'] + T_CAP))) if r > 3 else 0
            fx, fy = cx + rr_ * math.cos(th), cy + rr_ * math.sin(th)
            ph = k * 1.7 + fi
            h = (50 + 11 * math.sin(9 * t + ph) + 6 * math.sin(23 * t + 2 * ph)) * inten
            flames.append((fy, fx, h, 30 * (0.5 + 0.5 * inten), 6 * math.sin(7 * t + ph), k + 7 * fi))
    for fy, fx, h, w, sw, k in flames[::2]:  # smoke
        age = (t * 0.7 + k * 0.37) % 1.0
        px, py = fx - 14 * age, fy - h - 8 - 55 * age
        rr_ = (5 + 11 * age) * S
        d.ellipse([px * S - rr_, py * S - rr_, px * S + rr_, py * S + rr_], fill=(110, 110, 110, int(70 * (1 - age) * min(1, h / 40))))
    for m, st in zip(men, states):  # water jets
        x, y, fc, run, fi, phi = st
        if fi is None:
            continue
        cx, cy = fires[fi]['c']
        tx, ty = cx + R_RING * math.cos(phi), cy + R_RING * math.sin(phi)
        nx, ny = x + fc * 18 * K, y - 21 * K
        ctrl = ((nx + tx) / 2, min(ny, ty) - 40)
        for k in range(16):
            u = (k / 16 + 3.0 * t) % 1.0
            px = (1 - u) ** 2 * nx + 2 * (1 - u) * u * ctrl[0] + u * u * tx
            py = (1 - u) ** 2 * ny + 2 * (1 - u) * u * ctrl[1] + u * u * ty
            rr_ = (2.2 + 1.2 * u) * S
            d.ellipse([px * S - rr_, py * S - rr_, px * S + rr_, py * S + rr_], fill=(60, 140, 225, 235))
        for k in range(6):
            a = k * 1.05 + t * 9
            px, py = tx + 7 * math.cos(a), ty + 4 * math.sin(a)
            d.ellipse([px * S - 2 * S, py * S - 2 * S, px * S + 2 * S, py * S + 2 * S], fill=(170, 215, 250, 220))
    items = [(fl[0], 'f', fl) for fl in flames] + [(st[1], 'm', (st, k)) for k, st in enumerate(states)]
    for _, kind, it in sorted(items, key=lambda z: z[0]):
        if kind == 'f':
            fy, fx, h, w, sw, k = it
            if h > 2:
                draw_flame(d, fx, fy, h, w, sw)
        else:
            st, k = it
            draw_man(d, st[0], st[1], st[2], st[3], t, k * 1.3)
    # flying embers: a small flame on an arc, sparks behind it, its shadow on the grass
    for f in fires:
        if 'from' not in f or not (f['t'] - FLIGHT <= t < f['t']):
            continue
        (sx, sy), (ex, ey) = fires[f['from']]['c'], f['c']
        hgt = 40 + 0.35 * math.dist((sx, sy), (ex, ey))
        def at(u):
            return sx + (ex - sx) * u, sy - 18 + (ey - sy + 18) * u - hgt * 4 * u * (1 - u)
        u = (t - (f['t'] - FLIGHT)) / FLIGHT
        gx, gy = sx + (ex - sx) * u, sy + (ey - sy) * u
        d.ellipse([(gx - 12) * S, (gy - 4) * S, (gx + 12) * S, (gy + 4) * S], fill=(0, 0, 0, 70))
        for k in range(1, 10):
            uk = u - 0.03 * k
            if uk <= 0:
                break
            px, py = at(uk)
            rr_ = (6.0 - 0.5 * k) * S
            d.ellipse([px * S - rr_, py * S - rr_, px * S + rr_, py * S + rr_], fill=(255, 190 - 12 * k, 40, int(245 - 22 * k)))
        px, py = at(u)
        draw_flame(d, px, py + 14, 44, 26, 6 * math.sin(30 * t))
    im.alpha_composite(ov)
    out = im.convert('RGB').resize((W, H), Image.LANCZOS)
    if PREVIEW:
        out.save(f'{OUT}_{t:05.2f}.png')
    else:
        ff.stdin.write(out.tobytes())
if ff:
    ff.stdin.close(); ff.wait()
