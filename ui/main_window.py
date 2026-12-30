from pathlib import Path

from PySide6.QtCore import QThread, Qt, QTimer
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

import app
from app import downloader
from app.downloader import DownloadWorker, MediaInfo, ProbeWorker
from app.i18n import Translator
from app.settings import AppSettings
from ui.animation import Fade
from ui.info_card import InfoCard
from ui.search_input import H as INPUT_HEIGHT, SearchInput

LANG_BUTTON_WIDTH = 46
LANG_BUTTON_HEIGHT = 30
LANG_BUTTON_MARGIN = 20


class MainWindow(QWidget):
    def __init__(self,
                 translator: Translator,
                 settings: AppSettings,
                 title: str | None = None,
                 maximize: bool = True,
                 ) -> None:
        super().__init__()
        self.translator = translator
        self.settings = settings
        self.setWindowTitle(title or f"{app.APP_NAME} {app.__version__}")
        self.setObjectName("MainWindow")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setMinimumSize(950, 600)

        self.search = SearchInput(self, translator)
        self.search.hide()
        self.search.returnPressed.connect(self._submit)

        self.lang_button = QPushButton(self)
        self.lang_button.setObjectName("LangButton")
        self.lang_button.setFixedSize(LANG_BUTTON_WIDTH, LANG_BUTTON_HEIGHT)
        self.lang_button.clicked.connect(self._toggle_language)
        self._update_lang_button()

        self.status = QLabel("", self)
        self.status.setObjectName("StatusLabel")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.hide()
        self._status_fade = Fade(self.status)
        self._status_key = ""

        self.error = QLabel("", self)
        self.error.setObjectName("ErrorLabel")
        self.error.setAlignment(Qt.AlignCenter)
        self.error.setWordWrap(True)
        self.error.hide()
        self._error_fade = Fade(self.error)
        self._error_key = ""
        self._error_timer = QTimer(self)
        self._error_timer.setSingleShot(True)
        self._error_timer.timeout.connect(self._hide_error)

        self.card: InfoCard | None = None
        self.card_gone_anim = False
        self._thread: QThread | None = None
        self._worker = None
        self._entrance_pending = False
        self._shown = False

        if maximize:
            self.showMaximized()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._shown:
            self._shown = True
            self._entrance_pending = True
            QTimer.singleShot(200, self._play_entrance)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._entrance_pending and self.width() > 200:
            self._play_entrance()
        self._layout_all()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            if isinstance(self._worker, DownloadWorker):
                self._worker.cancel()
            if self._thread is not None and self._thread.isRunning():
                self._thread.quit()
                self._thread.wait(3000)

            if self.card and not self.card_gone_anim:
                self.card_gone_anim = True
                self._reset()
            else:
                self.close()
            return
        super().keyPressEvent(event)

    # def closeEvent(self, event):
    #     if isinstance(self._worker, DownloadWorker):
    #         self._worker.cancel()
    #     if self._thread is not None and self._thread.isRunning():
    #         self._thread.quit()
    #         self._thread.wait(3000)
    #     super().closeEvent(event)

    def _play_entrance(self) -> None:
        if not self._entrance_pending:
            return
        self._entrance_pending = False
        self.search.snap()
        self.search.show_input()

    def _layout_all(self) -> None:
        self.search.snap()
        if self.card is not None:
            self.card.snap()
        self._place_lang_button()
        if self.status.isVisible():
            self._place_status()
        if self.error.isVisible():
            self._place_error()

    def _place_lang_button(self) -> None:
        self.lang_button.move(self.width() - LANG_BUTTON_WIDTH - LANG_BUTTON_MARGIN,
                              LANG_BUTTON_MARGIN)

    def _place_status(self) -> None:
        width = min(520, max(120, self.width() - 48))
        self.status.setFixedWidth(width)
        height = self.status.sizeHint().height()
        self.status.setGeometry((self.width() - width) // 2,
                                (self.height() - height) // 2, width, height)

    def _place_error(self) -> None:
        width = min(520, max(120, self.width() - 48))
        self.error.setFixedWidth(width)
        height = self.error.sizeHint().height()
        self.error.setGeometry((self.width() - width) // 2,
                               (self.height() + INPUT_HEIGHT) // 2 + 14, width, height)

    def _update_lang_button(self) -> None:
        self.lang_button.setText(self.translator.language.upper())

    def _toggle_language(self) -> None:
        target = "en" if self.translator.language == "ru" else "ru"
        self.translator.set_language(target)
        self.settings.language = target
        self._update_lang_button()
        self._retranslate()

    def _retranslate(self) -> None:
        t = self.translator.t
        self.search.setPlaceholderText(t("search.placeholder"))
        if self._status_key:
            self.status.setText(t(self._status_key))
            self._place_status()
        if self._error_key:
            self.error.setText(t(self._error_key))
            self._place_error()
        if self.card is not None:
            self.card.retranslate()

    def _show_status(self, key: str) -> None:
        self._status_key = key
        self.status.setText(self.translator.t(key))
        self._place_status()
        self.status.show()
        self._status_fade.play(0.0, 1.0)

    def _hide_status(self) -> None:
        self._status_fade.play(1.0, 0.0, hide_at_end=True)

    def _show_error(self, key: str) -> None:
        self._error_key = key
        self.error.setText(self.translator.t(key))
        self._place_error()
        self.error.show()
        self._error_fade.play(0.0, 1.0)
        self._error_timer.start(4000)

    def _hide_error(self) -> None:
        self._error_timer.stop()
        self._error_fade.play(1.0, 0.0, hide_at_end=True)

    def _submit(self) -> None:
        text = self.search.text().strip()
        if not text:
            return
        if not downloader.looks_like_url(text):
            self._show_error(downloader.ERROR_INVALID_URL)
            return
        self._hide_error()
        self._start_probe(text)

    def _start_probe(self, url: str) -> None:
        self.search.hide_input()
        self._show_status("stages.probing")

        self._thread = QThread(self)
        self._worker = ProbeWorker(url)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.ok.connect(self._probe_ok)
        self._worker.err.connect(self._probe_err)
        self._worker.ok.connect(self._thread.quit)
        self._worker.err.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread_done)
        self._thread.start()

    def _thread_done(self) -> None:
        if self._thread is not None:
            self._thread.deleteLater()
        self._thread = None
        self._worker = None

    def _probe_ok(self, info: MediaInfo) -> None:
        self._hide_status()
        self.card = InfoCard(self, self.translator, self.settings, info)
        self.card.download_requested.connect(self._start_download)
        self.card.size_changed.connect(self.card.snap)
        self.card.anim.play_in(self.card.natural_rect())

    def _probe_err(self, key: str) -> None:
        self._hide_status()
        self.search.show_input(clear=False)
        self._show_error(key)

    def _start_download(self, fmt: str, quality: str, folder: str) -> None:
        if self.card is None:
            return
        self.card.lock()
        self._thread = QThread(self)
        self._worker = DownloadWorker(self.card.info.url, fmt, quality, Path(folder))
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.card.set_progress)
        self._worker.stage.connect(self._on_stage)
        self._worker.finished.connect(self._download_ok)
        self._worker.failed.connect(self._download_err)
        self._worker.finished.connect(self._thread.quit)
        self._worker.failed.connect(self._thread.quit)
        self._thread.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread_done)
        self._thread.start()

    def _on_stage(self, key: str) -> None:
        if self.card is not None:
            self.card.set_stage(key)

    def _download_ok(self, path: str) -> None:
        if self.card is not None:
            self.card.finish(path)
        QTimer.singleShot(1800, self._reset)

    def _download_err(self, key: str) -> None:
        if self.card is not None:
            self.card.unlock()
            self.card.set_stage(key, error=True)

    def _reset(self) -> None:
        if self.card is None:
            return
        self.card.anim.finished.connect(self._card_gone)
        self.card.anim.play_out(self.card.natural_rect())

    def _card_gone(self) -> None:
        if self.card is not None:
            self.card.deleteLater()
            self.card = None
            self.card_gone_anim = False
        self.search.show_input()
