"""Original soundtrack for the quad-outing motion post (15 s, synced to quad.html).

Engine rev crossing right→left → takeoff whine → landing impact = the drop (title slam) →
energetic 128 bpm groove (kick, clap, hats, Am–F–C–G bass + stabs) → pops on the route nodes,
coin "ka-ching" on the prices, stamp on the ribbon, chime on the button → final hit.
"""
import os

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR, DUR = 48000, 15.0
N = int(SR * DUR)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                   "thumbnail", "quad", "quad_audio.wav")
rng = np.random.default_rng(11)
mix = np.zeros((N, 2), np.float32)
DROP = 2.62
BPM = 128
BEAT = 60 / BPM


def add(sig, at, gain=1.0, pan=0.0):
    s = int(at * SR)
    if s >= N or s + len(sig) <= 0:
        return
    if s < 0:
        sig, s = sig[-s:], 0
    sig = sig[: N - s]
    if sig.ndim == 1:
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        mix[s:s + len(sig), 0] += sig * gain * l * 1.41
        mix[s:s + len(sig), 1] += sig * gain * r * 1.41
    else:
        mix[s:s + len(sig)] += sig * gain


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, "lowpass", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, "highpass", fs=SR, output="sos"), x)


def env(n, a, d, sus=0.0, curve=4.0):
    t = np.arange(n) / SR
    e = np.minimum(t / max(a, 1e-4), 1.0)
    return e * (sus + (1 - sus) * np.exp(-np.maximum(t - a, 0) * curve / max(d, 1e-4)))


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def saw(freq_arr):
    ph = np.cumsum(freq_arr) / SR
    return 2 * (ph - np.floor(ph + 0.5))


# ---------------- engine (quad 1) ----------------
def engine(t0, t1, f_of, g_of, pan_of, grit=1.0):
    n = int((t1 - t0) * SR)
    tt = t0 + np.arange(n) / SR
    f = f_of(tt)
    s = saw(f) * 0.6 + saw(f * 2.01) * 0.3 + np.sin(2 * np.pi * np.cumsum(f * 0.5) / SR) * 0.5
    putt = 0.65 + 0.35 * np.sign(np.sin(2 * np.pi * np.cumsum(f * 0.25) / SR))  # cylinder firing
    s = s * putt + grit * bp(rng.normal(0, 1, n), 300, 2500) * 0.25
    s = lp(s, 2400) * g_of(tt)
    p = pan_of(tt)
    out = np.zeros((n, 2), np.float32)
    out[:, 0] = s * np.cos((p + 1) * np.pi / 4) * 1.41
    out[:, 1] = s * np.sin((p + 1) * np.pi / 4) * 1.41
    add(out, t0)


def f1(t):
    base = 62 + 18 * np.clip((t - 0.6) / 1.1, 0, 1)
    rev = 70 * np.exp(-((t - 1.55) / 0.18) ** 2)             # throttle before the crest
    air = 95 * np.clip((t - 1.75) / 0.25, 0, 1) * (t < 2.62)  # wheels free in the air: high whine
    after = -25 * np.clip((t - 2.62) / 0.4, 0, 1)
    return base + rev + air + after


def g1(t):
    return 0.55 * np.clip((t - 0.45) / 0.5, 0, 1) * np.clip((3.9 - t) / 0.8, 0, 1)


def p1(t):
    x = np.interp(t, [0.6, 1.75, 2.62, 3.6], [1300, 862, 330, -350])
    return np.clip((x - 540) / 600, -1, 1)


engine(0.4, 4.0, f1, g1, p1)

# landing thump + gravel
n = int(0.6 * SR)
thump = np.sin(2 * np.pi * np.cumsum(np.linspace(90, 38, n)) / SR) * env(n, 0.002, 0.25)
add(thump, DROP, 1.1)
add(bp(rng.normal(0, 1, n), 800, 6000) * env(n, 0.002, 0.3) * 0.5, DROP, 0.8, -0.3)

# riser into the drop
n = int(2.2 * SR)
tt = np.arange(n) / SR
riser = bp(rng.normal(0, 1, n), 1500, 9000) * (tt / tt[-1]) ** 2.5 * 0.35
add(riser, DROP - 2.2, 0.7)

# whoosh + cinematic impact on the title slam
n = int(0.5 * SR)
w = bp(rng.normal(0, 1, n), 400, 5000) * np.sin(np.linspace(0, np.pi, n)) ** 2
add(w, DROP - 0.42, 0.5)
n = int(2.2 * SR)
boom = np.sin(2 * np.pi * np.cumsum(np.linspace(70, 30, n)) / SR) * env(n, 0.003, 1.6)
add(boom, DROP, 1.2)
add(lp(rng.normal(0, 1, n), 3000) * env(n, 0.001, 0.9) * 0.6, DROP, 0.7)

# ---------------- groove after the drop ----------------
def kick():
    n = int(0.35 * SR)
    f = 50 + 110 * np.exp(-np.arange(n) / SR * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.28)


def clap():
    n = int(0.25 * SR)
    x = bp(rng.normal(0, 1, n), 900, 4000)
    e = env(n, 0.001, 0.12) + 0.6 * env(n, 0.001, 0.03)
    return x * e * 0.8


def hat(open_=False):
    n = int((0.22 if open_ else 0.05) * SR)
    return hp(rng.normal(0, 1, n), 7000) * env(n, 0.001, 0.18 if open_ else 0.035) * 0.35


CHORDS = [(57, [69, 72, 76]), (53, [65, 69, 72]), (48, [67, 72, 76]), (55, [67, 71, 74])]  # Am F C G
END = 14.3
b = 0
while True:
    t = DROP + b * BEAT
    if t >= END:
        break
    add(kick(), t, 0.9)
    if b % 4 in (1, 3):
        add(clap(), t, 0.55, 0.1)
    add(hat(True), t + BEAT / 2, 0.45, 0.35)
    for k in (1, 3):
        add(hat(), t + k * BEAT / 4, 0.3, -0.35)
    root, ch = CHORDS[(b // 4) % 4]
    # bass: offbeat pumping eighths
    for k in (0.5, 1.0):
        st = t + (k - 0.5) * BEAT + BEAT * 0.5 * (k == 1.0) * 0
    for k in range(2):
        st = t + k * BEAT / 2 + BEAT / 4
        n = int(BEAT / 2.2 * SR)
        f = np.full(n, hz(root - 12))
        s = lp(saw(f) * 0.7 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.6, 600) * env(n, 0.005, 0.18, 0.4)
        add(s, st, 0.45)
    # stabs on the offbeats of beats 2 and 4
    if b % 2 == 1:
        n = int(0.22 * SR)
        s = sum(saw(np.full(n, hz(m))) + saw(np.full(n, hz(m) * 1.006)) for m in ch)
        s = lp(s, 2600) * env(n, 0.004, 0.16) * 0.12
        add(s, t + BEAT / 2, 0.8, 0.0)
    b += 1

# sidechain-ish pump on the music bus is implicit; final hit
n = int(1.4 * SR)
fin = sum(saw(np.full(n, hz(m))) for m in (57, 64, 69, 72, 76)) * 0.1
add(lp(fin, 3000) * env(n, 0.003, 1.2), END, 0.9)
add(kick(), END, 1.1)
add(boom[: int(1.4 * SR)] * 0.6, END, 0.8)


# ---------------- UI sound effects ----------------
def pop(f0=700):
    n = int(0.12 * SR)
    f = f0 * (1 + 1.2 * np.exp(-np.arange(n) / SR * 60))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.09)


add(pop(650), 3.7, 0.5)
for i, t in enumerate((4.2, 4.8, 5.4, 6.0)):
    add(pop(600 * 2 ** (i * 3 / 12)), t, 0.6, 0.5 - i * 0.33)

# swoosh up for the food card
n = int(0.45 * SR)
add(bp(rng.normal(0, 1, n), 600, 6000) * np.sin(np.linspace(0, np.pi, n)) ** 2 * 0.6, 6.55, 0.6)


def kaching():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    bell = (np.sin(2 * np.pi * 2093 * t) + 0.6 * np.sin(2 * np.pi * 2637 * t) + 0.4 * np.sin(2 * np.pi * 3136 * t)) * np.exp(-t * 5)
    click = hp(rng.normal(0, 1, n), 3000) * np.exp(-t * 60)
    return (bell * 0.35 + click * 0.5)


add(kaching(), 7.8, 0.5, 0.4)
add(kaching(), 8.4, 0.55, -0.4)
# stamp on the ribbon
n = int(0.35 * SR)
add(np.sin(2 * np.pi * np.cumsum(np.linspace(160, 60, n)) / SR) * env(n, 0.001, 0.2) + bp(rng.normal(0, 1, n), 300, 3000) * env(n, 0.001, 0.05) * 0.6, 9.4, 0.8)
# chime on the button
for i, m in enumerate((81, 84, 88)):
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    add(np.sin(2 * np.pi * hz(m) * t) * np.exp(-t * 4) * 0.4, 10.2 + i * 0.07, 0.6)

# distant quad 2 crossing (soft)
engine(10.2, 15.0, lambda t: 70 + 10 * np.sin(t * 3), lambda t: 0.12 * np.clip((t - 10.2) / 1.0, 0, 1) * np.clip((15 - t) / 1.0, 0, 1),
       lambda t: np.clip(-1 + 2 * (t - 10.2) / 4.8, -1, 1), grit=0.5)

# ---------------- master ----------------
x = mix
x = x / (np.abs(x).max() + 1e-9) * 0.98
x = np.tanh(x * 1.6) / np.tanh(1.6)
fade = np.clip((DUR - np.arange(N) / SR) / 0.6, 0, 1)
x *= fade[:, None]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
wavfile.write(OUT, SR, (x * 32767 * 0.9).astype(np.int16))
print("wrote", OUT)
