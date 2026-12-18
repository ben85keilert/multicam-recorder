"""Reste abgebrochener Aufnahmen auf den Geräten (Prüfliste Punkt 9, Pixel 10, 14.12.2026:
0-Byte-Video und Zeiten nur mit Kopf von einem Start um 18:11 blieben liegen)."""

import pytest

from leitstand.kern import protokoll
from leitstand.kern.ablauf import AblaufFehler, Sitzung
from leitstand.kern.attrappe import Attrappe
from leitstand.kern.geraete import AgentKamera, Einstellung


def _namen(a: Attrappe) -> set[str]:
    return {d["name"] for d in a.dateien()["dateien"]}


def test_leere_reste_weg_volle_bleiben(tmp_path, attrappe):
    o = attrappe.ordner
    (o / "alt_leer.mp4").write_bytes(b"")
    (o / "alt_leer_zeiten.csv").write_text(protokoll.zeiten_schreiben([]))
    (o / "alt_ohne_zeiten.mp4").write_bytes(b"\0" * 100)
    (o / "alt_ohne_zeiten_zeiten.csv").write_text(protokoll.zeiten_schreiben([]))
    (o / "alt_voll.mp4").write_bytes(b"\0" * 1000)
    (o / "alt_voll_zeiten.csv").write_text(protokoll.zeiten_schreiben([1, 2, 3]))

    k = AgentKamera("127.0.0.1", attrappe.http_port)
    reste = {r.aufnahme_id: r for r in k.reste()}
    assert {a: r.leer for a, r in reste.items()} == {
        "alt_leer": True, "alt_ohne_zeiten": True, "alt_voll": False}
    assert reste["alt_voll"].dateien == ["alt_voll.mp4", "alt_voll_zeiten.csv"]

    meldungen = []
    ergebnis = Sitzung(tmp_path / "aufnahmen", [k]).reste_abraeumen(meldungen.append)
    assert ergebnis[k.schluessel()] == ["alt_voll"]
    assert _namen(attrappe) == {"alt_voll.mp4", "alt_voll_zeiten.csv"}
    assert any("alt_voll" in m and "nicht eingesammelt" in m for m in meldungen), meldungen


def test_misslungener_start_raeumt_auf(tmp_path, attrappe):
    # Die zweite Attrappe ist nicht eingestellt und lehnt den Start ab; die erste hat ihn
    # angenommen und darf danach nichts auf dem Gerät behalten
    zweite = Attrappe(tmp_path / "geraet2", name="Attrappe 2").starten()
    try:
        eins = AgentKamera("127.0.0.1", attrappe.http_port)
        eins.einstellen(Einstellung(breite=160, hoehe=120, bildrate=30))
        sitzung = Sitzung(tmp_path / "aufnahmen", [eins, AgentKamera("127.0.0.1", zweite.http_port, code=zweite.code)])
        with pytest.raises(AblaufFehler, match="Start"):
            sitzung.starten("probe_abbruch", vorlauf_s=1.0)
        assert _namen(attrappe) == set()
        assert _namen(zweite) == set()
    finally:
        zweite.beenden()
