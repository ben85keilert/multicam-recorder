"""Fenster ohne Bildschirm (QT_QPA_PLATFORM=offscreen): eine Aufnahme mit der Attrappe über die Knöpfe."""

import json
import time

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from leitstand.kern.geraete import AgentKamera  # noqa: E402
from leitstand.oberflaeche.fenster import Fenster  # noqa: E402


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
        time.sleep(3.0)
        f.k_stopp.click()
        assert warten(lambda: "Fertig" in f.protokoll.toPlainText(), 30), f.protokoll.toPlainText()
        ordner = next((tmp_path / "ablage").glob("*_knopf"))
        bericht = json.loads((ordner / "aufnahme.json").read_text(encoding="utf-8"))
        assert bericht["zuschnitt"]["bilder"] > 20
        assert (ordner / "videos" / "cam01.mp4").is_file()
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
