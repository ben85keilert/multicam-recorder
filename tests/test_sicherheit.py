"""Protokoll 2 gegen die Attrappe: Verschlüsselung, Kopplung, Ruhe, Fortsetzen, Vorschau in der
Aufnahme; dazu die alte App (Protokoll 1), die der Leitstand weiter bedienen muss."""

import hashlib
import http.client
import json
import ssl
import stat
import time

import cv2
import numpy as np
import pytest

from leitstand.kern import kalibrieren, kalibrierhilfe, protokoll, tafel, uhr
from leitstand.kern.ablauf import Sitzung
from leitstand.kern.agent import Agent, AgentFehler, NichtGekoppelt
from leitstand.kern.attrappe import Attrappe
from leitstand.kern.geraete import AgentKamera, Einstellung
from leitstand.kern.kopplung import KopplungFehler, KopplungNoetig, Kopplungen

KLEIN = Einstellung(breite=640, hoehe=360, bildrate=30)


@pytest.fixture
def fremd(tmp_path):
    """Eine Attrappe, die der Leitstand noch nie gesehen hat."""
    a = Attrappe(tmp_path / "fremd", name="Fremd").starten()
    yield a
    a.beenden()


@pytest.fixture
def alt(tmp_path):
    """Wie die App bis dev-17: Protokoll 1."""
    a = Attrappe(tmp_path / "alt", name="Alt", nummer=1).starten()
    yield a
    a.beenden()


def _roh(attrappe, weg, kopf=None):
    kontext = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    kontext.check_hostname, kontext.verify_mode = False, ssl.CERT_NONE
    v = http.client.HTTPSConnection("127.0.0.1", attrappe.http_port, timeout=5, context=kontext)
    try:
        v.request("GET", weg, headers=kopf or {})
        antwort = v.getresponse()
        return antwort.status, antwort.read()
    finally:
        v.close()


def test_rechenprobe_der_kopplung(beispiele):
    probe = json.loads((beispiele / "kopplung.json").read_text(encoding="utf-8"))
    assert protokoll.code_normal(probe["code_angezeigt"]) == probe["code"]
    assert protokoll.code_normal(probe["code_angezeigt"].lower().replace("-", " ")) == probe["code"]
    assert protokoll.code_anzeige(probe["code"]) == probe["code_angezeigt"]
    assert protokoll.schluessel_leitgeraet(probe["code_angezeigt"], probe["fingerabdruck"]) == (
        probe["schluessel_leitgeraet"])
    assert protokoll.beweis_agent(probe["code"], probe["fingerabdruck"]) == probe["beweis_agent"]
    assert probe["kopf"] == "Authorization: Multicam " + probe["schluessel_leitgeraet"]
    antwort = json.loads((beispiele / "kopplung_antwort.json").read_text(encoding="utf-8"))
    assert antwort == {"ok": True, "beweis": probe["beweis_agent"]}
    with pytest.raises(protokoll.ProtokollFehler):
        protokoll.code_normal("ABCD-EFGH")                # zu kurz
    with pytest.raises(protokoll.ProtokollFehler):
        protokoll.code_normal("ABCD-EFGH-JKLM-NPQ0")      # 0 gehört nicht zu den Zeichen


def test_ohne_schluessel_geht_nur_info(fremd):
    status, daten = _roh(fremd, "/v2/info")
    assert status == 200 and json.loads(daten)["geraet"]["kennung"] == fremd.kennung
    for weg in ("/v2/zustand", "/v2/dateien", "/v2/vorschau.jpg", "/v2/kopplung"):
        status, daten = _roh(fremd, weg)
        assert status == 401 and json.loads(daten) == {"ok": False, "fehler": "nicht gekoppelt"}, weg
    status, _ = _roh(fremd, "/v2/zustand", {"Authorization": "Multicam " + "0" * 64})
    assert status == 401
    richtig = protokoll.schluessel_leitgeraet(fremd.code, fremd.fingerabdruck)
    assert _roh(fremd, "/v2/zustand", {"Authorization": "Multicam " + richtig})[0] == 200
    assert _roh(fremd, "/v1/info")[0] == 404              # die neue App spricht nur Protokoll 2
    # ohne Verschlüsselung kommt gar nichts
    v = http.client.HTTPConnection("127.0.0.1", fremd.http_port, timeout=5)
    with pytest.raises((OSError, http.client.HTTPException)):
        v.request("GET", "/v2/info")
        v.getresponse()
    v.close()


def test_koppeln_mit_dem_code(fremd, tmp_path):
    ablage = Kopplungen(tmp_path / "geheim" / "kopplungen.json")
    with pytest.raises(KopplungNoetig) as noetig:
        AgentKamera("127.0.0.1", fremd.http_port, kopplungen=ablage)
    assert noetig.value.kennung == fremd.kennung and noetig.value.name == "Fremd"
    with pytest.raises(KopplungFehler, match="stimmt nicht"):
        AgentKamera("127.0.0.1", fremd.http_port, kopplungen=ablage, code="ABCD-EFGH-JKLM-NPQR")
    assert ablage.holen(fremd.kennung) is None            # nichts gemerkt
    k = AgentKamera("127.0.0.1", fremd.http_port, kopplungen=ablage,
                    code=protokoll.code_anzeige(fremd.code).lower())
    assert k.gesichert and k.kennung == fremd.kennung
    assert ablage.holen(fremd.kennung) == {"name": "Fremd", "fingerabdruck": fremd.fingerabdruck,
                                           "code": fremd.code}
    assert stat.S_IMODE(ablage.datei.stat().st_mode) == 0o600
    # beim nächsten Mal ohne Code
    assert AgentKamera("127.0.0.1", fremd.http_port, kopplungen=ablage).zustand()["zustand"] == "bereit"


def test_anderes_zertifikat_verlangt_den_code_neu(fremd, tmp_path):
    ablage = Kopplungen(tmp_path / "kopplungen.json")
    ablage.merken(fremd.kennung, "Fremd", "ab" * 32, fremd.code)      # gekoppelt mit anderem Zertifikat
    with pytest.raises(KopplungNoetig, match="anderes Zertifikat"):
        AgentKamera("127.0.0.1", fremd.http_port, kopplungen=ablage)
    AgentKamera("127.0.0.1", fremd.http_port, kopplungen=ablage, code=fremd.code)
    assert ablage.holen(fremd.kennung)["fingerabdruck"] == fremd.fingerabdruck
    # Eine Verbindung, deren Zertifikat nicht das gekoppelte ist, bekommt den Schlüssel nie zu sehen
    agent = Agent("127.0.0.1", fremd.http_port, nummer=2)
    agent.erwartet, agent.schluessel = "cd" * 32, "geheim"
    with pytest.raises(KopplungFehler, match="anderen Zertifikat"):
        agent.zustand()
    assert not [a for a in fremd.anfragen if "zustand" in a]


def test_falscher_schluessel_ist_nicht_gekoppelt(fremd):
    agent = Agent("127.0.0.1", fremd.http_port)             # erkennt selbst, dass es Protokoll 2 ist
    assert agent.nummer == 2 and agent.info()["protokoll"] == 2
    assert agent.fingerabdruck == fremd.fingerabdruck
    agent.schluessel = "0" * 64
    with pytest.raises(NichtGekoppelt) as f:
        agent.zustand()
    assert f.value.status == 401


def test_alte_app_wird_weiter_bedient(alt, tmp_path):
    """Protokoll 1: ohne Kopplung, ohne die neuen Felder, sonst der ganze Ablauf."""
    k = AgentKamera("127.0.0.1", alt.http_port)
    assert not k.gesichert and k.agent.nummer == 1 and k.kennung is None
    sitzung = Sitzung(tmp_path / "aufnahmen", [k])
    try:
        e = sitzung.einstellen(Einstellung(breite=640, hoehe=360, bildrate=30, belichtung_max_ns=5_000_000,
                                           vorschau_aufnahme_jedes=10))
        assert not [f for f in e.values() if isinstance(f, Exception)], e
        assert set(alt.letztes_einstellen) == {"kamera", "breite", "hoehe", "bildrate", "bitrate", "fokus",
                                               "belichtung"}
        assert not k.vorschau_in_aufnahme()
        k.ruhe()                                          # kennt die alte App nicht: geschieht nichts
        assert alt.zustand == "eingestellt"
        aufnahme_id = sitzung.starten("alt_1", vorlauf_s=1.0)
        time.sleep(2.0)
        assert k.vorschau_jpeg() is None
        assert all(not isinstance(f, Exception) for f in sitzung.stoppen().values())
        bericht = sitzung.einsammeln(melden=lambda _: None)
    finally:
        k.schliessen()
    assert bericht["zuschnitt"]["bilder"] > 10 and bericht["kameras"][0]["geraet"]["protokoll"] == 1
    assert (tmp_path / "aufnahmen" / aufnahme_id / "videos" / "cam01.mp4").is_file()
    k.waehlen("0", 0.5)
    with pytest.raises(RuntimeError, match="neue App"):
        k.einstellen(KLEIN)


def test_abgebrochene_uebertragung_wird_fortgesetzt(attrappe, tmp_path):
    inhalt = np.random.default_rng(1).integers(0, 256, 3_500_000, dtype=np.uint8).tobytes()
    (attrappe.ordner / "probe_1.mp4").write_bytes(inhalt)
    summe = hashlib.sha256(inhalt).hexdigest()
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    schritte = []
    attrappe.abbruch_nach = 1_200_000
    ziel = k.agent.holen("probe_1.mp4", tmp_path / "geholt.mp4", summe, fortschritt=schritte.append,
                         pause_s=0.05)
    assert ziel.read_bytes() == inhalt and not ziel.with_name("geholt.mp4.teil").exists()
    holen = [a for a in attrappe.anfragen if "probe_1.mp4" in a]
    assert len(holen) == 2 and holen[0].endswith("probe_1.mp4")
    ab = int(holen[1].rpartition("bytes=")[2].rstrip("-"))
    assert 0 < ab <= 1_200_000 and schritte == sorted(schritte) and schritte[-1] == len(inhalt)
    # Der Rest hinter der Datei: 416; eine falsche Prüfsumme lässt nichts liegen
    richtig = {"Authorization": "Multicam " + protokoll.schluessel_leitgeraet(attrappe.code, attrappe.fingerabdruck)}
    status, daten = _roh(attrappe, "/v2/dateien/probe_1.mp4", {**richtig, "Range": "bytes=3499990-"})
    assert status == 206 and daten == inhalt[-10:]
    assert _roh(attrappe, "/v2/dateien/probe_1.mp4", {**richtig, "Range": f"bytes={len(inhalt)}-"})[0] == 416
    with pytest.raises(AgentFehler, match="Prüfsumme"):
        k.agent.holen("probe_1.mp4", tmp_path / "falsch.mp4", "0" * 64)
    assert not list(tmp_path.glob("falsch*"))


def test_uebertragung_gibt_nach_vier_anlaeufen_auf(attrappe, tmp_path):
    (attrappe.ordner / "probe_2.mp4").write_bytes(b"x" * 100_000)
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    attrappe.beenden()
    with pytest.raises(AgentFehler):
        k.agent.holen("probe_2.mp4", tmp_path / "nie.mp4", "0" * 64, pause_s=0.01)
    assert not list(tmp_path.glob("nie*"))


def test_ruhe_auf_befehl_und_nach_zeit(attrappe):
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    k.ruhe()
    assert k.zustand()["zustand"] == "bereit"             # war nicht eingestellt: bleibt bereit
    ist = k.einstellen(Einstellung(breite=640, hoehe=360, bildrate=30, ruhe_nach_s=300))
    assert ist["ruhe_nach_s"] == 300 and 290 < k.zustand()["ruhe_in_s"] <= 300
    assert k.vorschau_jpeg() is not None
    k.ruhe()
    assert k.zustand()["zustand"] == "ruhe" and k.vorschau_jpeg() is None
    with pytest.raises(AgentFehler, match="erst einstellen"):
        k.agent.start("ruhe_1", attrappe.uhr_ns() + 2_000_000_000)
    k.einstellen(Einstellung(breite=640, hoehe=360, bildrate=30, ruhe_nach_s=300))    # weckt
    assert k.zustand()["zustand"] == "eingestellt"
    # Zustand, Vorschau und Dateiliste halten nicht wach; ein Befehl schon
    attrappe.letzter_befehl -= 299
    k.vorschau_jpeg(), k.zustand(), k.agent.dateien()
    time.sleep(1.2)
    assert k.zustand()["zustand"] == "ruhe"
    ist = k.einstellen(Einstellung(breite=640, hoehe=360, bildrate=30, ruhe_nach_s=0))  # nie
    attrappe.letzter_befehl -= 10**6
    z = k.zustand()
    assert z["zustand"] == "eingestellt" and z["ruhe_in_s"] is None and ist["ruhe_nach_s"] == 0


@pytest.mark.parametrize("jedes", [0, 10])
def test_vorschau_waehrend_der_aufnahme(attrappe, jedes):
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    ist = k.einstellen(Einstellung(breite=640, hoehe=360, bildrate=30, vorschau_aufnahme_jedes=jedes,
                                   vorschau_breite=960))
    assert ist["vorschau_aufnahme_jedes"] == jedes and k.vorschau_in_aufnahme() == bool(jedes)
    bild = cv2.imdecode(np.frombuffer(k.vorschau_jpeg(), np.uint8), cv2.IMREAD_COLOR)
    assert bild.shape[1] == 960
    k.uhr_vorher()
    k.starten("vorschau_1", uhr.jetzt_ns() + 300_000_000)
    try:
        assert _warten(lambda: attrappe.zustand == "aufnahme")
        assert (k.vorschau_jpeg() is not None) == bool(jedes)
    finally:
        k.stoppen("vorschau_1")


def _warten(bedingung, sekunden=5.0):
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende:
        if bedingung():
            return True
        time.sleep(0.02)
    return False


def test_uhr_wird_auch_nach_gescheitertem_stopp_gemessen(attrappe):
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    k.einstellen(KLEIN)
    with pytest.raises(AgentFehler):
        k.stoppen("gibt_es_nicht")
    assert isinstance(k.nachher, uhr.Messung)


def test_objektiv_waehlen(attrappe):
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    assert k.wahlen() == [("hinten", "0", 1.0), ("hinten weit (0.5×)", "0", 0.5),
                          ("vorn", "1", 1.0), ("vorn weit (0.5×)", "1", 0.5)]
    assert k.fokus_schluessel() == "Attrappe/0"
    k.waehlen("1", 0.5)
    ist = k.einstellen(Einstellung(breite=640, hoehe=360, bildrate=30, belichtung_max_ns=5_000_000,
                                   bitrate=10_000_000))
    assert (ist["kamera"], ist["zoom"], ist["bitrate"]) == ("1", 0.5, 10_000_000)
    assert ist["belichtung_ns"] == 5_000_000 and ist["iso"] == 640       # kürzer, dafür höhere ISO
    assert k.fokus_schluessel() == "Attrappe/1z0.5"
    geraet = {"geraet": {"name": "Attrappe"}, "einstellung": ist}
    assert kalibrieren._schluessel(geraet, (640, 360)) == "Attrappe/1z0.5@640x360"
    geraet["einstellung"] = {**ist, "zoom": 1.0}
    assert kalibrieren._schluessel(geraet, (640, 360)) == "Attrappe/1@640x360"
    with pytest.raises(protokoll.ProtokollFehler):
        protokoll.einstellen_pruefen({**attrappe.letztes_einstellen, "zoom": 0})
    with pytest.raises(protokoll.ProtokollFehler):
        protokoll.einstellen_pruefen({**attrappe.letztes_einstellen, "ruhe_nach_s": -1})


def test_adresse_wechselt_kopplung_bleibt(attrappe, fremd):
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    schluessel = k.schluessel()
    k.adresse_aendern("localhost", attrappe.http_port)
    assert k.zustand()["zustand"] == "bereit" and k.schluessel() == schluessel
    assert k.adresse() == f"localhost:{attrappe.http_port}"


def tafel_im_bild(breite=960, hoehe=540, mitte=(0.3, 0.5), tafel_hoehe=0.8) -> np.ndarray:
    """Die Optik-Tafel aufrecht auf grauem Grund, wie ein Vorschaubild."""
    blatt = tafel.optik_blatt().bild(4.0)
    h = int(hoehe * tafel_hoehe)
    b = int(blatt.shape[1] * h / blatt.shape[0])
    klein = cv2.resize(blatt, (b, h), interpolation=cv2.INTER_AREA)
    bild = np.full((hoehe, breite), 120, np.uint8)
    x, y = int(mitte[0] * breite - b / 2), int(mitte[1] * hoehe - h / 2)
    bild[y:y + h, x:x + b] = klein
    return cv2.cvtColor(bild, cv2.COLOR_GRAY2BGR)


def test_kalibrierhilfe_zaehlt_die_abdeckung():
    abdeckung = kalibrierhilfe.Abdeckung()
    assert kalibrierhilfe.sicht(b"kein Bild") is None
    leer = kalibrierhilfe.sicht(cv2.imencode(".jpg", np.full((540, 960, 3), 120, np.uint8))[1].tobytes())
    abdeckung.aufnehmen(leer)
    assert not leer.zaehlt and abdeckung.bilder == 0 and abdeckung.text(leer).startswith("Tafel nicht erkannt")
    links = kalibrierhilfe.sicht(cv2.imencode(".jpg", tafel_im_bild(mitte=(0.25, 0.5)))[1].tobytes())
    assert links.zaehlt and len(links.ecken) == 24
    abdeckung.aufnehmen(links)
    nur_links = abdeckung.raster.copy()
    assert nur_links[:, :2].any() and not nur_links[:, 2:].any()        # nur die linke Bildhälfte
    assert abdeckung.text(links).startswith("Tafel erkannt, 24 Ecken  ·  abgedeckt ")
    rechts = kalibrierhilfe.sicht(cv2.imencode(".jpg", tafel_im_bild(mitte=(0.75, 0.5)))[1].tobytes())
    abdeckung.aufnehmen(rechts)
    assert abdeckung.bilder == 2 and abdeckung.anteil > nur_links.mean() and abdeckung.raster[:, 2:].any()
    gemalt = kalibrierhilfe.zeichnen(rechts, abdeckung.raster)
    gespiegelt = kalibrierhilfe.zeichnen(rechts, abdeckung.raster, spiegeln=True)
    assert gemalt.shape == rechts.bild.shape and (gespiegelt == gemalt[:, ::-1]).all()
    assert (gemalt != rechts.bild).any()
    # dasselbe Raster wie bei der Rechnung der Optik
    assert (kalibrieren.felder(np.array([[10.0, 10.0], [950.0, 530.0]]), (960, 540))
            == np.array([[1, 0, 0, 0]] + [[0, 0, 0, 0]] * 4 + [[0, 0, 0, 1]], bool)).all()
