# Owner: Arpa
# Generates every music loop and sound effect in assets/music and assets/sounds.
# Everything is synthesized from scratch (no downloaded audio), so there are no
# licensing issues. The .wav files are committed, so you only need to run this
# again if you change a sound:
#
#     pip install numpy
#     python tools/make_sounds.py

import os
import wave

import numpy as np

SR = 22050
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUND_DIR = os.path.join(ROOT, "assets", "sounds")
MUSIC_DIR = os.path.join(ROOT, "assets", "music")
rng = np.random.default_rng(581)


# ---------- building blocks ----------

def midi(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def times(dur):
    return np.arange(max(1, int(SR * dur))) / SR


def env(n, attack=0.005, release=0.03):
    """Fade in/out so notes never click."""
    e = np.ones(n)
    a = min(n, max(1, int(SR * attack)))
    r = min(n, max(1, int(SR * release)))
    e[:a] *= np.linspace(0, 1, a)
    e[-r:] *= np.linspace(1, 0, r)
    return e


def osc(freq, dur, shape="sine"):
    """Oscillator. freq can be a number or an array (for pitch slides)."""
    n = len(times(dur))
    f = np.full(n, float(freq)) if np.isscalar(freq) else np.asarray(freq)[:n]
    phase = 2 * np.pi * np.cumsum(f) / SR
    if shape == "sine":
        return np.sin(phase)
    if shape == "square":
        return np.sign(np.sin(phase))
    if shape == "tri":
        return 2 / np.pi * np.arcsin(np.sin(phase))
    if shape == "saw":
        return 2 * ((phase / (2 * np.pi)) % 1) - 1
    raise ValueError(shape)


def smooth(x, k):
    """Cheap low-pass filter (moving average)."""
    return np.convolve(x, np.ones(k) / k, mode="same")


def noise(dur):
    return rng.uniform(-1, 1, len(times(dur)))


def place(parts, total):
    """Mix [(start_seconds, samples, gain)] into one clip."""
    out = np.zeros(int(SR * total))
    for start, x, gain in parts:
        i = int(SR * start)
        j = min(len(out), i + len(x))
        out[i:j] += gain * x[: j - i]
    return out


def save(folder, name, x, peak=0.8):
    os.makedirs(folder, exist_ok=True)
    loudest = np.max(np.abs(x)) or 1.0
    data = (np.clip(x / loudest * peak, -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(folder, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print(f"  {name}.wav  ({len(x) / SR:.1f}s)")


# ---------- instruments ----------

def epiano(note, dur):
    t = times(dur)
    f = midi(note)
    x = (np.sin(2 * np.pi * f * t)
         + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-6 * t)
         + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-14 * t))
    x *= np.exp(-2.2 * t) * (1 + 0.06 * np.sin(2 * np.pi * 4.5 * t))
    return x * env(len(t), 0.004, 0.06)


def vibes(note, dur):
    t = times(dur)
    f = midi(note)
    x = np.sin(2 * np.pi * f * t) + 0.15 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-10 * t)
    x *= np.exp(-1.8 * t) * (1 + 0.25 * np.sin(2 * np.pi * 6 * t))
    return x * env(len(t), 0.003, 0.08)


def bass(note, dur):
    t = times(dur)
    f = midi(note)
    x = np.sin(2 * np.pi * f * t) + 0.3 * osc(f, dur, "tri")
    return x * np.exp(-3 * t) * env(len(t), 0.004, 0.03)


def lead(note, dur):
    t = times(dur)
    x = osc(midi(note), dur, "square") * np.exp(-1.2 * t)
    return smooth(x, 5) * env(len(t), 0.004, 0.04)


def bell(note, dur, ratios=(1, 2.0, 2.76, 5.4), amps=(1, 0.35, 0.25, 0.1),
         decays=(2.2, 3, 5, 9)):
    t = times(dur)
    f = midi(note)
    x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-d * t)
            for r, a, d in zip(ratios, amps, decays))
    return x * env(len(t), 0.002, 0.05)


def kick():
    t = times(0.18)
    f = 45 + 70 * np.exp(-30 * t)
    return osc(f, 0.18) * np.exp(-18 * t)


def hat():
    t = times(0.05)
    x = noise(0.05)
    return (x - smooth(x, 6)) * np.exp(-70 * t)


def shaker():
    t = times(0.08)
    x = noise(0.08)
    return (x - smooth(x, 4)) * np.exp(-35 * t) * env(len(t), 0.01, 0.01)


def rim():
    t = times(0.04)
    return (np.sin(2 * np.pi * 1700 * t) + 0.4 * noise(0.04)) * np.exp(-80 * t)


def snare():
    t = times(0.18)
    return smooth(noise(0.18), 2) * np.exp(-20 * t) + 0.6 * np.sin(2 * np.pi * 190 * t) * np.exp(-25 * t)


# ---------- music ----------

# One tune shared by all three tracks, so rush hour sounds like the store
# music having a panic attack. (voicing, bass root) per bar, key of F.
PROG = [
    ([53, 57, 60, 64], 41),  # Fmaj7
    ([53, 57, 60, 62], 38),  # Dm7
    ([55, 58, 62, 65], 43),  # Gm7
    ([52, 55, 58, 62], 36),  # C9
    ([55, 57, 60, 64], 45),  # Am7
    ([54, 57, 60, 62], 38),  # D7
    ([55, 58, 62, 65], 43),  # Gm7
    ([52, 55, 58, 62], 36),  # C9
]

# (beat, note, length in beats) per bar
MELODY = [
    [(0, 69, 1), (1, 72, 1), (2, 76, 1.5), (3.5, 74, 0.5)],
    [(0, 72, 1), (1, 69, 1), (2, 65, 2)],
    [(0.5, 70, 0.5), (1, 69, 0.5), (1.5, 67, 0.5), (2, 70, 1), (3, 74, 1)],
    [(0, 72, 1.5), (1.5, 70, 0.5), (2, 67, 2)],
    [(0, 76, 1), (1, 72, 1), (2, 69, 1), (3, 67, 0.5), (3.5, 69, 0.5)],
    [(0, 66, 1.5), (1.5, 69, 0.5), (2, 72, 1), (3, 74, 1)],
    [(0, 77, 1.5), (1.5, 74, 0.5), (2, 70, 1), (3, 69, 1)],
    [(0, 67, 1), (1, 64, 1), (2.5, 72, 1)],
]


class Track:
    """Collects notes on a beat grid and renders a seamless loop."""

    def __init__(self, bpm, bars):
        self.beat = 60 / bpm
        self.length = int(SR * self.beat * 4 * bars)
        self.buf = np.zeros(self.length + SR * 3)

    def add(self, beat, x, gain):
        i = int(SR * beat * self.beat)
        self.buf[i:i + len(x)] += gain * x

    def render(self):
        out = self.buf[:self.length].copy()
        tail = self.buf[self.length:]
        out[:len(tail)] += tail  # notes ringing past the end wrap to the start
        return out


def store_music():
    """Smooth bossa-nova muzak, the official sound of every grocery store."""
    tr = Track(bpm=104, bars=16)
    b = tr.beat
    for bar in range(16):
        voicing, root = PROG[bar % 8]
        b0 = bar * 4
        for cb in ([0, 1.5, 3] if bar % 2 == 0 else [1, 2.5]):
            for n in voicing:
                tr.add(b0 + cb, epiano(n, b * 0.9), 0.10)
        for beat, n, d in [(0, root, 1.5), (1.5, root + 7, 0.5), (2, root + 7, 1.5), (3.5, root, 0.5)]:
            tr.add(b0 + beat, bass(n, d * b), 0.35)
        for k in range(8):
            tr.add(b0 + k * 0.5, shaker(), 0.08 if k % 2 else 0.05)
        tr.add(b0, kick(), 0.3)
        tr.add(b0 + 2, kick(), 0.2)
        for cb in ([0, 1.5, 3] if bar % 2 == 0 else [1, 2.5]):
            tr.add(b0 + cb, rim(), 0.08)
        up = 0 if bar < 8 else 12  # second time through, melody goes up an octave
        for beat, n, d in MELODY[bar % 8]:
            tr.add(b0 + beat, vibes(n + up, d * b + 0.6), 0.22 if bar < 8 else 0.15)
    return tr.render()


def menu_music():
    """Slower, sleepier version: chords, bass, and a vibraphone arpeggio."""
    tr = Track(bpm=88, bars=8)
    b = tr.beat
    for bar in range(8):
        voicing, root = PROG[bar]
        b0 = bar * 4
        for n in voicing:
            tr.add(b0, epiano(n, 3.8 * b), 0.09)
            tr.add(b0 + 2.5, epiano(n, 1.4 * b), 0.04)
        tr.add(b0, bass(root, 2 * b), 0.3)
        tr.add(b0 + 2, bass(root + 7, 2 * b), 0.25)
        tones = sorted(voicing)
        for k, idx in enumerate([0, 1, 2, 3, 3, 2, 1, 2]):
            tr.add(b0 + k * 0.5, vibes(tones[idx] + 12, 0.5), 0.07)
        for k in range(4):
            tr.add(b0 + k + 0.5, shaker(), 0.04)
        if bar % 2:
            tr.add(b0 + 3, rim(), 0.05)
    return tr.render()


def rush_music():
    """Rush hour: same tune, way too fast, with real drums."""
    tr = Track(bpm=150, bars=16)
    b = tr.beat
    for bar in range(16):
        voicing, root = PROG[bar % 8]
        b0 = bar * 4
        for k in range(4):
            tr.add(b0 + k, kick(), 0.35)
        tr.add(b0 + 1, snare(), 0.25)
        tr.add(b0 + 3, snare(), 0.25)
        for k in range(8):
            tr.add(b0 + k * 0.5, hat(), 0.08 if k % 2 else 0.05)
        for k in range(8):
            tr.add(b0 + k * 0.5, bass(root + (12 if k % 2 else 0), 0.45 * b), 0.3)
        for off in (0.5, 1.5, 2.5, 3.5):
            for n in voicing:
                tr.add(b0 + off, epiano(n + 12, 0.3 * b), 0.07)
        up = 0 if bar < 8 else 12
        for beat, n, d in MELODY[bar % 8]:
            tr.add(b0 + beat, lead(n + up, d * b), 0.14)
    return tr.render()


# ---------- sound effects ----------

def sfx_click():
    t = times(0.035)
    return osc(1200, 0.035, "tri") * np.exp(-80 * t) * env(len(t), 0.001, 0.005)


def sfx_add_item():
    # Grocery scanner "beep"
    x = smooth(osc(1850, 0.11, "square"), 3)
    return x * env(len(x), 0.004, 0.015)


def sfx_remove_item():
    t = times(0.12)
    return osc(np.linspace(900, 500, len(t)), 0.12) * np.exp(-15 * t) * env(len(t))


def sfx_clear_cart():
    t = times(0.4)
    hump = np.sin(np.pi * t / t[-1]) ** 2
    whoosh = smooth(noise(0.4), 8) * hump
    slide = 0.3 * osc(np.linspace(600, 150, len(t)), 0.4) * hump
    return whoosh + slide


def sfx_wrong_item():
    buzz = smooth(osc(140, 0.09, "square"), 4) * env(len(times(0.09)), 0.003, 0.01)
    return place([(0, buzz, 1), (0.14, buzz, 1)], 0.24)


def sfx_squeak(low, high):
    # Sneaker squeak on shiny store floor
    t = times(0.08)
    f = np.linspace(low, high, len(t)) * (1 + 0.03 * np.sin(2 * np.pi * 45 * t))
    return osc(f, 0.08) * np.sin(np.pi * t / t[-1])


def sfx_cart_roll():
    # Wobbly shopping cart wheel
    t = times(0.32)
    rattle = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 28 * t))
    return smooth(noise(0.32), 6) * rattle * np.sin(np.pi * t / t[-1])


def sfx_tick(freq):
    t = times(0.06)
    return (np.sin(2 * np.pi * freq * t) * np.exp(-60 * t)
            + 0.3 * np.sin(2 * np.pi * freq * 2.5 * t) * np.exp(-90 * t))


def sfx_checkout():
    # "Ka-ching!" cash register
    t = times(0.05)
    clack = smooth(noise(0.05), 3) * np.exp(-60 * t)
    drawer = smooth(noise(0.15), 20) * env(len(times(0.15)), 0.01, 0.1)
    ratios, amps, decays = (1, 2.4, 3.9), (1, 0.4, 0.2), (3, 5, 8)
    return place([
        (0, clack, 0.6),
        (0.03, drawer, 0.25),
        (0.09, bell(96, 1.2, ratios, amps, decays), 0.5),
        (0.16, bell(100, 1.1, ratios, amps, decays), 0.35),
    ], 1.4)


def sfx_sparkle():
    notes = [84, 88, 91, 96, 100]
    return place([(i * 0.05, vibes(n, 0.6), 0.4) for i, n in enumerate(notes)], 0.9)


def sfx_time_up():
    # Sad trombone: wah wah wah wahhhh
    parts, start = [], 0.0
    for note, dur in [(58, 0.4), (57, 0.4), (56, 0.4), (55, 1.2)]:
        t = times(dur)
        f = midi(note) * 2 ** (-0.4 * np.exp(-25 * t) / 12)  # slides up into each note
        if dur > 1:
            f = f * (1 + 0.015 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.3))
        bright = 1 - np.exp(-6 * t)  # the "wah"
        x = bright * osc(f, dur, "saw") + (1 - bright) * osc(f, dur)
        x = smooth(x, 8) * env(len(t), 0.03, 0.12)
        parts.append((start, x, 1))
        start += dur
    return place(parts, start + 0.1)


def sfx_order_start():
    # "Ding-dong-ding" store PA chime: attention shoppers!
    soft = dict(ratios=(1, 2, 3), amps=(1, 0.2, 0.05), decays=(1.6, 3, 6))
    return place([(i * 0.45, bell(n, 1.6, **soft), 1) for i, n in enumerate([79, 76, 72])], 2.5)


def sfx_rush_start():
    soft = dict(ratios=(1, 2, 3), amps=(1, 0.2, 0.05), decays=(2.5, 4, 7))
    notes = [(0, 72), (0.11, 76), (0.22, 79), (0.33, 84), (0.6, 84), (0.71, 84)]
    return place([(s, bell(n, 0.8, **soft), 1) for s, n in notes], 1.6)


def sfx_day_complete():
    tune = [(0, 67, 0.12), (0.13, 72, 0.12), (0.26, 76, 0.12), (0.39, 79, 0.3),
            (0.72, 76, 0.12), (0.85, 79, 0.9)]
    parts = [(s, lead(n, d), 0.5) for s, n, d in tune]
    parts += [(0.85, epiano(n, 1.2), 0.25) for n in (60, 64, 67, 72)]
    parts += [(0.85, bass(48, 1.2), 0.5)]
    parts += [(1.0, sfx_sparkle(), 0.4)]
    return place(parts, 2.2)


def main():
    print("Music:")
    save(MUSIC_DIR, "menu", menu_music(), 0.7)
    save(MUSIC_DIR, "store", store_music(), 0.7)
    save(MUSIC_DIR, "rush", rush_music(), 0.7)

    print("Sound effects:")
    effects = {
        "click": (sfx_click(), 0.5),
        "add_item": (sfx_add_item(), 0.35),
        "remove_item": (sfx_remove_item(), 0.5),
        "clear_cart": (sfx_clear_cart(), 0.55),
        "wrong_item": (sfx_wrong_item(), 0.5),
        "squeak1": (sfx_squeak(2200, 3100), 0.22),
        "squeak2": (sfx_squeak(2500, 3400), 0.22),
        "squeak3": (sfx_squeak(1900, 2700), 0.22),
        "cart_roll": (sfx_cart_roll(), 0.4),
        "tick": (sfx_tick(1000), 0.5),
        "tock": (sfx_tick(1400), 0.65),
        "checkout": (sfx_checkout(), 0.75),
        "sparkle": (sfx_sparkle(), 0.45),
        "time_up": (sfx_time_up(), 0.7),
        "order_start": (sfx_order_start(), 0.6),
        "rush_start": (sfx_rush_start(), 0.65),
        "day_complete": (sfx_day_complete(), 0.75),
    }
    for name, (x, peak) in effects.items():
        save(SOUND_DIR, name, x, peak)


if __name__ == "__main__":
    main()
