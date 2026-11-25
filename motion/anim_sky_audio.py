"""Original soundtrack (royalty-free) for the animated «سماء الأمل» story — 12 s, synced to anim_sky.py.

Bm ambience → a rising twinkle for every star → riser → burst (impact + choir 'aah' + full chord) on the gold star
→ warm D–A–Bm–G progression with choir and piano → soft ending.
"""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, lfilter

SR = 48000
DUR = 12.0
N = int(SR * DUR)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "thumbnail", "story_sky_audio.wav")
rng = np.random.default_rng(5)
mix = np.zeros((N, 2), np.float32)


def hz(note):  # MIDI → Hz
    return 440.0 * 2 ** ((note - 69) / 12)


def add(sig, at, gain=1.0, pan=0.0):
    s = int(at * SR)
    if s >= N:
        return
    sig = sig[: N - s]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    mix[s:s + len(sig), 0] += sig * gain * l * 1.41
    mix[s:s + len(sig), 1] += sig * gain * r * 1.41


def env(n, a, r, sustain=True):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-3))
    if r:
        e *= np.clip((n / SR - t) / r, 0, 1)
    return e


def piano(f, d, vel=1.0):
    t = np.arange(int(SR * d)) / SR
    x = sum(a * np.sin(2 * np.pi * f * k * t + 0.002 * k) * np.exp(-t * (1.2 + k * 0.9))
            for k, a in [(1, 1), (2, .5), (3, .22), (4, .12), (5, .05)])
    x *= 1 - np.exp(-t * 300)
    return x * vel


def bell(f, d, vel=1.0):
    t = np.arange(int(SR * d)) / SR
    x = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (2.5 + k)) for k, a in [(1, 1), (2.76, .35), (5.4, .12)])
    return x * (1 - np.exp(-t * 500)) * vel


def pad(freqs, d, a=1.2, r=1.2):
    n = int(SR * d)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0, 0.12):
            ff = f * 2 ** (det / 12)
            x += np.sin(2 * np.pi * ff * t + rng.random() * 6) + 0.35 * np.sin(2 * np.pi * 2 * ff * t)
    x = sosfilt(butter(2, 1600, "low", fs=SR, output="sos"), x)
    return x * env(n, a, r) / (len(freqs) * 3)


FORMANTS = [(800, 80, 1.0), (1150, 90, 0.5), (2900, 120, 0.25), (3900, 130, 0.12)]  # vowel 'aa'


def choir(freqs, d, a=0.8, r=1.5):
    """Additive 'aah' choir: harmonics shaped by vowel formants, vibrato, 3 detuned voices per note."""
    n = int(SR * d)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f0 in freqs:
        for v in range(3):
            vib = 1 + 0.006 * np.sin(2 * np.pi * (5.0 + v * 0.3) * t + v) + (v - 1) * 0.004
            ph = 2 * np.pi * f0 * np.cumsum(vib) / SR
            k = 1
            while f0 * k < 5000:
                fk = f0 * k
                amp = sum(g * np.exp(-((fk - fc) / bw) ** 2) for fc, bw, g in FORMANTS) + 0.02
                x += amp / k ** 0.3 * np.sin(k * ph)
                k += 1
    x = sosfilt(butter(2, [120, 6000], "band", fs=SR, output="sos"), x)
    return x * env(n, a, r) / (len(freqs) * 3)


def noise_riser(d):
    n = int(SR * d)
    t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    out = np.zeros(n)
    blocks = 80
    edges = np.linspace(0, n, blocks + 1).astype(int)
    for i in range(blocks):
        fc = 300 * (20 ** (i / blocks))
        sos = butter(2, [fc * 0.7, min(SR / 2 - 100, fc * 1.4)], "band", fs=SR, output="sos")
        out[edges[i]:edges[i + 1]] = sosfilt(sos, nz[edges[i]:edges[i + 1]])
    tone = np.sin(2 * np.pi * np.cumsum(220 * 4 ** (t / d)) / SR) * 0.3
    return (out + tone) * (t / d) ** 2.2


def impact(d=2.5):
    t = np.arange(int(SR * d)) / SR
    sub = np.sin(2 * np.pi * np.cumsum(45 + 80 * np.exp(-t * 14)) / SR) * np.exp(-t * 2.2)
    nz = sosfilt(butter(2, 3000, "low", fs=SR, output="sos"), rng.standard_normal(len(t))) * np.exp(-t * 7) * 0.45
    shimmer = sosfilt(butter(2, 7000, "high", fs=SR, output="sos"), rng.standard_normal(len(t))) * np.exp(-t * 1.8) * 0.12
    return sub + nz + shimmer


def whoosh(d=0.6):
    t = np.arange(int(SR * d)) / SR
    x = sosfilt(butter(2, [600, 4000], "band", fs=SR, output="sos"), rng.standard_normal(len(t)))
    return x * np.sin(np.pi * t / d) ** 2


def heartbeat(d=0.5):
    t = np.arange(int(SR * d)) / SR
    return np.sin(2 * np.pi * np.cumsum(55 + 40 * np.exp(-t * 30)) / SR) * np.exp(-t * 9)


# --- harmony (D major, opening on Bm for longing) ---
Bm, G, D, A = [47, 54, 59, 62], [43, 50, 55, 59], [50, 57, 62, 66], [45, 52, 57, 61]

# 0 – 5 s : longing
add(pad([hz(n) for n in Bm], 5.3, a=1.5, r=0.6), 0.0, 0.55)
add(pad([hz(38)], 5.2, a=2, r=0.5), 0.0, 0.35)              # low D drone
add(whoosh(0.7), 0.5, 0.25, -0.3)                            # title
add(bell(hz(78), 2.0), 1.1, 0.25, 0.2)                       # title shimmer (F#6)
for i, at in enumerate(np.arange(0.0, 5.0, 0.6)):           # gentle piano ostinato
    add(piano(hz([71, 74, 78, 74][i % 4]), 1.4, 0.35), at, 0.5, 0.25)
# a twinkle for every star as it appears (rising pentatonic) — 4 figures x 7 stars from 1.8 s, 0.6 s each
scale = [74, 76, 78, 81, 83, 86, 88, 90, 93, 95]
for fi in range(4):
    for si in range(7):
        at = 1.8 + fi * 0.6 + si / 7 * 0.6
        note = scale[min(len(scale) - 1, (fi * 7 + si) // 3)]
        add(bell(hz(note), 1.2, 0.5), at, 0.22, rng.uniform(-0.6, 0.6))
for at in np.arange(1.8, 5.0, 0.5):                          # soft heartbeat under the build
    add(heartbeat(), at, 0.35 * (at - 1.5) / 3.5)
add(noise_riser(1.3), 3.75, 0.3)                             # build into the star
add(choir([hz(n) for n in [62, 66, 69]], 1.4, a=1.2, r=0.2), 3.75, 0.35)

# 5 s : the gold star
add(impact(), 5.0, 0.8)
add(bell(hz(86), 3.0), 5.0, 0.35, 0.4)
add(bell(hz(90), 3.0), 5.06, 0.25, -0.4)
# 5 – 12 s : warm, emotional progression with choir
for (ch, at, d) in [(D, 5.0, 2.0), (A, 7.0, 1.8), (Bm, 8.8, 1.6), (G, 10.4, 1.6)]:
    add(pad([hz(n) for n in ch], d + 0.6, a=0.15, r=0.7), at, 0.5)
    add(choir([hz(n + 12) for n in ch[1:]], d + 0.6, a=0.25, r=0.8), at, 0.55)
    add(pad([hz(ch[0] - 12)], d + 0.4, a=0.1, r=0.5), at, 0.4)
    for j, n in enumerate([ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 24]):
        add(piano(hz(n), 1.6, 0.6), at + j * d / 4, 0.4, [-0.3, 0.1, 0.3, -0.1][j])
add(whoosh(0.5), 5.9, 0.18, 0.3)                              # message
add(bell(hz(81), 1.0), 6.55, 0.3)                             # button pop
add(bell(hz(86), 1.2), 6.62, 0.2)

# --- reverb (stereo comb + allpass), master ---
def reverb(x, wet=0.3):
    out = np.zeros_like(x)
    for d, g in [(1557, .82), (1617, .81), (1491, .82), (1422, .80), (1277, .79), (1356, .80)]:
        dd = int(d * SR / 25000)
        out += lfilter([1], [1] + [0] * (dd - 1) + [-g], x)
    out /= 6
    for d in (225, 556):
        dd = int(d * SR / 25000)
        out = lfilter([-0.5] + [0] * (dd - 1) + [1], [1] + [0] * (dd - 1) + [-0.5], out)
    return x * (1 - wet) + out * wet


mix[:, 0] = reverb(mix[:, 0], 0.35)
mix[:, 1] = reverb(np.roll(mix[:, 1], 240), 0.35)
fade = np.ones(N)
fade[-int(1.5 * SR):] = np.linspace(1, 0, int(1.5 * SR)) ** 1.5
fade[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
mix *= fade[:, None]
mix /= np.max(np.abs(mix)) + 1e-9
wavfile.write(OUT, SR, (mix * 0.89 * 32767).astype(np.int16))
print("wrote", OUT)
