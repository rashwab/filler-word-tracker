"""Background thread: microphone in, filler hits out."""
import queue
import urllib.error

import numpy as np
from PySide6.QtCore import QThread, Signal

from .model import ensure_model
from .recogniser import FillerRecogniser

SENSITIVITY = {"low": 1.5, "normal": 3.0, "high": 3.4}


def microphones() -> list[str]:
    try:
        import sounddevice as sd
        api = sd.query_hostapis(sd.default.hostapi)["name"]
        apis = sd.query_hostapis()
        names = [d["name"] for d in sd.query_devices()
                 if d["max_input_channels"] > 0 and apis[d["hostapi"]]["name"] == api]
        return list(dict.fromkeys(names))
    except Exception:
        return []


class Listener(QThread):
    progress = Signal(int)
    ready = Signal()
    heard = Signal(str)
    level = Signal(float)
    filler = Signal(str)
    failed = Signal(str)

    def __init__(self, store, model_root, parent=None):
        super().__init__(parent)
        self.settings = dict(store.settings, fillers=list(store.settings["fillers"]))
        self.model_root = model_root
        self.stopping = False
        self.new_fillers = None

    def stop(self):
        self.stopping = True

    def set_fillers(self, fillers):
        self.new_fillers = list(fillers)

    def run(self):
        try:
            folder = ensure_model(self.model_root, self.progress.emit, lambda: self.stopping)
        except InterruptedError:
            return
        except urllib.error.URLError as e:
            print("Model download failed:", e.reason)
            self.failed.emit(f"Couldn't download the speech model ({e.reason}). "
                             "Check your internet, then press Start.")
            return
        except OSError as e:
            self.failed.emit(str(e))
            return
        try:
            rec = FillerRecogniser(folder, self.settings["fillers"],
                                   SENSITIVITY.get(self.settings["sensitivity"], 3.0))
        except Exception as e:
            self.failed.emit(f"The speech model wouldn't load: {e}")
            return
        try:
            self._listen(rec)
        except Exception as e:
            self.failed.emit(f"Microphone problem: {e}. Check it's plugged in and that "
                             "Windows allows desktop apps to use it.")

    def _listen(self, rec):
        import sounddevice as sd
        name = self.settings["microphone"]
        device = None
        if name and name in microphones():
            device = next(i for i, d in enumerate(sd.query_devices())
                          if d["name"] == name and d["max_input_channels"] > 0)
        rate = int(sd.query_devices(device, "input")["default_samplerate"])
        blocks: queue.Queue = queue.Queue()

        def callback(data, frames, time_info, status):
            blocks.put(data[:, 0].copy())

        with sd.InputStream(device=device, channels=1, samplerate=rate, dtype="float32",
                            blocksize=rate // 10, callback=callback):
            self.ready.emit()
            text, silent_for = "", 0
            while not self.stopping:
                try:
                    block = blocks.get(timeout=0.5)
                    silent_for = 0
                except queue.Empty:
                    silent_for += 1
                    if silent_for >= 10:
                        raise RuntimeError("it stopped sending sound")
                    continue
                if self.new_fillers is not None:
                    rec.set_fillers(self.new_fillers)
                    self.new_fillers = None
                self.level.emit(float(np.sqrt(np.mean(block ** 2))))
                for word, _ in rec.feed(block, rate):
                    self.filler.emit(word)
                if rec.text != text:
                    text = rec.text
                    self.heard.emit(text)
