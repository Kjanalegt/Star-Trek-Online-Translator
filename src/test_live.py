"""Non-destructive checks. Run with the application Python environment."""

from pathlib import Path
from unittest.mock import patch, Mock
import unittest, os, tempfile, time, sqlite3
from chatlog import parse, Tail, latest
from translation_engines import OpenAIEngine, ArgosEngine, profile
from sto_lexicon import adapt, DEFAULT_RULES, glossary, translate_sto
from install_argos import installed

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import live


def row(msg, channel="Mission", who=""):
    return f"[850393855,20261212T133055,0,{who}@,@,,,{channel}]{msg}\r\n"


from vouvoiement import formalize
from temporal_fr import temporal_fr, mission_line


class LocalFrench(unittest.TestCase):
    def test_address(self):
        self.assertEqual(
            formalize("Tu as sauvé mon monde, et maintenant tu m'as sauvé."),
            "Vous avez sauvé mon monde, et maintenant vous m'avez sauvé.",
        )
        self.assertEqual(
            formalize("Je commence à t’aimer, amiral !"),
            "Je commence à vous aimer, amiral !",
        )
        self.assertEqual(formalize("Tu t'es trompé."), "Vous vous êtes trompé.")
        self.assertEqual(formalize("Je te connais !"), "Je vous connais !")

    def test_inversion(self):
        self.assertEqual(
            formalize("Peux-tu compter sur ton équipage et tes alliés ?"),
            "Pouvez-vous compter sur votre équipage et vos alliés ?",
        )
        self.assertEqual(formalize("Tu n'es pas seul."), "Vous n'êtes pas seul.")

    def test_imperative(self):
        self.assertEqual(
            formalize("Dis-nous ce que tu sais de ton vaisseau."),
            "Dites-nous ce que vous savez de votre vaisseau.",
        )
        self.assertEqual(
            formalize("Prépare-toi ! Attends, laisse-moi faire."),
            "Préparez-vous ! Attendez, laissez-moi faire.",
        )
        self.assertEqual(
            formalize("Cherche une étoile et tu trouveras ma maison."),
            "Cherchez une étoile et vous trouverez ma maison.",
        )

    def test_controls(self):
        for s in (
            "Suis-je seul ?",
            "Aide médicale",
            "T'Pol et T’Kuvma",
            "Le ton monte.",
            "J'attends. [VO : Tu as 2]",
            "Tu te résous à partir.",
            "Que fait-il ?",
        ):
            self.assertEqual(formalize(s), s)

    def test_user_choices(self):
        f = lambda s: "Tu as raison."
        self.assertEqual(translate_sto("Test.", "", f, False, False), "Tu as raison.")
        self.assertEqual(
            translate_sto("Test.", "", f, False, True), "Vous avez raison."
        )
        self.assertEqual(
            translate_sto("Test.", "Test. => Tu as raison.", f), "Tu as raison."
        )
        self.assertNotEqual(profile("argos", ""), profile("argos", "", True, False))
        self.assertEqual(profile("openai", ""), profile("openai", "", True, False))

    def test_orders_context(self):
        self.assertEqual(
            mission_line("Regroup and return fire!"), "Regroupez-vous et ripostez !"
        )
        for verb, fr in (("Defeat", "Neutralisez"), ("Defend", "Défendez")):
            self.assertTrue(
                mission_line(
                    verb + " the Krenim forces and rescue the delegates."
                ).startswith(fr)
            )
        self.assertEqual(mission_line("Stardate 560703.48"), "Date stellaire 560703.48")

    def test_context(self):
        self.assertEqual(
            temporal_fr("a preemptive strike", "une grève préventive"),
            "une frappe préventive",
        )
        self.assertEqual(
            temporal_fr("a strike", "une grève préventive"), "une grève préventive"
        )
        self.assertEqual(
            temporal_fr("I'm reading a book about an anomaly.", "Je lis un livre."),
            "Je lis un livre.",
        )
        self.assertEqual(
            temporal_fr("The Pastak is hailing us.", "Le Pastak nous salue."),
            "Le Pastak nous appelle.",
        )


class Logs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.p = self.root / "ChatLog_1.log"
        self.p.write_bytes(row("old").encode())
        self.t = 0
        self.tail = Tail(tmp.name, lambda: self.t)

    def feed(self, data):
        with self.p.open("ab") as f:
            f.write(data)
        return self.tail.read()

    def flush(self):
        self.t += 1
        return self.tail.read()

    def test_channels(self):
        self.assertEqual(
            parse(
                "\ufeff"
                + row("Hi\nthere", "NPC", "Q")
                + row("private", "Tell")
                + row("ignored", "Local")
                + row("hello")
            ),
            [("NPC", "Q", "Hi\nthere"), ("Mission", "", "hello")],
        )

    def test_utf8_split(self):
        b = row("Café").encode()
        self.assertEqual(self.feed(b[:-3]), [])
        self.assertEqual(self.flush(), [])
        self.feed(b[-3:])
        self.assertEqual(self.flush(), [("Mission", "", "Café")])

    def test_busy(self):
        self.assertEqual(self.feed(row("1").encode()), [])
        for n in range(2, 30):
            self.t += 0.1
            self.assertEqual(self.feed(row(str(n)).encode())[0][2], str(n - 1))
        self.assertEqual(self.flush()[0][2], "29")

    def test_rotation(self):
        self.feed(row("first").encode())
        p = self.root / "chat_2.log"
        p.write_bytes(row("second").encode())
        os.utime(p, (time.time() + 2,) * 2)
        self.assertEqual(self.tail.read()[0][2], "first")
        self.assertEqual(self.flush()[0][2], "second")
        p.unlink()
        self.assertEqual(self.flush(), [])

    def test_rewrite(self):
        self.p.write_bytes(row("new file longer than previous one").encode())
        self.tail.read()
        self.assertEqual(self.flush()[0][2], "new file longer than previous one")

    def test_blank_path(self):
        self.assertIsNone(latest(""))


class FrenchSTO(unittest.TestCase):
    def test_combat_versus_rendezvous(self):
        for phrase in (
            "meet them in battle",
            "meet them in combat",
            "meet him in battle",
        ):
            self.assertTrue(translate_sto(phrase, "", str).startswith("face "))
        for phrase in (
            "meet them at the station",
            "meet them in Battle Group Omega",
            "meet them in the briefing room",
            "meet them in combat training",
        ):
            self.assertEqual(translate_sto(phrase, "", str), phrase)

    def test_orders(self):
        self.assertEqual(
            translate_sto("Captain, we're taking heavy fire!", "", None),
            "Capitaine, nous essuyons des tirs nourris !",
        )
        self.assertEqual(
            translate_sto("All hands, battle stations!", "", None),
            "Tout l’équipage aux postes de combat !",
        )

    def test_navigation(self):
        self.assertEqual(
            translate_sto("Set a course for 20 Draconis.", "", None),
            "Cap sur 20 Draconis.",
        )
        self.assertEqual(
            translate_sto("Set course for Wolf 359!", "", None), "Cap sur Wolf 359 !"
        )

    def test_names(self):
        for s in (
            "The Lukari vessel",
            "A Lukari officer",
            "The Lukari Restoration Initiative",
            "The Tzenkethi fleet",
        ):
            self.assertEqual(translate_sto(s, "", str), s)
        self.assertEqual(
            translate_sto(
                "The Lukari need help.", "", lambda s: "Les Lukari ont besoin d’aide."
            ),
            "Les Lukaris ont besoin d’aide.",
        )

    def test_custom_wins(self):
        self.assertEqual(
            translate_sto("Stand down!", "Stand down! => Repos !", None), "Repos !"
        )
        self.assertEqual(
            translate_sto("Stand down!", "Stand down = Stop", str), "Stop!"
        )

    def test_switch(self):
        self.assertEqual(translate_sto("Stand down!", "", str, False), "Stand down!")
        self.assertNotEqual(profile("argos", "", True), profile("argos", "", False))
        self.assertEqual(profile("openai", "", True), profile("openai", "", False))


class Engines(unittest.TestCase):
    def test_numeric_name(self):
        backend = Mock(return_value="Incident à Draconis.")
        self.assertEqual(
            translate_sto("Incident at 20 Draconis.", "", backend),
            "Incident à 20 Draconis.",
        )
        self.assertEqual(backend.call_count, 1)

    def test_decimal_and_repeat(self):
        backend = Mock(return_value="2 vaisseaux et 2 sondes à 9,5.")
        self.assertEqual(
            translate_sto("2 ships and 2 probes at 9.5.", "", backend),
            backend.return_value,
        )
        self.assertEqual(backend.call_count, 1)

    def test_numeric_retry(self):
        backend = Mock(
            side_effect=["3 vaisseaux et 3 sondes.", "ZQXAA vaisseaux et ZQXAB sondes."]
        )
        self.assertEqual(
            translate_sto("2 ships and 3 probes.", "", backend),
            "2 vaisseaux et 3 sondes.",
        )

    def test_no_guess(self):
        backend = Mock(return_value="Des vaisseaux.")
        self.assertIn("[VO : 5 ships.]", translate_sto("5 ships.", "", backend))

    def test_explicit_rule(self):
        self.assertEqual(
            translate_sto("5 ships.", "5 ships. => Cinq vaisseaux.", None),
            "Cinq vaisseaux.",
        )

    def test_throttle(self):
        session = Mock()
        session.request.return_value = Mock(
            status_code=429, headers={"Retry-After": "70"}
        )
        g = OpenAIEngine(session, clock=lambda: 1)
        for _ in range(2):
            with self.assertRaises(RuntimeError):
                g.translate("hello", "test", "")
        self.assertEqual(session.request.call_count, 1)

    def test_missing_worker(self):
        with self.assertRaises(RuntimeError):
            ArgosEngine(python="missing.exe").translate("x")

    def test_orders(self):
        backend = Mock(side_effect=AssertionError("Unnecessary call"))
        self.assertEqual(
            translate_sto(
                "Return fire! Open a channel.\nBeam us up!", DEFAULT_RULES, backend
            ),
            "Ripostez ! Ouvrez un canal de communication.\nTéléportez-nous à bord !",
        )

    def test_custom(self):
        self.assertEqual(
            translate_sto("Return fire!", "Return fire! => À vous de tirer !", None),
            "À vous de tirer !",
        )

    def test_sensors(self):
        self.assertEqual(
            adapt("We're picking up two ships.", DEFAULT_RULES), "We detect two ships."
        )
        self.assertEqual(
            adapt("I'm reading a book about ships.", DEFAULT_RULES),
            "I'm reading a book about ships.",
        )

    def test_prefix(self):
        self.assertEqual(
            translate_sto("The I.K.S. Kor is here.", DEFAULT_RULES, lambda s: s),
            "The I.K.S. Kor is here.",
        )

    def test_sto(self):
        self.assertEqual(
            adapt(
                "I'm reading two ships. Incoming hail from the U.S.S. Enterprise.",
                DEFAULT_RULES,
            ),
            "I detect two ships. Incoming message from the USS Enterprise.",
        )
        self.assertEqual(
            adapt("I am reading a book.", DEFAULT_RULES), "I am reading a book."
        )
        with self.assertRaises(ValueError):
            glossary("incomplete")

    def test_profiles(self):
        self.assertNotEqual(profile("argos", "a"), profile("argos", "b"))
        self.assertNotEqual(profile("argos", "a"), profile("openai", "a"))

    def test_openai(self):
        session = Mock()
        session.request.return_value.status_code = 200
        session.request.return_value.json.return_value = {
            "choices": [{"message": {"content": "Bonjour"}, "finish_reason": "stop"}]
        }
        self.assertEqual(
            OpenAIEngine(session).translate("Hi", "test", "Vouvoie"), "Bonjour"
        )
        call = session.request.call_args
        self.assertEqual(call.args[1], "https://api.openai.com/v1/chat/completions")
        self.assertEqual(call.kwargs["json"]["model"], "gpt-6-luna")
        self.assertEqual(call.kwargs["json"]["reasoning_effort"], "none")
        self.assertEqual(call.kwargs["json"]["messages"][0]["role"], "developer")
        self.assertTrue(profile("openai", "test").startswith("gpt-6-luna-none-"))
        self.assertIn("Vouvoie", call.kwargs["json"]["messages"][0]["content"])
        self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer test")

    def test_project_errors(self):
        for status, expected in [
            (401, "Clé"),
            (403, "Model usage"),
            (404, "Model usage"),
            (429, "Crédit"),
        ]:
            session = Mock()
            session.request.return_value.status_code = status
            session.request.return_value.json.return_value = {
                "error": {"code": "insufficient_quota"}
            }
            with self.assertRaisesRegex(RuntimeError, expected):
                OpenAIEngine(session).translate("Hello", "test", "Traduis")

    def test_wrong_model(self):
        session = Mock()
        session.request.return_value.status_code = 200
        session.request.return_value.json.return_value = {"model": "other-model"}
        with self.assertRaisesRegex(RuntimeError, "correspond"):
            OpenAIEngine(session).translate("Hello", "test", "Traduis")


class Launcher(unittest.TestCase):
    def test_detect(self):
        import lcars

        with tempfile.TemporaryDirectory() as d, patch.dict(
            os.environ, {"ProgramFiles(x86)": d}
        ):
            root = (
                Path(d)
                / "Steam/steamapps/common/Star Trek Online/Star Trek Online_en/Star Trek Online/Live/logs/GameClient"
            )
            root.mkdir(parents=True)
            self.assertIsNone(lcars.readable(str(root)))
            p = root / "chat123.log"
            p.write_text("test")
            os.utime(p, (2222222222, 2222222222))
            self.assertEqual(lcars.discover(), str(root))
            self.assertEqual(lcars.readable(str(root)), p)
            self.assertIsNone(lcars.readable(str(root / "debug.log")))

    def test_install_progress(self):
        import lcars

        with tempfile.TemporaryDirectory() as d, patch.object(
            lcars, "ROOT", Path(d)
        ), patch.object(lcars, "local_ready", return_value=True), patch(
            "lcars.subprocess.Popen"
        ) as popen:
            proc = popen.return_value.__enter__.return_value
            proc.stdout = ["[1/5] test", "BLOCK 100", "MODEL 50", "MODEL 100"]
            proc.wait.return_value = 0
            task = lcars.Install()
            steps = []
            result = []
            task.progress.connect(lambda n, s: steps.append(n))
            task.result.connect(lambda ok, s: result.append(ok))
            task.run()
            self.assertEqual(steps, [8, 68, 97])
            self.assertEqual(result, [True])
            proc.wait.return_value = 2
            task.run()
            self.assertFalse(result[-1])

    def test_launcher(self):
        import struct

        target = Path(__file__).with_name("LANCER.exe")
        exe = (
            target if target.is_file() else target.parent.parent / "LANCER.exe"
        ).read_bytes()
        header = struct.unpack_from("<I", exe, 60)[0]
        self.assertEqual(exe[header : header + 6], b"PE\0\0\x64\x86")
        self.assertEqual(struct.unpack_from("<H", exe, header + 24 + 68)[0], 2)


class Interface(unittest.TestCase):
    @unittest.skipUnless(installed(), "Install the EN-FR model for this test")
    def test_live(self):
        app = live.QApplication.instance() or live.QApplication([])
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            live, "__file__", str(Path(tmp) / "live.py")
        ), patch.object(
            live,
            "QSettings",
            return_value=live.QSettings(
                str(Path(tmp) / "test.ini"), live.QSettings.IniFormat
            ),
        ), patch(
            "requests.sessions.Session.request", side_effect=AssertionError("network")
        ) as net, patch.dict(
            os.environ, OPENAI_API_KEY=""
        ):
            w = live.Window()

            def wait_for(check):
                end = time.monotonic() + 35
                while not check() and time.monotonic() < end:
                    app.processEvents()
                    time.sleep(0.02)
                self.assertTrue(check(), w.status.text())

            try:
                w.show()
                self.assertEqual(w.engine.currentData(), "argos")
                w.demo()
                wait_for(lambda: "Bienvenue" in w.preview.text())
                self.assertNotIn("▁", w.preview.text())
                p = Path(tmp) / "chat.log"
                p.write_bytes(row("old").encode())
                w.path.setText(str(p))
                w.enabled.setChecked(True)
                w.chat_enabled.setChecked(True)
                w.locked.setChecked(True)
                self.assertTrue(w.formal.isChecked())
                self.assertFalse(w.bilingual.isChecked())
                w.bilingual.setChecked(True)
                self.assertIn("PRÊT", w.home.state.text())
                with patch("lcars.local_ready", return_value=False):
                    w.home.refresh()
                    self.assertFalse(w.home.go.isEnabled())
                    self.assertTrue(w.home.install.isEnabled())
                w.path.clear()
                self.assertFalse(w.home.go.isEnabled())
                w.path.setText(str(p))
                w.home.go.click()
                self.assertTrue(w.timer.isActive())
                with p.open("ab") as f:
                    f.write(
                        (
                            row("private", "Tell")
                            + row("hidden", "NPC", "Spectator")
                            + row("I'll follow your lead, Admiral!") * 2
                        ).encode()
                    )
                wait_for(lambda: "amiral" in w.subtitle.text().lower())
                self.assertEqual(w.output.toPlainText().count("Mission"), 1)
                self.assertIn("VO • I'll follow your lead", w.output.toPlainText())
                self.assertNotIn("VO •", w.chat_output.toPlainText())
                self.assertNotIn("VO •", w.subtitle.text())
                self.assertTrue(w.overlay.isVisible())
                w.toggle_boxes()
                self.assertFalse(w.chat.isVisible())
                w.toggle_lock()
                self.assertTrue(w.chat.isVisible())
                w.showMinimized()
                app.processEvents()
                w.restore_panel()
                gen = w.generation
                w.home.go.click()
                self.assertFalse(w.timer.isActive())
                w.home.history.click()
                self.assertTrue(w.journal.isVisible())
                self.assertIn("amiral", w.output.toPlainText().lower())
                w.bilingual.setChecked(False)
                self.assertNotIn("VO •", w.output.toPlainText())
                w.bilingual.setChecked(True)
                self.assertIn("VO •", w.output.toPlainText())
                w.journal.search.setText("zzzzx")
                self.assertFalse(w.output.toPlainText())
                w.journal.search.setText("AMIRAL")
                out = Path(tmp) / "session.txt"
                with patch(
                    "lcars.QFileDialog.getSaveFileName", return_value=(str(out), "")
                ):
                    w.journal.export()
                self.assertEqual(
                    out.read_text(encoding="utf-8-sig"), w.output.toPlainText()
                )
                w.back.click()
                self.assertTrue(w.home.isVisible())
                self.assertLess(w.height(), 550)
                w.show_result(gen, "NPC", "Q", "obsolete", 1)
                self.assertNotIn("obsolete", w.output.toPlainText())
                self.assertFalse(w.subtitle.text())
                w.sample.setText(
                    "I'm reading two ships in local space. Incoming hail from the I.K.S. Kor, Admiral."
                )
                w.demo()
                wait_for(lambda: "Je détecte" in w.preview.text())
                self.assertIn("Message entrant", w.preview.text())
                self.assertIn("I.K.S. Kor", w.preview.text())
                self.assertEqual(
                    [w.engine.itemData(i) for i in range(w.engine.count())],
                    ["argos", "openai"],
                )
                w.sample.setText("We're being hailed by the I.K.S. Kor. Return fire!")
                w.demo()
                wait_for(lambda: "Ripostez" in w.preview.text())
                self.assertIn("I.K.S. Kor", w.preview.text())
                w.sample.setText(
                    "I have read your report on the incident at 20 Draconis."
                )
                w.demo()
                wait_for(lambda: "20 Draconis" in w.preview.text())
                self.assertNotIn("[VO", w.preview.text())
                self.assertIn("rapport", w.preview.text())
                w.sample.setText(
                    "I am General Rodek, security advisor to the Lukari. If the Tzenkethi are behind all of this, we must be ready to meet them in battle!"
                )
                self.assertTrue(w.sto_fr.isChecked())
                w.demo()
                wait_for(lambda: "affronter au combat" in w.preview.text())
                self.assertIn("conseiller à la sécurité des Lukaris", w.preview.text())
                self.assertIn("les Tzenkethis", w.preview.text())
                w.sto_fr.setChecked(False)
                w.demo()
                wait_for(lambda: "rencontrer au combat" in w.preview.text())
                w.sto_fr.setChecked(True)
                self.assertTrue(w.api_help.isHidden())
                w.engine.setCurrentIndex(w.engine.findData("openai"))
                self.assertFalse(w.api_help.isHidden())
                self.assertTrue(w.sto_fr.isHidden())
                self.assertFalse(w.ready())
                net.assert_not_called()
                net.side_effect = None
                net.return_value.status_code = 200
                net.return_value.json.return_value = {
                    "model": "gpt-6-luna",
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {"content": "Test traduit"},
                        }
                    ],
                }
                w.key.setText("test")
                for i in range(2):
                    w.demo()
                    wait_for(lambda: "gpt-6-luna" in w.preview.text())
                    self.assertIn("Test traduit", w.preview.text())
                    self.assertEqual(net.call_count, i + 1)
            finally:
                w.close()
                w.thread.join(5)
            self.assertFalse(w.thread.is_alive())
            db = sqlite3.connect(str(Path(tmp) / "cache.sqlite"))
            try:
                self.assertEqual(
                    db.execute(
                        "SELECT DISTINCT engine FROM engine_translations"
                    ).fetchall(),
                    [(profile("argos", DEFAULT_RULES),)],
                )
            finally:
                db.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
