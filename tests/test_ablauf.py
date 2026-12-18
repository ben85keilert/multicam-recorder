"""Ganze Aufnahme: Testbild-Webcam + zwei Attrappen (eine mit Drift und krummer Bildrate)."""

import json
import time

from leitstand.kern import pruefen, zuschnitt
from leitstand.kern.ablauf import Sitzung
from leitstand.kern.attrappe import Attrappe
from leitstand.kern.geraete import AgentKamera, Einstellung
from leitstand.kern.webcam import TestbildQuelle, WebcamKamera


def test_aufnahme_von_anfang_bis_ablage(tmp_path, attrappe):
    zweite = Attrappe(tmp_path / "geraet2", name="Attrappe 2", versatz_s=-3.0, drift_ppm=200,
                      bildrate_ist=29.9).starten()
    # Laptop-Kamera wie gemessen: 31,15 statt 30 Bilder je Sekunde, dazu zwei verlorene Bilder mitten in der Aufnahme (Bild 120 und 121; Aufnahme etwa Bild 75–165)
    webcam = WebcamKamera(TestbildQuelle(bildrate_ist=31.15, fehlende={120, 121}), "Testbild",
                          tmp_path / "arbeit", "webcam:test")
    kameras = [webcam, AgentKamera("127.0.0.1", attrappe.http_port),
               AgentKamera("127.0.0.1", zweite.http_port, code=zweite.code)]
    sitzung = Sitzung(tmp_path / "aufnahmen", kameras)
    try:
        e = sitzung.einstellen(Einstellung(breite=320, hoehe=240, bildrate=30))
        assert not [f for f in e.values() if isinstance(f, Exception)], e
        assert abs(e["webcam:test"]["bildrate"] - 31.15) < 0.2

        aufnahme_id = sitzung.starten("probe_1", vorlauf_s=1.0)
        time.sleep(3.0)
        assert all(not isinstance(f, Exception) for f in sitzung.stoppen().values())
        bericht = sitzung.einsammeln(melden=lambda _: None)
    finally:
        for k in kameras:
            k.schliessen()
        zweite.beenden()

    ordner = tmp_path / "aufnahmen" / aufnahme_id
    gespeichert = json.loads((ordner / "aufnahme.json").read_text(encoding="utf-8"))
    assert gespeichert == bericht
    assert [k["name"] for k in bericht["kameras"]] == ["cam01", "cam02", "cam03"]

    # Zeiten aller Kameras in der Uhr des Leitstands: erste Bilder liegen nahe am Start
    for k in bericht["kameras"]:
        assert "fehler" not in k, k
    erste = []
    for name in ("cam01", "cam02", "cam03"):
        text = (ordner / "roh" / f"{name}_zeiten.csv").read_text()
        z = [int(zeile.split(",")[1]) for zeile in text.splitlines()[1:]]
        erste.append(z[0])
        assert abs(z[0] - bericht["start_ns"]) < 50_000_000, name  # < 50 ms nach dem Start

    # verlorene Bilder der Webcam sind gefunden
    webcam_befund = bericht["kameras"][0]["pruefung"]
    assert webcam_befund["luecken"] == 1 and webcam_befund["fehlende_bilder"] == 2
    # Drift der zweiten Attrappe ist gemessen (200 ppm, Messung über wenige Sekunden: grob)
    assert 100 < bericht["kameras"][2]["uhr"]["drift_ppm"] < 300

    # Zuschnitt: alle Videos gleich lang, Rest höchstens etwa ein halber Abstand
    z = bericht["zuschnitt"]
    assert z["bilder"] >= 55  # 3 s gewartet, davon 1 s Vorlauf
    # Attrappen ohne Lücken: höchstens ein halber Abstand (≈ 16,7 ms) plus Messfehler der Uhr
    for name in ("cam02", "cam03"):
        assert z["rest_max_ms"][name] < 17.5, (name, z["rest_max_ms"][name])
        assert z["doppelt"][name] == 0
    # Webcam: an der Lücke (2 Bilder fehlen) springt das nächste Bild weiter weg und wird doppelt genommen
    assert 17.5 < z["rest_max_ms"]["cam01"] < 50
    assert z["doppelt"]["cam01"] >= 1
    for name in ("cam01", "cam02", "cam03"):
        probe = pruefen.ffprobe(ordner / "videos" / f"{name}.mp4")
        assert int(probe["nb_read_frames"]) == z["bilder"]
        assert probe["r_frame_rate"] == "30/1"

    # Auf den Geräten ist aufgeräumt
    assert attrappe.dateien() == {"dateien": []}


def test_plan_waehlt_naechstes_bild():
    ms = 1_000_000
    zeiten = {"a": [0, 33 * ms, 66 * ms, 100 * ms], "b": [10 * ms, 40 * ms, 70 * ms, 100 * ms]}
    plan = zuschnitt.planen(zeiten, 30)
    assert plan.beginn_ns == 10 * ms and plan.bilder == 3
    assert plan.auswahl["a"] == [0, 1, 2]  # 10 ms → 0 (Abstand 10) statt 33 (Abstand 23)
    assert plan.auswahl["b"] == [0, 1, 2]
