from PySide6.QtCore import QRect
from PySide6.QtWidgets import QLineEdit

from ui.animation import FadeSlide

W, H = 520, 44


class SearchInput(QLineEdit):
    def __init__(self, parent, translator):
        super().__init__(parent)
        self.setObjectName("SearchInput")
        self.setPlaceholderText(translator.t("search.placeholder"))
        self.resize(W, H)
        self.anim = FadeSlide(self)

    def natural_rect(self) -> QRect:
        parent = self.parentWidget()
        return QRect((parent.width() - W) // 2, (parent.height() - H) // 2, W, H)

    def show_input(self, clear: bool = True) -> None:
        if clear:
            self.clear()
        self.anim.play_in(self.natural_rect())
        self.setFocus()

    def hide_input(self) -> None:
        self.anim.play_out(self.natural_rect())

    def snap(self) -> None:
        self.anim.snap(self.natural_rect())
