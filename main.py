import sys
from pathlib import Path

from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

from app.i18n import Translator
from app.paths import res_path
from app.settings import AppSettings, load_settings, save_settings
from ui.main_window import MainWindow
from ui.theme import stylesheet


def main() -> int:
    settings: AppSettings = load_settings()
    locales_dir = res_path("locales")
    translator = Translator(locales_dir=locales_dir, language=settings.language)


    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(stylesheet())

    for f in res_path("ui/fonts").rglob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))

    window = MainWindow(translator=translator, settings=settings, maximize=True)
    window.show()

    exit_code = app.exec()

    settings.language = window.translator.language
    save_settings(settings)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
