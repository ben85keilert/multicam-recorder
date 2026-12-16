"""Fokus je Handy messen und merken, danach den gemerkten Wert vorgeben (docs/plan.md, M2b)."""

import json

from leitstand.kern import fokus
from leitstand.kern.ablauf import Sitzung
from leitstand.kern.geraete import AgentKamera, Einstellung


def test_messen_merken_dann_fest(tmp_path, attrappe):
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    sitzung = Sitzung(tmp_path, [k])
    meldungen = []
    ergebnis = sitzung.einstellen(Einstellung(breite=640, hoehe=360), melden=meldungen.append)
    assert ergebnis[k.schluessel()]["fokus_dioptrien"] == 0.5
    gemerkt = json.loads((tmp_path / fokus.DATEI).read_text(encoding="utf-8"))
    assert gemerkt == {"Attrappe/0": {"fokus_dioptrien": 0.5, "fokus_kalibrierung": "APPROXIMATE",
                                      "gemessen": gemerkt["Attrappe/0"]["gemessen"]}}
    assert any("Fokus 0.500 gemerkt" in m for m in meldungen)

    # Von Hand geändert: der gemerkte Wert geht so an das Gerät, wie er in der Datei steht
    gemerkt["Attrappe/0"]["fokus_dioptrien"] = 2.5
    (tmp_path / fokus.DATEI).write_text(json.dumps(gemerkt), encoding="utf-8")
    ergebnis = sitzung.einstellen(Einstellung(breite=640, hoehe=360, fokus="fest"))
    assert ergebnis[k.schluessel()]["fokus_dioptrien"] == 2.5
    # „fest“ überschreibt nichts
    assert fokus.werte(tmp_path) == {"Attrappe/0": 2.5}


def test_fest_ohne_gemerkten_wert_ist_ein_fehler(tmp_path, attrappe):
    k = AgentKamera("127.0.0.1", attrappe.http_port)
    ergebnis = Sitzung(tmp_path, [k]).einstellen(Einstellung(breite=640, hoehe=360, fokus="fest"))
    assert isinstance(ergebnis[k.schluessel()], RuntimeError)
    assert "kein gemerkter Fokus" in str(ergebnis[k.schluessel()])
