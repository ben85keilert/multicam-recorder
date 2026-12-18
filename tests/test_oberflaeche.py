"""Fenster ohne Bildschirm (QT_QPA_PLATFORM=offscreen): eine Aufnahme mit der Attrappe über die Knöpfe."""

import json
import re
import time

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from PySide6.QtCore import Qt  # noqa: E402

from leitstand.kern import protokoll  # noqa: E402
from leitstand.kern.attrappe import Attrappe  # noqa: E402
from leitstand.kern.geraete import AgentKamera  # noqa: E402
from leitstand.kern.kopplung import Kopplungen  # noqa: E402
from leitstand.kern.suche import Fund  # noqa: E402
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
        # Vorschau läuft während der Aufnahme weiter (jedes 10. Bild); die Attrappe zählt die Bilder ins Bild
        vorher = attrappe.anfragen.count("GET /v2/vorschau.jpg")
        warten(lambda: False, 3.0)
        assert attrappe.zustand == "aufnahme" and attrappe.anfragen.count("GET /v2/vorschau.jpg") - vorher >= 4
        assert attrappe.letztes_einstellen["vorschau_aufnahme_jedes"] == 10
        assert attrappe.letztes_einstellen["vorschau_breite"] == 960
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
                              "ISO 400, Vorschau in der Aufnahme: jedes 10. Bild") for z in zeilen), zeilen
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
    """Haken weg: kein Bild, keine Anfragen; die Webcam ist freigegeben, das Handy in der Ruhe;
    beide brauchen danach „Einstellen“."""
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
        assert warten(lambda: attrappe.zustand == "ruhe", 5)          # das Handy schließt seine Kamera
        warten(lambda: False, 1.2)                                    # Anfragen, die unterwegs waren
        bisher = len(gefragt)
        warten(lambda: False, 2.5)
        assert len(gefragt) == bisher and not bild(handy) and not bild("webcam:t")

        f.tafel.item(0, 0).setCheckState(Qt.Checked)                  # beide wieder an
        f.tafel.item(1, 0).setCheckState(Qt.Checked)
        assert f.tafel.item(0, 3).text() == f.tafel.item(1, 3).text() == "nicht eingestellt"
        warten(lambda: False, 1.0)
        assert len(gefragt) == bisher and not bild(handy) and not bild("webcam:t")   # beide Kameras sind zu
        f.k_start.click()
        assert "Attrappe, Testbild war ausgeschaltet: erst „Einstellen“" in f.protokoll.toPlainText()
        assert not f.laeuft and f._beschaeftigt == 0
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt, " in f.tafel.item(1, 3).text())
        assert attrappe.zustand == "eingestellt"
        assert warten(lambda: bild("webcam:t") and bild(handy), 5) and quelle.offen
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


def test_koppeln_ueber_den_knopf(tmp_path):
    """Ein Handy, das der Leitstand nicht kennt: wartet auf „Koppeln …“; falscher Code, dann der richtige."""
    app = QApplication.instance() or QApplication([])
    neu = Attrappe(tmp_path / "neu", name="Neu").starten()
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    try:
        assert not f.k_koppeln.isEnabled()
        f._fund_aufnehmen(Fund("Neu", "127.0.0.1", neu.http_port, neu.udp_port, "2", neu.kennung))
        assert warten(lambda: f.k_koppeln.text() == "Koppeln … (1)") and f.k_koppeln.isEnabled()
        assert f.tafel.rowCount() == 0 and "noch nicht gekoppelt" in f.protokoll.toPlainText()
        gefragt = []
        f.code_erfragen = lambda name: gefragt.append(name) or "ABCDEFGHJKLMNPQR"
        f.k_koppeln.click()
        assert warten(lambda: "Kopplungscode stimmt nicht" in f.protokoll.toPlainText())
        assert f.tafel.rowCount() == 0 and f.k_koppeln.isEnabled() and gefragt == ["Neu"]
        f.code_erfragen = lambda name: protokoll.code_anzeige(neu.code)
        f.k_koppeln.click()
        assert warten(lambda: f.tafel.rowCount() == 1)
        assert f.k_koppeln.text() == "Koppeln …" and not f.k_koppeln.isEnabled()
        assert Kopplungen().holen(neu.kennung)["code"] == neu.code
        # dasselbe Handy noch einmal gefunden, unter anderem Namen der Adresse: keine zweite Zeile, neue Adresse
        f._fund_aufnehmen(Fund("Neu", "localhost", neu.http_port, neu.udp_port, "2", neu.kennung))
        assert f.tafel.rowCount() == 1 and f.tafel.item(0, 2).text() == f"localhost:{neu.http_port}"
        assert "neue Adresse" in f.protokoll.toPlainText()
        f._zustand_holen()                                            # geht auch über die neue Adresse
        assert warten(lambda: f.tafel.item(0, 4).text() == "100%, 30 °C", 5), f.tafel.item(0, 4).text()
    finally:
        f.close()
        app.processEvents()
        neu.beenden()


def test_alte_app_wird_als_ungesichert_gemeldet(tmp_path):
    app = QApplication.instance() or QApplication([])
    alt = Attrappe(tmp_path / "alt", name="Alt", nummer=1).starten()
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    try:
        f._fund_aufnehmen(Fund("Alt", "127.0.0.1", alt.http_port, alt.udp_port, "1"))
        assert warten(lambda: f.tafel.rowCount() == 1)
        assert "spricht noch Protokoll 1: Verbindung unverschlüsselt" in f.protokoll.toPlainText()
        wahl = f.tafel.cellWidget(0, 1)                               # vorn und hinten gehen auch mit der alten App
        assert [wahl.itemText(i) for i in range(wahl.count())] == ["hinten", "vorn"]
        f._fund_aufnehmen(Fund("Zukunft", "127.0.0.1", 1, None, "3"))
        assert "Zukunft: Protokoll 3, der Leitstand kann 1 und 2" in f.protokoll.toPlainText()
    finally:
        f.close()
        app.processEvents()
        alt.beenden()


def test_grossbild_fuehrt_die_tafel_waehrend_der_aufnahme(tmp_path, attrappe):
    """Klick aufs Vorschaubild: großes Bild mit erkannter Tafel und Abdeckung, auch während der Aufnahme."""
    from test_sicherheit import tafel_im_bild

    app = QApplication.instance() or QApplication([])
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    handy = "agent:127.0.0.1:%d" % attrappe.http_port
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.aufloesung.setCurrentIndex(2)
        f.belichtung.setCurrentIndex(1)                               # kurz, für die bewegte Tafel
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(0, 3).text())
        assert attrappe.letztes_einstellen["belichtung_max_ns"] == 5_000_000
        attrappe.vorschau_bild = tafel_im_bild(mitte=(0.25, 0.5))
        f.vorschauen[handy].geklickt.emit()
        gross = f._gross[handy]
        assert gross.isVisible() and gross.spiegeln.isChecked()
        assert warten(lambda: gross.abdeckung.bilder >= 1, 5)
        assert gross.text.text().startswith("Tafel erkannt, 24 Ecken  ·  abgedeckt ")
        links = gross.abdeckung.raster.copy()
        assert links[:, :2].any() and not links[:, 2:].any() and not gross.bild.pixmap().isNull()
        f.k_start.click()
        assert warten(lambda: f.laeuft and attrappe.zustand == "aufnahme")
        attrappe.vorschau_bild = tafel_im_bild(mitte=(0.75, 0.5))     # die Tafel wandert nach rechts
        assert warten(lambda: gross.abdeckung.raster[:, 2:].any(), 5)
        assert attrappe.zustand == "aufnahme" and gross.abdeckung.anteil > links.mean()
        attrappe.vorschau_bild[:] = 120                               # Tafel weg
        assert warten(lambda: gross.text.text().startswith("Tafel nicht erkannt"), 5)
        gross.zuruecksetzen()
        assert gross.abdeckung.bilder == 0
        gross.hilfe.setChecked(False)                                 # nur das Bild
        assert warten(lambda: gross.text.text() == "", 5)
        f.k_stopp.click()
        assert warten(lambda: "Fertig" in f.protokoll.toPlainText(), 30), f.protokoll.toPlainText()
    finally:
        f.close()
        app.processEvents()


def test_ruhe_und_objektiv_im_fenster(tmp_path, attrappe):
    """Das Handy geht nach der eingestellten Zeit in die Ruhe: Das Fenster zeigt es und verlangt
    „Einstellen“. Ein anderes Objektiv ebenso."""
    app = QApplication.instance() or QApplication([])
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        wahl = f.tafel.cellWidget(0, 1)
        assert [wahl.itemText(i) for i in range(wahl.count())] == [
            "hinten", "hinten weit (0.5×)", "vorn", "vorn weit (0.5×)"]
        f.aufloesung.setCurrentIndex(2)
        f.ruhe.setCurrentIndex(0)                                     # nach 5 min
        f.bitrate.setCurrentIndex(1)
        f.vorschau_an.setChecked(False)
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(0, 3).text())
        gesendet = attrappe.letztes_einstellen
        assert (gesendet["ruhe_nach_s"], gesendet["bitrate"], gesendet["vorschau_aufnahme_jedes"]) == (
            300, 10_000_000, 0)
        attrappe.letzter_befehl -= 301                                # fünf Minuten später
        f._zustand_holen()
        assert warten(lambda: f.tafel.item(0, 3).text() == "Ruhe", 5)
        assert "in der Ruhe, Kamera geschlossen: vor dem Start „Einstellen“" in f.protokoll.toPlainText()
        f.k_start.click()
        assert "Attrappe war ausgeschaltet: erst „Einstellen“" in f.protokoll.toPlainText() and not f.laeuft
        wahl.setCurrentIndex(1)                                       # Weitwinkel
        wahl.activated.emit(1)
        assert f.tafel.item(0, 3).text() == "nicht eingestellt"
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt, " in f.tafel.item(0, 3).text())
        assert attrappe.zustand == "eingestellt" and attrappe.einstellung["zoom"] == 0.5
        assert "Zoom 0.5×" in f.protokoll.toPlainText()
    finally:
        f.close()
        app.processEvents()
