from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QObject, QPropertyAnimation, QRect, Signal
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget


class FadeSlide(QObject):
    finished = Signal()

    def __init__(self, widget: QWidget, duration: int = 600, scale: float = 0.94, offset: int = 32) -> None:
        super().__init__(widget)
        self._widget = widget
        self._duration = duration
        self._scale = scale
        self._offset = offset
        self._effect: QGraphicsOpacityEffect | None = None
        self._geo: QPropertyAnimation | None = None
        self._fade: QPropertyAnimation | None = None
        self._hiding = False

    def scaled(self, target: QRect) -> QRect:
        width = int(target.width() * self._scale)
        height = int(target.height() * self._scale)
        center = target.center()
        return QRect(center.x() - width // 2,
                     center.y() - height // 2 + self._offset, width, height)

    def is_running(self) -> bool:
        return self._geo is not None and self._geo.state() == QAbstractAnimation.State.Running

    def snap(self, target: QRect) -> None:
        if self.is_running():
            self._geo.setEndValue(target)
        else:
            self._widget.setGeometry(target)

    def play_in(self, target: QRect) -> None:
        self._hiding = False
        self._run(self.scaled(target), target, 0.0, 1.0)

    def play_out(self, target: QRect) -> None:
        self._hiding = True
        self._run(self._widget.geometry(), self.scaled(target), 1.0, 0.0)

    def _run(self, start: QRect, end: QRect, fade_from: float, fade_to: float) -> None:
        if self._geo is not None:
            self._geo.stop()
        if self._fade is not None:
            self._fade.stop()

        self._effect = QGraphicsOpacityEffect(self._widget)
        self._effect.setOpacity(fade_from)
        self._widget.setGraphicsEffect(self._effect)

        self._geo = QPropertyAnimation(self._widget, b"geometry", self)
        self._geo.setDuration(self._duration)
        self._geo.setEasingCurve(QEasingCurve.OutCubic)
        self._geo.setStartValue(start)
        self._geo.setEndValue(end)

        self._fade = QPropertyAnimation(self._effect, b"opacity", self)
        self._fade.setDuration(self._duration)
        self._fade.setEasingCurve(QEasingCurve.OutCubic)
        self._fade.setStartValue(fade_from)
        self._fade.setEndValue(fade_to)
        self._fade.finished.connect(self._cleanup)

        self._widget.show()
        self._widget.raise_()
        self._geo.start()
        self._fade.start()

    def _cleanup(self) -> None:
        self._widget.setGraphicsEffect(None)
        self._effect = None
        if self._hiding:
            self._widget.hide()
        self.finished.emit()


class Fade(QObject):
    finished = Signal()

    def __init__(self, widget: QWidget, duration: int = 220) -> None:
        super().__init__(widget)
        self._widget = widget
        self._duration = duration
        self._anim: QPropertyAnimation | None = None

    def play(self, start: float, end: float, hide_at_end: bool = False) -> None:
        if self._anim is not None:
            self._anim.stop()

        effect = QGraphicsOpacityEffect(self._widget)
        effect.setOpacity(start)
        self._widget.setGraphicsEffect(effect)

        self._anim = QPropertyAnimation(effect, b"opacity", self)
        self._anim.setDuration(self._duration)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.setStartValue(start)
        self._anim.setEndValue(end)
        self._anim.finished.connect(lambda: self._cleanup(hide_at_end))
        self._anim.start()

    def _cleanup(self, hide: bool) -> None:
        self._widget.setGraphicsEffect(None)
        if hide:
            self._widget.hide()
        self.finished.emit()
