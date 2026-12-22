from lcars import Home, Journal, STYLE, button, discover, readable, local_ready
import math, sys, os, time, sqlite3, queue, threading, ctypes
from ctypes import wintypes
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QFileDialog,
    QPlainTextEdit,
    QCheckBox,
    QSpinBox,
    QComboBox,
    QTabWidget,
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject, QEvent, QPointF
from translation_engines import OpenAIEngine, ArgosEngine, DEFAULT_PROMPT, profile
from sto_lexicon import DEFAULT_RULES, glossary, translate_sto
from PyQt5.QtGui import (
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
    QRegion,
    QPolygonF,
    QColor,
    QBrush,
    QPen,
    QRadialGradient,
    QLinearGradient,
)
from PyQt5.QtCore import QSettings
from chatlog import Tail, latest, recent

GUIDE = Path(__file__).with_name("LISEZ-MOI.txt").read_text(encoding="utf-8")


def subtitle_allowed(kind, name):
    return kind in ("Mission", "NPC") and not name.strip().strip("@")


# Windows : empêcher le badge de prendre le focus, sans ignorer les clics.
IS_WINDOWS = sys.platform == "win32"
WM_MOUSEACTIVATE, WM_HOTKEY, MA_NOACTIVATE = 0x0021, 0x0312, 3
HOTKEY_ID, VK_F2, MOD_NOREPEAT = 0x5354, 0x71, 0x4000
if IS_WINDOWS:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    user32.SetWindowLongW.restype = ctypes.c_long
    user32.RegisterHotKey.argtypes = [
        wintypes.HWND,
        ctypes.c_int,
        wintypes.UINT,
        wintypes.UINT,
    ]
    user32.RegisterHotKey.restype = wintypes.BOOL
    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.UnregisterHotKey.restype = wintypes.BOOL


def native_message(message):
    return wintypes.MSG.from_address(int(message))


class Signals(QObject):
    result = pyqtSignal(int, str, str, str, float, str, str)
    error = pyqtSignal(int, object, str)


class StarfleetBadge(QWidget):
    sig_right = pyqtSignal()
    sig_click = pyqtSignal()
    sig_dclick = pyqtSignal()
    W, H = 58, 64

    def __init__(self):
        super().__init__(None)
        self.setFixedSize(self.W, self.H)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.PointingHandCursor)
        self._drag_start = None
        self._dragging = False
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(QApplication.doubleClickInterval())
        self._double = False
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setToolTip(
            "Clic gauche : afficher/masquer | Double clic : verrouiller/déverrouiller | Clic droit : panneau | Glisser : déplacer"
        )
        self._click_timer.timeout.connect(self.sig_click)

        self._apply_mask()

    def showEvent(self, event):
        if IS_WINDOWS:
            hwnd = int(self.winId())
            style = user32.GetWindowLongW(hwnd, -20)
            user32.SetWindowLongW(hwnd, -20, style | 0x08000000)  # WS_EX_NOACTIVATE
        super().showEvent(event)

    def nativeEvent(self, event_type, message):
        if IS_WINDOWS and native_message(message).message == WM_MOUSEACTIVATE:
            return True, MA_NOACTIVATE
        return super().nativeEvent(event_type, message)

    def _hex_pts(self, cx, cy, r):
        return [
            QPointF(
                cx + r * math.cos(math.radians(30 + 60 * i)),
                cy + r * math.sin(math.radians(30 + 60 * i)),
            )
            for i in range(6)
        ]

    def _apply_mask(self):
        cx, cy = self.W / 2, self.H / 2
        r = min(cx, cy) - 1
        path = QPainterPath()
        pts = self._hex_pts(cx, cy, r)
        path.moveTo(pts[0])
        for pt in pts[1:]:
            path.lineTo(pt)
        path.closeSubpath()
        self.setMask(QRegion(path.toFillPolygon().toPolygon()))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.W / 2, self.H / 2
        r = min(cx, cy) - 2

        if r > 0:
            poly = QPolygonF(self._hex_pts(cx, cy, r))
            grad = QRadialGradient(cx, cy * 0.8, r * 1.1)
            grad.setColorAt(0.0, QColor(20, 45, 90, 250))
            grad.setColorAt(0.7, QColor(10, 20, 50, 250))
            grad.setColorAt(1.0, QColor(5, 10, 25, 250))
            p.setBrush(QBrush(grad))
            p.setPen(QPen(QColor(180, 148, 55), 2.2))
            p.drawPolygon(poly)

            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(140, 110, 40, 100), 1))
            p.drawPolygon(QPolygonF(self._hex_pts(cx, cy, r - 5)))

            bw = r * 0.56
            bh = r * 0.78
            top = cy - bh * 0.52
            bot = cy + bh * 0.48
            nx = bw * 0.13
            ny = bot - bh * 0.26

            delta = QPolygonF(
                [
                    QPointF(cx, top),
                    QPointF(cx + bw, bot),
                    QPointF(cx + nx, ny),
                    QPointF(cx, ny + bh * 0.07),
                    QPointF(cx - nx, ny),
                    QPointF(cx - bw, bot),
                ]
            )
            dg = QLinearGradient(cx - bw, top, cx + bw, bot)
            dg.setColorAt(0.0, QColor(255, 220, 100))
            dg.setColorAt(0.4, QColor(240, 195, 80))
            dg.setColorAt(1.0, QColor(190, 150, 50))
            p.setBrush(QBrush(dg))
            p.setPen(QPen(QColor(130, 100, 30), 0.8))
            p.drawPolygon(delta)

            p.setBrush(QBrush(QColor(255, 255, 255, 30)))
            p.setPen(Qt.NoPen)
            p.drawPolygon(
                QPolygonF(
                    [
                        QPointF(cx, top),
                        QPointF(cx + bw * 0.4, top + bh * 0.22),
                        QPointF(cx, top + bh * 0.30),
                        QPointF(cx - bw * 0.4, top + bh * 0.22),
                    ]
                )
            )

        p.end()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._drag_start = e.globalPos()
            self._dragging = False
            self._double = False
        e.accept()

    def mouseMoveEvent(self, e):
        if self._drag_start is not None and e.buttons() & Qt.LeftButton:
            delta = e.globalPos() - self._drag_start
            if self._dragging or delta.manhattanLength() > 5:
                self._dragging = True
                self._click_timer.stop()
                self.move(self.pos() + delta)
                self._drag_start = e.globalPos()
        e.accept()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.RightButton:
            self._click_timer.stop()
            self.sig_right.emit()
        elif e.button() == Qt.LeftButton and not self._dragging and not self._double:
            self._click_timer.start()
        self._drag_start = None
        self._dragging = False
        self._double = False
        e.accept()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._click_timer.stop()
            self._double = True
            self.sig_dclick.emit()
        e.accept()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("STO Live Translator — V0.69-LCARS")
        self.setWindowFlags(
            Qt.Window
            | Qt.WindowStaysOnTopHint
            | Qt.WindowMinimizeButtonHint
            | Qt.WindowCloseButtonHint
        )
        self.resize(722, 432)
        self.setStyleSheet(STYLE)
        root_layout = QVBoxLayout(self)
        self.back = button("‹  Accueil LCARS", lambda: self.page(self.home))
        root_layout.addWidget(self.back)
        self.tabs = tabs = QTabWidget()
        root_layout.addWidget(tabs, 1)
        main = QWidget()
        translation = QWidget()
        tabs.addTab(main, "Direct")
        tabs.addTab(translation, "Traduction")
        guide = QWidget()
        tabs.addTab(guide, "À lire avant")
        gl = QVBoxLayout(guide)
        self.guide = QPlainTextEdit()
        self.guide.setReadOnly(True)
        self.guide.setPlainText(GUIDE)
        gl.addWidget(self.guide)
        l = QVBoxLayout(main)
        tl = QVBoxLayout(translation)
        self.path = QLineEdit(
            "C:/Program Files (x86)/Steam/steamapps/common/Star Trek Online/Star Trek Online_en/Star Trek Online/Live/logs/GameClient"
        )
        self.path.setPlaceholderText("Dossier GameClient ou fichier chat.log")
        l.addWidget(self.path)
        r = QHBoxLayout()
        l.addLayout(r)
        b = QPushButton("Dossier")
        b.clicked.connect(
            lambda: self.path.setText(
                QFileDialog.getExistingDirectory(self) or self.path.text()
            )
        )
        r.addWidget(b)
        b = QPushButton("Fichier")
        b.clicked.connect(
            lambda: self.path.setText(
                QFileDialog.getOpenFileName(
                    self, "ChatLog", "", "Logs (*.log);;Tous (*)"
                )[0]
                or self.path.text()
            )
        )
        r.addWidget(b)
        self.settings = QSettings("STOLiveTranslator", "Prototype")
        self.path.setText(self.settings.value("log_path", self.path.text()))
        self.key = QLineEdit(
            self.settings.value("api_key", "") or os.getenv("OPENAI_API_KEY", "")
        )
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("Clé API OpenAI")
        self.api_help = QPushButton("Passer à Luna • clé API, test et tarifs")
        self.api_help.clicked.connect(self.open_api_help)
        tl.addWidget(self.api_help)
        tl.addWidget(self.key)
        self.remember = QCheckBox(
            "Mémoriser la clé sur ce PC (stockage local non chiffré)"
        )
        self.remember.setChecked(bool(self.settings.value("api_key", "")))
        tl.addWidget(self.remember)
        self.key.editingFinished.connect(self.save_key)
        self.remember.toggled.connect(self.save_key)
        self.engine = QComboBox()
        for label, code in [
            ("Argos • STO (local, sans clé)", "argos"),
            ("OpenAI • GPT-6 Luna (API payante)", "openai"),
        ]:
            self.engine.addItem(label, code)
        self.engine.setCurrentIndex(
            max(0, self.engine.findData(self.settings.value("engine_v06", "argos")))
        )
        tl.insertWidget(0, QLabel("Moteur de traduction anglais → français"))
        tl.insertWidget(1, self.engine)
        self.engine_info = QLabel()
        self.engine_info.setWordWrap(True)
        tl.addWidget(self.engine_info)
        self.sto_fr = QCheckBox(
            "Français STO • combat, capteurs, voyages temporels et noms des peuples"
        )
        self.sto_fr.setChecked(self.settings.value("sto_fr_v1", True, type=bool))
        self.sto_fr.setToolTip(
            "Décochez cette case et le vouvoiement pour retrouver les règles de la v0.6.6."
        )
        tl.addWidget(self.sto_fr)
        self.sto_fr.toggled.connect(self.toggle_sto_fr)
        self.formal = QCheckBox("Vouvoiement • adapter les dialogues Argos")
        self.formal.setChecked(self.settings.value("formal_v1", True, type=bool))
        self.formal.toggled.connect(self.toggle_formal)
        tl.addWidget(self.formal)
        self.style_title = QLabel()
        tl.addWidget(self.style_title)
        self.rules = QPlainTextEdit(self.settings.value("sto_rules_v1", DEFAULT_RULES))
        self.prompt = QPlainTextEdit(
            self.settings.value("sto_prompt_v1", DEFAULT_PROMPT)
        )
        for widget in (self.rules, self.prompt):
            widget.setMaximumHeight(115)
            tl.addWidget(widget)
            widget.textChanged.connect(self.style_changed)
        self.reset_style = QPushButton("Restaurer les réglages STO de ce moteur")
        self.reset_style.clicked.connect(self.reset_instructions)
        tl.addWidget(self.reset_style)
        self.sample = QLineEdit("Welcome aboard, Admiral!")
        self.sample.setMaxLength(1000)
        tl.addWidget(self.sample)
        demo = QPushButton("Tester la phrase ci-dessus")
        demo.clicked.connect(self.demo)
        tl.addWidget(demo)
        self.preview = QLabel("Welcome aboard, Admiral!")
        self.preview.setTextFormat(Qt.PlainText)
        self.preview.setWordWrap(True)
        tl.addWidget(self.preview)
        tl.addStretch()
        self.engine.currentIndexChanged.connect(self.engine_changed)
        self.engine_changed()
        self.ambient = QCheckBox("Ignorer les spectateurs")
        self.ambient.setChecked(
            self.settings.value("ignore_spectators", True, type=bool)
        )
        switches = QHBoxLayout()
        switches.addWidget(self.ambient)
        self.bilingual = QCheckBox("Afficher la VO sous le français dans le journal")
        self.bilingual.setChecked(self.settings.value("bilingual", False, type=bool))
        self.bilingual.toggled.connect(
            lambda checked: self.settings.setValue("bilingual", checked)
        )

        l.addLayout(switches)
        self.status = QLabel("Prêt")
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)

        self.overlay = QWidget(None, Qt.Tool | Qt.WindowStaysOnTopHint)
        self.overlay.setWindowTitle("STO — Sous-titres")
        self.overlay.resize(900, 200)
        ol = QVBoxLayout(self.overlay)
        self.subtitle = QLabel("")
        self.subtitle.setTextFormat(Qt.PlainText)
        self.subtitle.setWordWrap(True)
        self.subtitle.setAlignment(Qt.AlignCenter)
        ol.addWidget(self.subtitle, 1)
        self.subtitle.setMinimumSize(0, 0)
        self.overlay.setMinimumSize(300, 120)
        self.overlay.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.chat = QWidget(None, Qt.Tool | Qt.WindowStaysOnTopHint)
        self.chat.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.chat.setWindowTitle("STO — Chatbox")
        self.chat.resize(520, 320)
        cl = QVBoxLayout(self.chat)
        self.chat_output = QPlainTextEdit()
        self.chat_output.setReadOnly(True)
        cl.addWidget(self.chat_output)
        for window, tag in [(self.overlay, "subtitle"), (self.chat, "chat")]:
            geometry = self.settings.value(tag + "_geometry")
            if geometry:
                window.restoreGeometry(geometry)
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.next_subtitle)
        self.sub_queue = []
        self.sub_pages = []
        self.sub_index = 0
        self.sub_current = None
        controls = QHBoxLayout()
        l.addLayout(controls)
        controls.addWidget(QLabel("Police chat"))
        self.fontsize = QSpinBox()
        self.fontsize.setRange(8, 40)
        self.fontsize.setValue(int(self.settings.value("chat_font", 12)))
        controls.addWidget(self.fontsize)
        controls.addWidget(QLabel("Sous-titres"))
        self.subsize = QSpinBox()
        self.subsize.setRange(12, 60)
        self.subsize.setValue(int(self.settings.value("sub_font", 22)))
        controls.addWidget(self.subsize)
        self.enabled = QCheckBox("Afficher les sous-titres")
        l.addWidget(self.enabled)
        self.enabled.toggled.connect(self.toggle_overlay)
        self.chat_enabled = QCheckBox("Afficher la chatbox")
        l.addWidget(self.chat_enabled)
        self.chat_enabled.toggled.connect(self.sync_visibility)
        self.locked = QCheckBox("Verrouiller les overlays (clics traversants)")
        l.addWidget(self.locked)
        self.locked.toggled.connect(self.apply_lock)
        r = QHBoxLayout()
        l.addLayout(r)
        r.addWidget(QLabel("Opacité chat %"))
        self.chat_opacity = QSpinBox()
        self.chat_opacity.setRange(20, 100)
        self.chat_opacity.setValue(int(self.settings.value("chat_opacity", 85)))
        r.addWidget(self.chat_opacity)
        r.addWidget(QLabel("Sous-titres %"))
        self.sub_opacity = QSpinBox()
        self.sub_opacity.setRange(20, 100)
        self.sub_opacity.setValue(int(self.settings.value("sub_opacity", 90)))
        r.addWidget(self.sub_opacity)
        for control in (
            self.fontsize,
            self.subsize,
            self.chat_opacity,
            self.sub_opacity,
        ):
            control.valueChanged.connect(self.update_fonts)
        self.resize_timer = QTimer(self)
        self.resize_timer.setSingleShot(True)
        self.resize_timer.timeout.connect(self.repage)
        self.overlay.installEventFilter(self)
        self.hotkey_registered = False
        self.hotkey_hwnd = None
        self.f2 = QCheckBox("Raccourci sur F2 — ouvrir le logiciel")
        l.addWidget(self.f2)
        self.f2_status = QLabel("")
        self.f2_status.setWordWrap(True)
        l.addWidget(self.f2_status)
        self.f2.toggled.connect(self.set_hotkey)
        self.badge = StarfleetBadge()
        self.badge.sig_click.connect(self.toggle_boxes)
        self.badge.sig_dclick.connect(self.toggle_lock)
        self.badge.sig_right.connect(self.restore_panel)
        self.boxes_hidden = False
        bp = self.settings.value("badge_pos")
        self.badge.move(
            bp
            if bp is not None and QApplication.screenAt(bp)
            else QApplication.primaryScreen().availableGeometry().topLeft()
        )
        self.update_fonts()
        self.enabled.setChecked(self.settings.value("sub_enabled", False, type=bool))
        self.chat_enabled.setChecked(
            self.settings.value("chat_enabled", False, type=bool)
        )
        self.locked.setChecked(self.settings.value("locked", False, type=bool))
        if not self.locked.isChecked():
            self.apply_lock(False)
        r = QHBoxLayout()
        l.addLayout(r)
        b = QPushButton("Tester les 5 derniers dialogues")
        b.clicked.connect(self.test)
        r.addWidget(b)
        b = QPushButton("Arrêter")
        b.clicked.connect(self.stop)
        r.addWidget(b)
        b = QPushButton("Réduire en badge")
        b.clicked.connect(self.showMinimized)
        r.addWidget(b)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.sig = Signals()
        self.sig.result.connect(self.show_result)
        self.sig.error.connect(self.on_error)
        self.jobs = queue.Queue(maxsize=128)
        self.seen = {}
        self.generation = 0
        self.tail = None
        self.output.setUndoRedoEnabled(False)
        self.chat_output.setMaximumBlockCount(3000)
        self.path.textChanged.connect(self.path_changed)
        self.status.clear()
        self.thread = threading.Thread(target=self.worker, daemon=True)
        self.thread.start()
        self.f2.setEnabled(IS_WINDOWS)
        if IS_WINDOWS and self.settings.value("hotkey_f2", False, type=bool):
            self.f2.setChecked(True)
        if not IS_WINDOWS:
            self.f2_status.setText(
                "Raccourci global F2 disponible sous Windows uniquement."
            )
        if not readable(self.path.text()):
            detected = discover()
            if detected:
                self.path.setText(detected)
        self.journal = Journal(self)
        self.home = Home(self)
        root_layout.addWidget(self.journal, 1)
        root_layout.addWidget(self.home, 1)
        root_layout.addWidget(self.status)
        self.status.setStyleSheet("color:#c6bcd4;font-size:13px;padding-left:9px")
        self.page(self.home)

    def page(self, widget):
        for item in (self.home, self.tabs, self.journal):
            item.setVisible(item is widget)
        self.back.setVisible(widget is not self.home)
        self.layout().activate()
        if widget is self.home:
            self.home.refresh()
            self.resize(722, 432)
        else:
            self.resize(806, 650)
            if widget is self.journal:
                self.journal.render()

    def set_hotkey(self, checked):
        if not IS_WINDOWS:
            return
        if checked:
            if self.hotkey_registered:
                return
            self.hotkey_hwnd = int(self.winId())
            if not user32.RegisterHotKey(
                self.hotkey_hwnd, HOTKEY_ID, MOD_NOREPEAT, VK_F2
            ):
                self.hotkey_hwnd = None
                self.f2.blockSignals(True)
                self.f2.setChecked(False)
                self.f2.blockSignals(False)
                self.settings.setValue("hotkey_f2", False)
                self.f2_status.setText(
                    "F2 indisponible : raccourci déjà utilisé ou refusé par Windows."
                )
                return
            self.hotkey_registered = True
            self.f2_status.setText("F2 actif globalement (réservé au traducteur).")
        else:
            if self.hotkey_registered:
                user32.UnregisterHotKey(self.hotkey_hwnd, HOTKEY_ID)
            self.hotkey_registered = False
            self.hotkey_hwnd = None
            self.f2_status.clear()
        self.settings.setValue("hotkey_f2", checked)

    def nativeEvent(self, event_type, message):
        if IS_WINDOWS:
            msg = native_message(message)
            if (
                msg.message == WM_HOTKEY
                and msg.wParam == HOTKEY_ID
                and getattr(self, "hotkey_registered", False)
            ):
                QTimer.singleShot(0, self.restore_panel)
                return True, 0
        return super().nativeEvent(event_type, message)

    def instructions(self, engine):
        if engine == "argos":
            return self.rules.toPlainText()
        if engine == "openai":
            return self.prompt.toPlainText().strip() or DEFAULT_PROMPT
        return ""

    def reset_instructions(self):
        if self.engine.currentData() == "argos":
            self.rules.setPlainText(DEFAULT_RULES)
        else:
            self.prompt.setPlainText(DEFAULT_PROMPT)

    def toggle_formal(self, checked):
        self.settings.setValue("formal_v1", checked)
        self.cancel_pending()
        self.status.setText(
            "Argos • vouvoiement activé" if checked else "Argos • vouvoiement désactivé"
        )

    def toggle_sto_fr(self, checked):
        self.settings.setValue("sto_fr_v1", checked)
        self.cancel_pending()
        self.status.setText(
            "Argos • français STO"
            if checked
            else "Argos • terminologie étendue désactivée"
        )

    def style_changed(self):
        self.settings.setValue("sto_rules_v1", self.rules.toPlainText())
        self.settings.setValue("sto_prompt_v1", self.prompt.toPlainText())
        if hasattr(self, "seen"):
            self.cancel_pending()
        try:
            glossary(self.rules.toPlainText())
        except ValueError as exc:
            self.preview.setText(str(exc))

    def open_api_help(self):
        from PyQt5.QtCore import QUrl
        from PyQt5.QtGui import QDesktopServices

        guide = Path(__file__).resolve().with_name("CLE_OPENAI.html")
        if not guide.is_file() or not QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(guide))
        ):
            self.preview.setText(
                "Ouvrez CLE_OPENAI.html dans le dossier du traducteur."
            )

    def engine_changed(self, *args):
        engine = self.engine.currentData()
        self.settings.setValue("engine_v06", engine)
        self.sto_fr.setVisible(engine == "argos")
        self.formal.setVisible(engine == "argos")
        self.rules.setVisible(engine == "argos")
        self.prompt.setVisible(engine == "openai")
        self.style_title.setText(
            "Lexique STO • anglais = anglais simplifié  ou  phrase anglaise => traduction exacte"
            if engine == "argos"
            else "Consignes envoyées à OpenAI avec chaque dialogue"
        )
        self.api_help.setVisible(engine == "openai")
        self.key.setVisible(engine == "openai")
        self.remember.setVisible(engine == "openai")
        self.engine_info.setText(
            {
                "argos": "Traduction sur votre PC, sans clé et sans envoi du texte. En cas de problème, utilisez Installer sur l’accueil LCARS.",
                "openai": "GPT-6 Luna • Effort de raisonnement désactivé. Chaque test envoie la phrase à OpenAI et utilise votre crédit API.",
            }[engine]
        )
        if hasattr(self, "seen"):
            self.cancel_pending()
            self.preview.clear()
            self.status.setText("Moteur sélectionné • " + self.engine.currentText())
            if self.timer.isActive() and not self.ready():
                self.timer.stop()

    def ready(self):
        if self.engine.currentData() == "argos":
            try:
                glossary(self.rules.toPlainText())
            except ValueError as exc:
                self.status.setText(str(exc))
                return False
        if self.engine.currentData() == "openai" and not self.key.text().strip():
            self.status.setText("Renseigner la clé OpenAI dans Traduction.")
            return False
        if self.engine.currentData() == "argos" and not local_ready():
            self.status.setText("Cliquez sur Installer dans Accueil LCARS.")
            return False
        return True

    def save_key(self, *args):
        if self.remember.isChecked():
            self.settings.setValue("api_key", self.key.text().strip())
        else:
            self.settings.remove("api_key")

    def update_fonts(self, *args):
        self.output.setFont(QFont("Segoe UI", self.fontsize.value()))
        self.chat_output.setFont(QFont("Segoe UI", self.fontsize.value()))
        self.subtitle.setFont(QFont("Segoe UI", self.subsize.value()))
        self.chat.setStyleSheet(
            "QWidget {background:#142131;color:white;} QPlainTextEdit {background:#142131;color:white;border:0;}"
        )
        self.overlay.setStyleSheet("QWidget {background:#101820;color:white;}")
        self.chat.setWindowOpacity(self.chat_opacity.value() / 100)
        self.overlay.setWindowOpacity(self.sub_opacity.value() / 100)
        if self.sub_current:
            self.repage()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and hasattr(self, "badge"):
            self.badge.setVisible(self.isMinimized())

    def restore_panel(self):
        self.badge._click_timer.stop()
        self.badge.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def toggle_boxes(self):
        self.boxes_hidden = not self.boxes_hidden
        self.sync_visibility()

    def toggle_lock(self):
        if self.boxes_hidden:
            self.boxes_hidden = False
        self.locked.setChecked(not self.locked.isChecked())
        self.sync_visibility()

    def sync_visibility(self, *args):
        if not hasattr(self, "boxes_hidden"):
            return
        self.chat.setVisible(self.chat_enabled.isChecked() and not self.boxes_hidden)
        self.overlay.setVisible(
            self.enabled.isChecked()
            and not self.boxes_hidden
            and (self.sub_current is not None or not self.locked.isChecked())
        )

    def apply_lock(self, checked):
        for window in (self.overlay, self.chat):
            rect = window.geometry()
            window.setWindowFlags(
                Qt.Tool
                | Qt.WindowStaysOnTopHint
                | Qt.WindowDoesNotAcceptFocus
                | (
                    Qt.FramelessWindowHint | Qt.WindowTransparentForInput
                    if checked
                    else Qt.WindowFlags()
                )
            )
            window.setAttribute(Qt.WA_ShowWithoutActivating, True)
            window.setGeometry(rect)
        if self.sub_current is None:
            self.subtitle.clear()
        self.sync_visibility()

    def clear_subtitle(self):
        self.subtitle.clear()
        self.sync_visibility()

    def toggle_overlay(self, checked):
        if not checked:
            self.hide_timer.stop()
            self.sub_queue.clear()
            self.sub_pages = []
            self.sub_current = None
            self.subtitle.clear()
        self.sync_visibility()

    def display_subtitle(self, name, msg):
        if not self.enabled.isChecked():
            return
        if len(self.sub_queue) >= 30:
            self.sub_queue.pop(0)
        self.sub_queue.append((name, msg))
        if self.sub_current is None:
            self.next_subtitle()

    def repage(self):
        if not self.sub_current:
            return
        name, msg = self.sub_current
        self.overlay.layout().activate()
        fm = QFontMetrics(self.subtitle.font())
        width = max(40, self.subtitle.width() - 16)
        rows = max(1, (self.subtitle.height() - 8) // max(1, fm.lineSpacing()) - 2)
        lines = []
        for paragraph in msg.splitlines():
            line = ""
            for word in paragraph.split():
                candidate = (line + " " + word).strip()
                if line and fm.horizontalAdvance(candidate) > width:
                    lines.append(line)
                    line = ""
                while fm.horizontalAdvance(word) > width and len(word) > 1:
                    cut = 1
                    while (
                        cut < len(word)
                        and fm.horizontalAdvance(word[: cut + 1]) <= width
                    ):
                        cut += 1
                    lines.append(word[:cut])
                    word = word[cut:]
                line = (line + " " + word).strip()
            if line:
                lines.append(line)
        self.sub_pages = [
            "\n".join(lines[i : i + rows]) for i in range(0, len(lines), rows)
        ] or [""]
        self.sub_index = min(self.sub_index, len(self.sub_pages) - 1)
        self.render_page()

    def render_page(self):
        name, _ = self.sub_current
        page = self.sub_pages[self.sub_index]
        self.subtitle.setText(
            name
            + "  ("
            + str(self.sub_index + 1)
            + "/"
            + str(len(self.sub_pages))
            + ")\n"
            + page
        )
        self.hide_timer.start(max(3500, int(len(page.split()) / 2.5 * 1000)))

    def next_subtitle(self):
        if self.sub_current and self.sub_index + 1 < len(self.sub_pages):
            self.sub_index += 1
            self.render_page()
            return
        self.sub_current = None
        if self.sub_queue and self.enabled.isChecked():
            self.sub_index = 0
            self.sub_current = self.sub_queue.pop(0)
            self.sync_visibility()
            self.repage()
        else:
            self.clear_subtitle()

    def eventFilter(self, obj, event):
        if obj is self.overlay and event.type() == QEvent.Resize and self.sub_current:
            self.resize_timer.start(150)
        return super().eventFilter(obj, event)

    def closeEvent(self, event):
        if self.home.busy or (self.home.task and self.home.task.isRunning()):
            self.status.setText(
                "Installation en cours. Attendez la fin avant de fermer."
            )
            event.ignore()
            return
        self.home.tick.stop()
        self.stop()
        self.jobs.put_nowait(None)
        self.save_key()
        self.settings.setValue("log_path", self.path.text())
        self.settings.setValue("ignore_spectators", self.ambient.isChecked())
        if IS_WINDOWS and self.hotkey_registered:
            user32.UnregisterHotKey(self.hotkey_hwnd, HOTKEY_ID)
            self.hotkey_registered = False
        self.settings.sync()
        self.settings.setValue("badge_pos", self.badge.pos())
        self.badge.close()
        for window, tag in [(self.overlay, "subtitle"), (self.chat, "chat")]:
            self.settings.setValue(tag + "_geometry", window.saveGeometry())
            window.close()
        for tag, control in [
            ("chat_font", self.fontsize),
            ("sub_font", self.subsize),
            ("chat_opacity", self.chat_opacity),
            ("sub_opacity", self.sub_opacity),
        ]:
            self.settings.setValue(tag, control.value())
        for tag, control in [
            ("sub_enabled", self.enabled),
            ("chat_enabled", self.chat_enabled),
            ("locked", self.locked),
        ]:
            self.settings.setValue(tag, control.isChecked())
        self.settings.sync()
        super().closeEvent(event)

    def path_changed(self, *args):
        if self.timer.isActive():
            self.stop()
        else:
            self.cancel_pending()

    def cancel_pending(self):
        self.generation += 1
        self.preview.clear()
        self.seen.clear()
        while True:
            try:
                self.jobs.get_nowait()
            except queue.Empty:
                break
        self.toggle_overlay(False)

    def start(self):
        if self.timer.isActive() or not self.ready():
            return
        try:
            self.tail = Tail(self.path.text())
        except OSError as exc:
            self.status.setText(str(exc))
            return
        self.timer.start(150)
        self.status.setText(
            "Surveillance active • "
            + self.tail.file.name
            + " • "
            + self.engine.currentText()
        )

    def stop(self):
        self.timer.stop()
        self.cancel_pending()
        self.status.setText("Surveillance arrêtée. File vidée.")

    def poll(self):
        try:
            entries = self.tail.read()
            if entries:
                self.submit(entries)
        except OSError as exc:
            self.status.setText(str(exc))

    def demo(self):
        if not self.ready():
            self.preview.setText(self.status.text())
            return
        self.preview.setText("Traduction en cours…")
        phrase = self.sample.text().strip()
        if not phrase:
            self.preview.setText("Saisissez une phrase à tester.")
            return
        self.submit([("Demo", "", phrase)], True)

    def test(self):
        if not self.ready():
            return
        try:
            p = latest(self.path.text())
            if not p:
                self.status.setText(
                    "Choisissez le dossier GameClient ou un fichier chat*.log."
                )
                return
            entries = [e for e in recent(p) if not self.ignored(e[1])][-5:]
            if not entries:
                self.status.setText(
                    "Aucun dialogue NPC ou Mission récent. Tapez /chatlog 1 puis parlez à un PNJ."
                )
                return
            self.submit(entries, True)
        except OSError as exc:
            self.status.setText(str(exc))

    def ignored(self, name):
        return self.ambient.isChecked() and name.casefold() == "spectator"

    def submit(self, entries, force=False):
        if not self.ready():
            return
        engine = self.engine.currentData()
        key = self.key.text().strip() if engine == "openai" else ""
        instructions = self.instructions(engine)
        now = time.monotonic()
        self.seen = {k: t for k, t in self.seen.items() if now - t < 60}
        for kind, name, msg in entries:
            if self.ignored(name):
                continue
            k = (engine, kind, name, msg)
            if not force and k in self.seen:
                continue
            try:
                self.jobs.put_nowait(
                    (
                        self.generation,
                        kind,
                        name,
                        msg,
                        key,
                        now,
                        engine,
                        instructions,
                        self.sto_fr.isChecked(),
                        self.formal.isChecked(),
                    )
                )
            except queue.Full:
                self.status.setText("File pleine. Des dialogues ont été ignorés.")
                break
            if not force:
                self.seen[k] = now
            self.status.setText("Traduction en cours • " + self.engine.currentText())

    def on_error(self, generation, k, error):
        if generation != self.generation:
            return
        if k is not None:
            self.seen.pop(k, None)
            if k[1] == "Demo":
                self.preview.setText(error)
        self.status.setText(error)

    def worker(self):
        db = None
        try:
            db = sqlite3.connect(
                str(Path(__file__).with_name("cache.sqlite")), timeout=1
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS translations (source TEXT PRIMARY KEY, target TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS engine_translations (engine TEXT, source TEXT, target TEXT, PRIMARY KEY(engine,source))"
            )
            db.commit()
        except sqlite3.Error:
            if db is not None:
                db.close()
            db = None
        online = OpenAIEngine()
        argos = ArgosEngine()
        while True:
            job = self.jobs.get()
            if job is None:
                break
            gen, kind, name, msg, key, start, engine, instructions, enhanced, formal = (
                job
            )
            if gen != self.generation:
                continue
            cache_id = profile(engine, instructions, enhanced, formal)
            try:
                row = None
                if db is not None and kind != "Demo":
                    try:
                        row = db.execute(
                            "SELECT target FROM engine_translations WHERE engine=? AND source=?",
                            (cache_id, msg),
                        ).fetchone()
                    except sqlite3.Error:
                        db.close()
                        db = None
                if row:
                    target = row[0]
                else:
                    if engine == "argos":
                        target = translate_sto(
                            msg, instructions, argos.translate, enhanced, formal
                        )
                    elif engine == "openai":
                        target = online.translate(msg, key, instructions)
                    else:
                        raise ValueError("Moteur non disponible")
                    if not target or not target.strip():
                        raise RuntimeError("Traduction vide")
                    if db is not None and kind != "Demo":
                        try:
                            with db:
                                db.execute(
                                    "INSERT OR REPLACE INTO engine_translations VALUES (?,?,?)",
                                    (cache_id, msg, target),
                                )
                        except sqlite3.Error:
                            db.close()
                            db = None
                origin = (
                    "Cache local"
                    if row
                    else (
                        "Argos • STO"
                        if engine == "argos"
                        else online.last_model or "Modèle non précisé par l’API"
                    )
                )
                self.sig.result.emit(
                    gen, kind, name, target, time.monotonic() - start, origin, msg
                )
                if db is None:
                    self.sig.error.emit(
                        gen,
                        None,
                        "Traduction affichée • cache indisponible, vérifiez le dossier.",
                    )
            except Exception as exc:
                reason = str(exc)
                if key:
                    reason = reason.replace(key, "***")
                self.sig.error.emit(
                    gen,
                    (engine, kind, name, msg),
                    "Erreur traduction : " + reason[:350],
                )
        if db is not None:
            db.close()
        argos.close()
        online.session.close()

    def show_result(self, gen, kind, name, msg, elapsed, origin="", original=""):
        if gen != self.generation:
            return
        if kind == "Demo":
            self.preview.setText(
                msg
                + (
                    f"\n{origin} • {elapsed:.2f} s"
                    if self.engine.currentData() == "openai"
                    else ""
                )
            )
            self.status.setText(f"Test réussi • {elapsed:.2f} s")
            return
        if subtitle_allowed(kind, name):
            self.display_subtitle(name or kind, msg)
        name = name or kind
        self.chat_output.appendPlainText(f"{name} — {elapsed:.2f} s\n{msg}\n")
        self.journal.add(name, msg, original, elapsed)
        self.status.setText(f"{origin} • {elapsed:.2f} s")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = Window()
    w.show()
    sys.exit(app.exec_())
