from pathlib import Path

from PySide6.QtCore import QRect, Qt, QUrl, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app import downloader
from app.downloader import MediaInfo
from app.i18n import Translator
from app.settings import AppSettings
from ui.animation import Fade, FadeSlide
from ui.preview import Preview

W = 520
PREVIEW_WIDTH = 480
PREVIEW_HEIGHT = 240
FOLDER_TEXT_WIDTH = 400


class InfoCard(QWidget):
    download_requested = Signal(str, str, str)
    size_changed = Signal()

    def __init__(self, parent: QWidget, translator: Translator, settings: AppSettings, info: MediaInfo) -> None:
        super().__init__(parent)
        self.setObjectName("InfoCard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(W)

        self.translator = translator
        self.settings = settings
        self.info = info
        self.anim = FadeSlide(self)
        self._stage: tuple[str, dict, bool] | None = None
        self._net = QNetworkAccessManager(self)

        self._build()
        self._load_preview()

    def _build(self) -> None:
        t = self.translator.t
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        self.preview = Preview(self, PREVIEW_WIDTH, PREVIEW_HEIGHT)
        self._preview_fade = Fade(self.preview, 260)

        self.title = QLabel(self.info.title, self)
        self.title.setObjectName("CardTitle")
        self.title.setWordWrap(True)

        meta = " · ".join(part for part in (self.info.platform, self.info.uploader, self.info.duration) if part)
        self.meta = QLabel(meta, self)
        self.meta.setObjectName("CardMeta")
        if not meta:
            self.meta.hide()

        self.format = QComboBox(self)
        self.format.setObjectName("CardCombo")
        self.format.addItem(t("card.video"), downloader.FORMAT_VIDEO)
        self.format.addItem(t("card.audio"), downloader.FORMAT_AUDIO)
        if not self.info.has_video:
            self.format.setCurrentIndex(self.format.count() - 1)
            self.format.model().item(0).setEnabled(False)
        self.format.currentIndexChanged.connect(self._fill_quality)

        self.quality = QComboBox(self)
        self.quality.setObjectName("CardCombo")

        formats_row = QHBoxLayout()
        formats_row.setSpacing(10)
        formats_row.addWidget(self.format, 1)
        formats_row.addWidget(self.quality, 1)

        self.folder_button = QPushButton(self)
        self.folder_button.setObjectName("GhostButton")
        self.folder_button.clicked.connect(self._pick_folder)
        self._update_folder_text()

        self.progress = QProgressBar(self)
        self.progress.setObjectName("CardProgress")
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 100)
        self.progress.hide()

        self.stage = QLabel("", self)
        self.stage.setObjectName("CardMeta")
        self.stage.setWordWrap(True)
        self.stage.hide()

        self.download = QPushButton(t("card.download"), self)
        self.download.setObjectName("PrimaryButton")
        self.download.clicked.connect(self._on_download)

        layout.addWidget(self.preview)
        layout.addWidget(self.title)
        layout.addWidget(self.meta)
        layout.addLayout(formats_row)
        layout.addWidget(self.folder_button)
        layout.addWidget(self.progress)
        layout.addWidget(self.stage)
        layout.addWidget(self.download)

        self._fill_quality()

    def natural_rect(self) -> QRect:
        parent = self.parentWidget()
        height = self.sizeHint().height()
        return QRect((parent.width() - W) // 2, (parent.height() - height) // 2, W, height)

    def snap(self) -> None:
        self.anim.snap(self.natural_rect())

    def retranslate(self) -> None:
        t = self.translator.t
        self.format.setItemText(0, t("card.video"))
        self.format.setItemText(1, t("card.audio"))
        self._fill_quality()
        self._update_folder_text()
        self.download.setText(t("card.download"))
        if self._stage is not None:
            self._render_stage()

    def lock(self) -> None:
        self.format.setEnabled(False)
        self.quality.setEnabled(False)
        self.folder_button.setEnabled(False)
        self.download.setEnabled(False)

    def unlock(self) -> None:
        self.format.setEnabled(True)
        self.quality.setEnabled(self.info.has_video or self.format.currentData() == downloader.FORMAT_AUDIO)
        self.folder_button.setEnabled(True)
        self.download.setEnabled(True)

    def set_progress(self, percent: int) -> None:
        if not self.progress.isVisible():
            self.progress.show()
            self._grow()
        self.progress.setValue(max(0, min(100, percent)))

    def set_stage(self, key: str, error: bool = False, **kwargs) -> None:
        self._stage = (key, kwargs, error)
        self._render_stage()

    def finish(self, path: str) -> None:
        self.progress.setValue(100)
        self.download.hide()
        self.set_stage("stages.saved", name=Path(path).name)
        self._grow()

    def _render_stage(self) -> None:
        if self._stage is None:
            return
        key, kwargs, error = self._stage
        first_time = not self.stage.isVisible()
        self.stage.setText(self.translator.t(key, **kwargs))
        self.stage.setProperty("error", error)
        self.stage.style().unpolish(self.stage)
        self.stage.style().polish(self.stage)
        self.stage.show()
        if first_time:
            self._grow()

    def _grow(self) -> None:
        self.adjustSize()
        self.size_changed.emit()

    def _fill_quality(self) -> None:
        t = self.translator.t
        current = self.quality.currentData()
        self.quality.clear()
        if self.format.currentData() == downloader.FORMAT_AUDIO:
            for bitrate in downloader.AUDIO_BITRATES:
                self.quality.addItem(t("card.bitrate", value=bitrate), bitrate)
        else:
            for height in downloader.VIDEO_HEIGHTS:
                if height == "best":
                    self.quality.addItem(t("card.best"), height)
                else:
                    self.quality.addItem(t("card.height", value=height), height)
        index = self.quality.findData(current)
        if index >= 0:
            self.quality.setCurrentIndex(index)

    def _update_folder_text(self) -> None:
        text = self.fontMetrics().elidedText(
            self.settings.download_dir, Qt.ElideMiddle, FOLDER_TEXT_WIDTH
        )
        self.folder_button.setText(f"{self.translator.t('card.folder')}: {text}")

    def _pick_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, self.translator.t("card.pick_folder"), self.settings.download_dir
        )
        if chosen:
            self.settings.download_dir = chosen
            self._update_folder_text()

    def _load_preview(self) -> None:
        if not self.info.thumbnail:
            return
        request = QNetworkRequest(QUrl(self.info.thumbnail))
        request.setHeader(QNetworkRequest.UserAgentHeader, "Mozilla/5.0")
        reply = self._net.get(request)
        reply.finished.connect(lambda: self._preview_ready(reply))

    def _preview_ready(self, reply) -> None:
        data = reply.readAll()
        reply.deleteLater()
        pixmap = QPixmap()
        if pixmap.loadFromData(data):
            self.preview.set_source(pixmap)
            self._preview_fade.play(0.0, 1.0)
            self._grow()

    def _on_download(self) -> None:
        self.download_requested.emit(
            self.format.currentData(),
            self.quality.currentData(),
            self.settings.download_dir,
        )
