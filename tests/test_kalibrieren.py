"""Kalibrieren an künstlichen Kameras: Die bekannte Optik und die bekannte Lage kommen wieder heraus.

Geprüft wird die Rechnung. Ob echte Handys die Blätter auf die Entfernung scharf genug sehen,
zeigt erst eine Aufnahme (android/README.md, Prüfliste).
"""

import json
import tomllib
from dataclasses import asdict, replace

import cv2
import numpy as np
import pytest

from leitstand.kern import kalibrieren, protokoll, tafel
from leitstand.kern.kalibrieren import Optik, Spur

OBEN = np.array([0.0, 0.0, 1.0])


class Kamera:
    """Lochkamera mit Verzeichnung; Welt mit Z nach oben, Bild 1080 × 1920 (hochkant wie die Handys)."""

    def __init__(self, ort, ziel, f=1350.0, groesse=(1080, 1920), D=(0.06, -0.12, 0.001, -0.0005)):
        ort, ziel = np.array(ort, float), np.array(ziel, float)
        z = (ziel - ort) / np.linalg.norm(ziel - ort)
        x = np.cross(z, OBEN)
        x /= np.linalg.norm(x)
        self.R = np.array([x, np.cross(z, x), z])
        self.t = -self.R @ ort
        self.ort, self.groesse = ort, groesse
        self.K = np.array([[f, 0, groesse[0] / 2 + 6], [0, f * 1.002, groesse[1] / 2 - 9], [0, 0, 1]])
        self.D = np.array(D)

    def optik(self) -> Optik:
        return Optik(self.groesse[0], self.groesse[1], self.K.tolist(), self.D.tolist())

    def sehen(self, punkte, rauschen=0.0, rng=None):
        """Pixel der Punkte, oder None, wenn einer außerhalb des Bildes oder hinter der Kamera liegt."""
        if ((punkte @ self.R.T + self.t)[:, 2] < 0.2).any():
            return None
        p = cv2.projectPoints(punkte.reshape(-1, 1, 3), cv2.Rodrigues(self.R)[0], self.t, self.K, self.D)[0].reshape(-1, 2)
        if (p < 5).any() or (p[:, 0] > self.groesse[0] - 5).any() or (p[:, 1] > self.groesse[1] - 5).any():
            return None
        return p + (rng.normal(0, rauschen, p.shape) if rauschen else 0)


def blatt_im_raum(mitte, zur_kamera, kippen=(0.0, 0.0, 0.0)):
    """Die vier Ecken eines Codes (Reihenfolge wie OpenCV), Vorderseite in Richtung `zur_kamera`."""
    n = np.array(zur_kamera, float) / np.linalg.norm(zur_kamera)
    x = np.cross(-n, OBEN)
    x /= np.linalg.norm(x)
    achsen = np.array([x, np.cross(-n, x), -n]).T                    # Spalten: rechts, unten, ins Blatt
    achsen = cv2.Rodrigues(np.array(kippen, float))[0] @ achsen
    ecken = tafel.code_ecken_mm() / 1000 - [tafel.CODE_MM / 2000, tafel.CODE_MM / 2000, 0]
    return np.array(mitte, float) + ecken @ achsen.T


BODENSTELLEN = [((0.0, 0.0), 0.0), ((0.9, 0.2), 0.6), ((0.3, 1.1), -0.4)]


def boden_ecken(stelle, dreh, hoehe=0.0):
    """Blatt flach auf dem Boden, Vorderseite nach oben; an der ersten Stelle zeigt seine Oberkante nach +X."""
    ecken = tafel.code_ecken_mm() / 1000 - [tafel.CODE_MM / 2000, tafel.CODE_MM / 2000, 0]
    flach = ecken * [1, -1, 0]
    c, s = np.cos(dreh), np.sin(dreh)
    return flach @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) + [stelle[0], stelle[1], hoehe]


def weg(t):
    """Wo das getragene Blatt zur Zeit t (s) ist: quer durch den Raum, vom Boden bis über Kopf."""
    mitte = [1.0 * np.sin(0.9 * t), 0.8 * np.sin(0.53 * t + 1), 1.1 + 0.8 * np.sin(0.37 * t)]
    return blatt_im_raum(mitte, [0.2 - mitte[0], -3.0 - mitte[1], 0.2],
                         kippen=(0.3 * np.sin(1.3 * t), 0.3 * np.cos(0.8 * t), 0.4 * np.sin(0.5 * t)))


def spuren(kameras, versatz_s, dauer_s=24.0, rauschen=0.3, boden=True, seed=3):
    rng = np.random.default_rng(seed)
    ergebnis = []
    for (name, kamera), versatz in zip(kameras.items(), versatz_s):
        zeiten = np.arange(0, dauer_s, 1 / 30) + versatz
        codes = {}
        for bild, t in enumerate(zeiten):
            je = {}
            if (p := kamera.sehen(weg(t), rauschen, rng)) is not None:
                je[tafel.CODE_LAGE] = p
            if boden and t > 2:                                   # je 2 s an einer Stelle, dazwischen 0,3 s in der Hand
                phase, rest = divmod(t - 2, 2.3)
                stelle, dreh = BODENSTELLEN[int(phase) % 3]
                ecken = boden_ecken(stelle, dreh) if rest < 2 else boden_ecken(stelle, dreh, hoehe=0.5 + rest)
                if (p := kamera.sehen(ecken, rauschen, rng)) is not None:
                    je[tafel.CODE_BODEN] = p
            if je:
                codes[bild] = je
        ergebnis.append(Spur(name, (zeiten * 1e9).astype(np.int64) + 5_000_000_000, codes, kamera.optik()))
    return ergebnis


def drei_kameras():
    return {"cam01": Kamera([-1.6, -3.0, 1.0], [0, 0, 1.0]),
            "cam02": Kamera([1.9, -2.8, 1.2], [0, 0, 1.0]),
            "cam03": Kamera([0.2, -3.6, 1.7], [0, 0, 0.9])}


def test_optik_kommt_wieder_heraus():
    rng = np.random.default_rng(5)
    kamera = Kamera([0, 0, 0], [0, 1, 0])
    ecken_tafel = tafel.optik_tafel().getChessboardCorners().astype(float)
    sichten = []
    while len(sichten) < 80:
        # Tafel so, dass ihre Mitte auf einem zufälligen Bildpunkt liegt, 0,35–0,9 m entfernt, gekippt
        strahl = np.linalg.inv(kamera.K) @ [rng.uniform(150, 930), rng.uniform(250, 1670), 1]
        mitte_kamera = strahl * rng.uniform(0.35, 0.9)
        dreh = cv2.Rodrigues(rng.uniform(-0.6, 0.6, 3))[0]
        punkte_kamera = (ecken_tafel - ecken_tafel.mean(axis=0)) @ dreh.T + mitte_kamera
        welt = (punkte_kamera - kamera.t) @ kamera.R                  # zurück in die Welt der Kamera
        p = cv2.projectPoints(welt.reshape(-1, 1, 3), cv2.Rodrigues(kamera.R)[0], kamera.t, kamera.K, kamera.D)[0].reshape(-1, 2)
        innen = (p[:, 0] > 5) & (p[:, 0] < 1075) & (p[:, 1] > 5) & (p[:, 1] < 1915)
        if innen.sum() >= 8:
            sichten.append((p[innen] + rng.normal(0, 0.15, (innen.sum(), 2)), np.flatnonzero(innen)))
    optik = kalibrieren.optik_rechnen(sichten, (1080, 1920))
    assert optik.bilder == 60 and optik.fehler_px < 0.35
    assert abs(optik.matrix[0][0] / kamera.K[0, 0] - 1) < 0.005 and abs(optik.matrix[1][1] / kamera.K[1, 1] - 1) < 0.005
    assert abs(optik.matrix[0][2] - kamera.K[0, 2]) < 6 and abs(optik.matrix[1][2] - kamera.K[1, 2]) < 6
    assert abs(optik.verzeichnung[0] - kamera.D[0]) < 0.02
    assert optik.abdeckung > 0.8 and 0.3 < optik.abstand_m[0] < optik.abstand_m[1] < 1.2


def test_optik_braucht_genug_bilder():
    with pytest.raises(kalibrieren.KalibrierFehler, match="nur in 0 Bildern"):
        kalibrieren.optik_rechnen([(np.zeros((0, 2)), np.zeros(0, int))] * 20, (1080, 1920))


def test_optik_wird_in_der_ablage_gemerkt(tmp_path):
    optik = Kamera([0, 0, 0], [0, 1, 0]).optik()
    schluessel = kalibrieren.optik_schluessel("Google Pixel 10", "0", 1080, 1920)
    kalibrieren.optik_merken(tmp_path, schluessel, optik, 0.265, "2026-12-17_optik")
    kalibrieren.optik_merken(tmp_path, "Xiaomi/0@1080x1920", optik, None, "x")
    gemerkt = kalibrieren.optik_laden(tmp_path)
    assert set(gemerkt) == {"Google Pixel 10/0@1080x1920", "Xiaomi/0@1080x1920"}
    assert gemerkt[schluessel]["fokus_dioptrien"] == 0.265 and gemerkt[schluessel]["aufnahme"] == "2026-12-17_optik"
    assert kalibrieren._optik_aus_eintrag(gemerkt[schluessel]) == optik


def test_lage_dreier_kameras_mit_boden():
    kameras = drei_kameras()
    # die Kameras lösen nicht gleichzeitig aus: ohne Umrechnen auf dieselbe Zeit läge das Blatt
    # bei 13 ms und rund 1 m/s über 1 cm daneben
    lage = kalibrieren.lage_rechnen(spuren(kameras, versatz_s=(0.0, 0.013, 0.021)))
    b = lage.bericht
    assert b["boden"]["art"] == "ebene" and b["boden"]["stellen"] == 3 and b["boden"]["eben_mm"] < 8
    assert b["warnungen"] == []
    null = np.array([*BODENSTELLEN[0][0], 0.0])                       # Nullpunkt = erste Stelle des Bodenblatts
    for name, kamera in kameras.items():
        R, t = lage.kameras[name]
        assert np.linalg.norm(-R.T @ t - (kamera.ort - null)) < 0.02, name
        winkel = np.degrees(np.arccos(np.clip((np.trace(R @ kamera.R.T) - 1) / 2, -1, 1)))
        assert winkel < 0.4, name
        assert abs(b["kameras"][name]["ort_m"][2] - kamera.ort[2]) < 0.015        # Höhe über dem Boden
    wahr = np.linalg.norm(kameras["cam01"].ort - kameras["cam02"].ort)
    assert abs(b["abstand_m"]["cam01–cam02"] / wahr - 1) < 0.005
    for p in b["paare"]:
        assert p["fehler_px"]["median"] < 0.6
        assert abs(p["diagonale_mm"]["median"] / p["diagonale_mm"]["soll"] - 1) < 0.01
        assert abs(p["boden_seite_mm"]["median"] / tafel.CODE_MM - 1) < 0.02    # unabhängig vom Maßstab-Blatt
    assert b["raum_m"]["z"][0] < 0.5 and b["raum_m"]["z"][1] > 1.7


def test_umrechnen_auf_dieselbe_zeit_ist_noetig():
    """Gegenprobe: Werden die Zeiten der zweiten Kamera verfälscht, wird das Ergebnis messbar schlechter."""
    kameras = dict(list(drei_kameras().items())[:2])
    gut = spuren(kameras, versatz_s=(0.0, 0.013))
    falsch = spuren(kameras, versatz_s=(0.0, 0.013))
    falsch[1].zeiten_ns = falsch[1].zeiten_ns - 13_000_000 - 16_000_000      # ein halbes Bild daneben
    fehler = [kalibrieren.lage_rechnen(s).bericht["paare"][0]["fehler_px"]["median"] for s in (gut, falsch)]
    assert fehler[0] < 0.6 and fehler[1] > 2 * fehler[0]


def test_lage_ohne_bodenblatt_warnt():
    kameras = dict(list(drei_kameras().items())[:2])
    lage = kalibrieren.lage_rechnen(spuren(kameras, versatz_s=(0.0, 0.004), boden=False))
    assert lage.bericht["boden"]["art"] == "ohne"
    assert any("Bodenblatt" in w for w in lage.bericht["warnungen"])
    wahr = np.linalg.norm(kameras["cam01"].ort - kameras["cam02"].ort)
    assert abs(lage.bericht["abstand_m"]["cam01–cam02"] / wahr - 1) < 0.005


def test_lage_warnt_wenn_das_blatt_nur_an_einem_fleck_war(monkeypatch):
    """Ben, 20.12.2026 (Wohnzimmer, zwei Handys, eines zu dunkel): Die Lage nannte 13 cm Abstand bei
    0,15 px Fehler im Bild; die Kameras standen in der Höhe allein 38 cm auseinander. An einem Fleck
    gesehen bestimmt das Blatt den Abstand nicht; der Fehler im Bild bleibt trotzdem klein."""
    import sys

    def fleck(t):
        mitte = [0.08 * np.sin(0.9 * t), 0.06 * np.sin(0.53 * t + 1), 1.1 + 0.08 * np.sin(0.37 * t)]
        return blatt_im_raum(mitte, [0.2 - mitte[0], -3.0 - mitte[1], 0.2],
                             kippen=(0.2 * np.sin(1.3 * t), 0.2 * np.cos(0.8 * t), 0.2 * np.sin(0.5 * t)))

    kameras = dict(list(drei_kameras().items())[:2])
    gut = kalibrieren.lage_rechnen(spuren(kameras, versatz_s=(0.0, 0.004), boden=False)).bericht
    assert gut["unsicher"] == [] and not [w for w in gut["warnungen"] if "unsicher" in w]
    monkeypatch.setattr(sys.modules[__name__], "weg", fleck)
    for seed in range(4):       # die Suche nach der Lage wählt Punkte mit Zufall: Die Warnung darf davon nicht abhängen
        cv2.setRNGSeed(seed)
        b = kalibrieren.lage_rechnen(spuren(kameras, versatz_s=(0.0, 0.004), boden=False, seed=seed)).bericht
        assert b["unsicher"], (seed, b["abstand_m"])
        assert any("Die Lage ist unsicher" in w and "Maßband" in w for w in b["warnungen"])
        assert kalibrieren._kurzbericht(b)["unsicher"] == b["unsicher"]


def test_lage_haengt_nicht_am_zufall_der_suche():
    """Aus jedem zweiten oder dritten Bild einer guten Aufnahme kommt derselbe Abstand heraus. Vor
    dem zweiten Anfang aus der Lage des Blatts (`_aus_blatt`) kam am 20.12.2026 aus einer Hälfte
    0,45 m statt 2,02 m, bei 0,39 px Fehler im Bild."""
    kameras = drei_kameras()
    je = {s.name: s for s in spuren(kameras, versatz_s=(0.0, 0.013, 0.021), boden=False)}
    wahr = np.linalg.norm(kameras["cam01"].ort - kameras["cam03"].ort)
    for seed in range(3):
        cv2.setRNGSeed(seed)
        for teil in (None, (0, 2), (1, 2), (0, 3), (1, 3), (2, 3)):
            abstand = np.linalg.norm(kalibrieren._paar(je["cam01"], je["cam03"], 15, teil)["t"])
            assert abs(abstand / wahr - 1) < 0.01, (seed, teil, abstand)
    # der Anfang aus dem Blatt allein liegt schon nahe: Richtung der Verschiebung und Abstand
    pa, pb, _, _ = kalibrieren._gleichzeitig(je["cam01"], je["cam03"])
    R, t = kalibrieren._aus_blatt(pa, pb)
    assert abs(np.linalg.norm(t) / wahr - 1) < 0.2


def test_lage_meldet_kamera_ohne_gemeinsame_bilder():
    kameras = drei_kameras()
    s = spuren(kameras, versatz_s=(0.0, 0.0, 0.0), dauer_s=6.0, boden=False)
    s[2].codes = {b: c for b, c in s[2].codes.items() if b < 10}
    with pytest.raises(kalibrieren.KalibrierFehler, match="cam03"):
        kalibrieren.lage_rechnen(s)
    with pytest.raises(kalibrieren.KalibrierFehler, match="zwei Kameras"):
        kalibrieren.lage_rechnen(s[:1])


def test_datei_fuer_pose2sim():
    kamera = Kamera([1, -3, 1.2], [0, 0, 1])
    text = kalibrieren.pose2sim_toml({"cam01": (kamera.optik(), kamera.R, kamera.t)})
    gelesen = tomllib.loads(text)
    # dieselben Felder, die Pose2Sim schreibt (calibration.py, toml_write)
    assert set(gelesen["cam01"]) == {"name", "size", "matrix", "distortions", "rotation", "translation", "fisheye"}
    assert gelesen["cam01"]["size"] == [1080.0, 1920.0] and len(gelesen["cam01"]["distortions"]) == 4
    assert np.allclose(cv2.Rodrigues(np.array(gelesen["cam01"]["rotation"]))[0], kamera.R)
    assert np.allclose(gelesen["cam01"]["translation"], kamera.t) and gelesen["metadata"]["adjusted"] is False


# ---------------------------------------------------------------- mit Videodateien, von Anfang bis Ende

def _bild(kamera, blaetter):
    """Zeichnet Blätter (Vorlage, vier Blattecken im Raum) in ein Kamerabild."""
    bild = np.full((kamera.groesse[1], kamera.groesse[0]), 120, np.uint8)
    for vorlage, ecken_welt in blaetter:
        p = cv2.projectPoints(ecken_welt.reshape(-1, 1, 3), cv2.Rodrigues(kamera.R)[0], kamera.t, kamera.K, kamera.D)[0]
        h, w = vorlage.shape
        H = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), p.reshape(4, 2).astype(np.float32))
        maske = cv2.warpPerspective(np.full_like(vorlage, 255), H, kamera.groesse)
        gezeichnet = cv2.warpPerspective(vorlage, H, kamera.groesse, flags=cv2.INTER_AREA)
        bild[maske > 127] = gezeichnet[maske > 127]
    return cv2.cvtColor(cv2.GaussianBlur(bild, (0, 0), 0.7), cv2.COLOR_GRAY2BGR)


def _blattecken(code_ecken, blatt):
    """Aus den vier Ecken des Codes im Raum die vier Ecken des ganzen A4-Blatts."""
    x = (code_ecken[1] - code_ecken[0]) / tafel.CODE_MM
    y = (code_ecken[3] - code_ecken[0]) / tafel.CODE_MM
    null = code_ecken[0] - blatt.links_mm * x - blatt.oben_mm * y
    return np.array([null, null + 210 * x, null + 210 * x + 297 * y, null + 297 * y])


def _aufnahme(ordner, kameras, bilder_je_kamera, zeiten, bildrate=30, ort=None, begonnen=None, geraete=None,
              fokus=0.3):
    """`geraete`: Kameraname → Gerätename, wenn `cam01` nicht „Handy cam01“ sein soll."""
    (ordner / "roh").mkdir(parents=True)
    for name, kamera in kameras.items():
        aus = cv2.VideoWriter(str(ordner / "roh" / f"{name}.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), bildrate, kamera.groesse)
        for bild in bilder_je_kamera[name]:
            aus.write(bild)
        aus.release()
        (ordner / "roh" / f"{name}_zeiten.csv").write_text(protokoll.zeiten_schreiben(zeiten[name]), encoding="utf-8")
    (ordner / "aufnahme.json").write_text(json.dumps({
        "aufnahme_id": ordner.name, "ort": ort, "begonnen": begonnen,
        "kameras": [{"name": n, "geraet": {"name": (geraete or {}).get(n, f"Handy {n}")},
                     "einstellung": {"kamera": "0", "fokus_dioptrien": fokus}} for n in kameras]}), encoding="utf-8")


def _leere_aufnahme(ordner, kameras, **mehr):
    """Aufnahme mit drei leeren Bildern je Kamera: genug, um ihr eine Lage zuzuordnen."""
    _aufnahme(ordner, kameras, {n: [_bild(k, [])] * 3 for n, k in kameras.items()},
              {n: [0, 33_000_000, 66_000_000] for n in kameras}, **mehr)


def test_von_der_aufnahme_bis_zur_datei(tmp_path):
    """Zwei Kameras, halbe Auflösung: Optik aus einem Video der Tafel, Lage aus einem Video der Blätter."""
    kw = dict(f=700.0, groesse=(540, 960), D=(0.03, -0.05, 0.0, 0.0))
    kameras = {"cam01": Kamera([-1.2, -1.9, 1.7], [0.3, 0.3, 0.5], **kw),
               "cam02": Kamera([1.5, -1.7, 1.8], [0.3, 0.3, 0.5], **kw)}
    rng = np.random.default_rng(11)

    # 1. Optik: die Tafel in 24 Lagen vor jeder Kamera
    optik_blatt = tafel.optik_blatt()
    vorlage = optik_blatt.bild(4.0)
    mm = np.array([[0, 0, 0], [210, 0, 0], [210, 297, 0], [0, 297, 0]]) / 1000 - [0.105, 0.148, 0]
    bilder = {n: [] for n in kameras}
    for name, kamera in kameras.items():
        for _ in range(24):
            strahl = np.linalg.inv(kamera.K) @ [rng.uniform(170, 370), rng.uniform(280, 680), 1]
            ecken_kamera = mm @ cv2.Rodrigues(rng.uniform(-0.5, 0.5, 3))[0].T + strahl * rng.uniform(0.3, 0.45)
            bilder[name].append(_bild(kamera, [(vorlage, (ecken_kamera - kamera.t) @ kamera.R)]))
    optik_ordner = tmp_path / "ablage" / "2026-12-17_optik"
    zeiten = {n: [int(i * 1e9 / 5) for i in range(24)] for n in kameras}
    _aufnahme(optik_ordner, kameras, bilder, zeiten, bildrate=5,     # gerechnet wird mit 5 Bildern je Sekunde
              ort="Raum", begonnen="2026-12-17T10:00:00")
    assert kalibrieren.main(["optik", str(optik_ordner)]) == 0
    assert kalibrieren.optik_laden(tmp_path / "ablage") == {}      # nicht ohne Ort, sondern beim Ort
    gemerkt = kalibrieren.optik_laden(tmp_path / "ablage" / "orte" / "Raum")
    assert set(gemerkt) == {"Handy cam01/0@540x960", "Handy cam02/0@540x960"}
    for name, eintrag in gemerkt.items():
        assert abs(eintrag["matrix"][0][0] / 700 - 1) < 0.03 and eintrag["fehler_px"] < 0.8, (name, eintrag)
        assert eintrag["fokus_dioptrien"] == 0.3 and eintrag["aufnahme"] == optik_ordner.name

    # 2. Lage: ein Blatt wird getragen, das andere liegt an drei Stellen
    lage_vorlage, boden_vorlage = tafel.code_blatt(tafel.CODE_LAGE), tafel.code_blatt(tafel.CODE_BODEN)
    bilder, zeiten = {n: [] for n in kameras}, {}
    for (name, kamera), versatz in zip(kameras.items(), (0.0, 0.012)):
        zeiten[name] = [int((i / 30 + versatz) * 1e9) for i in range(120)]
        for i in range(120):
            t = i / 30 + versatz
            mitte = [0.3 + 0.6 * np.sin(1.7 * t), 0.3 + 0.5 * np.sin(1.1 * t + 1), 0.9 + 0.5 * np.sin(0.9 * t)]
            getragen = blatt_im_raum(mitte, [0.2 - mitte[0], -2.0 - mitte[1], 1.0], kippen=(0.2 * np.sin(2 * t), 0.2 * np.cos(t), 0))
            stelle, dreh = BODENSTELLEN[i // 40]
            bilder[name].append(_bild(kamera, [(boden_vorlage.bild(4.0), _blattecken(boden_ecken(stelle, dreh), boden_vorlage)),
                                               (lage_vorlage.bild(4.0), _blattecken(getragen, lage_vorlage))]))
    ordner = tmp_path / "ablage" / "2026-12-17_lage"
    _aufnahme(ordner, kameras, bilder, zeiten, ort="Raum", begonnen="2026-12-17T10:05:00")
    # Schon da, als die Lage gerechnet wird: eine Aufnahme danach am selben Ort (Handys in anderer
    # Reihenfolge), eine davor und eine an einem anderen Ort
    vertauscht = {"cam01": kameras["cam02"], "cam02": kameras["cam01"]}
    andersherum = {"cam01": "Handy cam02", "cam02": "Handy cam01"}
    ablage = tmp_path / "ablage"
    _leere_aufnahme(ablage / "danach", vertauscht, ort="Raum", begonnen="2026-12-17T10:20:00", geraete=andersherum)
    _leere_aufnahme(ablage / "davor", kameras, ort="Raum", begonnen="2026-12-17T09:00:00")
    _leere_aufnahme(ablage / "woanders", kameras, ort="Buero", begonnen="2026-12-17T11:00:00")
    assert kalibrieren.main(["lage", str(ordner)]) == 0
    for name in ("davor", "woanders"):
        assert not (ablage / name / "calibration").exists()
    herkunft = json.loads((ablage / "danach" / "calibration" / "herkunft.json").read_text(encoding="utf-8"))
    assert herkunft["lage_aufnahme"] == ordner.name and herkunft["ort"] == "Raum" and not herkunft["warnungen"]
    lage_datei = tomllib.loads((ordner / "calibration" / "Calib_multicam.toml").read_text(encoding="utf-8"))
    danach = tomllib.loads((ablage / "danach" / "calibration" / "Calib_multicam.toml").read_text(encoding="utf-8"))
    assert danach["cam01"]["translation"] == lage_datei["cam02"]["translation"]      # dasselbe Handy
    assert danach["cam02"]["rotation"] == lage_datei["cam01"]["rotation"] and danach["cam01"]["name"] == "cam01"
    assert not (ordner / "calibration" / "herkunft.json").exists()                   # die Lage-Aufnahme selbst
    b = json.loads((ordner / "calibration" / "kalibrierung.json").read_text(encoding="utf-8"))
    assert b["boden"]["stellen"] == 3 and b["aufnahme"] == ordner.name
    wahr = np.linalg.norm(kameras["cam01"].ort - kameras["cam02"].ort)
    assert abs(b["abstand_m"]["cam01–cam02"] / wahr - 1) < 0.03
    for name, kamera in kameras.items():
        assert np.linalg.norm(np.array(b["kameras"][name]["ort_m"]) - kamera.ort) < 0.08, b["kameras"]
    datei = tomllib.loads((ordner / "calibration" / "Calib_multicam.toml").read_text(encoding="utf-8"))
    assert set(datei) == {"cam01", "cam02", "metadata"} and datei["cam01"]["size"] == [540.0, 960.0]


def test_lage_ohne_gemerkte_optik(tmp_path):
    kamera = Kamera([0, -2, 1.5], [0, 0, 0.5], f=700.0, groesse=(540, 960))
    ordner = tmp_path / "ablage" / "a"
    _aufnahme(ordner, {"cam01": kamera, "cam02": kamera}, {n: [_bild(kamera, [])] * 3 for n in ("cam01", "cam02")},
              {n: [0, 33_000_000, 66_000_000] for n in ("cam01", "cam02")})
    assert kalibrieren.main(["lage", str(ordner)]) == 1
    assert kalibrieren.main(["optik", str(ordner)]) == 1          # keine Tafel im Bild
    assert kalibrieren.main(["unsinn"]) == 2


# ---------------------------------------------------------------- Lage den Aufnahmen eines Orts zuordnen

def _lage_ablegen(ablage, ort, aufnahme, begonnen, kameras, fokus=0.3, versatz=0.0):
    """Legt eine Lage so ab, wie `lage_aus_aufnahme` es tut; `versatz` macht sie von anderen unterscheidbar."""
    ordner = ablage / "orte" / ort / "lagen"
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / f"{aufnahme}.json").write_text(json.dumps({
        "aufnahme": aufnahme, "begonnen": begonnen, "gerechnet": "2026-12-17T23:00:00",
        "kameras": {f"Handy {n}/0@{k.groesse[0]}x{k.groesse[1]}": {
            "name": n, "optik": asdict(k.optik()), "fokus_dioptrien": fokus,
            "R": k.R.tolist(), "t": (k.t + versatz).tolist()} for n, k in kameras.items()}}), encoding="utf-8")


def _zwei_kleine():
    kw = dict(f=700.0, groesse=(540, 960), D=(0.03, -0.05, 0.0, 0.0))
    return {"cam01": Kamera([-1.2, -1.9, 1.7], [0.3, 0.3, 0.5], **kw),
            "cam02": Kamera([1.5, -1.7, 1.8], [0.3, 0.3, 0.5], **kw)}


def test_aufnahme_bekommt_die_letzte_lage_davor(tmp_path):
    kameras, ablage, meldungen = _zwei_kleine(), tmp_path / "ablage", []
    _lage_ablegen(ablage, "Raum", "lage_frueh", "2026-12-17T10:00:00", kameras)
    _lage_ablegen(ablage, "Raum", "lage_spaet", "2026-12-17T12:00:00", kameras, versatz=1.0)
    _leere_aufnahme(ablage / "a", kameras, ort="Raum", begonnen="2026-12-17T11:00:00")
    _leere_aufnahme(ablage / "b", kameras, ort="Raum", begonnen="2026-12-17T13:00:00")
    _leere_aufnahme(ablage / "c", kameras, ort="Raum", begonnen="2026-12-17T09:00:00")
    _leere_aufnahme(ablage / "ohne", kameras, begonnen="2026-12-17T13:00:00")

    assert kalibrieren.lage_zuordnen(ablage / "a", meldungen.append)["lage_aufnahme"] == "lage_frueh"
    assert kalibrieren.main(["zuordnen", str(ablage / "b")]) == 0
    t = {n: tomllib.loads((ablage / n / "calibration" / "Calib_multicam.toml").read_text(encoding="utf-8"))
         ["cam01"]["translation"] for n in "ab"}
    assert np.allclose(t["a"], kameras["cam01"].t) and np.allclose(t["b"], kameras["cam01"].t + 1.0)
    assert kalibrieren.lage_zuordnen(ablage / "c", meldungen.append) is None      # vor der ersten Lage
    assert kalibrieren.lage_zuordnen(ablage / "ohne", meldungen.append) is None   # ohne Ort
    assert not (ablage / "c" / "calibration").exists() and not (ablage / "ohne" / "calibration").exists()
    assert any("noch keine Lage" in m for m in meldungen)
    assert kalibrieren.lage_verteilen(ablage, "Raum", meldungen.append) == ["a", "b"]


def test_zuordnen_nur_wenn_handys_und_aufloesung_passen(tmp_path):
    kameras, ablage, meldungen = _zwei_kleine(), tmp_path / "ablage", []
    _lage_ablegen(ablage, "Raum", "lage", "2026-12-17T10:00:00", kameras)
    quer = {n: Kamera(k.ort, [0.3, 0.3, 0.5], f=700.0, groesse=(960, 540)) for n, k in kameras.items()}
    _leere_aufnahme(ablage / "quer", quer, ort="Raum", begonnen="2026-12-17T11:00:00")
    _leere_aufnahme(ablage / "fremd", kameras, ort="Raum", begonnen="2026-12-17T11:00:00",
                    geraete={"cam02": "Anderes Handy"})
    _leere_aufnahme(ablage / "fokus", kameras, ort="Raum", begonnen="2026-12-17T11:00:00", fokus=0.9)
    assert kalibrieren.lage_zuordnen(ablage / "quer", meldungen.append) is None
    assert kalibrieren.lage_zuordnen(ablage / "fremd", meldungen.append) is None
    assert "Anderes Handy/0@540x960" in meldungen[-1]
    assert not (ablage / "quer" / "calibration").exists() and not (ablage / "fremd" / "calibration").exists()
    # anderer Fokus: zugeordnet, aber mit Warnung
    herkunft = kalibrieren.lage_zuordnen(ablage / "fokus", meldungen.append)
    assert len(herkunft["warnungen"]) == 2 and "Fokus 0.900" in herkunft["warnungen"][0]


# ---------------------------------------------------------------- Schritte des Kalibrierfensters

def optik_bilder(kamera, rng, anzahl=24):
    """Die Optik-Tafel in `anzahl` Lagen vor einer Kamera mit 540 × 960 (wie in test_von_der_aufnahme_bis_zur_datei)."""
    vorlage = tafel.optik_blatt().bild(4.0)
    mm = np.array([[0, 0, 0], [210, 0, 0], [210, 297, 0], [0, 297, 0]]) / 1000 - [0.105, 0.148, 0]
    bilder = []
    for _ in range(anzahl):
        strahl = np.linalg.inv(kamera.K) @ [rng.uniform(170, 370), rng.uniform(280, 680), 1]
        ecken_kamera = mm @ cv2.Rodrigues(rng.uniform(-0.5, 0.5, 3))[0].T + strahl * rng.uniform(0.3, 0.45)
        bilder.append(_bild(kamera, [(vorlage, (ecken_kamera - kamera.t) @ kamera.R)]))
    return bilder


def lage_bild(kamera, t):
    """Nur das getragene Blatt, zur Zeit t (s) nach dem Start."""
    vorlage = tafel.code_blatt(tafel.CODE_LAGE)
    mitte = [0.3 + 0.6 * np.sin(1.7 * t), 0.3 + 0.5 * np.sin(1.1 * t + 1), 0.9 + 0.5 * np.sin(0.9 * t)]
    getragen = blatt_im_raum(mitte, [0.2 - mitte[0], -2.0 - mitte[1], 1.0], kippen=(0.2 * np.sin(2 * t), 0.2 * np.cos(t), 0))
    return _bild(kamera, [(vorlage.bild(4.0), _blattecken(getragen, vorlage))])


def boden_bild(kamera, stelle):
    """Das Bodenblatt an einer der drei Stellen; `stelle` None: kein Blatt im Bild."""
    if stelle is None:
        return _bild(kamera, [])
    vorlage = tafel.code_blatt(tafel.CODE_BODEN)
    return _bild(kamera, [(vorlage.bild(4.0), _blattecken(boden_ecken(*BODENSTELLEN[stelle]), vorlage))])


def boden_folge(bilder_je_stelle=30, pause=5):
    """Je Bild die Stelle des Bodenblatts: drei Stellen nacheinander, dazwischen kurz kein Blatt."""
    return [s for stelle in range(3) for s in [stelle] * bilder_je_stelle + [None] * pause]


def optik_beim_ort(platz, kameras, fokus=0.3):
    """Legt die wahre Optik der Kameras so beim Ort ab, als wäre sie gerechnet."""
    for name, kamera in kameras.items():
        kalibrieren.optik_merken(platz, f"Handy {name}/0@{kamera.groesse[0]}x{kamera.groesse[1]}",
                                 replace(kamera.optik(), fehler_px=0.3, bilder=30, abdeckung=0.9), fokus, "optik")


def test_boden_in_eigener_aufnahme(tmp_path):
    """Wie im Kalibrierfenster: erst die Lage ohne Bodenblatt, dann der Boden für sich. Beide
    Aufnahmen sind danach gelöscht, das Ergebnis liegt beim Ort."""
    kameras, ablage = _zwei_kleine(), tmp_path / "ablage"
    platz = ablage / "orte" / "Raum"
    anfaenge = {n: f"Handy {n}/0" for n in kameras}
    gemerkt = {a: 0.3 for a in anfaenge.values()}
    leer = kalibrieren.stand(platz, anfaenge, (960, 540), gemerkt)
    assert [s.zustand for s in leer["optik"].values()] == ["offen", "offen"] and leer["lage"].zustand == "offen"
    assert kalibrieren.stand_kurz(leer) == "Optik 0 von 2 · Lage offen · Boden offen"
    optik_beim_ort(platz, kameras)

    zeiten = {n: [int((i / 30 + v) * 1e9) for i in range(120)] for n, v in zip(kameras, (0.0, 0.012))}
    bilder = {n: [lage_bild(k, z / 1e9) for z in zeiten[n]] for n, k in kameras.items()}
    _aufnahme(ablage / "kal_lage", kameras, bilder, zeiten, ort="Raum", begonnen="2026-12-20T10:00:00")
    _leere_aufnahme(ablage / "danach", kameras, ort="Raum", begonnen="2026-12-20T10:30:00")
    meldungen, staende = [], []
    kalibrieren.schritt_rechnen("lage", ablage / "kal_lage", melden=meldungen.append,
                                stand=lambda text, anteil=None: staende.append(text))
    assert not (ablage / "kal_lage").exists()                        # das Video ist weg, die Lage liegt beim Ort
    assert any(s.startswith("Blätter in den Videos suchen: cam01 Bild ") for s in staende)
    lage = kalibrieren.lagen_laden(platz)[-1]
    assert lage["aufnahme"] == "kal_lage" and lage["bericht"]["boden"]["art"] == "ohne"
    wahr = np.linalg.norm(kameras["cam01"].ort - kameras["cam02"].ort)
    assert abs(lage["bericht"]["abstand_m"]["cam01–cam02"] / wahr - 1) < 0.03 and lage["bericht"]["fehler_px"] < 1.0
    s = kalibrieren.stand(platz, anfaenge, (960, 540), gemerkt)
    assert [o.zustand for o in s["optik"].values()] == ["gut", "gut"]
    assert s["lage"].zustand == "gut" and s["lage"].text.startswith("Fehler im Bild 0.")
    assert s["boden"].zustand == "offen" and kalibrieren.stand_kurz(s) == "Optik ✓ · Lage ✓ · Boden offen"

    # Boden ohne Blatt im Bild: Fehler, die Lage bleibt, wie sie ist; die Aufnahme ist trotzdem weg
    folge = [None] * 20
    _aufnahme(ablage / "kal_leer", kameras, {n: [boden_bild(k, s_) for s_ in folge] for n, k in kameras.items()},
              {n: [int(i / 30 * 1e9) for i in range(len(folge))] for n in kameras},
              ort="Raum", begonnen="2026-12-20T10:03:00")
    with pytest.raises(kalibrieren.KalibrierFehler, match="in keinem Bild von zwei Kameras"):
        kalibrieren.schritt_rechnen("boden", ablage / "kal_leer", melden=meldungen.append)
    assert not (ablage / "kal_leer").exists() and kalibrieren.lagen_laden(platz)[-1] == lage

    folge = boden_folge()
    zeiten = {n: [int((i / 30 + v) * 1e9) for i in range(len(folge))] for n, v in zip(kameras, (0.0, 0.012))}
    _aufnahme(ablage / "kal_boden", kameras, {n: [boden_bild(k, s_) for s_ in folge] for n, k in kameras.items()},
              zeiten, ort="Raum", begonnen="2026-12-20T10:05:00")
    kalibrieren.schritt_rechnen("boden", ablage / "kal_boden", melden=meldungen.append)
    assert not (ablage / "kal_boden").exists()
    lage = kalibrieren.lagen_laden(platz)[-1]
    boden = lage["bericht"]["boden"]
    assert boden["art"] == "ebene" and boden["stellen"] == 3 and boden["aufnahme"] == "kal_boden"
    assert abs(boden["seite_mm"] / tafel.CODE_MM - 1) < 0.03
    for name, kamera in kameras.items():                             # die Welt steht jetzt auf dem Boden
        e = lage["kameras"][f"Handy {name}/0@540x960"]
        assert np.linalg.norm(-np.array(e["R"]).T @ np.array(e["t"]) - kamera.ort) < 0.08, (name, e)
    assert not [w for w in lage["bericht"]["warnungen"] if "Bodenblatt" in w]
    s = kalibrieren.stand(platz, anfaenge, (960, 540), gemerkt)
    assert s["boden"].zustand == "gut" and s["boden"].text.startswith("Ebene durch 3 Stellen")
    assert kalibrieren.stand_kurz(s) == "Optik ✓ · Lage ✓ · Boden ✓"
    # die Aufnahme, die schon da war, hat die Lage mit Boden bekommen
    danach = tomllib.loads((ablage / "danach" / "calibration" / "Calib_multicam.toml").read_text(encoding="utf-8"))
    assert np.allclose(danach["cam01"]["translation"], lage["kameras"]["Handy cam01/0@540x960"]["t"])

    # überholt: andere Auflösung, Fokus neu gemessen, Optik nach der Lage neu gerechnet, andere Kamera dabei
    assert kalibrieren.stand(platz, anfaenge, (1920, 1080), gemerkt)["optik"]["cam01"].zustand == "offen"
    neu = kalibrieren.stand(platz, anfaenge, (960, 540), {**gemerkt, "Handy cam01/0": 0.9})
    assert neu["optik"]["cam01"].zustand == "warnung" and "Fokus seither neu gemessen" in neu["optik"]["cam01"].text
    assert neu["lage"].zustand == "warnung" and "Fokus von cam01" in neu["lage"].text
    optiken = kalibrieren.optik_laden(platz)
    optiken["Handy cam02/0@540x960"]["gerechnet"] = "2099-01-01T00:00:00"
    (platz / kalibrieren.OPTIK_DATEI).write_text(json.dumps(optiken), encoding="utf-8")
    spaeter = kalibrieren.stand(platz, anfaenge, (960, 540), gemerkt)
    assert spaeter["lage"].zustand == "warnung" and "Optik von cam02 seither neu gerechnet" in spaeter["lage"].text
    assert kalibrieren.stand_kurz(spaeter) == "Optik ✓ · Lage ! (wiederholen) · Boden ✓"
    fremd = kalibrieren.stand(platz, {**anfaenge, "cam03": "Drittes Handy/0"}, (960, 540), gemerkt)
    # unsicher gerechnete Lage und ein Bodenblatt mit falschem Maß stehen als „wiederholen“ da
    datei = next((platz / kalibrieren.LAGEN_ORDNER).glob("*.json"))
    inhalt = datei.read_text(encoding="utf-8")
    zweifel = json.loads(inhalt)
    zweifel["bericht"]["unsicher"] = ["cam01–cam02: Das Blatt misst je nach Stelle 140–210 mm (Soll 168)"]
    zweifel["bericht"]["boden"]["seite_mm"] = 199.5
    datei.write_text(json.dumps(zweifel), encoding="utf-8")
    unsicher = kalibrieren.stand(platz, anfaenge, (960, 540), gemerkt)
    assert unsicher["lage"].zustand == "warnung" and "unsicher" in unsicher["lage"].text
    assert unsicher["boden"].zustand == "warnung" and "199.5 mm statt 168" in unsicher["boden"].text
    datei.write_text(inhalt, encoding="utf-8")
    assert fremd["lage"].zustand == "offen" and "ohne cam03" in fremd["lage"].text and fremd["boden"].zustand == "offen"
    allein = kalibrieren.stand(platz, {"cam01": "Handy cam01/0"}, (960, 540), gemerkt)
    assert allein["optik"]["cam01"].zustand == "gut" and "zwei Kameras" in allein["lage"].text


def test_boden_braucht_eine_lage(tmp_path):
    kameras, ablage = _zwei_kleine(), tmp_path / "ablage"
    _leere_aufnahme(ablage / "boden", kameras, ort="Raum", begonnen="2026-12-20T10:00:00")
    _leere_aufnahme(ablage / "ohne", kameras, begonnen="2026-12-20T10:00:00")
    with pytest.raises(kalibrieren.KalibrierFehler, match="noch keine Lage gerechnet"):
        kalibrieren.boden_aus_aufnahme(ablage / "boden")
    assert kalibrieren.main(["boden", str(ablage / "ohne")]) == 1
    with pytest.raises(kalibrieren.KalibrierFehler, match="keine Optik gerechnet"):
        kalibrieren.schritt_rechnen("optik", ablage / "ohne", behalten=True, melden=lambda _t: None)
    assert (ablage / "ohne" / "aufnahme.json").is_file()            # behalten: die Aufnahme bleibt


# ---------------------------------------------------------------- Suche um die letzte Fundstelle

def _blaetter_bild(kamera, t=None, stelle=None):
    """Graubild mit dem getragenen Blatt zur Zeit t (s) und dem Bodenblatt an einer Stelle; None: ohne."""
    blaetter = []
    if stelle is not None:
        vorlage = tafel.code_blatt(tafel.CODE_BODEN)
        blaetter.append((vorlage.bild(4.0), _blattecken(boden_ecken(*BODENSTELLEN[stelle]), vorlage)))
    if t is not None:
        vorlage = tafel.code_blatt(tafel.CODE_LAGE)
        mitte = [0.3 + 0.6 * np.sin(1.7 * t), 0.3 + 0.5 * np.sin(1.1 * t + 1), 0.9 + 0.5 * np.sin(0.9 * t)]
        getragen = blatt_im_raum(mitte, [0.2 - mitte[0], -2.0 - mitte[1], 1.0],
                                 kippen=(0.2 * np.sin(2 * t), 0.2 * np.cos(t), 0))
        blaetter.append((vorlage.bild(4.0), _blattecken(getragen, vorlage)))
    return cv2.cvtColor(_bild(kamera, blaetter), cv2.COLOR_BGR2GRAY)


def _beide_suchen(bilder):
    """Je Bild, was die Suche im ganzen Bild findet und was die Suche um die letzte Fundstelle findet."""
    suche = kalibrieren.CodeSuche()
    return [kalibrieren.codes_finden(b) for b in bilder], [suche.finden(b) for b in bilder], suche


def _kleine_kamera():
    return Kamera([-1.2, -1.9, 1.7], [0.3, 0.3, 0.5], f=700.0, groesse=(540, 960), D=(0.03, -0.05, 0.0, 0.0))


def test_suche_um_die_fundstelle_findet_dasselbe():
    """Ein getragenes Blatt: erst nicht im Bild, dann getragen, dann ein Sprung an eine andere Stelle
    (weiter, als das Fenster reicht), dann vier Bilder verdeckt. In jedem Bild dasselbe wie die
    Suche im ganzen Bild, aber nur selten im ganzen Bild gesucht."""
    kamera = _kleine_kamera()
    zeiten = ([None] * 3 + [i / 30 for i in range(45)] + [4.25 + i / 30 for i in range(20)]
              + [None] * 4 + [4.25 + (24 + i) / 30 for i in range(10)])
    ganz, fenster, suche = _beide_suchen([_blaetter_bild(kamera, t) for t in zeiten])
    assert sum(bool(g) for g in ganz) == 75                       # die Vorlage taugt: in jedem Bild mit Blatt erkannt
    for nr, (g, f) in enumerate(zip(ganz, fenster)):
        assert set(f) == set(g), nr
        for nummer in g:
            assert np.abs(f[nummer] - g[nummer]).max() < 0.1, (nr, nummer)
    # ganz gesucht: 3 leere Bilder, der erste Fund, der Sprung, 4 verdeckte Bilder, die Rückkehr;
    # dazu jedes VOLL_JEDES-te Bild, weil das zweite Blatt auftauchen könnte
    assert suche.bilder == len(zeiten) and suche.voll <= 10 + len(zeiten) // kalibrieren.VOLL_JEDES, suche.voll


def test_suche_findet_das_zweite_blatt_nach_kurzer_zeit():
    """Das Bodenblatt liegt, dann kommt das getragene Blatt dazu: Es fehlt höchstens VOLL_JEDES − 1
    Bilder. Das Bodenblatt ist in jedem Bild da wie bei der Suche im ganzen Bild, auch wenn es
    drei Bilder verdeckt war und wenn es an eine andere Stelle gelegt wird."""
    kamera = _kleine_kamera()
    folge = ([(None, 0)] * 20 + [(i / 30, 0) for i in range(30)] + [(1 + i / 30, None) for i in range(3)]
             + [(1.1 + i / 30, 0) for i in range(10)] + [(1.5 + i / 30, 1) for i in range(20)])
    ganz, fenster, suche = _beide_suchen([_blaetter_bild(kamera, t, stelle) for t, stelle in folge])
    lage, boden = tafel.CODE_LAGE, tafel.CODE_BODEN
    assert [boden in f for f in fenster] == [boden in g for g in ganz]
    assert sum(boden in g for g in ganz) == len(folge) - 3
    fehlt = [nr for nr, (g, f) in enumerate(zip(ganz, fenster)) if lage in g and lage not in f]
    assert sum(lage in g for g in ganz) == len(folge) - 20
    assert len(fehlt) < kalibrieren.VOLL_JEDES and all(20 <= nr < 20 + kalibrieren.VOLL_JEDES for nr in fehlt), fehlt
    for g, f in zip(ganz, fenster):
        for nummer in f:
            assert np.abs(f[nummer] - g[nummer]).max() < 0.1
    assert suche.voll < len(folge) / 3, suche.voll
