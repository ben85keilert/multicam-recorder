import json

import pytest

from leitstand.kern import protokoll as p


def lade(beispiele, name):
    return json.loads((beispiele / name).read_text(encoding="utf-8"))


def test_beispiele_halten_den_vertrag(beispiele):
    p.info_pruefen(lade(beispiele, "info.json"))
    p.zustand_pruefen(lade(beispiele, "zustand.json"))
    p.einstellen_pruefen(lade(beispiele, "einstellen.json"))
    assert p.einstellen_pruefen(lade(beispiele, "einstellen_fokus_fest.json"))["fokus_dioptrien"] == 0.33
    p.antwort_pruefen(lade(beispiele, "einstellen_antwort.json"))
    p.start_pruefen(lade(beispiele, "start.json"))
    p.antwort_pruefen(lade(beispiele, "stop_antwort.json"))
    p.antwort_pruefen(lade(beispiele, "ok.json"))
    assert len(p.dateien_pruefen(lade(beispiele, "dateien.json"))) == 2
    with pytest.raises(p.ProtokollFehler, match="Vergangenheit"):
        p.antwort_pruefen(lade(beispiele, "fehler.json"))


def test_udp_wie_im_beispiel(beispiele):
    u = lade(beispiele, "uhr.json")
    anfrage = p.udp_anfrage(u["anfrage"]["nummer"], u["anfrage"]["t1_ns"])
    antwort = p.udp_antwort(u["antwort"]["nummer"], u["antwort"]["t2_ns"])
    assert anfrage.hex() == u["anfrage"]["hex"]
    assert antwort.hex() == u["antwort"]["hex"]
    assert p.udp_lesen(antwort) == (7, 5000000123)
    with pytest.raises(p.ProtokollFehler):
        p.udp_lesen(b"XXXX" + antwort[4:])
    with pytest.raises(p.ProtokollFehler):
        p.udp_lesen(antwort[:-1])


def test_zeiten_csv(beispiele):
    text = (beispiele / "zeiten.csv").read_text(encoding="utf-8")
    z = p.zeiten_lesen(text)
    assert z.zeit_ns == (123456789000, 123490122333, 123523455666)
    assert p.zeiten_schreiben(z.zeit_ns) == text


@pytest.mark.parametrize("name", ["../x.mp4", "a b.mp4", "x.mov", "x_zeiten.txt", "", "a" * 65 + ".mp4"])
def test_dateinamen_werden_abgewiesen(name):
    with pytest.raises(p.ProtokollFehler):
        p.dateiname_pruefen(name)


def test_wahrheitswert_ist_keine_zahl():
    with pytest.raises(p.ProtokollFehler):
        p.start_pruefen({"aufnahme_id": "a", "start_ns": True})


@pytest.mark.parametrize("aenderung", [{"fokus_dioptrien": None}, {"fokus_dioptrien": -0.1},
                                       {"fokus_dioptrien": "0.3"}, {"fokus_dioptrien": True},
                                       {"fokus_dioptrien": float("nan")}])
def test_fokus_fest_braucht_einen_wert(beispiele, aenderung):
    e = lade(beispiele, "einstellen_fokus_fest.json")
    e.update(aenderung)
    if e["fokus_dioptrien"] is None:
        del e["fokus_dioptrien"]
    with pytest.raises(p.ProtokollFehler):
        p.einstellen_pruefen(e)
