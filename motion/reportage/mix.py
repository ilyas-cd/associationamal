"""Audio mix: cleaned dialog (+ echo on the last word of the cold-open lines), beach ambience, sfx, ducked score.
Writes final_audio.wav (48 kHz stereo) and muxes reportage_v1.mp4.
"""
import json
import os
import subprocess
import sys

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, lfilter

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, "input", "reportage_work", "build")
SFX = os.path.join(ROOT, "motion", "sfx")
TL = json.load(open(os.path.join(WORK, "timeline.json")))
TOTAL = TL["total"]
N = int(SR * (TOTAL + 0.5))


def load(src, ss, dur, af=None):
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", src, "-vn", "-ac", "1", "-ar", str(SR)]
    if af:
        cmd += ["-af", af]
    cmd += ["-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def fade(x, a=0.03, b=0.05):
    n = len(x)
    ia, ib = min(n, int(a * SR)), min(n, int(b * SR))
    if ia:
        x[:ia] *= np.linspace(0, 1, ia)
    if ib:
        x[-ib:] *= np.linspace(1, 0, ib)
    return x


def voiced_rms(x):
    fr = 1024
    k = len(x) // fr
    if k == 0:
        return np.sqrt((x ** 2).mean() + 1e-12)
    e = np.sqrt((x[:k * fr].reshape(k, fr) ** 2).mean(1) + 1e-12)
    th = np.percentile(e, 60)
    return np.sqrt((e[e >= th] ** 2).mean())


def lp(x, fc):
    return sosfilt(butter(2, fc, "low", fs=SR, output="sos"), x)


def reverb(x, wet=0.35, size=1.0):
    out = np.zeros_like(x)
    for d, g in [(1557, .86), (1617, .85), (1491, .86), (1422, .84), (1277, .83), (1356, .84)]:
        dd = int(d * size * SR / 25000)
        out += lfilter([1], [1] + [0] * (dd - 1) + [-g], x)
    out /= 6
    for d in (225, 556):
        dd = int(d * SR / 25000)
        out = lfilter([-0.5] + [0] * (dd - 1) + [1], [1] + [0] * (dd - 1) + [-0.5], out)
    return x * (1 - wet) + out * wet


dlg = np.zeros((N, 2), np.float32)
vad = np.zeros(N, np.float32)
VOICE_AF = "highpass=f=85,lowpass=f=11000,afftdn=nf=-28:nr=14:tn=1,equalizer=f=220:t=q:w=1.2:g=-2,equalizer=f=3000:t=q:w=1.4:g=2.5,deesser=i=0.25,acompressor=threshold=-26dB:ratio=3:attack=6:release=160"
TARGET = 10 ** (-19 / 20)

starts = sorted(ev["at"] for ev in TL["a"])
for e in TL["a"]:
    nxt = min([t for t in starts if t > e["at"] + 0.01], default=1e9)
    extra = 0.0 if e.get("echo") else max(0.0, min(0.5, nxt - (e["at"] + e["dur"]) - 0.05))
    x = load(e["src"], e["ss"], e["dur"] + (0.6 if e.get("echo") else extra), VOICE_AF)
    x *= TARGET / voiced_rms(x)
    at = int(e["at"] * SR)
    if e.get("echo"):
        w0, w1 = e["echo"]
        cut = int((w1 - e["ss"] + 0.28) * SR)
        word = x[int((w0 - e["ss"]) * SR):min(len(x), cut)].copy()
        dry = fade(x[:cut].copy(), 0.03, 0.09)
        L = len(dry)
        dlg[at:at + L, 0] += dry
        dlg[at:at + L, 1] += dry
        vad[at:at + L] = 1
        # echo taps on the last word: ping-pong, darker and softer each time, into a long reverb
        tail = np.zeros(int(SR * 4.0), np.float32)
        tl2 = np.zeros((len(tail), 2), np.float32)
        wl = len(word)
        for k, (dly, g) in enumerate([(0.34, .55), (0.68, .38), (1.02, .26), (1.38, .17), (1.76, .10), (2.15, .06)]):
            seg = fade(lp(word, 5200 - k * 650).astype(np.float32), 0.01, 0.06) * g
            s = int(dly * SR)
            ch = k % 2
            tl2[s:s + wl, ch] += seg * 0.9
            tl2[s:s + wl, 1 - ch] += seg * 0.45
        tl2[:, 0] = reverb(tl2[:, 0], 0.55, 1.3)
        tl2[:, 1] = reverb(tl2[:, 1], 0.55, 1.35)
        s0 = at + int((w1 - e["ss"]) * SR) - int(0.30 * SR)
        e1 = min(N, s0 + len(tl2))
        dlg[s0:e1] += tl2[:e1 - s0]
    else:
        x = fade(x, 0.04, 0.25 if extra > 0.2 else 0.12)
        e1 = min(N, at + len(x))
        dlg[at:e1, 0] += x[:e1 - at]
        dlg[at:e1, 1] += x[:e1 - at]
        vad[at:e1] = 1
# narrator voice-over
VO_SRC = os.path.join(ROOT, "input", "reportage_work", "vo", "rec48.wav")
VO_AF = "highpass=f=80,lowpass=f=12000,afftdn=nf=-30:nr=10,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.4:g=2,deesser=i=0.3,acompressor=threshold=-24dB:ratio=3:attack=8:release=200"
for v in TL.get("vo", []):
    x = load(VO_SRC, v["ss"], v["dur"], VO_AF)
    x *= (10 ** (-18 / 20)) / voiced_rms(x)
    x = fade(x, 0.08, 0.4)
    st = np.stack([x, x], 1)
    st[:, 0] = reverb(st[:, 0], 0.18, 1.1)
    st[:, 1] = reverb(st[:, 1], 0.18, 1.15)
    at = int(v["at"] * SR)
    e1 = min(N, at + len(st))
    dlg[at:e1] += st[:e1 - at]
    vad[at:e1] = 1
# a touch of room on all dialog
for ch in range(2):
    dlg[:, ch] = reverb(dlg[:, ch], 0.08, 0.8)

# ambience (beach audio)
amb = np.zeros((N, 2), np.float32)
for a in TL["amb"]:
    x = load(a["file"], a["ss"], a["dur"], "highpass=f=60,lowpass=f=9000")
    x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * 10 ** (-33 / 20) * a["gain"]
    x = fade(x, a.get("fade", 0.5), a.get("fade", 0.5))
    s = int(a["at"] * SR)
    e1 = min(N, s + len(x))
    amb[s:e1, 0] += x[:e1 - s]
    amb[s:e1, 1] += np.roll(x, 400)[:e1 - s]

# synthetic sea + seagulls (the beach clips' own audio has a voice in it)
rng = np.random.default_rng(3)
sec = dict(TL["sections"])


def sea(dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal((n, 2)).astype(np.float32)
    lo = np.stack([sosfilt(butter(2, [80, 900], "band", fs=SR, output="sos"), noise[:, c]) for c in range(2)], 1)
    hi = np.stack([sosfilt(butter(2, [1500, 7000], "band", fs=SR, output="sos"), noise[:, c]) for c in range(2)], 1)
    # waves: slow swells (~7 s) with a hiss as each breaks
    sw = np.zeros(n)
    k = 0.0
    while k < dur:
        per = rng.uniform(5.5, 9.0)
        i0, i1 = int(k * SR), min(n, int((k + per) * SR))
        u = np.linspace(0, 1, i1 - i0)
        sw[i0:i1] = np.sin(np.pi * u) ** 2 * rng.uniform(0.6, 1.0)
        k += per * 0.8
    brk = np.clip(np.gradient(sw) * SR * 0.6, 0, 1)
    x = lo * (0.35 + 0.65 * sw)[:, None] + hi * (0.08 + 0.5 * brk + 0.12 * sw)[:, None]
    return x / (np.sqrt((x ** 2).mean()) + 1e-9) * 10 ** (-34 / 20)


def gull():
    d = rng.uniform(0.35, 0.6)
    t = np.arange(int(d * SR)) / SR
    f0 = rng.uniform(1700, 2300)
    f = f0 * (1 + 0.35 * np.sin(np.pi * t / d)) * (1 - 0.25 * t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)
    x *= (np.sin(np.pi * t / d) ** 0.7) * (1 + 0.35 * np.sin(2 * np.pi * 28 * t))
    x = sosfilt(butter(2, [900, 7000], "band", fs=SR, output="sos"), x)
    return x / np.max(np.abs(x))


def gulls(dur, every=(3.0, 7.0)):
    n = int(dur * SR)
    y = np.zeros((n, 2), np.float32)
    t = rng.uniform(0.8, 2.5)
    while t < dur - 1:
        far = rng.uniform(0.25, 0.6)
        pan = rng.uniform(-0.8, 0.8)
        for k in range(rng.integers(1, 4)):  # a call is 1-3 cries
            g = gull() * far * 10 ** (-38 / 20) * 8
            s0 = int((t + k * rng.uniform(0.35, 0.55)) * SR)
            e0 = min(n, s0 + len(g))
            if s0 < n:
                y[s0:e0, 0] += g[:e0 - s0] * (1 - pan) / 2
                y[s0:e0, 1] += g[:e0 - s0] * (1 + pan) / 2
        t += rng.uniform(*every)
    for c in range(2):
        y[:, c] = reverb(y[:, c], 0.4, 1.4)
    return y


def place(buf, x, at, fin=1.0, fout=1.0):
    x = x.copy()
    a, b = int(fin * SR), int(fout * SR)
    x[:a] *= np.linspace(0, 1, a)[:, None]
    x[-b:] *= np.linspace(1, 0, b)[:, None]
    s0 = int(at * SR)
    e0 = min(N, s0 + len(x))
    buf[s0:e0] += x[:e0 - s0]


for (a0, a1, fi, fo) in [(0.0, 3.8, 1.5, 1.2), (sec["beach"] - 0.5, sec["memories"] + 0.5, 1.5, 1.5),
                         (sec["final"] - 0.3, TOTAL, 1.5, 3.0)]:
    place(amb, sea(a1 - a0), a0, fi, fo)
    if a1 - a0 > 8:
        place(amb, gulls(a1 - a0), a0, fi, fo)

# sfx
sfx = np.zeros((N, 2), np.float32)
for name, at, g in TL["sfx"]:
    sr, y = wavfile.read(os.path.join(SFX, name))
    y = y.astype(np.float32) / 32768
    if y.ndim == 1:
        y = np.stack([y, y], 1)
    s = int(at * SR)
    e1 = min(N, s + len(y))
    sfx[s:e1] += y[:e1 - s] * g * 0.5

# score with ducking
sr, sc = wavfile.read(os.path.join(WORK, "score.wav"))
sc = sc.astype(np.float32) / 32768
sc = sc[:N] if len(sc) >= N else np.pad(sc, ((0, N - len(sc)), (0, 0)))
# smooth the VAD (attack 0.25 s, release 0.7 s) -> duck by ~-11 dB
duck = np.zeros(N, np.float32)
att, rel = 1 - np.exp(-1 / (0.25 * SR / 64)), 1 - np.exp(-1 / (0.7 * SR / 64))
v = vad[::64]
d = np.zeros_like(v)
cur = 0.0
for i, val in enumerate(v):
    cur += (val - cur) * (att if val > cur else rel)
    d[i] = cur
duck = np.repeat(d, 64)[:N]
music_gain = 0.42 * (1 - 0.72 * duck)
# keep the very start and the end soft
t = np.arange(N) / SR
music_gain *= np.clip(t / 2.0, 0, 1)
master = dlg * 1.0 + amb * 0.9 + sfx + sc * music_gain[:, None]
master[-int(2.5 * SR):] *= np.linspace(1, 0, int(2.5 * SR))[:, None]
tmp = os.path.join(WORK, "mix_raw.wav")
wavfile.write(tmp, SR, np.clip(master, -1, 1).astype(np.float32))
out = os.path.join(WORK, "final_audio.wav")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp, "-af",
                "acompressor=threshold=-18dB:ratio=2:attack=10:release=200,loudnorm=I=-15:TP=-1.5:LRA=11,alimiter=limit=0.89:level=false",
                "-ar", str(SR), out], check=True)
print("audio ready")
if "--mux" in sys.argv:
    vid = os.path.join(WORK, "video_text.mp4")
    final = os.path.join(ROOT, "thumbnail", "reportage", "reportage_v1.mp4")
    os.makedirs(os.path.dirname(final), exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", vid, "-i", out, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", final], check=True)
    print("wrote", final)
