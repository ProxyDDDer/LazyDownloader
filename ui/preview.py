from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QLabel, QWidget

RADIUS = 12


class Preview(QLabel):
    def __init__(self, parent: QWidget, width: int, height: int) -> None:
        super().__init__(parent)
        self.setObjectName("Preview")
        self._width = width
        self._height = height
        self.setFixedSize(width, height)
        self.hide()

    def set_source(self, source: QPixmap) -> None:
        scaled = source.scaled(self._width, self._height,
                               Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        left = max(0, (scaled.width() - self._width) // 2)
        top = max(0, (scaled.height() - self._height) // 2)
        cropped = scaled.copy(left, top, self._width, self._height)

        rounded = QPixmap(self._width, self._height)
        rounded.fill(Qt.transparent)
        painter = QPainter(rounded)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, self._width, self._height), RADIUS, RADIUS)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, cropped)
        painter.end()

        self.setPixmap(rounded)
        self.show()
