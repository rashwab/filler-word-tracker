"""Main window: the day's total, a tally per word, and what the mic last heard."""
import html
import re
from datetime import datetime

from PySide6.QtCore import QRectF, QSize, Qt, QTime, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QFormLayout, QFrame, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSlider,
                               QTimeEdit, QVBoxLayout, QWidget)

from .detector import normalise, phrase_key
from .listener import Listener, microphones
from .overlay import FlashOverlay
from .sound import SOUNDS, SoundPlayer
from .store import data_dir, next_reset

LIGHT = dict(bg="#F4F5F8", ink="#15171C", soft="#5B6170", line="#D5D8E0", field="#FFFFFF",
             red="#D90F1A", on_ink="#FFFFFF")
DARK = dict(bg="#15171C", ink="#F2F3F6", soft="#9BA1B0", line="#2F333D", field="#1F222A",
            red="#FF4A52", on_ink="#15171C")


def stylesheet(c):
    return f"""
    QWidget {{ background: {c['bg']}; color: {c['ink']}; font-family: Barlow; font-size: 15px; }}
    #total {{ font-family: 'Barlow Condensed'; font-weight: 700; font-size: 168px; }}
    #soft {{ color: {c['soft']}; }}
    #word {{ font-weight: 600; font-size: 19px; }}
    #count {{ font-family: 'Barlow Condensed'; font-weight: 700; font-size: 28px; }}
    #error {{ color: {c['red']}; }}
    QFrame#row {{ border: none; border-bottom: 1px solid {c['line']}; }}
    QPushButton {{ background: transparent; border: 1px solid {c['line']}; border-radius: 6px;
                   padding: 8px 14px; font-weight: 500; }}
    QPushButton:hover, QPushButton:focus {{ border-color: {c['ink']}; }}
    QPushButton#main {{ background: {c['ink']}; color: {c['on_ink']}; border-color: {c['ink']};
                        font-weight: 600; font-size: 17px; padding: 12px; }}
    QPushButton#main:hover, QPushButton#main:focus {{ border-color: {c['red']}; }}
    QPushButton#remove {{ border: none; color: {c['soft']}; padding: 4px 8px; font-size: 18px; }}
    QPushButton#remove:hover, QPushButton#remove:focus {{ color: {c['red']}; }}
    QLineEdit, QComboBox, QTimeEdit {{ background: {c['field']}; border: 1px solid {c['line']};
                   border-radius: 6px; padding: 8px 10px; }}
    QLineEdit:focus, QComboBox:focus, QTimeEdit:focus {{ border-color: {c['ink']}; }}
    QScrollArea {{ border: none; }}
    """


class Tally(QWidget):
    """Hand-count marks: four strokes and a slash. Squeezes, then caps, to fit its width."""

    def __init__(self, colours):
        super().__init__()
        self.colours, self.count = colours, 0
        self.setMinimumWidth(60)
        self.setFixedHeight(26)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(self.colours["red"]), 2.4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        group = 36
        fit = max(1, (self.width() - 4) // group) * 5
        n = min(self.count, fit)
        for i in range(n):
            x = 5 + (i // 5) * group
            if i % 5 == 4:
                p.drawLine(int(x - 4), 20, int(x + 25), 6)
            else:
                p.drawLine(int(x + (i % 5) * 7), 4, int(x + (i % 5) * 7), 22)


class Meter(QWidget):
    def __init__(self, colours):
        super().__init__()
        self.colours, self.value = colours, 0.0
        self.setFixedSize(QSize(72, 6))

    def set_level(self, rms):
        self.value = max(min(1.0, (rms * 12) ** 0.5), self.value * 0.8)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.colours["line"]))
        p.drawRoundedRect(self.rect(), 3, 3)
        p.setBrush(QColor(self.colours["ink"]))
        p.drawRoundedRect(QRectF(0, 0, self.width() * self.value, 6), 3, 3)


class Settings(QDialog):
    def __init__(self, store, preview, parent):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        s = store.settings
        self.mic = QComboBox()
        self.mic.addItem("System default", "")
        for name in microphones():
            self.mic.addItem(name, name)
        self.mic.setCurrentIndex(max(0, self.mic.findData(s["microphone"])))
        self.mic.setMaximumWidth(260)
        self.sensitivity = QComboBox()
        for label, key in (("Low: fewer false alarms", "low"), ("Normal", "normal"),
                           ("High: catches more um and uh", "high")):
            self.sensitivity.addItem(label, key)
        self.sensitivity.setCurrentIndex(max(0, self.sensitivity.findData(s["sensitivity"])))
        self.reset = QTimeEdit(QTime.fromString(s["reset_time"], "HH:mm"))
        self.reset.setDisplayFormat("HH:mm")
        self.flash = QSlider(Qt.Orientation.Horizontal)
        self.flash.setRange(30, 100)
        self.flash.setValue(s["flash_strength"])
        self.sound = QComboBox()
        for key, label in SOUNDS.items():
            self.sound.addItem(label, key)
        self.sound.setCurrentIndex(max(0, self.sound.findData(s["sound"])))
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(s["volume"])
        test = QPushButton("Test flash and sound")
        test.clicked.connect(lambda: preview(self.flash.value(), self.sound.currentData(),
                                             self.volume.value()))
        form = QFormLayout()
        form.setVerticalSpacing(14)
        form.setHorizontalSpacing(18)
        form.addRow("Microphone", self.mic)
        form.addRow("Sensitivity", self.sensitivity)
        form.addRow("Reset counts at", self.reset)
        form.addRow("Flash strength", self.flash)
        form.addRow("Sound", self.sound)
        form.addRow("Volume", self.volume)
        form.addRow("", test)
        save, cancel = QPushButton("Save"), QPushButton("Cancel")
        save.setObjectName("main")
        save.setDefault(True)
        save.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addWidget(cancel)
        buttons.addWidget(save, 1)
        box = QVBoxLayout(self)
        box.setContentsMargins(24, 24, 24, 24)
        box.setSpacing(22)
        box.addLayout(form)
        box.addLayout(buttons)


class MainWindow(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store, self.listener = store, None
        self.old_listeners = []
        self.overlay = FlashOverlay()
        self.player = SoundPlayer()
        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        self.c = DARK if dark else LIGHT
        self.setWindowTitle("Filler Word Tracker")
        self.setStyleSheet(stylesheet(self.c))
        self.setMinimumSize(400, 620)
        self.resize(440, 760)

        self.status = QLabel("Not listening")
        self.meter = Meter(self.c)
        settings = QPushButton("Settings")
        settings.clicked.connect(self.open_settings)
        top = QHBoxLayout()
        top.addWidget(self.status)
        top.addSpacing(6)
        top.addWidget(self.meter)
        top.addStretch()
        top.addWidget(settings)

        self.total = QLabel("0")
        self.total.setObjectName("total")
        self.total.setFixedHeight(156)
        self.subtitle = QLabel()
        self.subtitle.setObjectName("soft")
        self.subtitle.setWordWrap(True)

        self.rows = QVBoxLayout()
        self.rows.setContentsMargins(0, 0, 0, 0)
        self.rows.setSpacing(0)
        holder = QWidget()
        outer = QVBoxLayout(holder)
        outer.setContentsMargins(0, 0, 6, 0)
        outer.addLayout(self.rows)
        outer.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(holder)

        self.entry = QLineEdit()
        self.entry.setPlaceholderText("Add a word or phrase, e.g. you know")
        self.entry.setMaxLength(30)
        self.entry.returnPressed.connect(self.add_word)
        add = QPushButton("Add")
        add.clicked.connect(self.add_word)
        adding = QHBoxLayout()
        adding.addWidget(self.entry, 1)
        adding.addWidget(add)

        self.heard = QLabel("Press Start and talk. The last thing heard shows up here.")
        self.heard.setObjectName("soft")
        self.heard.setWordWrap(True)
        self.heard.setTextFormat(Qt.TextFormat.RichText)
        self.heard.setFixedHeight(46)
        self.heard.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.button = QPushButton("Start listening")
        self.button.setObjectName("main")
        self.button.clicked.connect(self.toggle)
        reset = QPushButton("Reset now")
        reset.clicked.connect(self.confirm_reset)
        bottom = QHBoxLayout()
        bottom.addWidget(self.button, 1)
        bottom.addWidget(reset)

        box = QVBoxLayout(self)
        box.setContentsMargins(24, 18, 24, 22)
        box.setSpacing(12)
        box.addLayout(top)
        box.addWidget(self.total)
        box.addWidget(self.subtitle)
        box.addWidget(scroll, 1)
        box.addLayout(adding)
        box.addWidget(self.heard)
        box.addLayout(bottom)

        self.build_rows()
        self.button.setFocus()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)

    # --- counts -------------------------------------------------------------
    def build_rows(self):
        while item := self.rows.takeAt(0):
            item.widget().deleteLater()
        self.row_parts = {}
        for word in self.store.settings["fillers"]:
            row = QFrame()
            row.setObjectName("row")
            line = QHBoxLayout(row)
            line.setContentsMargins(0, 9, 0, 9)
            name, tally, count = QLabel(word), Tally(self.c), QLabel()
            name.setObjectName("word")
            name.setMinimumWidth(84)
            name.setTextFormat(Qt.TextFormat.PlainText)
            count.setObjectName("count")
            remove = QPushButton("\u00d7")
            remove.setObjectName("remove")
            remove.setToolTip(f"Stop tracking {word}")
            remove.setAccessibleName(f"Stop tracking {word}")
            remove.clicked.connect(lambda _=False, w=word: self.remove_word(w))
            line.addWidget(name)
            line.addWidget(tally, 1)
            line.addWidget(count)
            line.addWidget(remove)
            self.rows.addWidget(row)
            self.row_parts[word] = (tally, count)
        self.refresh()

    def refresh(self):
        self.total.setText(str(self.store.total))
        for word, (tally, count) in self.row_parts.items():
            tally.count = self.store.counts.get(word, 0)
            tally.update()
            count.setText(str(tally.count))
        now = datetime.now()
        minutes = int((next_reset(now, self.store.settings["reset_time"]) - now).total_seconds() // 60)
        left = f"{minutes // 60} h {minutes % 60} min" if minutes >= 60 else f"{minutes} min"
        text = f"filler words today. Resets at {self.store.settings['reset_time']}, in {left}."
        if self.store.previous_total is not None:
            text += f" Last day: {self.store.previous_total}."
        self.subtitle.setText(text)

    def tick(self):
        self.store.reset_if_due()
        self.refresh()

    def on_filler(self, word):
        if word not in self.store.settings["fillers"]:
            return
        count = self.store.add(word)
        s = self.store.settings
        self.overlay.flash(word, count, s["flash_strength"])
        self.player.play(s["sound"], s["volume"])
        self.refresh()

    def add_word(self):
        word = " ".join(self.entry.text().lower().split())
        fillers = self.store.settings["fillers"]
        if not phrase_key(word):
            return
        match = next((f for f in fillers if phrase_key(f) == phrase_key(word)), None)
        if match:
            self.show_note(f"\u201c{match}\u201d already covers that.")
            return
        fillers.append(word)
        self.store.save()
        self.entry.clear()
        self.fillers_changed()

    def remove_word(self, word):
        self.store.remove_filler(word)
        self.fillers_changed()

    def fillers_changed(self):
        if self.listener:
            self.listener.set_fillers(self.store.settings["fillers"])
        self.build_rows()

    def confirm_reset(self):
        if QMessageBox.question(self, "Reset counts", "Set every count back to zero?") \
                == QMessageBox.StandardButton.Yes:
            self.store.reset_now()
            self.refresh()

    # --- listening ----------------------------------------------------------
    def toggle(self):
        self.stop() if self.listener else self.start()

    def start(self):
        self.listener = lis = Listener(self.store, data_dir())
        lis.progress.connect(lambda p: self.status.setText(f"Getting speech model, {p}%"))
        lis.ready.connect(lambda: self.status.setText("Listening"))
        lis.level.connect(self.meter.set_level)
        lis.heard.connect(self.show_heard)
        lis.filler.connect(self.on_filler)
        lis.failed.connect(self.on_failed)
        self.status.setText("Starting")
        self.button.setText("Stop listening")
        lis.start()

    def stop(self):
        if self.listener:
            lis, self.listener = self.listener, None
            for signal in (lis.progress, lis.ready, lis.level, lis.heard, lis.filler, lis.failed):
                signal.disconnect()
            lis.stop()
            self.old_listeners = [o for o in self.old_listeners if o.isRunning()] + [lis]
        self.meter.value = 0
        self.meter.update()
        self.status.setText("Not listening")
        self.button.setText("Start listening")

    def on_failed(self, message):
        self.stop()
        self.show_note(message, error=True)

    def show_note(self, text, error=False):
        colour = self.c["red"] if error else self.c["ink"]
        self.heard.setText(f"<span style='color:{colour}'>{html.escape(text)}</span>")

    def show_heard(self, text):
        singles = {k[0] for k in map(phrase_key, self.store.settings["fillers"]) if len(k) == 1}
        words = text.split()[-14:]
        self.heard.setText(" ".join(
            f"<b style='color:{self.c['red']}'>{html.escape(w)}</b>" if normalise(w) in singles
            else html.escape(w) for w in words))

    def open_settings(self):
        def preview(strength, sound, volume):
            self.overlay.flash("bro", 1, strength)
            self.player.play(sound, volume)

        dialog = Settings(self.store, preview, self)
        if not dialog.exec():
            return
        s = self.store.settings
        audio_before = (s["microphone"], s["sensitivity"])
        s["microphone"] = dialog.mic.currentData()
        s["sensitivity"] = dialog.sensitivity.currentData()
        s["flash_strength"] = dialog.flash.value()
        s["sound"] = dialog.sound.currentData()
        s["volume"] = dialog.volume.value()
        if dialog.reset.time().toString("HH:mm") != s["reset_time"]:
            self.store.set_reset_time(dialog.reset.time().toString("HH:mm"))
        self.store.save()
        self.refresh()
        if self.listener and audio_before != (s["microphone"], s["sensitivity"]):
            self.stop()
            self.start()

    def closeEvent(self, event):
        self.stop()
        for old in self.old_listeners:
            old.wait(5000)
        self.overlay._close()
        self.player.close()
        event.accept()
