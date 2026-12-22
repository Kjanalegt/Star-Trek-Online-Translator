"""GUI entry point for the embedded Windows interpreter."""

import ctypes, sys, traceback
from pathlib import Path


def error(*exc):
    details = "".join(traceback.format_exception(*exc))
    try:
        Path(__file__).with_name("demarrage.log").write_text(details, encoding="utf-8")
    except OSError:
        pass
    ctypes.windll.user32.MessageBoxW(
        None,
        "Vérifiez que tout le ZIP est extrait dans un dossier accessible en écriture.\n\n"
        + details[-420:],
        "STO Live Translator",
        16,
    )


if __name__ == "__main__":
    sys.excepthook = error
    from live import QApplication, Window

    app = QApplication(sys.argv)
    w = Window()
    w.show()
    sys.exit(app.exec_())
