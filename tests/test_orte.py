"""Orte mit Namen: Fokus, Optik und Lage je Aufnahmeort (kern/orte.py)."""

import json
import time

import pytest

from leitstand.kern import fokus, orte
from leitstand.kern.ablauf import Sitzung
from leitstand.kern.attrappe import Attrappe
from leitstand.kern.geraete import AgentKamera, Einstellung


def test_anlegen_auflisten_zuletzt(tmp_path):
    assert orte.liste(tmp_path) == [] and orte.zuletzt(tmp_path) is None
    orte.zuletzt_merken(tmp_path, None)
    assert not (tmp_path / "orte").exists()              # ohne Ort entsteht nichts
    (tmp_path / fokus.DATEI).write_text(json.dumps({"Handy/0": {"fokus_dioptrien": 0.27}}), encoding="utf-8")
    assert orte.anlegen(tmp_path, " Raum ", fokus_uebernehmen=True) == "Raum"
    assert orte.anlegen(tmp_path, "Büro 2") == "Büro 2"
    assert orte.liste(tmp_path) == ["Büro 2", "Raum"]
    assert fokus.werte(orte.ordner(tmp_path, "Raum")) == {"Handy/0": 0.27}
    assert fokus.werte(orte.ordner(tmp_path, "Büro 2")) == {}
    assert fokus.werte(orte.ordner(tmp_path, None)) == {"Handy/0": 0.27}     # ohne Ort: die Ablage selbst
    orte.zuletzt_merken(tmp_path, "Raum")
    assert orte.zuletzt(tmp_path) == "Raum" and orte.liste(tmp_path) == ["Büro 2", "Raum"]
    orte.zuletzt_merken(tmp_path, None)
    assert orte.zuletzt(tmp_path) is None


@pytest.mark.parametrize("name", ["", "  ", "../oben", "a/b", ".versteckt", "x" * 41, "zu\nlang"])
def test_namen_die_kein_ordner_sein_duerfen(tmp_path, name):
    with pytest.raises(orte.OrtFehler):
        orte.anlegen(tmp_path, name)
    assert orte.liste(tmp_path) == []


def test_ort_nicht_doppelt(tmp_path):
    orte.anlegen(tmp_path, "Raum")
    with pytest.raises(orte.OrtFehler, match="gibt es schon"):
        orte.anlegen(tmp_path, "raum")


def test_ort_loeschen(tmp_path):
    """Der Ordner des Orts ist weg, Aufnahmen und andere Orte bleiben."""
    orte.anlegen(tmp_path, "Raum")
    orte.anlegen(tmp_path, "Buero")
    platz = orte.ordner(tmp_path, "Raum")
    (platz / fokus.DATEI).write_text(json.dumps({"Handy/0": {"fokus_dioptrien": 0.27}}), encoding="utf-8")
    (platz / orte.OPTIK_DATEI).write_text(json.dumps({"Handy/0@1920x1080": {}, "Zwei/0@1920x1080": {}}), encoding="utf-8")
    (platz / orte.LAGEN_ORDNER).mkdir()
    (platz / orte.LAGEN_ORDNER / "lage.json").write_text("{}", encoding="utf-8")
    for name, ort in (("a", "Raum"), ("b", "Buero"), ("c", None)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "aufnahme.json").write_text(json.dumps({"aufnahme_id": name, "ort": ort}), encoding="utf-8")
    orte.zuletzt_merken(tmp_path, "Raum")
    assert orte.inhalt(tmp_path, "Raum") == {"fokus": 1, "optik": 2, "lagen": 1, "aufnahmen": ["a"]}
    assert orte.inhalt(tmp_path, "Buero") == {"fokus": 0, "optik": 0, "lagen": 0, "aufnahmen": ["b"]}
    orte.loeschen(tmp_path, "Raum")
    assert orte.liste(tmp_path) == ["Buero"] and not platz.exists() and orte.zuletzt(tmp_path) is None
    assert (tmp_path / "a" / "aufnahme.json").is_file()
    with pytest.raises(orte.OrtFehler, match="gibt es nicht"):
        orte.loeschen(tmp_path, "Raum")
    with pytest.raises(orte.OrtFehler):
        orte.loeschen(tmp_path, "../a")
    assert (tmp_path / "a").is_dir()


def test_fokus_je_ort(tmp_path, attrappe):
    """Zwei Orte merken sich verschiedene Werte; „fest“ nimmt den des gewählten Orts."""
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    raum, buero = Sitzung(tmp_path, [k], ort="Raum"), Sitzung(tmp_path, [k], ort="Buero")
    meldungen = []
    raum.einstellen(Einstellung(breite=640, hoehe=360), melden=meldungen.append)
    assert any("Fokus 0.500 gemerkt" in m and "Ort „Raum“" in m for m in meldungen)
    assert fokus.werte(tmp_path / "orte" / "Raum") == {"Attrappe/0": 0.5}
    assert not (tmp_path / fokus.DATEI).exists()         # nichts ohne Ort gemerkt
    # Im Büro ist noch nichts gemessen: „fest“ ist dort ein Fehler, im Raum nicht
    ergebnis = buero.einstellen(Einstellung(breite=640, hoehe=360, fokus="fest"))
    assert "kein gemerkter Fokus" in str(ergebnis[k.schluessel()])
    (tmp_path / "orte" / "Buero").mkdir()
    (tmp_path / "orte" / "Buero" / fokus.DATEI).write_text(
        json.dumps({"Attrappe/0": {"fokus_dioptrien": 0.8}}), encoding="utf-8")
    assert buero.einstellen(Einstellung(breite=640, hoehe=360, fokus="fest"))[k.schluessel()]["fokus_dioptrien"] == 0.8
    assert raum.einstellen(Einstellung(breite=640, hoehe=360, fokus="fest"))[k.schluessel()]["fokus_dioptrien"] == 0.5


def test_aufnahme_am_ort_bekommt_die_lage(tmp_path, attrappe):
    """Einsammeln ordnet die letzte Lage des Orts zu; die Handys stehen dabei in anderer Reihenfolge."""
    zweite = Attrappe(tmp_path / "geraet2", name="Attrappe 2", versatz_s=-3.0).starten()
    kameras = [AgentKamera("127.0.0.1", zweite.http_port, code=zweite.code), AgentKamera("127.0.0.1", attrappe.http_port)]
    optik = {"breite": 320, "hoehe": 240, "matrix": [[300.0, 0, 160.0], [0, 300.0, 120.0], [0, 0, 1]],
             "verzeichnung": [0.0, 0.0, 0.0, 0.0], "fehler_px": 0.3, "bilder": 30, "abdeckung": 0.9,
             "abstand_m": [0.6, 1.0]}
    lagen = tmp_path / "ablage" / "orte" / "Buero" / "lagen"
    lagen.mkdir(parents=True)
    (lagen / "lage.json").write_text(json.dumps({
        "aufnahme": "lage", "begonnen": "2026-01-01T00:00:00", "gerechnet": "2026-01-01T00:10:00",
        "kameras": {f"{name}/0@320x240": {"name": cam, "optik": optik, "fokus_dioptrien": 0.5,
                                          "R": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "t": [x, 0.0, 0.0]}
                    for name, cam, x in (("Attrappe", "cam01", 1.0), ("Attrappe 2", "cam02", 2.0))}}), encoding="utf-8")
    meldungen = []
    try:
        for ort in ("Buero", "Flur"):
            sitzung = Sitzung(tmp_path / "ablage", kameras, ort=ort)
            e = sitzung.einstellen(Einstellung(breite=320, hoehe=240, bildrate=30), melden=meldungen.append)
            assert not [f for f in e.values() if isinstance(f, Exception)], e
            sitzung.starten(f"probe_{ort}", vorlauf_s=0.5)
            time.sleep(1.5)
            sitzung.stoppen()
            bericht = sitzung.einsammeln(melden=meldungen.append)
            assert bericht["ort"] == ort and bericht["begonnen"].startswith("20")
    finally:
        for k in kameras:
            k.schliessen()
        zweite.beenden()
    import tomllib
    datei = tomllib.loads((tmp_path / "ablage" / "probe_Buero" / "calibration" / "Calib_multicam.toml")
                          .read_text(encoding="utf-8"))
    # cam01 ist in dieser Aufnahme „Attrappe 2“, bei der Lage war es „Attrappe“
    assert datei["cam01"]["translation"] == [2.0, 0.0, 0.0] and datei["cam02"]["translation"] == [1.0, 0.0, 0.0]
    assert any("Lage aus lage (Ort „Buero“) zugeordnet" in m for m in meldungen)
    assert not (tmp_path / "ablage" / "probe_Flur" / "calibration").exists()
    assert any("für den Ort „Flur“ ist noch keine Lage gerechnet" in m for m in meldungen)
