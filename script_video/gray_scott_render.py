"""Gray–Scott reaction–diffusion (Pearson 1993), spot-splitting regime, rendered as a video.

A nearly uniform state with a few small perturbations; spots appear, grow and divide until
they fill the domain. Colours match slide 50: dark #1C2231 background, spots #E5A279.
Run with --help for the options; the defaults reproduce assets/gray_scott.webm.
"""
import argparse, subprocess, sys
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser(
    description='Simulate the Gray–Scott model and render the v concentration as a WebM (or MP4) video '
                '(or as PNG snapshots with --snapshots).',
    formatter_class=argparse.ArgumentDefaultsHelpFormatter)
ap.add_argument('output', help='output video file (.webm for VP9, .mp4 for H.264); with --snapshots, the prefix of the PNG files')
ap.add_argument('--snapshots', type=int, nargs='+', metavar='STEP',
                help='instead of a video, save PNG snapshots after these simulation steps (PREFIX_STEP.png)')
ap.add_argument('--grid', type=int, nargs=2, default=[168, 147], metavar=('NX', 'NY'),
                help='simulation grid size; fewer cells give bigger spots on screen')
ap.add_argument('--size', type=int, nargs=2, default=[1120, 980], metavar=('W', 'H'), help='video size in pixels')
ap.add_argument('-F', '--feed', type=float, default=0.0367, help='feed rate F of the substance u')
ap.add_argument('-k', '--kill', type=float, default=0.0649, help='kill rate k of the substance v')
ap.add_argument('--du', type=float, default=0.16, help='diffusion coefficient of u')
ap.add_argument('--dv', type=float, default=0.08, help='diffusion coefficient of v')
ap.add_argument('--dt', type=float, default=1.0, help='time step of the explicit Euler integration')
ap.add_argument('--steps', type=int, default=13000, help='total simulation steps shown in the video')
ap.add_argument('--fps', type=int, default=30, help='video frame rate')
ap.add_argument('--seconds', type=float, default=15, help='duration of the evolving part of the video, in seconds')
ap.add_argument('--hold', type=float, default=1.5, help='seconds the last frame is held at the end')
ap.add_argument('--seed', type=int, default=3, help='seed of the random noise added to the initial state')
args = ap.parse_args()

OUT = args.output
SNAPS = args.snapshots or []
NX, NY = args.grid                # simulation grid (aspect of the slide's picture box, 11.09 x 9.7)
W, H = args.size                  # video size
F, K = args.feed, args.kill       # default: Pearson's "mitosis" regime
DU, DV, DT = args.du, args.dv, args.dt
STEPS, FPS, SECONDS, HOLD = args.steps, args.fps, args.seconds, args.hold
BG = np.array([28, 34, 49], np.float32)
FG = np.array([229, 162, 121], np.float32)

rng = np.random.default_rng(args.seed)
u = np.ones((NY, NX), np.float32)
v = np.zeros((NY, NX), np.float32)
for cy, cx in [(0.32, 0.30), (0.62, 0.58), (0.40, 0.75), (0.75, 0.25)]:   # small perturbations
    y, x = int(cy * NY), int(cx * NX)
    u[y - 3:y + 3, x - 3:x + 3] = 0.50
    v[y - 3:y + 3, x - 3:x + 3] = 0.25
u += 0.02 * rng.standard_normal(u.shape).astype(np.float32)
v += 0.02 * rng.standard_normal(v.shape).astype(np.float32)
np.clip(v, 0, 1, out=v)

def lap(a):
    return np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1) - 4 * a

def step():
    global u, v
    uvv = u * v * v
    u += DT * (DU * lap(u) - uvv + F * (1 - u))
    v += DT * (DV * lap(v) + uvv - (F + K) * v)

def frame():
    # upsample the concentration itself, then threshold it in a narrow band: crisp spot edges
    big = np.asarray(Image.fromarray(v.astype(np.float32), 'F').resize((W, H), Image.BICUBIC))
    a = np.clip((big - 0.14) / 0.05, 0, 1)
    a = (a * a * (3 - 2 * a))[..., None]
    return (BG * (1 - a) + FG * a).astype(np.uint8)

def codec_args(out):
    """ffmpeg encoder options chosen by the output extension: VP9 for .webm, H.264 otherwise."""
    if out.lower().endswith('.webm'):
        return ['-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '30', '-deadline', 'good', '-cpu-used', '2', '-row-mt', '1', '-pix_fmt', 'yuv420p']
    return ['-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']

if SNAPS:
    n = 0
    for target in sorted(SNAPS):
        while n < target:
            step(); n += 1
        Image.fromarray(frame()).save(f'{OUT}_{target:06d}.png')
    sys.exit()

ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       *codec_args(OUT), OUT], stdin=subprocess.PIPE)
frames = int(FPS * SECONDS)
# steps grow gently over the clip so the first spots are seen forming, then the filling speeds up
cum = (np.linspace(0, 1, frames + 1) ** 1.6 * STEPS).astype(int)
n = 0
for k in range(frames + 1):
    while n < cum[k]:
        step(); n += 1
    ff.stdin.write(frame().tobytes())
last = frame().tobytes()
for _ in range(int(FPS * HOLD)):
    ff.stdin.write(last)
ff.stdin.close(); ff.wait()
