"""Fenster ohne Bildschirm (QT_QPA_PLATFORM=offscreen): eine Aufnahme mit der Attrappe über die Knöpfe."""

import json
import re
import time

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from PySide6.QtCore import Qt  # noqa: E402

from leitstand.kern.geraete import AgentKamera  # noqa: E402
from leitstand.kern.webcam import TestbildQuelle, WebcamKamera  # noqa: E402
from leitstand.oberflaeche.fenster import Fenster, _senden, _Signale, einstellung_text  # noqa: E402


def warten(bedingung, sekunden=20.0):
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende:
        QApplication.processEvents()
        if bedingung():
            return True
        time.sleep(0.02)
    return False


def test_aufnahme_ueber_die_knoepfe(tmp_path, attrappe):
    app = QApplication.instance() or QApplication([])
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.aufloesung.setCurrentIndex(2)  # 640 × 480
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(0, 3).text())
        assert warten(lambda: f.vorschauen["agent:127.0.0.1:%d" % attrappe.http_port].pixmap() is not None
                      and not f.vorschauen["agent:127.0.0.1:%d" % attrappe.http_port].pixmap().isNull(), 5)
        f.name.setText("knopf")
        f.k_start.click()
        assert warten(lambda: f.laeuft)
        assert not f.k_start.isEnabled() and f.k_stopp.isEnabled()
        f.tafel.item(0, 0).setCheckState(Qt.Unchecked)                # während der Aufnahme: bleibt an
        assert f.tafel.item(0, 0).checkState() == Qt.Checked and "erst nach der Aufnahme" in (
            f.protokoll.toPlainText())
        assert warten(lambda: f.stand.text().startswith("● Aufnahme läuft"), 2)
        time.sleep(3.0)
        f.k_stopp.click()
        staende = set()     # die Zeile über dem Protokoll sagt, was gerade gerechnet wird
        assert warten(lambda: staende.add(f.stand.text()) or "Fertig" in f.protokoll.toPlainText(), 30), (
            f.protokoll.toPlainText())
        assert any(re.match(r"Einsammeln – zuschneiden: cam01 \(1 von 1\), Bild \d+ von \d+ "
                            r"\(\d+ %\)  ·  seit \d:\d\d$", s) for s in staende), staende
        assert warten(lambda: f.stand.text() == "bereit", 2)
        ordner = next((tmp_path / "ablage").glob("*_knopf"))
        bericht = json.loads((ordner / "aufnahme.json").read_text(encoding="utf-8"))
        assert bericht["zuschnitt"]["bilder"] > 20
        assert (ordner / "videos" / "cam01.mp4").is_file()
        # Protokoll: Abschnitte mit Datum und Uhrzeit, durch Leerzeilen getrennt; Zeilen mit Uhrzeit
        zeilen = f.protokoll.toPlainText().split("\n")
        koepfe = [z for z in zeilen if re.match(r"\d\d\.\d\d\.\d{4} \d\d:\d\d:\d\d — ", z)]
        assert [k.split(" — ")[1] for k in koepfe] == ["Kameras", "Einstellen", f"Aufnahme {ordner.name}"]
        assert all(re.match(r"  \d\d:\d\d:\d\d  \S", z) for z in zeilen if z and z not in koepfe), zeilen
        assert [zeilen[i - 1] for i, z in enumerate(zeilen) if z in koepfe[1:]] == ["", ""]
        assert "{'" not in f.protokoll.toPlainText()                  # keine rohe Antwort des Geräts
        assert any(z.endswith("  Attrappe: 640×480, 30 Bilder/s, Fokus fest 0.5, Belichtung fest 8 ms, "
                              "ISO 400") for z in zeilen), zeilen
    finally:
        f.close()
        app.processEvents()


def test_gemerkter_fokus_steht_im_bericht(tmp_path, attrappe):
    """„gemerkten Wert nehmen“: aufnahme.json nennt die vorgegebenen Werte (Test11B, 17.12.2026: leer)."""
    app = QApplication.instance() or QApplication([])
    ablage = tmp_path / "ablage"
    ablage.mkdir()
    (ablage / "fokus.json").write_text(json.dumps({"Attrappe/0": {"fokus_dioptrien": 2.5}}), encoding="utf-8")
    f = Fenster(ziel=ablage, suchen=False)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.aufloesung.setCurrentIndex(2)
        f.fokus.setCurrentIndex(f.fokus.findData("fest"))
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(0, 3).text())
        f.name.setText("fest")
        f.k_start.click()
        assert warten(lambda: f.laeuft)
        time.sleep(2.0)
        f.k_stopp.click()
        assert warten(lambda: "Fertig" in f.protokoll.toPlainText(), 30), f.protokoll.toPlainText()
        bericht = json.loads((next(ablage.glob("*_fest")) / "aufnahme.json").read_text(encoding="utf-8"))
        assert bericht["einstellung"]["fokus"] == "fest"
        assert bericht["einstellung"]["fokus_werte"] == {"Attrappe/0": 2.5}
        assert bericht["kameras"][0]["einstellung"]["fokus_dioptrien"] == 2.5
    finally:
        f.close()
        app.processEvents()


def test_ort_waehlen_und_merken(tmp_path, attrappe):
    """Neuer Ort übernimmt auf Wunsch den bisherigen Fokus; Einstellen und Aufnahme gehören zum Ort."""
    app = QApplication.instance() or QApplication([])
    ablage = tmp_path / "ablage"
    ablage.mkdir()
    (ablage / "fokus.json").write_text(json.dumps({"Attrappe/0": {"fokus_dioptrien": 2.5}}), encoding="utf-8")
    f = Fenster(ziel=ablage, suchen=False)
    try:
        assert f.gewaehlter_ort() is None and f.ort.count() == 2      # „(ohne Ort)“, „neuer Ort …“
        f.ort_anlegen("../unsinn")
        assert f.gewaehlter_ort() is None and "Ort:" in f.protokoll.toPlainText()
        f.ort_anlegen("Raum", fokus_uebernehmen=True)
        f.ort_anlegen("Buero")
        assert f.gewaehlter_ort() == "Buero" and [f.ort.itemText(i) for i in range(f.ort.count())] == [
            "(ohne Ort)", "Buero", "Raum", "neuer Ort …"]
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.aufloesung.setCurrentIndex(2)
        f.k_einstellen.click()                                         # Büro: messen und merken
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(0, 3).text())
        assert json.loads((ablage / "orte" / "Buero" / "fokus.json").read_text(encoding="utf-8"))[
            "Attrappe/0"]["fokus_dioptrien"] == 0.5
        f.ort.setCurrentIndex(f.ort.findData("Raum"))
        f._ort_gewaehlt(f.ort.currentIndex())
        f.fokus.setCurrentIndex(f.fokus.findData("fest"))
        f.name.setText("raum")
        f.k_start.click()                                              # noch für das Büro eingestellt
        assert "erst „Einstellen“" in f.protokoll.toPlainText() and not f.laeuft
        assert not list(ablage.glob("*_raum"))
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and f._eingestellt_fuer == "Raum")
        f.k_start.click()
        assert warten(lambda: f.laeuft)
        time.sleep(2.0)
        f.k_stopp.click()
        assert warten(lambda: "Fertig" in f.protokoll.toPlainText(), 30), f.protokoll.toPlainText()
        bericht = json.loads((next(ablage.glob("*_raum")) / "aufnahme.json").read_text(encoding="utf-8"))
        assert bericht["ort"] == "Raum" and bericht["einstellung"]["fokus_werte"] == {"Attrappe/0": 2.5}
        assert bericht["kameras"][0]["einstellung"]["fokus_dioptrien"] == 2.5
    finally:
        f.close()
        app.processEvents()
    zweites = Fenster(ziel=ablage, suchen=False)
    try:
        assert zweites.gewaehlter_ort() == "Raum"                     # der zuletzt gewählte
    finally:
        zweites.close()
        app.processEvents()


class _Quelle(TestbildQuelle):
    """Testbild, das mitschreibt, ob die Kamera offen ist."""

    offen = False

    def oeffnen(self, breite, hoehe, bildrate):
        self.offen = True
        return super().oeffnen(breite, hoehe, bildrate)

    def schliessen(self):
        self.offen = False


def test_abgewaehlte_kamera_ist_aus(tmp_path, attrappe):
    """Haken weg: kein Bild, keine Anfragen; die Webcam ist freigegeben und braucht danach „Einstellen“."""
    app = QApplication.instance() or QApplication([])
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    quelle = _Quelle()
    webcam = WebcamKamera(quelle, "Testbild", tmp_path / "arbeit", "webcam:t")
    handy = "agent:127.0.0.1:%d" % attrappe.http_port
    gefragt = []
    vorschau = attrappe.vorschau
    attrappe.vorschau = lambda: gefragt.append(1) or vorschau()

    def bild(s):
        return not f.vorschauen[s].pixmap().isNull()

    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.kamera_hinzufuegen(webcam, "test")
        f.aufloesung.setCurrentIndex(2)
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(1, 3).text())
        assert warten(lambda: bild(handy) and bild("webcam:t"), 5) and quelle.offen

        f.tafel.item(1, 0).setCheckState(Qt.Unchecked)                # Webcam aus
        assert not bild("webcam:t") and f.vorschauen["webcam:t"].text() == "Testbild\naus"
        assert f.tafel.item(1, 3).text() == "aus"
        assert warten(lambda: f._beschaeftigt == 0 and not quelle.offen, 5)
        assert webcam._lauf is None and webcam.vorschau_jpeg() is None

        f.tafel.item(0, 0).setCheckState(Qt.Unchecked)                # Handy aus
        assert not bild(handy) and f.tafel.item(0, 3).text() == "aus"
        warten(lambda: False, 1.2)                                    # Anfragen, die unterwegs waren
        bisher = len(gefragt)
        warten(lambda: False, 2.5)
        assert len(gefragt) == bisher and not bild(handy) and not bild("webcam:t")

        f.tafel.item(0, 0).setCheckState(Qt.Checked)                  # beide wieder an
        f.tafel.item(1, 0).setCheckState(Qt.Checked)
        assert "eingestellt" in f.tafel.item(0, 3).text() and f.tafel.item(1, 3).text() == "nicht eingestellt"
        assert warten(lambda: bild(handy), 5) and not bild("webcam:t")
        f.k_start.click()                                             # Webcam ist noch zu
        assert "Testbild war ausgeschaltet: erst „Einstellen“" in f.protokoll.toPlainText()
        assert not f.laeuft and f._beschaeftigt == 0
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt, " in f.tafel.item(1, 3).text())
        assert warten(lambda: bild("webcam:t"), 5) and quelle.offen
        f.k_start.click()
        assert warten(lambda: f.laeuft)
        f.k_stopp.click()
        assert warten(lambda: "Fertig" in f.protokoll.toPlainText(), 30), f.protokoll.toPlainText()
    finally:
        f.close()
        app.processEvents()


def test_schliessen_wartet_auf_den_hintergrund(tmp_path):
    """Fenster zu, während im Hintergrund gearbeitet wird (18.12.2026: Aufnahme blieb ohne
    aufnahme.json): Es schließt erst danach, und eine Meldung ans geschlossene Fenster bricht nichts ab."""
    app = QApplication.instance() or QApplication([])
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    f.show()
    fertig = []

    def arbeit():
        for schritt in range(10):
            time.sleep(0.05)
            f._melde(f"Schritt {schritt}")
            f._stand_senden("Schritt", schritt / 10)
        fertig.append(True)

    f._hintergrund(arbeit, was="Probe")
    f.close()
    assert f.isVisible() and not fertig
    assert "Es läuft noch: Probe" in f.protokoll.toPlainText()
    assert "danach schließt das Fenster" in f.stand.text()
    assert warten(lambda: not f.isVisible(), 5) and fertig
    assert "Schritt 9" in f.protokoll.toPlainText()
    app.processEvents()

    from shiboken6 import delete
    quelle = _Signale()
    signal = quelle.fertig
    delete(quelle)
    _senden(signal, 1)          # „Signal source has been deleted“ darf nicht nach außen dringen


def test_einstellung_in_einer_zeile(beispiele):
    antwort = json.loads((beispiele / "einstellen_antwort.json").read_text(encoding="utf-8"))
    assert einstellung_text(antwort["einstellung"]) == (
        "1920×1080, 30 Bilder/s, Fokus fest 0.45, Belichtung fest 8 ms, ISO 400")
    assert einstellung_text({"breite": 1280, "hoehe": 720, "bildrate": 29.412, "bildrate_gewuenscht": 30,
                             "fokus": "messen_dann_fest", "boost": 288}) == (
        "1280×720, 29.412 Bilder/s (gewünscht 30), Fokus messen_dann_fest, Boost 288")
