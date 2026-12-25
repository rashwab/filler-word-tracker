"""Run on real Windows by the build: the flash is red, on top, and never steals focus."""
import ctypes
import subprocess
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from filler_tracker.model import BUNDLED, ensure_model
from filler_tracker.recogniser import FillerRecogniser
from filler_tracker.store import Store
from filler_tracker.window import MainWindow

import sounddevice

assert ensure_model(Path(tempfile.mkdtemp())) == BUNDLED, "model is not bundled"
FillerRecogniser(BUNDLED, ["bro"])
print("model loads; audio library:", sounddevice.get_portaudio_version()[1])

user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = ctypes.c_void_p
app = QApplication(sys.argv)
window = MainWindow(Store(Path(tempfile.mkdtemp())))
window.show()
other = subprocess.Popen(["notepad.exe"])
result = {}


def before():
    result["before"] = user32.GetForegroundWindow()
    window.on_filler("bro")
    QTimer.singleShot(300, during)


def during():
    result["during"] = user32.GetForegroundWindow()
    shot = app.primaryScreen().grabWindow(0)
    shot.save("flash-on-windows.png")
    c = shot.toImage().pixelColor(shot.width() // 20, shot.height() // 20)
    result["colour"] = (c.red(), c.green(), c.blue())
    QTimer.singleShot(1500, after)


def after():
    result["after"] = user32.GetForegroundWindow()
    result["gone"] = not window.overlay.panes
    app.quit()


QTimer.singleShot(4000, before)
app.exec()
other.kill()
print(result)
r, g, b = result["colour"]
assert r > 150 and r > g * 1.8 and r > b * 1.8, "no red flash on screen"
assert result["before"] == result["during"] == result["after"], "the flash changed the active window"
assert result["gone"], "the flash stayed on screen"
print("Windows check passed")
