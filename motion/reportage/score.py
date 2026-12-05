"""Original score for the reportage, built on the timeline sections (royalty-free, synthesized).

cold: dark drone + a single piano note after each echoed line
title: choir swell
beach: melancholic piano (Dm – Bb – F – C)
memories: warm nostalgic arpeggios (D – A – Bm – G)
hard: cold low strings, sparse minor piano
growth: building pulse to the numbers
newera: uplifting, choir + piano + soft percussion
final: piano alone, resolve on D
"""
import json
import os
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, lfilter

SR = 48000
WORK = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "input", "reportage_work", "build")
TLJ = json.load(open(os.path.join(WORK, "timeline.json")))
TOTAL = TLJ["total"] + 1.0
N = int(SR * TOTAL)
mix = np.zeros((N, 2), np.float32)
rng = np.random.default_rng(11)
SEC = dict(TLJ["sections"])


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def add(sig, at, gain=1.0, pan=0.0):
    s = int(at * SR)
    if s >= N or s < 0:
        return
    sig = sig[: N - s]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    mix[s:s + len(sig), 0] += sig * gain * l * 1.41
    mix[s:s + len(sig), 1] += sig * gain * r * 1.41


def env(n, a, r):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-3))
    if r:
        e *= np.clip((n / SR - t) / r, 0, 1)
    return e


def piano(f, d, vel=1.0):
    t = np.arange(int(SR * d)) / SR
    x = sum(a * np.sin(2 * np.pi * f * k * t + 0.002 * k) * np.exp(-t * (0.9 + k * 0.8))
            for k, a in [(1, 1), (2, .45), (3, .2), (4, .1), (5, .05), (6, .02)])
    x *= 1 - np.exp(-t * 250)
    x = sosfilt(butter(2, 5000, "low", fs=SR, output="sos"), x)
    return x * vel


def pad(freqs, d, a=1.5, r=1.5, bright=1400):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for det in (-0.1, 0, 0.1):
            ff = f * 2 ** (det / 12)
            x += np.sin(2 * np.pi * ff * t + rng.random() * 6) + 0.3 * np.sin(2 * np.pi * 2 * ff * t + rng.random() * 6)
    x = sosfilt(butter(2, bright, "low", fs=SR, output="sos"), x)
    return x * env(n, a, r) / (len(freqs) * 3)


def strings(freqs, d, a=2.0, r=2.0):
    """Soft bowed-string section: detuned saws, low-passed, slow vibrato."""
    n = int(SR * d)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for det in (-0.08, 0.0, 0.08):
            vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t + rng.random() * 6)
            ph = np.cumsum(f * 2 ** (det / 12) * vib) / SR
            x += 2 * (ph % 1) - 1
    x = sosfilt(butter(2, 900, "low", fs=SR, output="sos"), x)
    x = sosfilt(butter(1, 80, "high", fs=SR, output="sos"), x)
    return x * env(n, a, r) / (len(freqs) * 3) * 0.6


FORMANTS = [(800, 80, 1.0), (1150, 90, 0.5), (2900, 120, 0.25), (3900, 130, 0.12)]


def choir(freqs, d, a=1.0, r=2.0):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f0 in freqs:
        for v in range(3):
            vib = 1 + 0.006 * np.sin(2 * np.pi * (5.0 + v * 0.3) * t + v) + (v - 1) * 0.004
            ph = 2 * np.pi * f0 * np.cumsum(vib) / SR
            k = 1
            while f0 * k < 4500:
                fk = f0 * k
                amp = sum(g * np.exp(-((fk - fc) / bw) ** 2) for fc, bw, g in FORMANTS) + 0.02
                x += amp / k ** 0.3 * np.sin(k * ph)
                k += 1
    x = sosfilt(butter(2, [120, 6000], "band", fs=SR, output="sos"), x)
    return x * env(n, a, r) / (len(freqs) * 3)


def kick(vel=1.0):
    t = np.arange(int(SR * 0.5)) / SR
    return np.sin(2 * np.pi * np.cumsum(48 + 90 * np.exp(-t * 28)) / SR) * np.exp(-t * 7) * vel


def soft_clap(vel=1.0):
    t = np.arange(int(SR * 0.3)) / SR
    x = sosfilt(butter(2, [900, 5000], "band", fs=SR, output="sos"), rng.standard_normal(len(t)))
    return x * np.exp(-t * 22) * vel * 0.5


def chord_seq(start, end, chords, beat, fn):
    t = start
    i = 0
    while t < end - 0.05:
        d = min(beat, end - t)
        fn(chords[i % len(chords)], t, d)
        t += beat
        i += 1


Dm, Bb, Fm, C = [50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 55, 60, 64]
D, A, Bm, G = [50, 57, 62, 66], [45, 52, 57, 61], [47, 54, 59, 62], [43, 50, 55, 59]
Gm = [43, 50, 55, 58]
A7 = [45, 52, 55, 61]

# ---------------- cold open: drone + a lonely piano note after each echo
a, b = SEC["cold"], SEC["title"]
add(pad([hz(38), hz(45)], b - a + 1, a=4, r=3, bright=500), a + 1.0, 0.55)
add(strings([hz(50), hz(57)], b - a - 8, a=6, r=4), a + 6, 0.35)
for e in TLJ["a"]:
    if e.get("_cold") and e.get("echo"):
        t = e["at"] + e["echo"][1] - e["ss"] + 0.25
        add(piano(hz(74), 4.0, 0.5), t, 0.35, -0.2)
        add(piano(hz(62), 4.0, 0.5), t + 0.02, 0.25, 0.2)

# ---------------- title: choir swell on D major
t = SEC["title"]
add(choir([hz(62), hz(66), hz(69)], 7.0, a=1.0, r=2.5), t + 0.3, 0.55)
add(pad([hz(38), hz(50)], 7.5, a=0.4, r=2.5, bright=600), t + 0.5, 0.6)

# ---------------- beach: melancholic piano
a, b = SEC["beach"], SEC["memories"]
beat = 3.2


def beach_ch(ch, t, d):
    add(pad([hz(n) for n in ch[1:]], d + 0.8, a=0.8, r=0.9), t, 0.45)
    add(piano(hz(ch[0] - 12), 3.0, 0.5), t, 0.5)
    for j, n in enumerate([ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12]):
        add(piano(hz(n), 2.5, 0.55), t + j * d / 4, 0.45, [-.3, .1, .3, -.1][j])


chord_seq(a, b, [Dm, Bb, Fm, C], beat, beach_ch)
melody = [(0, 74), (1.6, 72), (3.2, 70), (4.8, 69), (6.4, 69), (8.0, 72), (9.6, 67), (11.2, 64), (12.8, 74), (14.4, 76),
          (16.0, 77), (17.6, 76), (19.2, 74), (20.8, 72), (22.4, 69)]
for (dt, n) in melody:
    if a + dt < b - 1:
        add(piano(hz(n), 3.0, 0.7), a + 0.8 + dt, 0.35, 0.0)

# ---------------- memories: warm nostalgic arpeggios
a, b = SEC["memories"], SEC["hard"]
beat = 3.15


def mem_ch(ch, t, d):
    add(pad([hz(n) for n in ch[1:]], d + 1.0, a=0.6, r=1.0, bright=1800), t, 0.4)
    add(strings([hz(ch[0])], d + 0.8, a=0.6, r=0.8), t, 0.5)
    for j in range(8):
        n = [ch[1], ch[2], ch[3], ch[2] + 12, ch[3] + 12, ch[2] + 12, ch[3], ch[2]][j] + 12
        add(piano(hz(n), 1.6, 0.4), t + j * d / 8, 0.38, [-.3, -.1, .1, .3, .2, 0, -.2, -.1][j])


chord_seq(a, b, [D, A, Bm, G], beat, mem_ch)

# ---------------- hard days: cold low strings + sparse minor piano
a, b = SEC["hard"], SEC["growth"]
beat = 6.3


def hard_ch(ch, t, d):
    add(strings([hz(ch[0] - 12), hz(ch[1] - 12), hz(ch[2])], d + 1.5, a=2.0, r=1.5), t, 0.55)
    add(pad([hz(ch[0] - 12)], d + 1, a=1.5, r=1.5, bright=400), t, 0.5)
    add(piano(hz(ch[3] + 12), 5.0, 0.45), t + d * 0.5, 0.35, 0.2)


chord_seq(a, b, [Dm, Gm, Bb, A7], beat, hard_ch)

# ---------------- growth: building pulse into the numbers
a, b = SEC["growth"], SEC["newera"]
bpm = 92
spb = 60 / bpm
num_start = None
for s in TLJ["sfx"]:
    if s[0] == "riser.wav":
        num_start = s[1] + 1.6
n_beats = int((b - a) / spb)
for k in range(n_beats):
    t = a + k * spb
    prog_ = k / max(1, n_beats)
    ch = [Bm, G, D, A][(k // 8) % 4]
    if k % 8 == 0:
        add(strings([hz(ch[0]), hz(ch[1]), hz(ch[2])], spb * 8 + 0.5, a=0.4, r=0.6), t, 0.4 + 0.3 * prog_)
        add(pad([hz(n) for n in ch[1:]], spb * 8 + 0.5, a=0.3, r=0.6, bright=2200), t, 0.35)
    if k % 2 == 0:
        add(piano(hz(ch[k // 2 % 3 + 1] + 12), 1.0, 0.45), t, 0.3 + 0.2 * prog_, -0.2)
    add(piano(hz(ch[(k + 1) % 3 + 1] + 24), 0.8, 0.3), t + spb / 2, 0.2 + 0.2 * prog_, 0.25)
    if num_start and t >= num_start - 4 * spb:
        add(kick(0.8), t, 0.6)
        if k % 2 == 1:
            add(soft_clap(), t, 0.5, 0.1)
    elif k % 4 == 0 and prog_ > 0.15:
        add(kick(0.5), t, 0.4)
if num_start:
    add(choir([hz(62), hz(66), hz(69)], 11.0, a=0.3, r=2.5), num_start, 0.45)

# ---------------- new era: uplifting
a, b = SEC["newera"], SEC["final"]
spb = 60 / 84
beat = spb * 8
add(choir([hz(66), hz(69), hz(74)], 6.0, a=0.6, r=2.0), a + 0.2, 0.4)


def era_ch(ch, t, d):
    add(pad([hz(n) for n in ch[1:]], d + 0.8, a=0.5, r=0.8, bright=2400), t, 0.4)
    add(strings([hz(ch[0]), hz(ch[1]), hz(ch[3])], d + 0.6, a=0.6, r=0.8), t, 0.4)
    add(choir([hz(ch[2] + 12), hz(ch[3] + 12)], d + 0.5, a=0.6, r=0.9), t, 0.25)
    for j in range(8):
        n = [ch[1], ch[2], ch[3], ch[2] + 12, ch[3] + 12, ch[2] + 12, ch[3], ch[2]][j] + 12
        add(piano(hz(n), 1.4, 0.45), t + j * d / 8, 0.36, [-.3, -.1, .1, .3, .2, 0, -.2, -.1][j])
    for j in range(8):
        add(kick(0.55), t + j * d / 8, 0.32)
        if j % 2 == 1:
            add(soft_clap(0.8), t + j * d / 8, 0.35, -0.1)


chord_seq(a, b, [D, A, Bm, G], beat, era_ch)

# ---------------- final: piano alone, resolve
a, b = SEC["final"], SEC["end"]
for j, (dt, ch) in enumerate([(0, D), (4.0, G), (8.0, Bm), (12.0, A), (16.0, D)]):
    t = a + dt
    add(pad([hz(n) for n in ch[1:]], 5.5 if j < 4 else 9, a=1.0, r=2.5), t, 0.35)
    for k, n in enumerate([ch[1], ch[2], ch[3], ch[2] + 12]):
        add(piano(hz(n + 12), 4.0 if j < 4 else 8, 0.5), t + k * 0.45, 0.35, [-.3, -.1, .1, .3][k])
add(piano(hz(50), 9.0, 0.7), a + 16.0, 0.45)
add(choir([hz(62), hz(66), hz(69)], 8.0, a=1.5, r=4.0), a + 15.0, 0.3)


# ---------------- reverb + export (no ducking here; the mixer ducks)
def reverb(x, wet=0.3):
    out = np.zeros_like(x)
    for d, g in [(1557, .84), (1617, .83), (1491, .84), (1422, .82), (1277, .81), (1356, .82)]:
        dd = int(d * SR / 25000)
        out += lfilter([1], [1] + [0] * (dd - 1) + [-g], x)
    out /= 6
    for d in (225, 556):
        dd = int(d * SR / 25000)
        out = lfilter([-0.5] + [0] * (dd - 1) + [1], [1] + [0] * (dd - 1) + [-0.5], out)
    return x * (1 - wet) + out * wet


mix[:, 0] = reverb(mix[:, 0], 0.32)
mix[:, 1] = reverb(np.roll(mix[:, 1], 300), 0.32)
mix /= np.max(np.abs(mix)) + 1e-9
wavfile.write(os.path.join(WORK, "score.wav"), SR, (mix * 0.9 * 32767).astype(np.int16))
print("score", TOTAL)
