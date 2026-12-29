#!/usr/bin/env python3
"""Generate firmware/sounds/*.wav (22050 Hz, 16-bit, mono). Standard library only."""
import math
import struct
import wave
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parent.parent / "firmware" / "sounds"
# name: (note frequencies in Hz, seconds between notes)
CHIMES = {
    "focus": ((523, 659, 784), 0.12),
    "deep_work": ((392, 523, 659, 784), 0.12),
    "break": ((784, 659), 0.15),
    "long_break": ((784, 659, 523), 0.18),
    "pause": ((587,), 0.1),
    "stop": ((523, 392), 0.12),
    "volume": ((784,), 0.1),
    "done": ((784, 988, 1175, 988, 1175), 0.16),
}
RING = 0.45  # seconds each note fades for


def render(notes, gap):
    samples = [0.0] * int(RATE * (gap * (len(notes) - 1) + RING))
    for n, freq in enumerate(notes):
        start = int(n * gap * RATE)
        for i in range(int(RING * RATE)):
            t = i / RATE
            envelope = min(1, t / 0.005) * math.exp(-8 * t) * min(1, (RING - t) / 0.02)
            tone = math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)
            samples[start + i] += envelope * tone
    peak = max(abs(s) for s in samples)
    return b"".join(struct.pack("<h", int(s / peak * 29000)) for s in samples)


OUT.mkdir(parents=True, exist_ok=True)
for name, (notes, gap) in CHIMES.items():
    with wave.open(str(OUT / (name + ".wav")), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(render(notes, gap))
