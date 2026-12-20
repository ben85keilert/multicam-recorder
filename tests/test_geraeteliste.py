"""Verwaltung der Geräteliste im Fenster: merken, nicht erreichbar, umziehen, entfernen, aktualisieren."""

import socket
import time

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from leitstand.kern import protokoll  # noqa: E402
from leitstand.kern.attrappe import Attrappe  # noqa: E402
from leitstand.kern.bekannte import Bekannte, ausweis  # noqa: E402
from leitstand.kern.geraete import AgentKamera  # noqa: E402
from leitstand.kern.kopplung import Kopplungen  # noqa: E402
from leitstand.kern.suche import Fund  # noqa: E402
from leitstand.kern.webcam import TestbildQuelle, WebcamKamera  # noqa: E402
from leitstand.oberflaeche.fenster import FEHLT_AB, GRAU, PLATZ, Fenster  # noqa: E402


def warten(bedingung, sekunden=20.0):
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende:
        QApplication.processEvents()
        if bedingung():
            return True
        time.sleep(0.02)
    return False


def toter_port() -> int:
    """Ein Port, an dem gerade niemand hört: Die Verbindung wird sofort abgelehnt."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def fenster(tmp_path) -> Fenster:
    QApplication.instance() or QApplication([])
    return Fenster(ziel=tmp_path / "ablage", suchen=False)


def zu(f: Fenster) -> None:
    warten(lambda: f._beschaeftigt == 0 and not f._laufende, 10)
    f.close()
    QApplication.processEvents()


def grau(f: Fenster, zeile: int) -> bool:
    return f.tafel.item(zeile, 0).foreground().color().name() == GRAU


def fehlschlaege(f: Fenster, s: str, anzahl: int) -> None:
    """So viele Abfragen des Zustands ohne Antwort, wie sonst der Puls alle 5 s stellt."""
    for n in range(1, anzahl + 1):
        f._zustand_holen()
        assert warten(lambda: f._fehlt.get(s, 0) >= n or s in f._weg, 10)
        assert warten(lambda: s not in f._zustand_unterwegs, 10)


def test_ablage_der_gemerkten_geraete(tmp_path):
    b = Bekannte(tmp_path / "ordner" / "geraete.json")
    assert b.alle() == {}
    b.merken("k1", an=False)                                          # ohne Adresse entsteht kein Eintrag
    assert b.alle() == {}
    b.merken("k1", name="Pixel", host="10.0.0.5", port=8765, udp_port=8766)
    b.merken("k1", an=False, kamera_id="1", zoom=0.5)                 # ergänzt, überschreibt nichts anderes
    assert b.holen("k1") == {"name": "Pixel", "host": "10.0.0.5", "port": 8765, "udp_port": 8766,
                             "an": False, "kamera_id": "1", "zoom": 0.5}
    assert Bekannte(b.datei).holen("k1")["host"] == "10.0.0.5"        # steht in der Datei
    b.vergessen("k1")
    assert b.alle() == {} and b.holen("k1") is None
    b.datei.write_text("kaputt", encoding="utf-8")
    assert b.alle() == {}
    b.datei.write_text('{"x": {"name": "ohne Adresse"}, "y": 3}', encoding="utf-8")
    assert b.alle() == {}
    assert ausweis("abc", "Pixel") == "abc" and ausweis(None, "Pixel") == "alt:Pixel"


def test_nicht_erreichbar_bleibt_stehen_und_kommt_wieder(tmp_path, attrappe):
    """Antwortet ein Handy dreimal nicht, wird die Zeile grau. Sie bleibt mit Haken und Zustand;
    Einstellen nennt das fehlende Gerät, statt hineinzulaufen. Kommt es wieder, geht es weiter."""
    f = fenster(tmp_path)
    try:
        k = AgentKamera("127.0.0.1", attrappe.http_port)
        s = k.schluessel()
        f.kamera_hinzufuegen(k, "lokal")
        f.aufloesung.setCurrentIndex(2)
        f.k_einstellen.click()
        assert warten(lambda: f._beschaeftigt == 0 and "eingestellt" in f.tafel.item(0, 3).text())
        eingestellt = f.tafel.item(0, 3).text()

        k.adresse_aendern("127.0.0.1", toter_port())                  # das Handy ist weg
        fehlschlaege(f, s, FEHLT_AB - 1)
        assert f.tafel.item(0, 3).text() == eingestellt and not grau(f, 0)   # zwei Aussetzer: noch nichts
        fehlschlaege(f, s, FEHLT_AB)
        assert f.tafel.item(0, 3).text() == "nicht erreichbar" and grau(f, 0)
        assert f.tafel.item(0, 4).text() == "" and f.tafel.item(0, 0).checkState() == Qt.Checked
        assert f.vorschauen[s].text() == "Attrappe\nnicht erreichbar"
        assert "antwortet nicht. Die Zeile bleibt" in f.protokoll.toPlainText()
        anfragen = len(attrappe.anfragen)
        f._vorschau_holen()                                           # kein Bild holen, solange es fehlt
        assert s not in f._vorschau_unterwegs
        f.k_einstellen.click()
        assert "Attrappe: nicht erreichbar. Den Haken wegnehmen" in f.protokoll.toPlainText()
        f.k_start.click()
        assert f._beschaeftigt == 0 and not f.laeuft and len(attrappe.anfragen) == anfragen

        k.adresse_aendern("127.0.0.1", attrappe.http_port)            # wieder da
        f._zustand_holen()
        assert warten(lambda: s not in f._weg, 10)
        assert f.tafel.item(0, 3).text() == eingestellt and not grau(f, 0)
        assert f.vorschauen[s].text() in ("Attrappe", "") and "Attrappe ist wieder erreichbar" in (
            f.protokoll.toPlainText())
        assert warten(lambda: f.tafel.item(0, 4).text() == "100%, 30 °C", 5)
    finally:
        zu(f)


def test_abgewaehlt_hebt_nicht_erreichbar_auf(tmp_path, attrappe):
    f = fenster(tmp_path)
    try:
        k = AgentKamera("127.0.0.1", attrappe.http_port)
        s = k.schluessel()
        f.kamera_hinzufuegen(k, "lokal")
        k.adresse_aendern("127.0.0.1", toter_port())
        fehlschlaege(f, s, FEHLT_AB)
        assert f.tafel.item(0, 3).text() == "nicht erreichbar"
        f.tafel.item(0, 0).setCheckState(Qt.Unchecked)                # abgewählt wird nicht mehr gefragt
        assert f.tafel.item(0, 3).text() == "aus" and not grau(f, 0) and s not in f._weg
        f._zustand_holen()
        assert s not in f._zustand_unterwegs
    finally:
        zu(f)


def test_neue_adresse_nur_wenn_die_alte_schweigt(tmp_path, attrappe):
    """Dasselbe Handy (gleiche Kennung) meldet sich unter einer zweiten Adresse: keine zweite Zeile.
    Antwortet die alte Adresse noch, bleibt sie; die neue ist die Ausweiche für den ersten Aussetzer."""
    f = fenster(tmp_path)
    try:
        k = AgentKamera("127.0.0.1", attrappe.http_port)
        s = k.schluessel()
        f.kamera_hinzufuegen(k, "lokal")
        zweite = Fund("Attrappe", "localhost", attrappe.http_port, attrappe.udp_port, "2", attrappe.kennung)
        f._fund_aufnehmen(zweite)
        assert warten(lambda: s in f._ausweich, 10)
        assert f.tafel.rowCount() == 1 and k.adresse() == f"127.0.0.1:{attrappe.http_port}"
        assert "neue Adresse" not in f.protokoll.toPlainText()
        f._fund_aufnehmen(zweite)                                     # noch einmal angekündigt: nichts zu tun
        assert s not in f._prueft

        tot = toter_port()
        k.adresse_aendern("127.0.0.1", tot)                           # die erste Adresse fällt aus
        f._zustand_holen()                                            # ein Aussetzer genügt
        assert warten(lambda: k.adresse() == f"localhost:{attrappe.http_port}", 10) and s not in f._ausweich
        assert f.tafel.item(0, 2).text() == f"localhost:{attrappe.http_port}"
        assert f"neue Adresse localhost:{attrappe.http_port} (vorher 127.0.0.1:{tot})" in (
            f.protokoll.toPlainText())
        assert Bekannte().holen(attrappe.kennung)["host"] == "localhost"
        assert warten(lambda: f.tafel.item(0, 4).text() == "100%, 30 °C", 5) and s not in f._weg

        k.adresse_aendern("127.0.0.1", toter_port())                  # ohne Ausweiche: Fund nach dem Ausfall
        f._fund_aufnehmen(Fund("Attrappe", "127.0.0.1", attrappe.http_port, attrappe.udp_port, "2",
                               attrappe.kennung))
        assert warten(lambda: k.adresse() == f"127.0.0.1:{attrappe.http_port}", 10)
        assert f.tafel.rowCount() == 1
    finally:
        zu(f)


def test_alte_app_wird_am_namen_wiedererkannt(tmp_path):
    """Die alte App meldet keine Kennung. Gleicher Name unter neuer Adresse: Antwortet die alte
    Adresse nicht mehr, zieht die Zeile um; antwortet sie, ist es ein zweites Handy."""
    alt = Attrappe(tmp_path / "alt", name="Alt", nummer=1).starten()
    f = fenster(tmp_path)
    try:
        f._fund_aufnehmen(Fund("Alt", "127.0.0.1", alt.http_port, alt.udp_port, "1"))
        assert warten(lambda: f.tafel.rowCount() == 1)
        s, k = next(iter(f.kameras.items()))
        k.adresse_aendern("127.0.0.1", toter_port())                  # anderes Netz: alte Adresse tot
        f._fund_aufnehmen(Fund("Alt", "localhost", alt.http_port, alt.udp_port, "1"))
        assert warten(lambda: k.adresse() == f"localhost:{alt.http_port}", 10)
        assert f.tafel.rowCount() == 1 and f.tafel.item(0, 2).text() == f"localhost:{alt.http_port}"
        assert Bekannte().holen("alt:Alt")["host"] == "localhost"

        f._fund_aufnehmen(Fund("Alt", "127.0.0.1", alt.http_port, alt.udp_port, "1"))   # beide antworten
        assert warten(lambda: f.tafel.rowCount() == 2, 10)
        assert sorted(k.adresse() for k in f.kameras.values()) == sorted(
            [f"localhost:{alt.http_port}", f"127.0.0.1:{alt.http_port}"])
        assert len(set(f.kameras)) == 2
    finally:
        zu(f)
        alt.beenden()


def test_entfernen_und_aktualisieren(tmp_path, attrappe):
    """Entfernen nimmt die Zeile weg, schließt die Kamera und vergisst das Gerät; die Suche nimmt
    es erst nach „Aktualisieren“ wieder auf."""
    f = fenster(tmp_path)
    fund = Fund("Attrappe", "127.0.0.1", attrappe.http_port, attrappe.udp_port, "2", attrappe.kennung)
    try:
        f._fund_aufnehmen(fund)
        assert warten(lambda: f.tafel.rowCount() == 1)
        webcam = WebcamKamera(TestbildQuelle(), "Testbild", tmp_path / "arbeit", "webcam:t")
        f.kamera_hinzufuegen(webcam, "test")
        s = next(s for s, k in f.kameras.items() if k.art == "agent")
        assert Bekannte().holen(attrappe.kennung)["name"] == "Attrappe"
        f.grossbild_zeigen(s)

        f.laeuft = True                                               # nicht mitten in einer Aufnahme
        assert not f.entfernen(s) and f.tafel.rowCount() == 2
        f.laeuft = False
        assert f.entfernen(s)
        assert f.tafel.rowCount() == 1 and list(f.kameras) == ["webcam:t"] and list(f.vorschauen) == ["webcam:t"]
        assert f.raster.itemAtPosition(0, 0).widget() is f.vorschauen["webcam:t"]   # rückt nach
        assert s not in f._an and s not in f._gross and Bekannte().alle() == {}
        assert warten(lambda: "POST /v2/ruhe" in attrappe.anfragen, 10)   # Kamera im Handy zu
        assert Kopplungen().holen(attrappe.kennung) is not None       # die Kopplung bleibt
        assert warten(lambda: f._beschaeftigt == 0, 10)

        f._fund_aufnehmen(fund)                                       # kündigt sich wieder an: übergangen
        warten(lambda: False, 0.3)
        assert f.tafel.rowCount() == 1 and not f._verbindet
        f.aktualisieren()
        f._fund_aufnehmen(fund)
        assert warten(lambda: f.tafel.rowCount() == 2, 10)
        assert f.tafel.item(1, 0).checkState() == Qt.Checked

        assert f.entfernen("webcam:t") and f.tafel.rowCount() == 1    # auch eine Webcam
        assert "„Webcams suchen“ holt das Gerät zurück" in f.protokoll.toPlainText()
    finally:
        zu(f)


def test_kopplung_vergessen(tmp_path, attrappe):
    f = fenster(tmp_path)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        s = next(iter(f.kameras))
        assert f.kopplung_vergessen(s)
        assert f.tafel.rowCount() == 0 and Kopplungen().holen(attrappe.kennung) is None
        assert f.k_koppeln.text() == "Koppeln … (1)" and f.k_koppeln.isEnabled()
        assert "das Handy hat seinen Code behalten" in f.protokoll.toPlainText()
        with pytest.raises(Exception, match="noch nicht gekoppelt"):  # ohne Code geht nichts mehr
            AgentKamera("127.0.0.1", attrappe.http_port)
        f.code_erfragen = lambda name: protokoll.code_anzeige(attrappe.code)
        f.k_koppeln.click()
        assert warten(lambda: f.tafel.rowCount() == 1, 10)
        assert Kopplungen().holen(attrappe.kennung)["code"] == attrappe.code
    finally:
        zu(f)


def test_gemerkte_geraete_stehen_beim_start_wieder_da(tmp_path, attrappe):
    """Haken und Objektiv überleben den Neustart; ein gemerktes Handy, das nicht antwortet, bleibt
    als graue Zeile stehen und lässt sich entfernen."""
    f = fenster(tmp_path)
    try:
        f.kamera_hinzufuegen(AgentKamera("127.0.0.1", attrappe.http_port), "lokal")
        wahl = f.tafel.cellWidget(0, 1)
        wahl.setCurrentIndex(1)                                       # hinten weit (0.5×)
        wahl.activated.emit(1)
        f.tafel.item(0, 0).setCheckState(Qt.Unchecked)
    finally:
        zu(f)
    assert Bekannte().holen(attrappe.kennung) == {
        "name": "Attrappe", "host": "127.0.0.1", "port": attrappe.http_port, "udp_port": attrappe.udp_port,
        "protokoll": 2, "kamera_id": "0", "zoom": 0.5, "an": False}
    tot = toter_port()
    Bekannte().merken("fort", name="Fort", host="127.0.0.1", port=tot)

    f = fenster(tmp_path)
    try:
        assert f.tafel.rowCount() == 2 and not f.kameras              # stehen sofort da, noch ohne Verbindung
        assert [f.tafel.item(z, 0).text() for z in range(2)] == ["Attrappe", "Fort"]
        assert f.tafel.item(0, 3).text() == "gesucht …" and grau(f, 0) and f.gewaehlt() == []
        assert warten(lambda: len(f.kameras) == 1, 10)
        k = next(iter(f.kameras.values()))
        assert f.tafel.rowCount() == 2 and f.tafel.item(0, 0).data(Qt.UserRole) == k.schluessel()
        assert f.tafel.item(0, 0).checkState() == Qt.Unchecked and f.tafel.item(0, 3).text() == "aus"
        assert f.tafel.cellWidget(0, 1).currentText() == "hinten weit (0.5×)" and (k.kamera_id, k.zoom) == ("0", 0.5)
        assert warten(lambda: f.tafel.item(1, 3).text() == "nicht erreichbar", 15)
        assert f"Fort: unter der gemerkten Adresse 127.0.0.1:{tot} nicht erreichbar" in f.protokoll.toPlainText()
        assert f._beschaeftigt == 0 or warten(lambda: f._beschaeftigt == 0, 10)

        f.aktualisieren()                                             # sucht das gemerkte Handy noch einmal
        assert f.tafel.item(1, 3).text() == "gesucht …"
        assert warten(lambda: f.tafel.item(1, 3).text() == "nicht erreichbar", 15)
        assert f.entfernen(PLATZ + "fort")
        assert f.tafel.rowCount() == 1 and list(Bekannte().alle()) == [attrappe.kennung]
    finally:
        zu(f)


def test_eintrag_der_alten_app_geht_auf_die_kennung_ueber(tmp_path, attrappe):
    """Vor dem Update war das Handy ohne Kennung gemerkt (alte App). Nach dem Update meldet es eine:
    Haken und Objektiv gehen mit, die alte Zeile verschwindet."""
    Bekannte().merken("alt:Attrappe", name="Attrappe", host="127.0.0.1", port=toter_port(), protokoll=1,
                      an=False, kamera_id="1", zoom=1.0)
    f = fenster(tmp_path)
    try:
        assert f.tafel.rowCount() == 1 and f.tafel.item(0, 0).data(Qt.UserRole) == PLATZ + "alt:Attrappe"
        f._fund_aufnehmen(Fund("Attrappe", "127.0.0.1", attrappe.http_port, attrappe.udp_port, "2",
                               attrappe.kennung))
        assert warten(lambda: len(f.kameras) == 1, 10)
        assert f.tafel.rowCount() == 1 and f.tafel.item(0, 0).checkState() == Qt.Unchecked
        assert f.tafel.cellWidget(0, 1).currentText() == "vorn"
        gemerkt = Bekannte().alle()
        assert list(gemerkt) == [attrappe.kennung] and gemerkt[attrappe.kennung]["protokoll"] == 2
        assert gemerkt[attrappe.kennung]["port"] == attrappe.http_port
    finally:
        zu(f)
