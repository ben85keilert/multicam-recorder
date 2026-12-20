"""Kalibrierfenster ohne Bildschirm: Fokus, Optik, Lage und Boden über die Knöpfe, mit Attrappen,
die gezeichnete Blätter ins Video schreiben. Dazu: Orte löschen, Aufnehmen ohne Kalibrierung."""

import json
import tomllib

import cv2
import numpy as np
import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from leitstand.kern import kalibrieren, orte  # noqa: E402
from leitstand.kern.attrappe import Attrappe  # noqa: E402
from leitstand.kern.geraete import AgentKamera  # noqa: E402
from leitstand.oberflaeche import kalibrierfenster  # noqa: E402
from leitstand.oberflaeche.fenster import Fenster  # noqa: E402

from test_kalibrieren import _zwei_kleine, boden_bild, boden_folge, lage_bild, optik_bilder  # noqa: E402
from test_oberflaeche import warten  # noqa: E402
from test_sicherheit import tafel_im_bild  # noqa: E402


def fertig(f, k):
    return k.schritt is None and f._beschaeftigt == 0 and not f.laeuft


def test_alle_schritte_ueber_die_knoepfe(tmp_path, monkeypatch):
    """Zwei Handys an einem neuen Ort: Fokus, Optik, Lage, Boden. Danach bekommt eine gewöhnliche
    Aufnahme die Kalibrierung; von den kurzen Aufnahmen der Schritte bleibt nichts liegen."""
    app = QApplication.instance() or QApplication([])
    kameras = _zwei_kleine()
    attrappen = {n: Attrappe(tmp_path / n, name=f"Handy {n}", versatz_s=v).starten()
                 for n, v in zip(kameras, (5.0, -3.0))}
    ablage = tmp_path / "ablage"
    platz = ablage / "orte" / "Raum"
    f = Fenster(ziel=ablage, suchen=False)
    try:
        for a in attrappen.values():
            f.kamera_hinzufuegen(AgentKamera("127.0.0.1", a.http_port, code=a.code), "lokal")
        s1, s2 = (f"agent:127.0.0.1:{a.http_port}" for a in attrappen.values())
        f.aufloesung.addItem("540 × 960", (540, 960))        # hochkant und klein, wie die gezeichneten Kameras
        f.aufloesung.setCurrentIndex(f.aufloesung.count() - 1)
        assert f.kal_stand.text() == "ohne Ort: Aufnahmen bekommen keine Kalibrierung"
        assert not f.k_ort_loeschen.isEnabled()
        k = f.kalibrieren_zeigen()
        assert "Kein Ort gewählt" in k.kopf.text() and not k.knoepfe
        f.ort_anlegen("Raum")
        assert f.kal_stand.text() == ("Kalibrierung: Optik 0 von 2 · Lage offen · Boden offen — nur für die "
                                      "Auswertung in 3D nötig")
        assert set(k.knoepfe) == {("fokus", None), ("optik", s1), ("optik", s2), ("lage", None), ("boden", None)}
        assert k.status[("fokus", None)].text() == "○ Handy cam01: offen · Handy cam02: offen"

        # 1 Fokus: vorher geht keine Optik
        k.knoepfe[("optik", s1)].click()
        assert k.schritt is None and "kein Fokus gemerkt: erst Schritt 1" in k.anleitung.text()
        k.fokus_messen()
        assert warten(lambda: fertig(f, k) and k.status[("fokus", None)].text().startswith("✓ Handy cam01: 0.500 ("))
        assert f.fokus.currentData() == "fest" and not f._fuer_kalibrierung
        k.knoepfe[("lage", None)].click()
        assert k.schritt is None and "Erst die Optik von Handy cam01, Handy cam02" in k.anleitung.text()

        # 2 Optik: nur diese Kamera nimmt auf; endet von selbst, wenn die Vorschau genug Abdeckung zeigt
        monkeypatch.setattr(kalibrierfenster, "OPTIK_FRUEHESTENS_S", 5)
        monkeypatch.setattr(kalibrierfenster, "OPTIK_ABDECKUNG", 0.2)
        tafeln = optik_bilder(kameras["cam01"], np.random.default_rng(11))
        attrappen["cam01"].aufnahme_bild = lambda n: tafeln[n // 6 % len(tafeln)]    # gerechnet wird jedes 6. Bild
        attrappen["cam01"].vorschau_bild = tafel_im_bild()
        k.knoepfe[("optik", s1)].click()
        assert k.schritt["phase"] == "start" and not k.knoepfe[("lage", None)].isEnabled()
        assert warten(lambda: f.laeuft and k.schritt["phase"] == "aufnahme" and attrappen["cam01"].zustand == "aufnahme")
        assert attrappen["cam02"].zustand == "eingestellt"                # eingestellt, nimmt aber nicht auf
        for a in attrappen.values():
            e = a.letztes_einstellen
            assert (e["fokus"], e["fokus_dioptrien"], e["belichtung_max_ns"], e["vorschau_aufnahme_jedes"]) == (
                "fest", 0.5, 5_000_000, 10), e
        assert f._gross[s1].isVisible() and not f.k_start.isEnabled() and f.k_stopp.isEnabled()
        assert warten(lambda: "Feldern abgedeckt" in k.anleitung.text(), 5)
        k.close()                                                         # während der Aufnahme bleibt es offen
        assert k.isVisible() and "läuft noch" in k.anleitung.text()
        assert warten(lambda: fertig(f, k), 40), f.protokoll.toPlainText()
        assert k.status[("optik", s1)].text().startswith("✓ 540 × 960: Fehler 0."), f.protokoll.toPlainText()
        assert k.status[("optik", s2)].text() == "○ offen" and "Als Nächstes: Optik Handy cam02." in k.anleitung.text()
        optik = kalibrieren.optik_laden(platz)["Handy cam01/0@540x960"]
        assert abs(optik["matrix"][0][0] / 700 - 1) < 0.03 and optik["fokus_dioptrien"] == 0.5
        assert not list(ablage.glob("*_kal_*")) and not list((tmp_path / "cam01").glob("*.mp4"))
        f.k_start.click()                                                 # noch kurz belichtet: erst einstellen
        assert not f.laeuft and f._beschaeftigt == 0 and "noch für das Kalibrieren eingestellt" in f.protokoll.toPlainText()
        # die Optik des zweiten Handys liegt schon da (sonst dauerte die Prüfung doppelt so lang)
        kalibrieren.optik_merken(platz, "Handy cam02/0@540x960", kalibrieren.Optik(
            **{**kameras["cam02"].optik().__dict__, "fehler_px": 0.3, "bilder": 30, "abdeckung": 0.9}), 0.5, "optik")
        f.kalibrierung_zeigen()
        assert f.kal_stand.text().startswith("Kalibrierung: Optik ✓ · Lage offen")
        k.knoepfe[("boden", None)].click()
        assert k.schritt is None and "Erst die Lage (Schritt 3)" in k.anleitung.text()

        # 3 Lage: beide nehmen auf, ohne neu einzustellen; endet nach ihrer Zeit
        monkeypatch.setattr(kalibrierfenster, "LAGE_S", 4.5)
        eingestellt = [a.anfragen.count("POST /v2/einstellen") for a in attrappen.values()]
        for name, a in attrappen.items():
            bilder = [lage_bild(kameras[name], n / 30) for n in range(150)]
            a.aufnahme_bild = lambda n, bilder=bilder: bilder[min(n, len(bilder) - 1)]
            a.vorschau_bild = bilder[0]
        k.knoepfe[("lage", None)].click()
        assert warten(lambda: f.laeuft and all(a.zustand == "aufnahme" for a in attrappen.values()))
        assert warten(lambda: k._zugleich >= 2 and "in zwei Kameras zugleich gesehen" in k.anleitung.text(), 5)
        assert warten(lambda: fertig(f, k), 60), f.protokoll.toPlainText()
        assert [a.anfragen.count("POST /v2/einstellen") for a in attrappen.values()] == eingestellt
        assert k.status[("lage", None)].text().startswith("✓ Fehler im Bild "), f.protokoll.toPlainText()
        assert k.status[("boden", None)].text() == "○ offen" and "Als Nächstes: Boden." in k.anleitung.text()
        assert f.kal_stand.text().startswith("Kalibrierung: Optik ✓ · Lage ✓ · Boden offen")

        # 4 Boden: beendet über „Stopp“ im Hauptfenster
        folge = boden_folge()
        for name, a in attrappen.items():
            bilder = [boden_bild(kameras[name], stelle) for stelle in (0, 1, 2, None)]
            a.aufnahme_bild = lambda n, bilder=bilder: bilder[3 if n >= len(folge) or folge[n] is None else folge[n]]
            a.vorschau_bild = bilder[3]
        k.knoepfe[("boden", None)].click()
        assert warten(lambda: f.laeuft and all(a.bilder >= len(folge) for a in attrappen.values()), 15)
        f.k_stopp.click()
        assert warten(lambda: fertig(f, k), 60), f.protokoll.toPlainText()
        assert k.status[("boden", None)].text().startswith("✓ Ebene durch 3 Stellen"), f.protokoll.toPlainText()
        assert "Alle Schritte sind erledigt" in k.anleitung.text()
        assert f.kal_stand.text() == "Kalibrierung: Optik ✓ · Lage ✓ · Boden ✓"
        lage = kalibrieren.lagen_laden(platz)[-1]
        for name, kamera in kameras.items():
            e = lage["kameras"][f"Handy {name}/0@540x960"]
            assert np.linalg.norm(-np.array(e["R"]).T @ np.array(e["t"]) - kamera.ort) < 0.12, (name, e)
        assert not list(ablage.glob("*_kal_*"))
        assert all(not list((tmp_path / n).glob("*.mp4")) for n in attrappen)

        # danach: einstellen, aufnehmen; die Aufnahme bekommt die Lage des Orts
        for a in attrappen.values():
            a.aufnahme_bild = a.vorschau_bild = None
        f.name.setText("danach")
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and not f._fuer_kalibrierung)
        assert "belichtung_max_ns" not in attrappen["cam01"].letztes_einstellen
        f.k_start.click()
        assert warten(lambda: f.laeuft and all(a.bilder >= 15 for a in attrappen.values()), 15)
        f.k_stopp.click()
        assert warten(lambda: "Fertig: " in f.protokoll.toPlainText(), 40), f.protokoll.toPlainText()
        ordner = next(ablage.glob("*_danach"))
        datei = tomllib.loads((ordner / "calibration" / "Calib_multicam.toml").read_text(encoding="utf-8"))
        assert np.allclose(datei["cam01"]["translation"], lage["kameras"]["Handy cam01/0@540x960"]["t"])
        assert (ordner / "videos" / "cam02.mp4").is_file()
    finally:
        f.close()
        app.processEvents()
        for a in attrappen.values():
            a.beenden()


def test_schritt_scheitert_und_aufnahme_bleibt_auf_wunsch(tmp_path, attrappe):
    """Keine Tafel im Video: Der Schritt meldet den Fehler, bleibt offen und lässt sich wiederholen."""
    app = QApplication.instance() or QApplication([])
    ablage = tmp_path / "ablage"
    f = Fenster(ziel=ablage, suchen=False)
    handy = "agent:127.0.0.1:%d" % attrappe.http_port
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.aufloesung.setCurrentIndex(2)
        f.ort_anlegen("Buero")
        k = f.kalibrieren_zeigen()
        assert k.status[("lage", None)].text() == "○ braucht mindestens zwei Kameras"
        k.knoepfe[("lage", None)].click()
        assert k.schritt is None and "Lage braucht mindestens zwei Kameras" in k.anleitung.text()
        k.fokus_messen()
        assert warten(lambda: fertig(f, k) and k.status[("fokus", None)].text().startswith("✓"))
        for behalten in (False, True):
            k.behalten.setChecked(behalten)
            k.knoepfe[("optik", handy)].click()
            assert warten(lambda: f.laeuft and attrappe.bilder >= 20, 15)
            k.k_beenden.click()
            assert warten(lambda: fertig(f, k), 40), f.protokoll.toPlainText()
            assert "Optik Attrappe: Fehler: keine Optik gerechnet" in k.anleitung.text()
            assert k.status[("optik", handy)].text() == "○ offen" and k.knoepfe[("optik", handy)].isEnabled()
            assert "Tafel nur in 0 Bildern" in f.protokoll.toPlainText()
            assert len(list(ablage.glob("*_kal_optik"))) == int(behalten)
        geblieben = next(ablage.glob("*_kal_optik"))
        assert (geblieben / "roh" / "cam01.mp4").is_file() and not (geblieben / "videos").exists()
        bericht = json.loads((geblieben / "aufnahme.json").read_text(encoding="utf-8"))
        assert bericht["ort"] == "Buero" and "zuschnitt" not in bericht
        assert str(geblieben) in k.anleitung.text()
    finally:
        f.close()
        app.processEvents()


def test_ort_loeschen_und_aufnehmen_ohne_kalibrierung(tmp_path, attrappe):
    """Eine Aufnahme zur Dokumentation braucht keine Kalibrierung: Einstellen, Start, Stopp. Ein Ort
    lässt sich löschen, nur nicht während der Aufnahme; seine Aufnahmen bleiben."""
    app = QApplication.instance() or QApplication([])
    ablage = tmp_path / "ablage"
    f = Fenster(ziel=ablage, suchen=False)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        f.aufloesung.setCurrentIndex(2)
        f.ort_anlegen("Raum")
        f.ort_anlegen("Garten")
        f.ort.setCurrentIndex(f.ort.findData("Raum"))
        f._ort_gewaehlt(f.ort.currentIndex())
        assert f.k_ort_loeschen.isEnabled() and "nur für die Auswertung in 3D nötig" in f.kal_stand.text()
        f.name.setText("doku")
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(0, 3).text())
        f.k_start.click()
        assert warten(lambda: f.laeuft and attrappe.bilder >= 15, 15)
        assert not f.ort_loeschen("Raum") and orte.liste(ablage) == ["Garten", "Raum"]
        assert "erst nach der Aufnahme löschen" in f.protokoll.toPlainText()
        f.k_stopp.click()
        assert warten(lambda: "Fertig: " in f.protokoll.toPlainText(), 40), f.protokoll.toPlainText()
        ordner = next(ablage.glob("*_doku"))
        assert (ordner / "videos" / "cam01.mp4").is_file() and not (ordner / "calibration").exists()
        assert warten(lambda: f._beschaeftigt == 0)

        assert f.ort_loeschen("Raum")
        assert orte.liste(ablage) == ["Garten"] and not (ablage / "orte" / "Raum").exists()
        assert f.gewaehlter_ort() is None and f.ort.findData("Raum") == -1 and not f.k_ort_loeschen.isEnabled()
        assert "Ort „Raum“ gelöscht" in f.protokoll.toPlainText() and "1 Aufnahmen dieses Orts bleiben" in (
            f.protokoll.toPlainText())
        assert (ordner / "aufnahme.json").is_file()
        assert not f.ort_loeschen("Raum") and "nicht gelöscht" in f.protokoll.toPlainText()
        f.k_start.click()                                   # der Fokus des gelöschten Orts gilt nicht mehr
        assert not f.laeuft and "Der Ort ist seit dem Einstellen gewechselt" in f.protokoll.toPlainText()
    finally:
        f.close()
        app.processEvents()


def test_alte_app_ohne_vorschau_in_der_aufnahme(tmp_path, monkeypatch):
    """Protokoll 1 liefert während der Aufnahme kein Vorschaubild (Ben, 20.12.2026, Xiaomi mit der
    alten App: das große Bild blieb schwarz). Das Fenster sagt es vorher, öffnet kein großes Bild
    und beendet die Optik nach fester Zeit."""
    app = QApplication.instance() or QApplication([])
    alt = Attrappe(tmp_path / "alt", name="Altes Handy", nummer=1).starten()
    f = Fenster(ziel=tmp_path / "ablage", suchen=False)
    handy = "agent:127.0.0.1:%d" % alt.http_port
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", alt.http_port), "lokal")
        f.aufloesung.setCurrentIndex(2)
        f.ort_anlegen("Raum")
        k = f.kalibrieren_zeigen()
        assert "Altes Handy: alte App (Protokoll 1)" in k.kopf.text()
        k.fokus_messen()
        assert warten(lambda: fertig(f, k) and k.status[("fokus", None)].text().startswith("✓"))
        monkeypatch.setattr(kalibrierfenster, "OPTIK_BLIND_S", 2)
        k.knoepfe[("optik", handy)].click()
        assert warten(lambda: f.laeuft and k.schritt["phase"] == "aufnahme")
        assert handy not in f._gross and k.schritt["gross"] is None
        assert warten(lambda: "Altes Handy liefert während der Aufnahme kein Vorschaubild" in k.anleitung.text(), 3)
        assert "kein Vorschaubild während der Aufnahme (alte App, Protokoll 1" in f.protokoll.toPlainText()
        assert warten(lambda: fertig(f, k), 40), f.protokoll.toPlainText()      # endet von selbst
        assert "keine Optik gerechnet" in k.anleitung.text() and not list((tmp_path / "ablage").glob("*_kal_*"))
    finally:
        f.close()
        app.processEvents()
        alt.beenden()
