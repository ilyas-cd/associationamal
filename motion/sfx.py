"""Synthesize original sound effects (royalty-free) for the Amal video."""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, lfilter

SR = 48000
OUT = os.path.join(os.path.dirname(__file__), "sfx")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def norm(x, peak=0.9):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def stereo(x, width=0.0):
    l = x
    r = np.roll(x, int(width * SR)) if width else x
    return np.stack([l, r], 1)


def save(name, x):
    if x.ndim == 1:
        x = stereo(x)
    wavfile.write(os.path.join(OUT, name), SR, (norm(x) * 32767).astype(np.int16))


def sweep_filter(noise, f0, f1, q=2.0, blocks=200):
    """Band-pass noise with a centre frequency gliding from f0 to f1."""
    out = np.zeros_like(noise)
    n = len(noise)
    edges = np.linspace(0, n, blocks + 1).astype(int)
    zi = None
    for i in range(blocks):
        fc = f0 * (f1 / f0) ** (i / blocks)
        bw = fc / q
        sos = butter(2, [max(20, fc - bw / 2), min(SR / 2 - 100, fc + bw / 2)], "band", fs=SR, output="sos")
        seg = noise[edges[i]:edges[i + 1]]
        out[edges[i]:edges[i + 1]] = sosfilt(sos, seg)
    return out


# --- whoosh: airy swish, rises then falls -------------------------------
def whoosh(d=0.7, f0=300, f1=3500, name="whoosh.wav"):
    tt = t(d)
    x = sweep_filter(rng.standard_normal(len(tt)), f0, f1, q=1.5)
    env = np.sin(np.pi * (tt / d) ** 0.7) ** 2
    x = x * env
    save(name, np.stack([x * np.linspace(1.2, 0.6, len(x)), x * np.linspace(0.6, 1.2, len(x))], 1))


whoosh()
whoosh(0.45, 600, 5000, "swoosh_short.wav")

# --- pop: soft bubbly UI pop --------------------------------------------
def pop(f=900, name="pop.wav"):
    tt = t(0.18)
    freq = f * (1 + 1.2 * np.exp(-tt * 60))
    ph = 2 * np.pi * np.cumsum(freq) / SR
    x = np.sin(ph) * np.exp(-tt * 28)
    click = rng.standard_normal(len(tt)) * np.exp(-tt * 900) * 0.3
    save(name, x + click)


pop(900, "pop.wav")
pop(650, "pop_low.wav")
pop(1200, "pop_high.wav")

# --- chime: warm bell arpeggio (hopeful, major) ---------------------------
def bell(f, d, amp=1.0):
    tt = t(d)
    partials = [(1, 1), (2.0, 0.45), (3.01, 0.25), (4.2, 0.12), (5.4, 0.06)]
    x = sum(a * np.sin(2 * np.pi * f * p * tt) * np.exp(-tt * (1.6 + p * 0.9)) for p, a in partials)
    x *= 1 - np.exp(-tt * 400)
    return amp * x


def chime(notes, gap, d=2.6, name="chime.wav"):
    total = np.zeros(int(SR * (d + gap * len(notes))))
    for i, f in enumerate(notes):
        b = bell(f, d, 1 - i * 0.08)
        s = int(SR * gap * i)
        total[s:s + len(b)] += b
    # simple stereo reverb-ish tail
    l = lfilter([1], [1] + [0] * 2399 + [-0.35], total)
    r = lfilter([1], [1] + [0] * 3299 + [-0.33], total)
    save(name, np.stack([l, r], 1))


chime([523.25, 659.25, 783.99, 1046.5], 0.11, name="chime.wav")      # C E G C
chime([783.99, 1046.5], 0.08, 1.6, name="ding.wav")

# --- riser: noise + tone swelling up, for build-ups -----------------------
def riser(d=1.6, name="riser.wav"):
    tt = t(d)
    nz = sweep_filter(rng.standard_normal(len(tt)), 200, 6000, q=1.2)
    freq = 200 * (8 ** (tt / d))
    tone = np.sin(2 * np.pi * np.cumsum(freq) / SR) * 0.25
    env = (tt / d) ** 2.2
    x = (nz + tone) * env
    x[-int(SR * 0.02):] *= np.linspace(1, 0, int(SR * 0.02))
    save(name, x)


riser()

# --- soft impact / boom for logo reveal -----------------------------------
def impact(name="impact.wav"):
    tt = t(1.4)
    freq = 55 + 90 * np.exp(-tt * 18)
    sub = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-tt * 3.2)
    nz = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), rng.standard_normal(len(tt))) * np.exp(-tt * 9) * 0.5
    save(name, sub + nz)


impact()

# --- shimmer: sparkly glitter for text reveals ----------------------------
def shimmer(d=1.0, name="shimmer.wav"):
    x = np.zeros(int(SR * d))
    for _ in range(26):
        f = rng.uniform(2200, 5200)
        s = int(rng.uniform(0, d - 0.35) * SR)
        b = bell(f, 0.35, rng.uniform(0.2, 0.5))
        x[s:s + len(b)] += b
    env = np.sin(np.pi * t(d) / d)
    save(name, x * env)


shimmer()

# --- soft background music bed (ambient, hopeful, loops) ------------------
def music(d=56.0, name="music_bed.wav"):
    tt = t(d)
    # I - V - vi - IV in C major, 4s per chord
    chords = [[261.63, 329.63, 392.0], [196.0, 246.94, 392.0], [220.0, 261.63, 329.63], [174.61, 261.63, 349.23]]
    pad = np.zeros(len(tt))
    seg = int(SR * 4)
    fade = int(SR * 0.8)
    for i in range(int(d // 4)):
        ch = chords[i % 4]
        s = i * seg
        tc = np.arange(seg + fade) / SR
        tone = sum(np.sin(2 * np.pi * f * tc + np.sin(2 * np.pi * 0.2 * tc) * 0.4) + 0.3 * np.sin(2 * np.pi * f * 2.003 * tc) for f in ch)
        tone += 0.5 * np.sin(2 * np.pi * ch[0] / 2 * tc)
        env = np.minimum(1, np.minimum(tc / 0.8, (seg + fade) / SR - tc) / 0.8)
        e = min(len(pad), s + len(tone))
        pad[s:e] += (tone * env)[: e - s]
    pad = sosfilt(butter(2, 1800, "low", fs=SR, output="sos"), pad)
    # gentle plucked arpeggio
    arp = np.zeros(len(tt))
    step = 0.5
    for k in range(int(d / step)):
        ch = chords[int(k * step // 4) % 4]
        f = ch[k % 3] * 2
        b = bell(f, 1.2, 0.18)
        s = int(k * step * SR)
        e = min(len(arp), s + len(b))
        arp[s:e] += b[: e - s]
    x = pad * 0.6 + arp
    l = lfilter([1], [1] + [0] * 4799 + [-0.3], x)
    r = lfilter([1], [1] + [0] * 6599 + [-0.3], x)
    save(name, np.stack([l, r], 1) * 0.8)


music()
print("sfx written to", OUT, sorted(os.listdir(OUT)))
