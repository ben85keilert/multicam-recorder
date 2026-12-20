"""Einstellungen je Kamera ohne Bildschirm: Belichtung, Helligkeit, Grenze der Verstärkung und
Fokus für ein Handy, gemerkt in der Geräteliste; Abbrechen des Zuschnitts im Hauptfenster."""

import json
import time

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from leitstand.kern import fokus as fokus_ablage  # noqa: E402
from leitstand.kern import protokoll  # noqa: E402
from leitstand.kern.attrappe import Attrappe  # noqa: E402
from leitstand.kern.geraete import AgentKamera, Einstellung  # noqa: E402
from leitstand.oberflaeche.fenster import Fenster  # noqa: E402
from leitstand.oberflaeche.kamerafenster import ist_text, stufen_text  # noqa: E402

from test_oberflaeche import warten  # noqa: E402


def ruhig(f):
    return f._beschaeftigt == 0 and not f.laeuft


def test_einstellung_je_kamera():
    e = Einstellung(belichtung_max_ns=5_000_000, je_kamera={
        "a": {"belichtung_max_ns": 10_000_000, "belichtung_korrektur": 1, "iso_max": 1600},
        "b": {"belichtung_max_ns": 0}, "c": {"belichtung_korrektur": -0.5}})
    assert e.fuer("a") == {"belichtung_max_ns": 10_000_000, "belichtung_korrektur": 1.0, "iso_max": 1600}
    assert e.fuer("b") == {"belichtung_max_ns": None, "belichtung_korrektur": 0.0, "iso_max": None}    # 0 = messen
    assert e.fuer("c") == {"belichtung_max_ns": 5_000_000, "belichtung_korrektur": -0.5, "iso_max": None}
    assert e.fuer("fremd") == {"belichtung_max_ns": 5_000_000, "belichtung_korrektur": 0.0, "iso_max": None}
    assert stufen_text(0) == "wie gemessen" and stufen_text(1.0) == "+1 (doppelt so hell)" and stufen_text(-1.5) == "−1,5"
    assert ist_text(None) == "noch nicht eingestellt"
    assert ist_text({"belichtung_ns": 5e6, "iso": 6400, "boost": 150, "helligkeit": 0.5}) == (
        "5 ms · ISO 6400 × Boost 1.5 · Helligkeit 50% — zu dunkel")


def test_neue_felder_im_protokoll(beispiele):
    alles = json.loads((beispiele / "einstellen_alles.json").read_text(encoding="utf-8"))
    assert (alles["belichtung_korrektur"], alles["iso_max"]) == (0.5, 3200)
    protokoll.einstellen_pruefen(alles)
    antwort = json.loads((beispiele / "einstellen_antwort.json").read_text(encoding="utf-8"))["einstellung"]
    assert (antwort["belichtung_korrektur"], antwort["helligkeit"]) == (0.0, 1.0)
    for feld, wert in (("belichtung_korrektur", 4.5), ("belichtung_korrektur", "hell"), ("iso_max", 0), ("iso_max", 800.5)):
        with pytest.raises(protokoll.ProtokollFehler):
            protokoll.einstellen_pruefen({**alles, feld: wert})


def test_eigenes_je_kamera_ueber_das_fenster(tmp_path, attrappe):
    """Ben, 20.12.2026: „Es wäre gut, man könnte die Kameras separat einstellen für Fokus,
    Helligkeit und anderes, was die gemeinsame Kopplung nicht stört“."""
    app = QApplication.instance() or QApplication([])
    zweite = Attrappe(tmp_path / "zweite", name="Zweites Handy").starten()
    ablage = tmp_path / "ablage"
    f = Fenster(ziel=ablage, suchen=False)
    s1, s2 = "agent:127.0.0.1:%d" % attrappe.http_port, "agent:127.0.0.1:%d" % zweite.http_port
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", zweite.http_port, code=zweite.code), "lokal")
        f.ort_anlegen("Raum")
        f.einstellen()                                   # misst und merkt den Fokus (0,5)
        assert warten(lambda: ruhig(f) and attrappe.zustand == "eingestellt")
        j = f.je_kamera_zeigen()
        assert set(j.zeilen) == {s1, s2} and "Auflösung, Bildrate und Start bleiben für alle gleich" in j.kopf.text()
        z = j.zeilen[s1]
        assert z["fokus"].value() == 0.5 and "ISO 400" in z["ist"].text()
        z["belichtung"].setCurrentIndex(z["belichtung"].findData(10_000_000))
        z["helligkeit"].setCurrentIndex(z["helligkeit"].findData(1.0))
        z["iso"].setCurrentIndex(z["iso"].findData(1600))
        z["fokus"].setValue(0.8)
        attrappe.letztes_einstellen = zweite.letztes_einstellen = None
        j.k_uebernehmen.click()
        assert warten(lambda: ruhig(f) and attrappe.letztes_einstellen is not None and zweite.letztes_einstellen is not None)
        e = attrappe.letztes_einstellen
        assert (e["belichtung_max_ns"], e["belichtung_korrektur"], e["iso_max"]) == (10_000_000, 1.0, 1600)
        assert (e["fokus"], e["fokus_dioptrien"]) == ("fest", 0.8)
        # die andere Kamera bleibt beim Gemeinsamen; Bildrate und Auflösung sind bei beiden gleich
        e2 = zweite.letztes_einstellen
        assert "belichtung_max_ns" not in e2 and "belichtung_korrektur" not in e2 and "iso_max" not in e2
        assert (e2["fokus"], e2["fokus_dioptrien"]) == ("fest", 0.5)
        assert all(e[feld] == e2[feld] for feld in ("breite", "hoehe", "bildrate", "bitrate"))
        # doppelt so hell: 8 ms × ISO 400 gemessen → ISO 800 reicht, die Belichtung bleibt
        assert (attrappe.einstellung["belichtung_ns"], attrappe.einstellung["iso"], attrappe.einstellung["helligkeit"]) == (
            8_000_000, 800, 1.0)
        assert "8 ms · ISO 800 · Helligkeit 100% · Fokus 0.800" == j.zeilen[s1]["ist"].text()
        text = f.protokoll.toPlainText()
        assert "Fokus von Hand gesetzt (Ort „Raum“): Attrappe 0.800" in text and "Helligkeit +1 Stufen" in text
        assert f.fokus.currentData() == "fest"
        gemerkt = fokus_ablage.laden(ablage / "orte" / "Raum")["Attrappe/0"]
        assert gemerkt["fokus_dioptrien"] == 0.8 and gemerkt["von_hand"] is True
        assert f.bekannte.holen(f._ausweis(f.kameras[s1]))["eigene"] == {
            "belichtung_max_ns": 10_000_000, "belichtung_korrektur": 1.0, "iso_max": 1600}

        # eine Grenze der Verstärkung, die das Bild zu dunkel lässt, steht im Protokoll und in der Liste
        z = j.zeilen[s1]
        z["belichtung"].setCurrentIndex(z["belichtung"].findData(2_000_000))
        z["iso"].setCurrentIndex(z["iso"].findData(400))
        j.k_uebernehmen.click()
        assert warten(lambda: ruhig(f) and attrappe.einstellung.get("helligkeit") == 0.12)
        assert warten(lambda: "zu dunkel (12%)" in f.tafel.item(f._zeile(s1), 3).text())
        assert "Attrappe: Das Bild ist dunkler als gemessen: Bei 2 ms reicht die Verstärkung" in f.protokoll.toPlainText()
        assert "zu dunkel" in j.zeilen[s1]["ist"].text()

        # eine App, die die Felder noch nicht kennt: Der Leitstand sagt es
        attrappe.kennt_helligkeit = False
        j.k_uebernehmen.click()
        assert warten(lambda: ruhig(f) and "belichtung_korrektur und iso_max gilt hier nicht" in f.protokoll.toPlainText())
    finally:
        f.close()
        app.processEvents()
        zweite.beenden()
    # beim nächsten Programmstart gilt das Eigene wieder
    f = Fenster(ziel=ablage, suchen=False)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        assert f.eigenes(s1) == {"belichtung_max_ns": 2_000_000, "belichtung_korrektur": 1.0, "iso_max": 400}
        assert f._einstellung().je_kamera == {s1: f.eigenes(s1)}
    finally:
        warten(lambda: f._beschaeftigt == 0, 10)
        f.close()
        app.processEvents()


def test_zuschnitt_im_hauptfenster_abbrechen(tmp_path, attrappe):
    """„Abbrechen“ nach einer gewöhnlichen Aufnahme: Der Zuschnitt entfällt, die Rohvideos und
    aufnahme.json bleiben, auf dem Handy wird wie sonst gelöscht."""
    app = QApplication.instance() or QApplication([])
    ablage = tmp_path / "ablage"
    f = Fenster(ziel=ablage, suchen=False)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.einstellen()
        assert warten(lambda: ruhig(f) and attrappe.zustand == "eingestellt")
        assert not f.k_abbrechen.isEnabled()
        f.starten()
        assert warten(lambda: f.laeuft and attrappe.bilder >= 15, 15)
        assert not f.k_abbrechen.isEnabled()          # eine laufende Aufnahme endet mit Stopp
        f.stoppen()
        assert f.k_abbrechen.isEnabled()
        f.k_abbrechen.click()
        assert warten(lambda: ruhig(f), 30), f.protokoll.toPlainText()
        ordner = next(p for p in ablage.iterdir() if p.name != "orte")
        bericht = json.loads((ordner / "aufnahme.json").read_text(encoding="utf-8"))
        assert bericht["zuschnitt"] == {"fehler": "abgebrochen"}
        assert (ordner / "roh" / "cam01.mp4").is_file() and not (ordner / "videos").exists()
        text = f.protokoll.toPlainText()
        assert "Abbrechen: Der Zuschnitt entfällt." in text and "Fertig, aber ohne Zuschnitt (abgebrochen)" in text
        assert not list(attrappe.ordner.glob("*.mp4")) and not f.k_abbrechen.isEnabled()
    finally:
        f.close()
        app.processEvents()
