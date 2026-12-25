"""The full-screen red flash. Click-through, on every monitor, never takes focus."""
import sys

from PySide6.QtCore import QElapsedTimer, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget

HOLD_MS = 550
FADE_MS = 450
MIN_GAP_MS = 400   # words closer than this swap the text without re-flashing (seizure safety)


def _pin_to_current_space(pane):
    """macOS only: show over full-screen apps in place, instead of swiping to another desktop."""
    if sys.platform != "darwin" or QGuiApplication.platformName() != "cocoa":
        return
    import AppKit
    import objc
    window = objc.objc_object(c_void_p=int(pane.winId())).window()
    if window is None:
        return
    window.setCollectionBehavior_(AppKit.NSWindowCollectionBehaviorCanJoinAllSpaces
                                  | AppKit.NSWindowCollectionBehaviorFullScreenAuxiliary
                                  | AppKit.NSWindowCollectionBehaviorStationary
                                  | AppKit.NSWindowCollectionBehaviorIgnoresCycle)
    window.setLevel_(AppKit.NSScreenSaverWindowLevel)
    window.setHidesOnDeactivate_(False)
    window.setAnimationBehavior_(AppKit.NSWindowAnimationBehaviorNone)
    if window.isKindOfClass_(AppKit.NSPanel):
        window.setStyleMask_(window.styleMask() | AppKit.NSWindowStyleMaskNonactivatingPanel)


class _Pane(QWidget):
    def __init__(self, screen):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
                         | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        # macOS hides tool windows of background apps unless told not to.
        self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setGeometry(screen.geometry())
        self.word, self.count, self.alpha, self.fade = "", 0, 0.75, 1.0

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(self.fade)
        red = QColor("#E0101B")
        red.setAlphaF(self.alpha)
        p.fillRect(self.rect(), red)
        text = f"\u201c{self.word.upper()}\u201d"
        font = QFont("Barlow Condensed")
        font.setBold(True)
        font.setPixelSize(int(self.height() * 0.36))
        width = QFontMetricsF(font).horizontalAdvance(text)
        if width > self.width() * 0.88:
            font.setPixelSize(int(font.pixelSize() * self.width() * 0.88 / width))
        p.setFont(font)
        p.setPen(QColor("white"))
        p.drawText(QRectF(self.rect()), Qt.AlignmentFlag.AlignCenter, text)
        half = QFontMetricsF(font).height() / 2
        font.setPixelSize(max(20, int(self.height() * 0.045)))
        p.setFont(font)
        times = "once" if self.count == 1 else f"{self.count} times"
        p.drawText(QRectF(0, self.height() / 2 + half * 0.8, self.width(), self.height() * 0.1),
                   Qt.AlignmentFlag.AlignCenter, f"{times} today")


class FlashOverlay:
    def __init__(self):
        self.panes: list[_Pane] = []
        self.clock = QElapsedTimer()
        self.timer = QTimer()
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._tick)

    def flash(self, word: str, count: int, strength: int):
        visible = bool(self.panes) and self.clock.isValid()
        if not visible or self.clock.elapsed() > HOLD_MS:
            self._close()
            self.panes = [_Pane(s) for s in QGuiApplication.screens()]
        for pane in self.panes:
            pane.word, pane.count, pane.alpha = word, count, strength / 100
            pane.fade = 1.0
            if not pane.isVisible():
                _pin_to_current_space(pane)   # before showing, so macOS never switches desktop
                pane.show()
                _pin_to_current_space(pane)   # Qt resets some of this when it shows the window
                pane.raise_()
            pane.update()
        if not visible or self.clock.elapsed() > MIN_GAP_MS:
            self.clock.start()
        self.timer.start()

    def _tick(self):
        over = self.clock.elapsed() - HOLD_MS
        if over >= FADE_MS:
            self._close()
        elif over > 0:
            for pane in self.panes:
                pane.fade = 1 - over / FADE_MS
                pane.update()

    def _close(self):
        self.timer.stop()
        for pane in self.panes:
            pane.close()
            pane.deleteLater()
        self.panes = []
        self.clock.invalidate()
