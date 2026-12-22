"""STO launcher and session log. Both pages live inside the main window."""

import os, re, sys, subprocess, time
from pathlib import Path
from collections import deque
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QProgressBar,
    QFileDialog,
    QLineEdit,
)
from chatlog import latest
from install_argos import installed
from setup_local import ROOT, STAMP, digest
from sto_lexicon import glossary

STYLE = """
QWidget {background:#0d0d14;color:#f5f2ff;font-family:"Segoe UI";font-size:14px}
QLabel {background:transparent}
QPushButton {background:#303044;border:0;border-radius:14px;padding:7px 14px;font-weight:600}
QPushButton:hover {background:#504766}
QPushButton:disabled {color:#adaabd;background:#242330}
QPushButton#lav {background:#c9afff;color:#15121f;border-radius:22px;font-size:16px}
QPushButton#lav:hover {background:#e2d4ff}
QPushButton#lav:disabled {background:#292636;color:#81dfb5}
QPushButton#go {background:#ffbb77;color:#1d1320;border-radius:26px;font-size:21px;font-weight:bold}
QPushButton#go:hover {background:#ffd096}
QPushButton#go:disabled {background:#272534;color:#a49eb3}
QLineEdit,QPlainTextEdit,QComboBox,QSpinBox {background:#1b1927;color:#f4f1ff;border:1px solid #49425e;border-radius:6px;padding:4px;selection-background-color:#704b97}
QTabWidget::pane {border:1px solid #403c51}
QTabBar::tab {background:#282636;padding:9px 16px;margin-right:3px}
QTabBar::tab:selected {background:#c9afff;color:#12111a}
QCheckBox::indicator {width:15px;height:15px;border:1px solid #b8a5d6;border-radius:4px;background:#1d1927}
QCheckBox::indicator:checked {background:#84e4b7;border:3px solid #513f64;width:11px;height:11px}
QProgressBar {background:#292634;border:none}
QProgressBar::chunk {background:#ffbd79;width:12px;margin-right:3px}
"""


def local_ready():
    try:
        return installed() and (
            sys.platform != "win32"
            or ((ROOT / "python/.local-ok").exists() and STAMP.read_text() == digest())
        )
    except (OSError, ValueError):
        return False


def readable(value):
    try:
        p = latest(value)
        if p and p.name.lower().startswith("chat") and p.suffix.lower() == ".log":
            with p.open("rb"):
                return p
    except (OSError, ValueError):
        pass
    return None


def discover():
    program = Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)"))
    libraries = {program / "Steam", Path("C:/Steam")}
    if sys.platform == "win32":
        import winreg

        try:
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"
            ) as key:
                libraries.add(Path(winreg.QueryValueEx(key, "SteamPath")[0]))
        except OSError:
            pass
    for lib in list(libraries):
        try:
            vdf = (lib / "steamapps/libraryfolders.vdf").read_text(
                encoding="utf-8", errors="replace"
            )
            libraries.update(
                Path(x.replace(chr(92) * 2, chr(92)))
                for x in re.findall(r'"path"\s+"([^"]+)"', vdf)
                if re.match(r"^[A-Za-z]:", x)
            )
        except OSError:
            pass
    roots = [lib / "steamapps/common/Star Trek Online" for lib in libraries] + [
        program / "Star Trek Online",
        program / "Perfect World Entertainment/Star Trek Online",
        Path("C:/Games/Star Trek Online"),
        Path("C:/Program Files/Epic Games/StarTrekOnline"),
    ]
    options = []
    for base in roots:
        for folder in ("Star Trek Online_en/Star Trek Online", "Star Trek Online", ""):
            p = readable(str(base / folder / "Live/logs/GameClient"))
            if p:
                try:
                    options.append((p.stat().st_mtime_ns, str(p.parent)))
                except OSError:
                    pass
    return max(options)[1] if options else ""


class Install(QThread):
    progress = pyqtSignal(int, str)
    result = pyqtSignal(bool, str)

    def run(self):
        try:
            cmd = [
                str(ROOT / "python/python.exe"),
                "-X",
                "utf8",
                "-u",
                "setup_local.py",
            ]
            with (ROOT / "installation.log").open(
                "w", encoding="utf8"
            ) as log, subprocess.Popen(
                cmd,
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding="utf8",
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            ) as proc:
                i, n = 1, 5
                for line in proc.stdout:
                    m = re.match(r"\[(\d+)/(\d+)\]", line)
                    if m:
                        i, n = map(int, m.groups())
                    if line.startswith("BLOCK "):
                        self.progress.emit(
                            int(40 * (i - 1 + int(line.split()[1]) / 100) / n),
                            f"Composants du moteur  •  {i} / {n}",
                        )
                    elif line.startswith("MODEL "):
                        part = int(line.split()[1])
                        self.progress.emit(
                            40 + part * 57 // 100,
                            (
                                "Modèle anglais → français"
                                if part < 100
                                else "Vérification et test d’Argos"
                            ),
                        )
                    else:
                        log.write(line)
                        if "Telechargement" in line:
                            self.progress.emit(40, "Connexion au serveur Argos…")
                ok = proc.wait() == 0 and local_ready()
            self.result.emit(
                ok,
                (
                    ""
                    if ok
                    else "Échec de l’installation. Vérifiez Internet et consultez installation.log."
                ),
            )
        except Exception as e:
            self.result.emit(False, str(e))


def button(text, slot, style="", height=34):
    b = QPushButton(text)
    b.setObjectName(style)
    b.setMinimumHeight(height)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(slot)
    return b


def label(text, color, size=14):
    item = QLabel(text)
    item.setStyleSheet(f"color:{color};font-size:{size}px;font-weight:600")
    item.setTextFormat(Qt.PlainText)
    return item


class Home(QWidget):
    def __init__(self, w):
        super().__init__()
        self.w = w
        self.busy = False
        self.task = None
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 10, 8, 7)
        row.setSpacing(22)
        rail = QVBoxLayout()
        rail.setSpacing(7)
        row.addLayout(rail)
        for txt, c, css, k in [
            ("01", "#ffbd79", "border-top-left-radius:42px;", 2),
            ("STO\nEN → FR", "#c9afff", "", 3),
            ("02", "#fa8980", "border-bottom-left-radius:42px;", 2),
        ]:
            v = QLabel(txt)
            v.setFixedWidth(108)
            v.setAlignment(
                Qt.AlignCenter if k == 3 else Qt.AlignRight | Qt.AlignVCenter
            )
            v.setStyleSheet(
                f"background:{c};color:#181420;font-weight:bold;font-size:{19 if k==3 else 14}px;padding:10px;{css}"
            )
            rail.addWidget(v, k)
        col = QVBoxLayout()
        col.setSpacing(13)
        row.addLayout(col, 1)
        title = QHBoxLayout()
        col.addLayout(title)
        title.addWidget(label("TRADUCTEUR", "#ffbd79", 25))
        title.addStretch()
        self.state = QLabel()
        title.addWidget(self.state)
        self.hint = label("", "#e1dbef", 15)
        self.hint.setWordWrap(True)
        col.addWidget(self.hint)
        actions = QHBoxLayout()
        col.addLayout(actions)
        self.install = button("Installer", self.begin, "lav", 46)
        self.locate = button("Localiser chatlog", self.choose, "lav", 46)
        actions.addWidget(self.install, 1)
        actions.addWidget(self.locate, 1)
        self.go = button("Start", self.toggle, "go", 54)
        col.addWidget(self.go)
        tools = QHBoxLayout()
        col.addLayout(tools)
        self.history = button("Historique de session", lambda: w.page(w.journal))
        tools.addWidget(self.history, 2)
        tools.addWidget(button("Réglages", lambda: w.page(w.tabs)), 1)
        tools.addWidget(button("Badge", w.showMinimized), 1)
        col.addStretch()
        self.engine = label("", "#c9afff")
        col.addWidget(self.engine)
        meter = QHBoxLayout()
        col.addLayout(meter)
        self.progress = label("", "#c8c0d8", 13)
        meter.addWidget(self.progress)
        meter.addStretch()
        self.percent = label("", "#ffbd79", 13)
        meter.addWidget(self.percent)
        self.bar = QProgressBar()
        self.bar.setFixedHeight(10)
        self.bar.setTextVisible(False)
        col.addWidget(self.bar)
        self.tick = QTimer(self)
        self.tick.timeout.connect(self.refresh)
        self.tick.start(1500)
        self.refresh()
        w.path.textChanged.connect(self.refresh)
        w.engine.currentIndexChanged.connect(self.refresh)
        w.key.textChanged.connect(self.refresh)
        w.rules.textChanged.connect(self.refresh)

    def update_meter(self, p, s):
        self.progress.setText(s)
        self.percent.setText(f"{p} %")
        self.bar.setValue(p)

    def refresh(self, *_):
        w = self.w
        active = w.timer.isActive()
        argos = w.engine.currentData() == "argos"
        prepared = local_ready() if argos else False
        valid = prepared if argos else bool(w.key.text().strip())
        log = readable(w.path.text())
        if active and not valid:
            w.stop()
            active = False
        hint = "Cliquez sur Start, puis parlez à un PNJ dans STO."
        if active and not log:
            hint = "Chatlog temporairement indisponible. Reprise automatique dès son retour."
        elif active:
            hint = "Traduction en direct • réduisez en badge pour jouer."
        elif self.busy:
            hint = "Installation en cours. Laissez cette fenêtre ouverte."
        elif not valid:
            hint = (
                "Cliquez sur Installer pour préparer Argos sur ce PC."
                if argos
                else "Ajoutez votre clé dans Réglages → Traduction, ou choisissez Argos."
            )
        elif not log:
            hint = (
                "Tapez /chatlog 1 dans STO, parlez à un PNJ puis localisez le chatlog."
            )
        if argos and valid:
            try:
                glossary(w.rules.toPlainText())
            except ValueError:
                valid = False
                hint = "Corrigez le lexique dans Réglages → Traduction."
        ready = bool(valid and log and not self.busy)
        self.state.setText(
            "●  EN DIRECT"
            if active and log
            else (
                "●  PRÊT"
                if ready
                else "●  INSTALLATION" if self.busy else "●  EN ATTENTE"
            )
        )
        self.state.setStyleSheet(
            "font-weight:bold;font-size:16px;color:"
            + ("#74edaf" if ready else "#ffbd79")
        )
        self.engine.setText(w.engine.currentText())
        self.hint.setText(hint)
        self.install.setEnabled(argos and not prepared and not self.busy and not active)
        self.install.setText(
            "En cours…"
            if self.busy
            else (
                "✓  Installé"
                if argos and prepared
                else "Installer" if argos else "API OpenAI"
            )
        )
        self.locate.setEnabled(not active)
        self.locate.setText("✓  Chatlog localisé" if log else "Localiser chatlog")
        if log and not active:
            self.locate.setStyleSheet(
                "QPushButton {background:#292636;color:#81dfb5} QPushButton:hover {background:#3b374c}"
            )
        else:
            self.locate.setStyleSheet("")
        self.locate.setToolTip(
            str(log)
            if log
            else "Choisir un fichier chat*.log dans Live/logs/GameClient"
        )
        self.go.setText("Stop" if active else "Start")
        self.go.setEnabled(ready or active)
        if not self.busy:
            if argos:
                self.update_meter(
                    100 if prepared else 0,
                    ("Installation terminée" if prepared else "Installation d’Argos"),
                )
            else:
                self.update_meter(
                    100 if valid else 0,
                    (
                        "Clé renseignée • à tester dans Traduction"
                        if valid
                        else "Clé OpenAI requise"
                    ),
                )

    def toggle(self):
        w = self.w
        if w.timer.isActive():
            w.stop()
        else:
            if not (w.enabled.isChecked() or w.chat_enabled.isChecked()):
                w.locked.setChecked(True)
                w.chat_enabled.setChecked(True)
            w.boxes_hidden = False
            w.sync_visibility()
            w.start()
        self.refresh()

    def choose(self):
        if not readable(self.w.path.text()):
            detected = discover()
            if detected:
                self.w.path.setText(detected)
                self.w.status.setText("Dossier détecté • " + detected)
                return
        f, _ = QFileDialog.getOpenFileName(
            self,
            "Choisissez le chatlog de STO",
            self.w.path.text(),
            "Chatlog STO (chat*.log)",
        )
        if f:
            if not readable(f):
                self.w.status.setText("Choisissez un fichier chat*.log lisible.")
                return
            self.w.path.setText(str(Path(f).parent))
            self.w.status.setText("Suivi du dernier chatlog de ce dossier.")
            self.refresh()

    def begin(self):
        if self.busy or (self.task and self.task.isRunning()):
            return
        self.busy = True
        self.w.tabs.setEnabled(False)
        self.w.status.clear()
        self.task = Install(self)
        self.task.progress.connect(self.update_meter)
        self.task.result.connect(self.finished)
        self.update_meter(0, "Connexion…")
        self.refresh()
        self.task.start()

    def finished(self, ok, msg):
        self.busy = False
        self.w.tabs.setEnabled(True)
        self.w.status.setText("Argos installé et testé." if ok else msg)
        self.refresh()


class Journal(QWidget):
    def __init__(self, w):
        super().__init__()
        self.w = w
        self.rows = deque(maxlen=3000)
        v = QVBoxLayout(self)
        line = QHBoxLayout()
        v.addLayout(line)
        self.count = label("HISTORIQUE DE SESSION", "#ffbd79", 19)
        line.addWidget(self.count)
        line.addStretch()
        line.addWidget(button("Exporter TXT", self.export))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechercher un personnage ou une réplique…")
        v.addWidget(self.search)
        v.addWidget(w.bilingual)
        v.addWidget(w.output, 1)
        v.addWidget(
            label(
                "3 000 dernières répliques • historique réinitialisé à la fermeture",
                "#c9afff",
                13,
            )
        )
        self.search.textChanged.connect(self.render)
        w.bilingual.toggled.connect(self.render)
        self.render()

    def entry(self, row):
        when, name, fr, en, elapsed = row
        vo = "\nVO • " + en if en and self.w.bilingual.isChecked() else ""
        return f"{when}   {name} — {elapsed:.2f} s\n{fr}{vo}\n"

    def render(self, *_):
        q = self.search.text().strip().casefold()
        lines = [line for line in map(self.entry, self.rows) if q in line.casefold()]
        out = self.w.output
        out.setPlaceholderText(
            "Aucun résultat."
            if self.rows
            else "Les traductions s’afficheront ici dès la première réplique."
        )
        out.setPlainText("\n".join(lines))
        out.verticalScrollBar().setValue(out.verticalScrollBar().maximum())
        self.count.setText(f"HISTORIQUE DE SESSION   /   {len(lines)}")

    def add(self, name, fr, en, elapsed):
        full = len(self.rows) == self.rows.maxlen
        self.rows.append((time.strftime("%H:%M:%S"), name, fr, en, elapsed))
        if full or self.search.text().strip():
            self.render()
        else:
            self.w.output.appendPlainText(self.entry(self.rows[-1]))
            self.count.setText(f"HISTORIQUE DE SESSION   /   {len(self.rows)}")

    def export(self):
        if not self.w.output.toPlainText():
            self.w.status.setText("Aucune réplique à exporter.")
            return
        f, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter les répliques affichées",
            time.strftime("STO-%Y%m%d-%H%M.txt"),
            "Texte (*.txt)",
        )
        if f:
            try:
                Path(f).write_text(self.w.output.toPlainText(), encoding="utf-8-sig")
                self.w.status.setText("Historique exporté.")
            except OSError as e:
                self.w.status.setText(str(e))
