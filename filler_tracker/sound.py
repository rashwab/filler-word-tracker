"""Sound effects, made from scratch with maths so there are no audio files to ship or license."""
import threading
import time

import numpy as np

COMBO_S = 6.0                                    # words closer together than this build a combo
SCALE = (0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24)  # major pentatonic: every step up sounds good
SOUNDS = {"chime": "Combo chime", "pop": "Pop", "boom": "Bass boom", "off": "Off"}


def make_sound(name: str, combo: int, rate: int) -> np.ndarray:
    """One effect as mono float32. A higher combo gives a higher, happier note."""
    lift = 2 ** (SCALE[min(combo, len(SCALE) - 1)] / 12)
    if name == "chime":
        t = np.arange(int(rate * 0.55)) / rate
        wave = np.zeros_like(t)
        for start, ratio in ((0.0, 1.0), (0.07, 1.5)):      # two quick notes, a fifth apart
            local = np.clip(t - start, 0, None)
            on = t >= start
            for harmonic, level in ((1, 1.0), (2, 0.35), (3, 0.12)):
                tone = np.sin(2 * np.pi * 784 * lift * ratio * harmonic * local)
                wave += on * level * tone * np.exp(-local * (7 + 5 * harmonic))
    elif name == "pop":
        t = np.arange(int(rate * 0.14)) / rate
        pitch = 420 * lift * (1 + 1.6 * np.exp(-t * 45))
        wave = np.sin(2 * np.pi * np.cumsum(pitch) / rate) * np.exp(-t * 32)
    else:
        t = np.arange(int(rate * 0.8)) / rate
        pitch = 52 + 110 * np.exp(-t * 22)
        wave = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(pitch) / rate)) * np.exp(-t * 5)
    edge = int(rate * 0.004)                                # short fades stop clicks
    wave[:edge] *= np.linspace(0, 1, edge)
    wave[-edge * 4:] *= np.linspace(1, 0, edge * 4)
    return (wave / np.abs(wave).max()).astype(np.float32)


class SoundPlayer:
    """Keeps one output stream open, so effects start fast and can overlap."""

    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.stream = None
        self.playing: list[list] = []                       # [samples, position]
        self.lock = threading.Lock()
        self.combo, self.last = -1, -COMBO_S * 2

    def next_combo(self) -> int:
        now = self.clock()
        self.combo = self.combo + 1 if now - self.last < COMBO_S else 0
        self.last = now
        return self.combo

    def open(self):
        if self.stream is not None and self.stream.active:
            return
        self.close()
        import sounddevice as sd
        rate = int(sd.query_devices(None, "output")["default_samplerate"])
        self.stream = sd.OutputStream(channels=1, samplerate=rate, dtype="float32",
                                      latency="low", callback=self._fill)
        self.stream.start()

    def play(self, name: str, volume: int):
        """Never raises: with no speakers the app should still flash and count."""
        combo = self.next_combo()
        if name == "off" or volume <= 0:
            return
        try:
            self.open()
            samples = make_sound(name, combo, int(self.stream.samplerate)) * (volume / 100)
        except Exception as e:
            print("Couldn't play the sound:", e)
            return
        with self.lock:
            self.playing.append([samples, 0])

    def _fill(self, out, frames, time_info, status):
        mix = np.zeros(frames, np.float32)
        with self.lock:
            for voice in self.playing:
                part = voice[0][voice[1]:voice[1] + frames]
                mix[:len(part)] += part
                voice[1] += frames
            self.playing = [v for v in self.playing if v[1] < len(v[0])]
        out[:, 0] = np.clip(mix, -1, 1)

    def close(self):
        if self.stream is not None:
            self.stream.close()
            self.stream = None
        self.playing = []
