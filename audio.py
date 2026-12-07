#!/usr/bin/env python3
"""Astral Age — original synth-pad soundtrack (60 s, stereo 44.1 kHz).

All synthesis, no samples: detuned-saw chord pads (Am9 - Fmaj7 - Cmaj7 -
Gadd9, 15 s each), a slow pentatonic pluck arpeggio with echo, and a high
shimmer. Written as 16-bit stereo WAV to audio.wav.
"""
import numpy as np

SR = 44100
DUR = 60
N = SR * DUR
t = np.arange(N) / SR

# Chord progression: (root midi, [intervals in semitones])
CHORDS = [
    (57, [0, 3, 7, 10, 14]),   # Am9  (A2)
    (53, [0, 4, 7, 11]),       # Fmaj7 (F2)
    (48, [0, 4, 7, 11, 14]),   # Cmaj7 (C2)
    (55, [0, 4, 7, 14]),       # Gadd9 (G2)
]


def midi_freq(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def one_pole(x, a=0.998):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = a * acc + (1 - a) * x[i]
        y[i] = acc
    return y


def pad():
    sig = np.zeros(N)
    seg = N // 4
    for ci, (root, ivs) in enumerate(CHORDS):
        s0, s1 = ci * seg, min(N, (ci + 1) * seg + SR * 2)
        tt = np.arange(s1 - s0) / SR
        chord = np.zeros(s1 - s0)
        for iv in ivs:
            f = midi_freq(root + iv)
            for det in (-0.06, 0.0, 0.06):
                chord += np.sin(2 * np.pi * f * (1 + det / 100) * tt)
            chord += 0.5 * np.sin(2 * np.pi * f * 2 * tt)  # octave shimmer
        chord /= len(ivs) * 3.2
        # slow swell in, gentle out, 2 s crossfade handled by overlap add
        env = np.minimum(1.0, tt / 2.5) * np.minimum(
            1.0, np.maximum(0.0, (s1 - s0) / SR - tt) / 2.5 + 0.0)
        env = np.clip(env, 0, 1)
        # slow tremolo
        env *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * tt + ci)
        sig[s0:s1] += chord * env
    # soften with one-pole lowpass (cheap analogue-ish smoothing)
    sig = one_pole(sig, 0.9992)
    return sig * 0.5


def arpeggio():
    sig = np.zeros(N)
    scale = [69, 72, 74, 76, 79, 81, 84, 86, 88]  # A minor pentatonic
    step = 0.5
    idx = 0
    notes = [0, 2, 4, 6, 7, 5, 3, 1]
    tt = 0.0
    while tt < DUR:
        m = scale[notes[idx % len(notes)] % len(scale)] + 12 * (idx // 16 % 2)
        f = midi_freq(m)
        start = int(tt * SR)
        ln = int(1.4 * SR)
        seg_t = np.arange(ln) / SR
        pluck = (np.sin(2 * np.pi * f * seg_t)
                 + 0.4 * np.sin(2 * np.pi * f * 2 * seg_t)) \
            * np.exp(-seg_t * 3.2)
        end = min(N, start + ln)
        sig[start:end] += pluck[:end - start] * 0.16
        idx += 1
        tt += step
    # simple echo: two delayed copies
    for delay, gain in ((0.375, 0.35), (0.75, 0.18)):
        d = int(delay * SR)
        sig[d:] += sig[:-d] * gain
    return sig


def shimmer():
    sig = np.zeros(N)
    for f in (1318.5, 1975.5, 2637.0):
        sig += 0.05 * np.sin(2 * np.pi * f * t) \
            * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * t + f))
    return sig


mix = pad() + arpeggio() + shimmer()
# gentle fade in/out
fade = np.minimum(1.0, t / 1.5) * np.minimum(1.0, (DUR - t) / 2.0)
mix *= fade
peak = np.max(np.abs(mix))
mix = mix / peak * 0.85
stereo = np.stack([mix, mix * 0.97], axis=1)
pcm = (stereo * 32767).astype(np.int16)

import wave
with wave.open("audio.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f"audio.wav: {DUR}s stereo {SR}Hz, peak {peak:.3f} -> normalized 0.85")
