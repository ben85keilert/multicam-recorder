"""Kalibrieren für Pose2Sim: Optik je Handy, Lage der Kameras je Aufbau (docs/plan.md, M4a).

**Optik** (einmal je Handy, Fokus und Auflösung): Die ChArUco-Tafel (`tafel.py`) wird vor der
Kamera bewegt. Gerechnet wird wie in Pose2Sim 0.10.50 (`calibration.py`, `calibrate_intrinsics`:
`cv2.calibrateCamera` mit `CALIB_FIX_K3`), aber ohne Fenster zum Bestätigen. Das Ergebnis liegt in
der Ablage beim Ort der Aufnahme (`<Ziel>/orte/<Ort>/optik.json`, `orte.py`), nicht im Repo.

**Lage** (bei jedem Aufbau): Ein Blatt mit einem großen Code wird durch den Raum getragen, alle
Kameras filmen gleichzeitig. Pose2Sim nennt das für die Forschung empfohlen, hat es aber nicht
gebaut (`calibration.py` Zeile 914: `NotImplementedError`). Hier geht es, weil jedes Bild eine
Zeit in der Uhr des Leitstands trägt:

1. Je Kamerapaar: Ecken des Codes zur selben Zeit (die zweite Kamera wird zwischen ihren beiden
   Nachbarbildern auf die Zeit der ersten umgerechnet), daraus die gegenseitige Lage über die
   Epipolargeometrie (`cv2.findEssentialMat`, `recoverPose`), verfeinert auf den kleinsten
   Sampson-Abstand.
2. Maßstab aus der bekannten Seitenlänge des Codes.
3. Boden: das zweite Blatt liegt an mehreren Stellen flach; durch seine Ecken geht die Ebene.
   Nullpunkt ist die erste Stelle, Z zeigt nach oben (wie `object_coords_3d` in Pose2Sim).

Bei mehr als zwei Kameras werden die Paare verkettet; ein Ausgleich über alle Kameras zugleich
fehlt noch. **Stand 17.12.2026: nur an künstlichen Daten geprüft (`tests/test_kalibrieren.py`),
an keiner echten Aufnahme.**

**Zuordnen:** Eine Lage gilt für die Aufnahmen desselben Orts, die nach ihr kommen, bis zur
nächsten Lage. Sie wird je Handy abgelegt (`<Ziel>/orte/<Ort>/lagen/`), weil `cam01` nicht in jeder
Aufnahme dasselbe Handy ist. Der Leitstand ordnet beim Einsammeln zu; nach dem Rechnen einer Lage
werden die Aufnahmen nachgezogen, die schon da sind. Ob eine Kamera dazwischen verstellt wurde,
kann die Rechnung nicht wissen.

**Blätter suchen** (20.12.2026): Für Lage und Boden wird jedes Bild jeder Kamera durchsucht; das
ist der größte Teil der Rechenzeit. `CodeSuche` fängt darum um die letzte Fundstelle an und nimmt
das ganze Bild nur, wenn dort nichts ist.

**Boden für sich** (20.12.2026): Das Bodenblatt darf auch in einer eigenen Aufnahme nach der Lage
liegen (`boden_aus_aufnahme`). Die Lage der Kameras zueinander ist dann schon bekannt; aus ihr
werden die Ecken des Blatts im Raum gerechnet, und die letzte Lage des Orts bekommt Nullpunkt und
Senkrechte nachgetragen. Die Kameras dürfen dazwischen nicht bewegt werden.

**Schritte des Kalibrierfensters** (`oberflaeche/kalibrierfenster.py`): `schritt_rechnen` rechnet
Optik, Lage oder Boden aus einer kurzen Aufnahme und löscht sie danach; `stand` sagt, wie weit
ein Ort für die gewählten Kameras kalibriert ist.

    uv run python -m leitstand.kern.kalibrieren optik <Aufnahmeordner>
    uv run python -m leitstand.kern.kalibrieren lage <Aufnahmeordner>
    uv run python -m leitstand.kern.kalibrieren boden <Aufnahmeordner>
    uv run python -m leitstand.kern.kalibrieren zuordnen <Aufnahmeordner>
"""

from __future__ import annotations

import datetime as dt
import itertools
import json
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path

import cv2
import numpy as np

from . import orte, protokoll, tafel

OPTIK_DATEI = orte.OPTIK_DATEI
LAGEN_ORDNER = orte.LAGEN_ORDNER
HERKUNFT = "herkunft.json"     # in <Aufnahme>/calibration: von welcher Lage die Datei stammt
CODE_M = tafel.CODE_MM / 1000


class KalibrierFehler(Exception):
    pass


# ---------------------------------------------------------------- Erkennen

SEITE_SCHWANKT = 0.05   # Lage: so weit dürfen 16. und 84. Perzentil der gemessenen Seite des Blatts auseinander liegen
ABSTAND_SCHWANKT = 0.1  # Lage: so weit darf der Abstand zweier Kameras aus je der Hälfte der Bilder vom ganzen abweichen
RAUM_MINDESTENS_M = 0.5  # Lage: so weit muss das Blatt in mindestens zwei Richtungen getragen sein
MINDEST_ECKEN = 8       # weniger Ecken in einem Bild: zählt nicht für die Optik


def felder(ecken: np.ndarray, groesse: tuple[int, int]) -> np.ndarray:
    """In welchen Feldern der Bildfläche (Raster 4 breit × 6 hoch) Ecken liegen: 6 × 4 wahr/falsch."""
    raster = np.zeros((6, 4), bool)
    if len(ecken):
        raster[np.clip((ecken[:, 1] / groesse[1] * 6).astype(int), 0, 5),
               np.clip((ecken[:, 0] / groesse[0] * 4).astype(int), 0, 3)] = True
    return raster


def _parameter() -> cv2.aruco.DetectorParameters:
    p = cv2.aruco.DetectorParameters()
    p.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return p


def tafel_finden(grau: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Ecken der Optik-Tafel in einem Bild: (N × 2 Pixel, N Nummern)."""
    ecken, nummern, _, _ = cv2.aruco.CharucoDetector(tafel.optik_tafel(), detectorParams=_parameter()).detectBoard(grau)
    if nummern is None or len(nummern) == 0:
        return np.zeros((0, 2)), np.zeros(0, int)
    return np.asarray(ecken, np.float64).reshape(-1, 2), np.asarray(nummern).flatten().astype(int)


BLAETTER = (tafel.CODE_LAGE, tafel.CODE_BODEN)


def _code_sucher() -> cv2.aruco.ArucoDetector:
    return cv2.aruco.ArucoDetector(tafel.woerterbuch(), _parameter())


def _codes(sucher: cv2.aruco.ArucoDetector, grau: np.ndarray, versatz=(0, 0)) -> dict[int, np.ndarray]:
    gefunden, nummern, _ = sucher.detectMarkers(grau)
    if nummern is None:
        return {}
    return {int(n): np.asarray(e, np.float64).reshape(4, 2) + versatz
            for e, n in zip(gefunden, np.asarray(nummern).flatten()) if int(n) in BLAETTER}


def codes_finden(grau: np.ndarray) -> dict[int, np.ndarray]:
    """Die Blätter für Lage und Boden in einem Bild: Nummer → 4 × 2 Pixel."""
    return _codes(_code_sucher(), grau)


VOLL_JEDES = 15         # Bilder: so oft das ganze Bild, solange nicht beide Blätter gefunden sind
FENSTER_HALTEN = 15     # Bilder: so lange bleibt das Fenster eines Blatts stehen, das nicht mehr gefunden wird
FENSTER_RAND = 0.75     # Rand des Fensters um das Blatt, in Seitenlängen des Codes im Bild …
FENSTER_RAND_PX = 48    # … mindestens aber so viele Pixel


class CodeSuche:
    """Sucht die Blätter Bild für Bild eines Videos, zuerst um die letzte Fundstelle.

    Die Suche im ganzen Bild (`codes_finden`) braucht bei 1080 × 1920 rund 18 ms, die im Fenster um
    die letzte Fundstelle rund 3 ms, mit denselben Ecken (Abstand höchstens 0,03 px; gemessen am
    20.12.2026 am Laptop an `2026-12-18_175904_Optik`, Pixel 10 und Xiaomi, je 400 Bilder mit dem
    ruhig liegenden Boden-Blatt; an einem getragenen Blatt nur mit gezeichneten Bildern geprüft,
    `tests/test_kalibrieren.py`). Im ganzen Bild wird weiter gesucht,

    - wenn kein Fenster etwas findet (auch: solange noch kein Blatt gesehen wurde),
    - wenn ein Blatt aus dem vorigen Bild in seinem Fenster fehlt (zu schnell bewegt, verdeckt),
    - jedes `VOLL_JEDES`-te Bild, solange nur eines der beiden Blätter gefunden ist.

    Gegenüber der Suche in jedem ganzen Bild kann also nur ein zweites Blatt fehlen, das neu
    auftaucht oder sein Fenster verlassen hat, während das erste gefunden wird: höchstens
    `VOLL_JEDES` − 1 Bilder lang. Das Fenster eines Blatts, das nicht mehr gefunden wird, bleibt
    `FENSTER_HALTEN` Bilder stehen; so ist ein liegendes Blatt, das nur in manchen Bildern erkannt
    wird, in denselben Bildern da wie bei der Suche im ganzen Bild."""

    def __init__(self) -> None:
        self._sucher = _code_sucher()
        self._stellen: dict[int, tuple[np.ndarray, int]] = {}     # Nummer → (Ecken, Bilder seit dem Fund)
        self._seit_voll = 0
        self.bilder = 0         # so viele Bilder durchsucht …
        self.voll = 0           # … davon so viele ganz

    def _fenster(self, grau: np.ndarray, ecken: np.ndarray) -> dict[int, np.ndarray]:
        seite = float(np.linalg.norm(ecken - np.roll(ecken, -1, axis=0), axis=1).max())
        rand = max(FENSTER_RAND_PX, FENSTER_RAND * seite)
        x0, y0 = np.maximum(np.floor(ecken.min(axis=0) - rand), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(ecken.max(axis=0) + rand), [grau.shape[1], grau.shape[0]]).astype(int)
        return _codes(self._sucher, np.ascontiguousarray(grau[y0:y1, x0:x1]), (int(x0), int(y0)))

    def finden(self, grau: np.ndarray) -> dict[int, np.ndarray]:
        """Die Blätter im nächsten Bild des Videos: Nummer → 4 × 2 Pixel."""
        self.bilder += 1
        self._seit_voll += 1
        gefunden: dict[int, np.ndarray] = {}
        for nummer, (ecken, _) in self._stellen.items():
            if nummer not in gefunden:                            # sonst lag es schon im Fenster des anderen
                gefunden.update(self._fenster(grau, ecken))
        verloren = any(alter == 0 and nummer not in gefunden for nummer, (_, alter) in self._stellen.items())
        if not gefunden or verloren or (len(gefunden) < len(BLAETTER) and self._seit_voll >= VOLL_JEDES):
            gefunden.update(_codes(self._sucher, grau))
            self._seit_voll = 0
            self.voll += 1
        stellen = {nummer: (ecken, 0) for nummer, ecken in gefunden.items()}
        for nummer, (ecken, alter) in self._stellen.items():
            if nummer not in stellen and alter < FENSTER_HALTEN:
                stellen[nummer] = (ecken, alter + 1)
        self._stellen = stellen
        return gefunden


def _bilder(video: Path, jedes: int = 1):
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise KalibrierFehler(f"{video} lässt sich nicht lesen")
    nummer = 0
    try:
        while cap.grab():
            if nummer % jedes == 0:
                ok, bild = cap.retrieve()
                if ok:
                    yield nummer, cv2.cvtColor(bild, cv2.COLOR_BGR2GRAY)
            nummer += 1
    finally:
        cap.release()


# ---------------------------------------------------------------- Optik

@dataclass
class Optik:
    breite: int
    hoehe: int
    matrix: list[list[float]]
    verzeichnung: list[float]            # k1, k2, p1, p2
    fehler_px: float = 0.0
    bilder: int = 0
    abdeckung: float = 0.0               # Anteil der Bildfläche (Raster 4 × 6), in dem Ecken lagen
    abstand_m: list[float] = field(default_factory=list)   # nächste und fernste Lage der Tafel

    @property
    def K(self) -> np.ndarray:
        return np.array(self.matrix, np.float64)

    @property
    def D(self) -> np.ndarray:
        return np.array(self.verzeichnung, np.float64)

    @property
    def f(self) -> float:
        return float((self.matrix[0][0] + self.matrix[1][1]) / 2)


def _auswahl(sichten: list[tuple[np.ndarray, np.ndarray]], groesse: tuple[int, int], hoechstens: int):
    """Wählt Bilder, in denen die Tafel möglichst verschieden liegt (Ort im Bild und Größe)."""
    if len(sichten) <= hoechstens:
        return list(sichten)
    merkmal = np.array([[e[:, 0].mean() / groesse[0], e[:, 1].mean() / groesse[1],
                         np.log(e.std(axis=0).mean() + 1.0) / 3] for e, _ in sichten])
    gewaehlt = [int(np.argmax([len(n) for _, n in sichten]))]
    abstand = np.linalg.norm(merkmal - merkmal[gewaehlt[0]], axis=1)
    while len(gewaehlt) < hoechstens:
        naechste = int(np.argmax(abstand))
        gewaehlt.append(naechste)
        abstand = np.minimum(abstand, np.linalg.norm(merkmal - merkmal[naechste], axis=1))
    return [sichten[i] for i in sorted(gewaehlt)]


def optik_rechnen(sichten: list[tuple[np.ndarray, np.ndarray]], groesse: tuple[int, int],
                  hoechstens: int = 60) -> Optik:
    """Optik aus erkannten Tafel-Ecken; `sichten` = je Bild (N × 2 Pixel, N Nummern), `groesse` = (Breite, Höhe)."""
    sichten = [(e, n) for e, n in sichten if len(n) >= MINDEST_ECKEN]
    if len(sichten) < 10:
        raise KalibrierFehler(f"Tafel nur in {len(sichten)} Bildern mit mindestens {MINDEST_ECKEN} Ecken erkannt, "
                              "nötig sind 10 (besser 30)")
    sichten = _auswahl(sichten, groesse, hoechstens)
    alle = tafel.optik_tafel().getChessboardCorners()

    def rechnen(auswahl):
        obj = [alle[n].astype(np.float32) for _, n in auswahl]
        img = [e.astype(np.float32).reshape(-1, 1, 2) for e, _ in auswahl]
        rms, K, D, rvecs, tvecs = cv2.calibrateCamera(obj, img, groesse, None, None, flags=cv2.CALIB_FIX_K3)
        je_bild = []
        for o, i, r, t in zip(obj, img, rvecs, tvecs):
            p, _ = cv2.projectPoints(o, r, t, K, D)
            je_bild.append(float(np.sqrt(np.mean(np.sum((p - i) ** 2, axis=2)))))
        return rms, K, D, tvecs, np.array(je_bild)

    rms, K, D, tvecs, je_bild = rechnen(sichten)
    gut = je_bild <= 3 * np.median(je_bild)
    if not gut.all() and gut.sum() >= 10:              # einzelne verwackelte Bilder einmal aussortieren
        sichten = [s for s, g in zip(sichten, gut) if g]
        rms, K, D, tvecs, je_bild = rechnen(sichten)
    raster = np.zeros((6, 4), bool)
    for e, _ in sichten:
        raster |= felder(e, groesse)
    weite = [float(np.linalg.norm(t)) for t in tvecs]
    return Optik(groesse[0], groesse[1], K.tolist(), [float(x) for x in D.flatten()[:4]],
                 round(float(rms), 3), len(sichten), round(float(raster.mean()), 2),
                 [round(min(weite), 2), round(max(weite), 2)])


def optik_aus_video(video: Path, bilder_je_s: float = 5.0, fortschritt=None) -> Optik:
    """`fortschritt(bild, gesamt)`: wie weit das Video durchsucht ist."""
    cap = cv2.VideoCapture(str(video))
    rate = cap.get(cv2.CAP_PROP_FPS) or 30.0
    gesamt = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    cap.release()
    sichten, groesse = [], None
    for nummer, grau in _bilder(video, max(1, int(round(rate / bilder_je_s)))):
        groesse = (grau.shape[1], grau.shape[0])
        sichten.append(tafel_finden(grau))
        if fortschritt is not None:
            fortschritt(nummer + 1, gesamt)
    if groesse is None:
        raise KalibrierFehler(f"{video}: kein Bild")
    return optik_rechnen(sichten, groesse)


def optik_schluessel(geraet: str, kamera: str, breite: int, hoehe: int) -> str:
    return f"{geraet}/{kamera}@{breite}x{hoehe}"


def optik_laden(ziel: Path) -> dict[str, dict]:
    pfad = Path(ziel) / OPTIK_DATEI
    return json.loads(pfad.read_text(encoding="utf-8")) if pfad.is_file() else {}


def optik_merken(ziel: Path, schluessel: str, optik: Optik, fokus: float | None, aufnahme: str) -> None:
    alle = optik_laden(ziel)
    alle[schluessel] = {**asdict(optik), "fokus_dioptrien": fokus, "aufnahme": aufnahme,
                        "gerechnet": dt.datetime.now().isoformat(timespec="seconds")}
    Path(ziel).mkdir(parents=True, exist_ok=True)
    (Path(ziel) / OPTIK_DATEI).write_text(json.dumps(alle, ensure_ascii=False, indent=2), encoding="utf-8")


def _optik_aus_eintrag(e: dict) -> Optik:
    return Optik(**{k: e[k] for k in Optik.__dataclass_fields__ if k in e})


# ---------------------------------------------------------------- Lage

@dataclass
class Spur:
    """Was eine Kamera von den Blättern gesehen hat."""

    name: str
    zeiten_ns: np.ndarray                          # je Bild, Uhr des Leitstands
    codes: dict[int, dict[int, np.ndarray]]        # Bild → {Nummer: 4 × 2 Pixel}
    optik: Optik

    def normiert(self) -> dict[int, dict[int, np.ndarray]]:
        """Ecken ohne Verzeichnung, in Einheiten der Brennweite."""
        return {b: {n: cv2.undistortPoints(e.reshape(-1, 1, 2), self.optik.K, self.optik.D).reshape(4, 2)
                    for n, e in je.items()} for b, je in self.codes.items()}


@dataclass
class Lage:
    kameras: dict[str, tuple[np.ndarray, np.ndarray]]   # Name → (R, t): Kamera = R · Welt + t, in m
    bericht: dict


def _gleichzeitig(a: Spur, b: Spur):
    """Ecken beider Kameras zur Zeit der Bilder von `a`; `b` wird zwischen Nachbarbildern umgerechnet."""
    na, nb = a.normiert(), b.normiert()
    zb = np.asarray(b.zeiten_ns, np.int64)
    takt = float(np.median(np.diff(zb))) if len(zb) > 1 else 0.0
    pa, pb, nummern, bilder = [], [], [], []
    for bild in sorted(na):
        if bild >= len(a.zeiten_ns):
            continue
        t = int(a.zeiten_ns[bild])
        j = int(np.searchsorted(zb, t, side="right")) - 1
        if j < 0 or j + 1 >= len(zb) or zb[j + 1] - zb[j] > 1.6 * takt:
            continue
        w = (t - zb[j]) / (zb[j + 1] - zb[j])
        for nummer, ecken in na[bild].items():
            if nummer in nb.get(j, {}) and nummer in nb.get(j + 1, {}):
                pa.append(ecken)
                pb.append((1 - w) * nb[j][nummer] + w * nb[j + 1][nummer])
                nummern.append(nummer)
                bilder.append(bild)
    return np.array(pa).reshape(-1, 4, 2), np.array(pb).reshape(-1, 4, 2), np.array(nummern, int), np.array(bilder, int)


def _sampson(R: np.ndarray, t: np.ndarray, x1: np.ndarray, x2: np.ndarray) -> np.ndarray:
    E = np.array([[0, -t[2], t[1]], [t[2], 0, -t[0]], [-t[1], t[0], 0]]) @ R
    h1 = np.c_[x1, np.ones(len(x1))]
    h2 = np.c_[x2, np.ones(len(x2))]
    e1, e2 = h1 @ E.T, h2 @ E
    return np.sum(h2 * e1, axis=1) / np.sqrt(e1[:, 0] ** 2 + e1[:, 1] ** 2 + e2[:, 0] ** 2 + e2[:, 1] ** 2)


def _verfeinern(R: np.ndarray, t: np.ndarray, x1: np.ndarray, x2: np.ndarray, runden: int = 12):
    """Gauß-Newton über Drehung (3) und Richtung der Verschiebung (2), kleinster Sampson-Abstand."""
    t = t / np.linalg.norm(t)
    for _ in range(runden):
        basis = np.linalg.svd(t[None])[2][1:].T                  # 3 × 2, senkrecht auf t

        def rest(p, R=R, t=t, basis=basis):
            tn = t + basis @ p[3:]
            return _sampson(R @ cv2.Rodrigues(p[:3].reshape(3, 1))[0], tn / np.linalg.norm(tn), x1, x2)

        r0 = rest(np.zeros(5))
        J = np.stack([(rest(np.eye(5)[k] * 1e-6) - r0) / 1e-6 for k in range(5)], axis=1)
        schritt = np.linalg.lstsq(J, -r0, rcond=None)[0]
        if np.sum(rest(schritt) ** 2) >= np.sum(r0 ** 2):
            break
        tn = t + basis @ schritt[3:]
        R, t = R @ cv2.Rodrigues(schritt[:3].reshape(3, 1))[0], tn / np.linalg.norm(tn)
        if np.linalg.norm(schritt) < 1e-9:
            break
    return R, t


def _dreieck(R: np.ndarray, t: np.ndarray, x1: np.ndarray, x2: np.ndarray) -> np.ndarray:
    """Punkte im Raum (Koordinaten der ersten Kamera) aus beiden Blickstrahlen."""
    P1 = np.hstack([np.eye(3), np.zeros((3, 1))])
    P2 = np.hstack([R, t.reshape(3, 1)])
    X = cv2.triangulatePoints(P1, P2, x1.T.astype(np.float64), x2.T.astype(np.float64))
    return (X[:3] / X[3]).T


def _streuung(werte: np.ndarray) -> dict:
    return {"median": round(float(np.median(werte)), 2), "p16": round(float(np.percentile(werte, 16)), 2),
            "p84": round(float(np.percentile(werte, 84)), 2)}


# Ecken des Blatts in seiner eigenen Ebene, in der Reihenfolge der erkannten Ecken (ab oben links
# im Uhrzeigersinn), wie cv2.SOLVEPNP_IPPE_SQUARE sie verlangt
_BLATT = np.array([[-1, 1, 0], [1, 1, 0], [1, -1, 0], [-1, -1, 0]], np.float64) * CODE_M / 2


def _aus_blatt(pa: np.ndarray, pb: np.ndarray, hoechstens: int = 40):
    """Ein Anfang für die Lage von b gegen a, der nicht von der Epipolargeometrie abhängt: Jedes
    Bild des Blatts gibt für sich die Lage des Blatts vor jeder Kamera (bekannte Seitenlänge), und
    damit die Lage der Kameras zueinander. Ein einzelnes Bild ist ungenau und zweideutig (ein
    flaches Quadrat kippt nach vorn oder hinten); genommen wird der Vorschlag, zu dem alle Punkte
    am besten passen. Gibt (R, t) oder None zurück."""
    if len(pa) == 0:
        return None
    x1, x2 = pa.reshape(-1, 2), pb.reshape(-1, 2)
    jeder = max(1, len(x1) // 2000)
    x1, x2 = x1[::jeder], x2[::jeder]

    def lagen(ecken):
        try:
            _, rs, ts, _ = cv2.solvePnPGeneric(_BLATT, ecken.reshape(4, 1, 2).astype(np.float64), np.eye(3), None,
                                               flags=cv2.SOLVEPNP_IPPE_SQUARE)
        except cv2.error:
            return []
        return [(cv2.Rodrigues(r)[0], np.asarray(v, np.float64).flatten()) for r, v in zip(rs, ts)]

    beste = None
    for nr in np.unique(np.linspace(0, len(pa) - 1, min(len(pa), hoechstens)).astype(int)):
        for Ra, ta in lagen(pa[nr]):
            for Rb, tb in lagen(pb[nr]):
                R = Rb @ Ra.T
                v = tb - R @ ta
                if np.linalg.norm(v) < 1e-9:
                    continue
                wert = float(np.median(np.abs(_sampson(R, v / np.linalg.norm(v), x1, x2))))
                if beste is None or wert < beste[0]:
                    beste = (wert, R, v)
    return None if beste is None else (beste[1], beste[2])


def _paar(a: Spur, b: Spur, mindestens: int = 30, teil: tuple[int, int] | None = None) -> dict | None:
    """Lage von `b` gegen `a` (x_b = R · x_a + t, in m) und was dabei im Raum gemessen wurde.
    `teil` = (erstes, jedes): nur jedes soundsovielte gemeinsame Bild (Gegenprobe in `lage_rechnen`)."""
    pa, pb, nummern, bilder = _gleichzeitig(a, b)
    if teil is not None:
        pa, pb, nummern, bilder = (x[teil[0]::teil[1]] for x in (pa, pb, nummern, bilder))
    if len(pa) < mindestens:
        return None
    f = (a.optik.f + b.optik.f) / 2
    x1, x2 = pa.reshape(-1, 2), pb.reshape(-1, 2)
    # Zwei Anfänge, weil jeder für sich danebenliegen kann: die Epipolargeometrie (mit Zufall
    # gewählte Punkte; an künstlichen Daten kam am 20.12.2026 aus der Hälfte guter Bilder einmal
    # 0,45 m statt 2,02 m heraus, bei 0,39 px Fehler im Bild) und die Lage des Blatts vor jeder
    # Kamera (`_aus_blatt`). Beide werden verfeinert; es gilt der, zu dem alle Punkte besser passen.
    anfaenge = []
    E, maske = cv2.findEssentialMat(x1, x2, np.eye(3), method=cv2.RANSAC, prob=0.999, threshold=2.0 / f)
    if E is not None and E.shape == (3, 3):
        _, R, t, _ = cv2.recoverPose(E, x1, x2, np.eye(3), mask=maske)
        anfaenge.append((R, t.flatten()))
    if (blatt := _aus_blatt(pa, pb)) is not None:
        anfaenge.append(blatt)
    beste, grund = None, KalibrierFehler(f"{a.name}–{b.name}: keine Lage gefunden (Blatt zu wenig bewegt?)")
    for R, t in anfaenge:
        try:
            for grenze in (4.0, 3.0):                           # stimmige Punkte, zweimal neu gewählt
                stimmig = np.abs(_sampson(R, t / np.linalg.norm(t), x1, x2)) * f < grenze
                if stimmig.sum() < 4 * mindestens // 2:
                    raise KalibrierFehler(f"{a.name}–{b.name}: zu wenige stimmige Punkte ({int(stimmig.sum())})")
                R, t = _verfeinern(R, t, x1[stimmig], x2[stimmig])
        except KalibrierFehler as fehler:
            grund = fehler
            continue
        wert = float(np.median(np.abs(_sampson(R, t, x1, x2))))
        if beste is None or wert < beste[0]:
            beste = (wert, R, t)
    if beste is None:
        raise grund
    _, R, t = beste
    stimmig = (np.abs(_sampson(R, t, x1, x2)) * f < 3.0).reshape(-1, 4).all(axis=1)
    X = _dreieck(R, t, x1, x2).reshape(-1, 4, 3)
    vorn = (X[:, :, 2] > 0).all(axis=1) & ((X @ R.T + t)[:, :, 2] > 0).all(axis=1)
    gut = stimmig & vorn
    if gut.sum() < mindestens // 2:
        raise KalibrierFehler(f"{a.name}–{b.name}: nur {int(gut.sum())} brauchbare Bilder")

    def seiten(P):
        return np.linalg.norm(P - np.roll(P, -1, axis=1), axis=2)

    fuer_massstab = gut & (nummern == tafel.CODE_LAGE)
    if fuer_massstab.sum() < 10:
        fuer_massstab = gut
    massstab = CODE_M / float(np.median(seiten(X[fuer_massstab])))
    X, t = X * massstab, t * massstab
    # Fehler im Bild: Punkt zurück in beide Kameras, in Pixel der mittleren Brennweite
    za = X[..., :2] / X[..., 2:]
    Xb = X @ R.T + t
    zb = Xb[..., :2] / Xb[..., 2:]
    fehler = np.sqrt((np.sum((za - pa) ** 2, axis=2) + np.sum((zb - pb) ** 2, axis=2)) / 2)[gut] * f
    diagonalen = np.concatenate([np.linalg.norm(X[gut][:, 0] - X[gut][:, 2], axis=1),
                                 np.linalg.norm(X[gut][:, 1] - X[gut][:, 3], axis=1)])
    boden = gut & (nummern == tafel.CODE_BODEN)
    return {
        "a": a.name, "b": b.name, "R": R, "t": t, "X": X[gut], "nummern": nummern[gut], "bilder_a": bilder[gut],
        "bericht": {
            "a": a.name, "b": b.name, "bilder": int(len(pa)), "brauchbar": int(gut.sum()),
            "fehler_px": {"median": round(float(np.median(fehler)), 2),
                          "p90": round(float(np.percentile(fehler, 90)), 2)},
            "seite_mm": _streuung(seiten(X[fuer_massstab]).flatten() * 1000),
            "diagonale_mm": {**_streuung(diagonalen * 1000), "soll": round(tafel.CODE_MM * 2 ** 0.5, 2)},
            "boden_seite_mm": (_streuung(seiten(X[boden]).flatten() * 1000)
                               if boden.sum() and (fuer_massstab & ~boden).sum() >= 10 else None),
        },
    }


def _boden(X: np.ndarray, bilder: np.ndarray, kamera_orte: np.ndarray, warnungen: list[str]):
    """Welt aus dem Bodenblatt: (Rw, Nullpunkt, Bericht) mit Welt = Rw · (Punkt − Nullpunkt)."""
    stellen: list[list[np.ndarray]] = []
    for nr in np.argsort(bilder):
        mitte = X[nr].mean(axis=0)
        for s in stellen:
            if np.linalg.norm(np.mean([p.mean(axis=0) for p in s], axis=0) - mitte) < 0.04:
                s.append(X[nr])
                break
        else:
            stellen.append([X[nr]])
    ruhe = [np.median(np.array(s), axis=0) for s in stellen if len(s) >= 15]      # ≥ 0,5 s am selben Ort
    if not ruhe:
        warnungen.append("Bodenblatt nirgends ruhig von zwei Kameras gesehen: Welt = erste Kamera, "
                         "Z nach oben nur, wenn sie waagerecht steht")
        return np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]), np.zeros(3), {"art": "ohne", "stellen": 0}
    punkte = np.concatenate(ruhe)
    mitten = np.array([r.mean(axis=0) for r in ruhe])
    breit = np.linalg.svd(mitten - mitten.mean(axis=0), compute_uv=False) if len(ruhe) >= 3 else np.zeros(3)
    if len(ruhe) >= 3 and breit[1] > 0.15:
        schwer = punkte.mean(axis=0)
        normale = np.linalg.svd(punkte - schwer)[2][2]
        art = "ebene"
    else:
        schwer = ruhe[0].mean(axis=0)
        normale = np.cross(ruhe[0][1] - ruhe[0][0], ruhe[0][3] - ruhe[0][0])
        normale /= np.linalg.norm(normale)
        art = "ein_blatt"
        warnungen.append(f"Bodenblatt nur an {len(ruhe)} Stelle(n) oder in einer Linie: die Senkrechte "
                         "ist ungenau; besser drei Stellen im Dreieck, über 1 m auseinander")
    if np.mean((kamera_orte - schwer) @ normale) < 0:         # die Kameras stehen über dem Boden
        normale = -normale
    null = ruhe[0].mean(axis=0)
    null = null - ((null - schwer) @ normale) * normale
    x = ruhe[0][1] - ruhe[0][0]
    x = x - (x @ normale) * normale
    x /= np.linalg.norm(x)
    Rw = np.array([x, np.cross(normale, x), normale])
    return Rw, null, {"art": art, "stellen": len(ruhe),
                      "eben_mm": round(float(np.abs((punkte - schwer) @ normale).max()) * 1000, 1)}


def lage_rechnen(spuren: list[Spur]) -> Lage:
    """Lage aller Kameras aus dem, was sie von den Blättern gesehen haben."""
    if len(spuren) < 2:
        raise KalibrierFehler("die Lage braucht mindestens zwei Kameras")
    spuren = sorted(spuren, key=lambda s: s.name)
    je_name = {s.name: s for s in spuren}
    paare = {}
    for a, b in itertools.combinations(spuren, 2):
        p = _paar(a, b)
        if p is not None:
            paare[(a.name, b.name)] = p
    bezug = spuren[0].name
    lage = {bezug: (np.eye(3), np.zeros(3))}                  # Kamera = R · Bezug + t
    benutzt = []
    while len(lage) < len(spuren):
        frei = [(p["bericht"]["brauchbar"], k) for k, p in paare.items() if (k[0] in lage) != (k[1] in lage)]
        if not frei:
            fehlen = ", ".join(sorted(set(je_name) - set(lage)))
            raise KalibrierFehler(f"{fehlen}: mit keiner anderen Kamera genug gemeinsame Bilder des Blatts "
                                  "(nötig 30). Das Blatt dort zeigen, wo beide Kameras es sehen")
        _, (na, nb) = max(frei)
        p = paare[(na, nb)]
        if na in lage:
            Ra, ta = lage[na]
            lage[nb] = (p["R"] @ Ra, p["R"] @ ta + p["t"])
        else:
            Rb, tb = lage[nb]
            lage[na] = (p["R"].T @ Rb, p["R"].T @ (tb - p["t"]))
        benutzt.append((na, nb))
    # Punkte aller benutzten Paare im Bezug: x_bezug = Raᵀ · (x_a − ta)
    X, nummern, bilder = [], [], []
    for na, nb in benutzt:
        Ra, ta = lage[na]
        X.append((paare[(na, nb)]["X"] - ta) @ Ra)
        nummern.append(paare[(na, nb)]["nummern"])
        bilder.append(paare[(na, nb)]["bilder_a"])
    X, nummern, bilder = np.concatenate(X), np.concatenate(nummern), np.concatenate(bilder)
    orte = np.array([-R.T @ t for R, t in lage.values()])
    warnungen: list[str] = []
    auf_boden = nummern == tafel.CODE_BODEN
    Rw, null, boden = _boden(X[auf_boden], bilder[auf_boden], orte, warnungen)
    welt = {name: (R @ Rw.T, R @ null + t) for name, (R, t) in lage.items()}
    Xw = (X - null) @ Rw.T
    getragen = Xw[nummern == tafel.CODE_LAGE].reshape(-1, 3)
    for k, p in paare.items():
        if p["bericht"]["fehler_px"]["median"] > 1.5:
            warnungen.append(f"{k[0]}–{k[1]}: Fehler im Bild {p['bericht']['fehler_px']['median']} px "
                             "(gut ist unter 1): Optik prüfen, Blatt langsamer tragen")
    # Der Fehler im Bild bleibt auch bei einer falschen Lage klein, wenn das Blatt nur an einem
    # Fleck gesehen wurde (eigene Rechnung an künstlichen Daten, 20.12.2026: 0,13 m statt 0,52 m
    # bei 0,24 px). Zwei Zeichen dafür: Das Blatt misst je nach Stelle verschieden, und der Raum,
    # den es durchmessen hat, ist klein.
    unsicher: list[str] = []
    for k in benutzt:
        # Gegenprobe: dieselbe Rechnung aus jedem zweiten Bild, einmal den geraden, einmal den
        # ungeraden. Trägt die Aufnahme die Lage, kommt beide Male derselbe Abstand heraus.
        ganz, haelften = float(np.linalg.norm(paare[k]["t"])), []
        for erstes in (0, 1):
            try:
                h = _paar(je_name[k[0]], je_name[k[1]], 15, (erstes, 2))
            except KalibrierFehler:
                h = None
            haelften.append(float(np.linalg.norm(h["t"])) if h else float("nan"))
        if not all(abs(h / ganz - 1) <= ABSTAND_SCHWANKT for h in haelften):
            unsicher.append(f"{k[0]}–{k[1]}: Der Abstand kommt aus zwei Hälften der Bilder verschieden heraus ("
                            + " und ".join("nichts" if np.isnan(h) else f"{h:.2f} m" for h in haelften)
                            + f", aus allen {ganz:.2f} m)")
        seite = paare[k]["bericht"]["seite_mm"]
        if (seite["p84"] - seite["p16"]) / tafel.CODE_MM > SEITE_SCHWANKT:
            unsicher.append(f"{k[0]}–{k[1]}: Das Blatt misst je nach Stelle {seite['p16']:g}–{seite['p84']:g} mm "
                            f"(Soll {tafel.CODE_MM:g})")
    weite = sorted(float(np.ptp(getragen[:, i])) for i in range(3)) if len(getragen) else [0.0, 0.0, 0.0]
    if weite[1] < RAUM_MINDESTENS_M:
        unsicher.append("Beide Kameras haben das Blatt zugleich nur in einem kleinen Bereich gesehen ("
                        + " × ".join(f"{w:.1f}" for w in reversed(weite)) + " m)")
    if unsicher:
        warnungen.append("Die Lage ist unsicher, der Abstand der Kameras kann falsch sein: " + "; ".join(unsicher)
                         + ". Das Blatt durch den ganzen Raum tragen, nah und fern, hoch und tief, bei genug "
                         "Licht; danach den Abstand der Kameras gegen das Maßband prüfen")
    bericht = {
        "bezug": bezug,
        "kameras": {n: {"ort_m": [round(float(v), 3) for v in -R.T @ t],
                        "blick": [round(float(v), 3) for v in R.T @ np.array([0, 0, 1.0])]}
                    for n, (R, t) in welt.items()},
        "abstand_m": {f"{a}–{b}": round(float(np.linalg.norm(welt[a][0].T @ welt[a][1] - welt[b][0].T @ welt[b][1])), 3)
                      for a, b in itertools.combinations(sorted(welt), 2)},
        "paare": [p["bericht"] | {"benutzt": k in benutzt} for k, p in paare.items()],
        "boden": boden,
        "unsicher": unsicher,
        "raum_m": ({achse: [round(float(getragen[:, i].min()), 2), round(float(getragen[:, i].max()), 2)]
                    for i, achse in enumerate("xyz")} if len(getragen) else None),
        "warnungen": warnungen,
    }
    return Lage(welt, bericht)


def pose2sim_toml(kameras: dict[str, tuple[Optik, np.ndarray, np.ndarray]]) -> str:
    """Kalibrierdatei im Format von Pose2Sim (`calibration.py`, `toml_write`)."""
    teile = []
    for name, (o, R, t) in sorted(kameras.items()):
        r = cv2.Rodrigues(np.asarray(R, np.float64))[0].flatten()
        K, D = o.K, o.D
        teile.append(
            f"[{name}]\nname = \"{name}\"\nsize = [ {float(o.breite)}, {float(o.hoehe)}]\n"
            f"matrix = [ [ {K[0, 0]}, 0.0, {K[0, 2]}], [ 0.0, {K[1, 1]}, {K[1, 2]}], [ 0.0, 0.0, 1.0]]\n"
            f"distortions = [ {D[0]}, {D[1]}, {D[2]}, {D[3]}]\n"
            f"rotation = [ {r[0]}, {r[1]}, {r[2]}]\n"
            f"translation = [ {t[0]}, {t[1]}, {t[2]}]\nfisheye = false\n\n")
    return "".join(teile) + "[metadata]\nadjusted = false\nerror = 0.0\n"


# ---------------------------------------------------------------- aus einer Aufnahme

def _aufnahme(ordner: Path) -> tuple[dict, Path]:
    """Inhalt von aufnahme.json und der Ordner, in dem Optik und Lagen ihres Orts liegen."""
    ordner = Path(ordner)
    pfad = ordner / "aufnahme.json"
    if not pfad.is_file():
        raise KalibrierFehler(f"{pfad} fehlt")
    bericht = json.loads(pfad.read_text(encoding="utf-8"))
    try:
        return bericht, orte.ordner(ordner.parent, bericht.get("ort"))
    except orte.OrtFehler as f:
        raise KalibrierFehler(f"{pfad}: {f}") from f


def _am_ort(bericht: dict) -> str:
    return f" am Ort „{bericht['ort']}“" if bericht.get("ort") else ""


def _wann(bericht: dict) -> str:
    """Beginn der Aufnahme zum Ordnen; ältere Aufnahmen tragen ihn nur im Namen."""
    return bericht.get("begonnen") or bericht["aufnahme_id"]


def _bildgroesse(video: Path) -> tuple[int, int]:
    cap = cv2.VideoCapture(str(video))
    ok, bild = cap.read()
    cap.release()
    if not ok:
        raise KalibrierFehler(f"{video}: kein Bild")
    return bild.shape[1], bild.shape[0]


def _fokus_anders(fokus, damals) -> bool:
    return fokus is not None and damals is not None and abs(fokus - damals) > 0.02 * max(abs(damals), 0.1)


def _schluessel(kamera: dict, groesse: tuple[int, int]) -> str:
    e = kamera.get("einstellung", {})
    zoom = e.get("zoom")        # Weitwinkel ist eine andere Optik (wie Kamera.fokus_schluessel)
    wahl = str(e.get("kamera", "0")) + ("" if zoom in (None, 1, 1.0) else f"z{zoom:g}")
    return optik_schluessel(kamera["geraet"]["name"], wahl, *groesse)


def optik_aus_aufnahme(ordner: Path, melden=print, stand=None) -> dict[str, Optik]:
    """Rechnet für jede Kamera der Aufnahme, die die Tafel gesehen hat, die Optik und merkt sie in der Ablage.
    `stand(text, anteil)`: was gerade geschieht (wie in kern/ablauf.py)."""
    bericht, ablage = _aufnahme(ordner)
    ergebnis = {}
    for kamera in bericht["kameras"]:
        video = Path(ordner) / "roh" / f"{kamera['name']}.mp4"

        def fortschritt(bild: int, gesamt: int, name=kamera["name"]) -> None:
            if stand is not None:
                stand(f"{name}: Tafel im Video suchen, Bild {bild} von {gesamt}",
                      min(1.0, bild / gesamt) if gesamt else None)

        try:
            optik = optik_aus_video(video, fortschritt=fortschritt)
        except KalibrierFehler as f:
            melden(f"{kamera['name']} ({kamera['geraet']['name']}): {f}")
            continue
        schluessel = _schluessel(kamera, (optik.breite, optik.hoehe))
        if stand is not None:
            stand(f"{kamera['name']}: Optik merken", None)      # letzte Stelle zum Abbrechen
        optik_merken(ablage, schluessel, optik, kamera.get("einstellung", {}).get("fokus_dioptrien"),
                     bericht["aufnahme_id"])
        ergebnis[kamera["name"]] = optik
        melden(f"{kamera['name']} ({schluessel}{_am_ort(bericht)}): Brennweite {optik.f:.1f} px, Fehler {optik.fehler_px} px, "
               f"{optik.bilder} Bilder, Bildfläche zu {optik.abdeckung:.0%} abgedeckt, "
               f"Tafel in {optik.abstand_m[0]}–{optik.abstand_m[1]} m")
        if optik.abdeckung < 0.7:
            melden("   Hinweis: Die Tafel war nicht überall im Bild, vor allem die Ecken fehlen leicht.")
        if optik.fehler_px > 1.0:
            melden("   Hinweis: Fehler über 1 px (gut ist unter 0,5): langsamer bewegen, mehr Licht.")
    return ergebnis


def spur_aus_video(name: str, video: Path, zeiten_csv: Path, optik: Optik, fortschritt=None) -> Spur:
    """`fortschritt(name, bild, gesamt)`: wie weit das Video durchsucht ist."""
    zeiten = protokoll.zeiten_lesen(Path(zeiten_csv).read_text(encoding="utf-8")).zeit_ns
    codes, suche = {}, CodeSuche()
    for nummer, grau in _bilder(video):
        gefunden = suche.finden(grau)
        if gefunden:
            codes[nummer] = gefunden
        if fortschritt is not None:
            fortschritt(name, nummer + 1, len(zeiten))
    return Spur(name, np.array(zeiten, np.int64), codes, optik)


def _spuren(auftraege: list[tuple], stand=None) -> list[Spur]:
    """Sucht die Blätter in allen Videos zugleich. `auftraege`: je Kamera die Angaben für
    `spur_aus_video`; `stand(text, anteil)` nennt, wie weit die Suche ist."""
    weit: dict[str, tuple[int, int]] = {}
    sperre = threading.Lock()

    def fortschritt(name: str, bild: int, gesamt: int) -> None:
        if stand is None or (bild % 10 and bild != gesamt):
            return
        with sperre:
            weit[name] = (bild, gesamt)
            summe = sum(g for _, g in weit.values())
            anteil = min(1.0, sum(b for b, _ in weit.values()) / summe) if summe else None
            text = ", ".join(f"{n} Bild {b} von {g}" for n, (b, g) in sorted(weit.items()))
        stand("Blätter in den Videos suchen: " + text, anteil)

    with ThreadPoolExecutor(max_workers=len(auftraege)) as becken:
        return list(becken.map(lambda a: spur_aus_video(*a, fortschritt=fortschritt), auftraege))


def _kurzbericht(b: dict) -> dict:
    """Was `stand` von einer Lage zeigt; liegt mit der Lage beim Ort."""
    benutzt = [p["fehler_px"]["median"] for p in b["paare"] if p.get("benutzt")]
    return {"fehler_px": max(benutzt) if benutzt else None, "abstand_m": b["abstand_m"],
            "boden": b["boden"], "unsicher": b.get("unsicher", []), "raum_m": b.get("raum_m"),
            "warnungen": b["warnungen"]}


def lage_aus_aufnahme(ordner: Path, melden=print, stand=None) -> Lage:
    """Rechnet die Lage und schreibt `calibration/Calib_multicam.toml` und `kalibrierung.json` in die Aufnahme."""
    ordner = Path(ordner)
    bericht, ablage = _aufnahme(ordner)
    gemerkt = optik_laden(ablage)
    auftraege, hinweise, schluessel_je_kamera = [], [], {}
    for kamera in bericht["kameras"]:
        video = ordner / "roh" / f"{kamera['name']}.mp4"
        schluessel = _schluessel(kamera, _bildgroesse(video))
        if schluessel not in gemerkt:
            raise KalibrierFehler(f"keine Optik für {schluessel}{_am_ort(bericht)}: erst „optik“ mit "
                                  "diesem Handy, dieser Auflösung und Ausrichtung rechnen")
        schluessel_je_kamera[kamera["name"]] = schluessel
        fokus = kamera.get("einstellung", {}).get("fokus_dioptrien")
        damals = gemerkt[schluessel].get("fokus_dioptrien")
        if _fokus_anders(fokus, damals):
            hinweise.append(f"{kamera['name']}: Fokus {fokus:.3f}, die Optik wurde bei {damals:.3f} gemessen")
        auftraege.append((kamera["name"], video, ordner / "roh" / f"{kamera['name']}_zeiten.csv",
                          _optik_aus_eintrag(gemerkt[schluessel])))
    spuren = _spuren(auftraege, stand)
    for s in spuren:
        melden(f"{s.name}: Blatt in {len(s.codes)} von {len(s.zeiten_ns)} Bildern erkannt")
    if stand is not None:
        stand("Lage der Kameras rechnen", None)
    lage = lage_rechnen(spuren)
    if stand is not None:
        stand("Lage merken", None)      # letzte Stelle zum Abbrechen
    lage.bericht["warnungen"] += hinweise
    lage.bericht["aufnahme"] = bericht["aufnahme_id"]
    ziel = ordner / "calibration"
    ziel.mkdir(exist_ok=True)
    optiken = {s.name: s.optik for s in spuren}
    (ziel / "Calib_multicam.toml").write_text(
        pose2sim_toml({n: (optiken[n], R, t) for n, (R, t) in lage.kameras.items()}), encoding="utf-8")
    (ziel / "kalibrierung.json").write_text(json.dumps(lage.bericht, ensure_ascii=False, indent=2), encoding="utf-8")
    (ziel / HERKUNFT).unlink(missing_ok=True)          # war ihr vorher eine andere Lage zugeordnet
    if bericht.get("ort"):
        if len(set(schluessel_je_kamera.values())) < len(schluessel_je_kamera):
            melden("Zwei Kameras melden denselben Gerätenamen: Die Lage gilt nur für diese Aufnahme.")
        else:
            fokus = {k["name"]: k.get("einstellung", {}).get("fokus_dioptrien") for k in bericht["kameras"]}
            eintrag = {"aufnahme": bericht["aufnahme_id"], "begonnen": _wann(bericht),
                       "gerechnet": dt.datetime.now().isoformat(timespec="seconds"),
                       "bericht": _kurzbericht(lage.bericht),
                       "kameras": {schluessel_je_kamera[n]: {
                           "name": n, "optik": asdict(optiken[n]), "fokus_dioptrien": fokus[n],
                           "R": np.asarray(R).tolist(), "t": np.asarray(t).tolist()}
                           for n, (R, t) in lage.kameras.items()}}
            lagen = ablage / LAGEN_ORDNER
            lagen.mkdir(parents=True, exist_ok=True)
            (lagen / f"{bericht['aufnahme_id']}.json").write_text(
                json.dumps(eintrag, ensure_ascii=False, indent=2), encoding="utf-8")
            lage_verteilen(ordner.parent, bericht["ort"], melden)
    return lage


# ---------------------------------------------------------------- Boden aus einer eigenen Aufnahme

def boden_rechnen(spuren: list[Spur], kameras: dict[str, tuple[np.ndarray, np.ndarray]]):
    """Boden, wenn die Lage der Kameras schon bekannt ist (`kameras`: Name → (R, t) mit
    Kamera = R · Welt + t). Gibt (Rw, Nullpunkt, Bericht, Warnungen) zurück; die neue Welt ist
    Rw · (alte Welt − Nullpunkt)."""
    X, bilder, verworfen = [], [], 0
    for a, b in itertools.combinations(sorted(spuren, key=lambda s: s.name), 2):
        pa, pb, nummern, bild = _gleichzeitig(a, b)
        wahl = nummern == tafel.CODE_BODEN
        if not wahl.any():
            continue
        (Ra, ta), (Rb, tb) = kameras[a.name], kameras[b.name]
        R = Rb @ Ra.T                                   # x_b = R · x_a + t
        t = tb - R @ ta
        x1, x2 = pa[wahl].reshape(-1, 2), pb[wahl].reshape(-1, 2)
        f = (a.optik.f + b.optik.f) / 2
        P = _dreieck(R, t, x1, x2).reshape(-1, 4, 3)
        gut = ((np.abs(_sampson(R, t, x1, x2)) * f < 3.0).reshape(-1, 4).all(axis=1)
               & (P[:, :, 2] > 0).all(axis=1) & ((P @ R.T + t)[:, :, 2] > 0).all(axis=1))
        verworfen += int((~gut).sum())
        X.append((P[gut] - ta) @ Ra)                    # in die Welt der Lage: Raᵀ · (x_a − ta)
        bilder.append(bild[wahl][gut])
    bewegt = (f" {verworfen} Bilder passen nicht zur Lage: Wurde eine Kamera seit der Lage bewegt? "
              "Dann die Lage wiederholen." if verworfen else "")
    if not sum(len(x) for x in X):
        raise KalibrierFehler("Bodenblatt in keinem Bild von zwei Kameras zugleich gesehen." + (
            bewegt or " Näher an die Kameras legen und zur Seite treten."))
    X, bilder = np.concatenate(X), np.concatenate(bilder)
    warnungen: list[str] = []
    Rw, null, boden = _boden(X, bilder, np.array([-R.T @ t for R, t in kameras.values()]), warnungen)
    if boden["art"] == "ohne":
        raise KalibrierFehler("Bodenblatt nirgends ruhig von zwei Kameras gesehen: an jeder Stelle "
                              "3 s liegen lassen und zur Seite treten." + bewegt)
    boden["seite_mm"] = round(float(np.median(np.linalg.norm(X - np.roll(X, -1, axis=1), axis=2))) * 1000, 1)
    if abs(boden["seite_mm"] / tafel.CODE_MM - 1) > 0.05:
        warnungen.append(f"Das Bodenblatt misst {boden['seite_mm']} mm statt {tafel.CODE_MM:g}: Die Lage "
                         "passt nicht mehr (Kamera bewegt?), Lage wiederholen")
    elif verworfen > len(X):
        warnungen.append(bewegt.strip())
    return Rw, null, boden, warnungen


def boden_aus_aufnahme(ordner: Path, melden=print, stand=None) -> dict:
    """Trägt der letzten Lage des Orts den Boden nach: Nullpunkt und Senkrechte aus einer Aufnahme,
    in der das Bodenblatt an mehreren Stellen liegt. Schreibt die Lage beim Ort neu und ordnet sie
    den Aufnahmen des Orts neu zu. Gibt den Bericht zum Boden zurück."""
    ordner = Path(ordner)
    bericht, platz = _aufnahme(ordner)
    ort = bericht.get("ort")
    if not ort:
        raise KalibrierFehler("der Boden wird der Lage eines Orts nachgetragen; diese Aufnahme hat keinen Ort")
    davor = [e for e in lagen_laden(platz) if e["begonnen"] <= _wann(bericht)]
    if not davor:
        raise KalibrierFehler(f"für den Ort „{ort}“ ist noch keine Lage gerechnet: erst die Lage aufnehmen")
    lage = davor[-1]
    auftraege, posen = [], {}
    for kamera in bericht["kameras"]:
        video = ordner / "roh" / f"{kamera['name']}.mp4"
        e = lage["kameras"].get(_schluessel(kamera, _bildgroesse(video)))
        if e is None:
            melden(f"{kamera['name']} ({kamera['geraet']['name']}): war bei der Lage {lage['aufnahme']} "
                   "nicht dabei (anderes Handy, andere Auflösung oder Ausrichtung), zählt nicht für den Boden")
            continue
        auftraege.append((kamera["name"], video, ordner / "roh" / f"{kamera['name']}_zeiten.csv",
                          _optik_aus_eintrag(e["optik"])))
        posen[kamera["name"]] = (np.array(e["R"], np.float64), np.array(e["t"], np.float64))
    if len(auftraege) < 2:
        raise KalibrierFehler(f"der Boden braucht zwei Kameras, die bei der Lage {lage['aufnahme']} dabei waren")
    spuren = _spuren(auftraege, stand)
    for s in spuren:
        gesehen = sum(tafel.CODE_BODEN in je for je in s.codes.values())
        melden(f"{s.name}: Bodenblatt in {gesehen} von {len(s.zeiten_ns)} Bildern erkannt")
    if stand is not None:
        stand("Boden rechnen", None)
    Rw, null, boden, warnungen = boden_rechnen(spuren, posen)
    if stand is not None:
        stand("Boden merken", None)     # letzte Stelle zum Abbrechen
    for e in lage["kameras"].values():                  # alle Kameras der Lage, auch die hier nicht dabei waren
        R, t = np.array(e["R"], np.float64), np.array(e["t"], np.float64)
        e["R"], e["t"] = (R @ Rw.T).tolist(), (R @ null + t).tolist()
    boden = {**boden, "aufnahme": bericht["aufnahme_id"],
             "gerechnet": dt.datetime.now().isoformat(timespec="seconds")}
    kurz = lage.setdefault("bericht", {})
    kurz["boden"] = boden
    kurz["warnungen"] = [w for w in kurz.get("warnungen", []) if "Bodenblatt" not in w] + warnungen
    (platz / LAGEN_ORDNER / f"{lage['aufnahme']}.json").write_text(
        json.dumps(lage, ensure_ascii=False, indent=2), encoding="utf-8")
    eigene = ordner.parent / lage["aufnahme"] / "calibration"      # der Ordner der Lage-Aufnahme, wenn es ihn noch gibt
    if (eigene / "kalibrierung.json").is_file():
        (eigene / "Calib_multicam.toml").write_text(pose2sim_toml({
            e["name"]: (_optik_aus_eintrag(e["optik"]), np.array(e["R"]), np.array(e["t"]))
            for e in lage["kameras"].values()}), encoding="utf-8")
        alt = json.loads((eigene / "kalibrierung.json").read_text(encoding="utf-8"))
        alt["boden"] = boden
        alt["kameras"] = {e["name"]: {
            "ort_m": [round(float(v), 3) for v in -np.array(e["R"]).T @ np.array(e["t"])],
            "blick": [round(float(v), 3) for v in np.array(e["R"]).T @ np.array([0, 0, 1.0])]}
            for e in lage["kameras"].values()}
        (eigene / "kalibrierung.json").write_text(json.dumps(alt, ensure_ascii=False, indent=2), encoding="utf-8")
    melden(f"Boden: {boden['art']}, {boden['stellen']} Stellen, eben auf {boden['eben_mm']} mm, Seite des "
           f"Blatts {boden['seite_mm']} mm (Soll {tafel.CODE_MM:g}); der Lage {lage['aufnahme']} nachgetragen")
    for name, e in sorted((e["name"], e) for e in lage["kameras"].values()):
        hoehe = float((-np.array(e["R"]).T @ np.array(e["t"]))[2])
        melden(f"{name}: {hoehe:.2f} m über dem Boden")
    for w in warnungen:
        melden(f"Warnung: {w}")
    lage_verteilen(ordner.parent, ort, melden)
    return boden


# ---------------------------------------------------------------- Stand eines Orts, Schritte des Kalibrierfensters

@dataclass
class Schritt:
    zustand: str        # "gut", "warnung" (gerechnet, aber besser wiederholen) oder "offen"
    text: str


def datum_text(zeit: str | None) -> str:
    try:
        return dt.datetime.fromisoformat(zeit).strftime("%d.%m.%Y %H:%M")
    except (TypeError, ValueError):
        return "?"


def _passt(schluessel: str, anfang: str, groesse: tuple[int, int] | None) -> bool:
    """Gehört der Optik-Schlüssel `Gerät/Objektiv@BxH` zu diesem Gerät und Objektiv und, wenn
    `groesse` genannt ist, zu dieser Auflösung (hoch oder quer)?"""
    kopf, _, mass = schluessel.rpartition("@")
    if kopf != anfang:
        return False
    if groesse is None:
        return True
    try:
        return sorted(int(x) for x in mass.split("x")) == sorted(groesse)
    except ValueError:
        return False


def stand(platz: Path, kameras: dict[str, str], groesse: tuple[int, int] | None = None,
          fokus_werte: dict[str, float] | None = None) -> dict:
    """Wie weit ein Ort für diese Kameras kalibriert ist: {"optik": {Name: Schritt}, "lage": Schritt,
    "boden": Schritt}. `kameras`: Anzeigename → Gerät und Objektiv wie im Schlüssel der Optik
    (`Kamera.fokus_schluessel`); `groesse`: Auflösung, für die gefragt ist; `fokus_werte`: der
    Fokus, der jetzt für den Ort gemerkt ist (weicht er ab, ist die Optik überholt)."""
    fokus_werte = fokus_werte or {}
    optiken = optik_laden(platz)
    optik, neueste = {}, {}
    for name, anfang in kameras.items():
        treffer = sorted((e for s, e in optiken.items() if _passt(s, anfang, groesse)),
                         key=lambda e: e.get("gerechnet", ""))
        if not treffer:
            optik[name] = Schritt("offen", "offen")
            continue
        e = neueste[name] = treffer[-1]
        maengel = []
        if e["fehler_px"] > 1.0:
            maengel.append("Fehler über 1 px")
        if e["abdeckung"] < 0.7:
            maengel.append("Bildfläche unter 70 %")
        if _fokus_anders(fokus_werte.get(anfang), e.get("fokus_dioptrien")):
            maengel.append("Fokus seither neu gemessen")
        text = (f"{e['breite']} × {e['hoehe']}: Fehler {e['fehler_px']:.2f} px, Bildfläche "
                f"{e['abdeckung']:.0%}, {datum_text(e.get('gerechnet'))}")
        optik[name] = Schritt("warnung" if maengel else "gut",
                              text + (f" — {', '.join(maengel)}: wiederholen" if maengel else ""))
    lagen = lagen_laden(platz)
    nach_lage = Schritt("offen", "offen (nach der Lage)")
    if len(kameras) < 2:
        return {"optik": optik, "lage": Schritt("offen", "braucht mindestens zwei Kameras"),
                "boden": Schritt("offen", "braucht mindestens zwei Kameras")}
    if not lagen:
        return {"optik": optik, "lage": Schritt("offen", "offen"), "boden": nach_lage}
    e = lagen[-1]
    b = e.get("bericht") or {}
    dabei = {name: next((k for s, k in e["kameras"].items() if _passt(s, anfang, groesse)), None)
             for name, anfang in kameras.items()}
    fehlen = [name for name, k in dabei.items() if k is None]
    if fehlen:
        return {"optik": optik, "boden": nach_lage,
                "lage": Schritt("offen", f"offen: die letzte Lage ({datum_text(e.get('gerechnet'))}) ist ohne "
                                         f"{', '.join(fehlen)} oder in anderer Auflösung gerechnet")}
    maengel = []
    for name, k in dabei.items():
        if name in neueste and neueste[name].get("gerechnet", "") > e.get("gerechnet", ""):
            maengel.append(f"Optik von {name} seither neu gerechnet")
        if _fokus_anders(fokus_werte.get(kameras[name]), k.get("fokus_dioptrien")):
            maengel.append(f"Fokus von {name} seither neu gemessen")
    if (b.get("fehler_px") or 0) > 1.5:
        maengel.append("Fehler im Bild über 1,5 px")
    if b.get("unsicher"):
        maengel.append("unsicher (Blatt nur in einem kleinen Bereich gesehen, oder sein Maß schwankt)")
    teile = [f"Fehler im Bild {b['fehler_px']:.2f} px"] if b.get("fehler_px") is not None else []
    teile += [f"Abstand {paar} {wert:.2f} m" for paar, wert in (b.get("abstand_m") or {}).items()]
    teile.append(datum_text(e.get("gerechnet")))
    lage = Schritt("warnung" if maengel else "gut",
                   ", ".join(teile) + (f" — {', '.join(maengel)}: wiederholen" if maengel else ""))
    boden = b.get("boden") or {}
    if boden.get("seite_mm") and abs(boden["seite_mm"] / tafel.CODE_MM - 1) > 0.05:
        boden = Schritt("warnung", f"Das Bodenblatt misst {boden['seite_mm']:g} mm statt {tafel.CODE_MM:g}: Die "
                                   "Lage passt nicht (unsicher gerechnet, oder eine Kamera bewegt) — erst "
                                   "die Lage: wiederholen")
    elif boden.get("art") == "ebene":
        boden = Schritt("gut", f"Ebene durch {boden['stellen']} Stellen"
                        + (f", eben auf {boden['eben_mm']} mm" if "eben_mm" in boden else ""))
    elif boden.get("art") == "ein_blatt":
        boden = Schritt("warnung", f"nur {boden['stellen']} Stelle(n) oder in einer Linie: Die Senkrechte "
                                   "ist ungenau — drei Stellen im Dreieck: wiederholen")
    else:
        boden = Schritt("offen", "offen")
    return {"optik": optik, "lage": lage, "boden": boden}


def stand_kurz(s: dict) -> str:
    """Der Stand in einer Zeile, für das Hauptfenster."""
    zeichen = {"gut": "✓", "warnung": "! (wiederholen)", "offen": "offen"}
    zustaende = [o.zustand for o in s["optik"].values()]
    if zustaende and all(z == "gut" for z in zustaende):
        optik = "✓"
    elif zustaende and "offen" not in zustaende:
        optik = zeichen["warnung"]
    else:
        optik = f"{sum(z != 'offen' for z in zustaende)} von {len(zustaende)}"
    return f"Optik {optik} · Lage {zeichen[s['lage'].zustand]} · Boden {zeichen[s['boden'].zustand]}"


SCHRITTE = ("optik", "lage", "boden")


def schritt_rechnen(art: str, ordner: Path, behalten: bool = False, melden=print, stand=None) -> None:
    """Rechnet einen Schritt des Kalibrierfensters aus seiner kurzen Aufnahme. Das Ergebnis liegt
    danach beim Ort (Optik, Lage); die Aufnahme selbst wird gelöscht, auch wenn die Rechnung
    scheitert (`KalibrierFehler`), außer mit `behalten`."""
    ordner = Path(ordner)
    try:
        if art == "optik":
            if not optik_aus_aufnahme(ordner, melden, stand):
                raise KalibrierFehler("keine Optik gerechnet")
        elif art == "lage":
            bericht, platz = _aufnahme(ordner)
            _zeigen(lage_aus_aufnahme(ordner, melden, stand).bericht, melden)
            if not (platz / LAGEN_ORDNER / f"{bericht['aufnahme_id']}.json").is_file():
                raise KalibrierFehler("die Lage ließ sich dem Ort nicht merken (kein Ort gewählt, oder "
                                      "zwei Kameras melden denselben Gerätenamen)")
        elif art == "boden":
            boden_aus_aufnahme(ordner, melden, stand)
        else:
            raise ValueError(f"unbekannter Schritt {art!r}")
    finally:
        if not behalten:
            shutil.rmtree(ordner, ignore_errors=True)


# ---------------------------------------------------------------- Lage den Aufnahmen zuordnen

def lagen_laden(platz: Path) -> list[dict]:
    """Alle gerechneten Lagen eines Orts, die älteste zuerst."""
    ordner = Path(platz) / LAGEN_ORDNER
    if not ordner.is_dir():
        return []
    lagen = [json.loads(p.read_text(encoding="utf-8")) for p in ordner.glob("*.json")]
    return sorted(lagen, key=lambda e: e["begonnen"])


def lage_zuordnen(ordner: Path, melden=print) -> dict | None:
    """Gibt einer Aufnahme die letzte Lage ihres Orts, die vor ihr aufgenommen wurde: schreibt
    `calibration/Calib_multicam.toml` mit ihren Kameranamen und `calibration/herkunft.json`.
    None, wenn nichts zuzuordnen ist (ohne Ort, selbst die Lage-Aufnahme, keine passende Lage)."""
    ordner = Path(ordner)
    bericht, platz = _aufnahme(ordner)
    ort = bericht.get("ort")
    ziel = ordner / "calibration"
    if not ort or (ziel / "kalibrierung.json").is_file():
        return None
    davor = [e for e in lagen_laden(platz) if e["begonnen"] <= _wann(bericht)]
    if not davor:
        melden(f"Kalibrierung: für den Ort „{ort}“ ist noch keine Lage gerechnet, die vor dieser "
               "Aufnahme liegt.")
        return None
    lage = davor[-1]
    kameras, warnungen = {}, []
    for kamera in bericht["kameras"]:
        video = ordner / "roh" / f"{kamera['name']}.mp4"
        try:
            schluessel = _schluessel(kamera, _bildgroesse(video))
        except KalibrierFehler as f:
            melden(f"Kalibrierung: nicht zugeordnet ({f}).")
            return None
        e = lage["kameras"].get(schluessel)
        if e is None:
            melden(f"Kalibrierung: nicht zugeordnet. {schluessel} war bei der Lage {lage['aufnahme']} "
                   "nicht dabei (anderes Handy, andere Auflösung oder Ausrichtung).")
            return None
        fokus = kamera.get("einstellung", {}).get("fokus_dioptrien")
        if _fokus_anders(fokus, e.get("fokus_dioptrien")):
            warnungen.append(f"{kamera['name']}: Fokus {fokus:.3f}, bei der Lage {e['fokus_dioptrien']:.3f}")
        kameras[kamera["name"]] = (_optik_aus_eintrag(e["optik"]), np.array(e["R"]), np.array(e["t"]))
    if len(kameras) < 2:
        return None
    ziel.mkdir(exist_ok=True)
    (ziel / "Calib_multicam.toml").write_text(pose2sim_toml(kameras), encoding="utf-8")
    herkunft = {"ort": ort, "lage_aufnahme": lage["aufnahme"], "lage_begonnen": lage["begonnen"],
                "zugeordnet": dt.datetime.now().isoformat(timespec="seconds"), "warnungen": warnungen}
    (ziel / HERKUNFT).write_text(json.dumps(herkunft, ensure_ascii=False, indent=2), encoding="utf-8")
    melden(f"Kalibrierung: Lage aus {lage['aufnahme']} (Ort „{ort}“) zugeordnet.")
    for w in warnungen:
        melden(f"Kalibrierung, Warnung: {w}")
    return herkunft


def lage_verteilen(ablage: Path, ort: str, melden=print) -> list[str]:
    """Ordnet allen Aufnahmen des Orts in der Ablage ihre Lage (neu) zu; gibt die Namen der versorgten zurück."""
    versorgt = []
    for pfad in sorted(Path(ablage).glob("*/aufnahme.json")):
        try:
            if json.loads(pfad.read_text(encoding="utf-8")).get("ort") != ort:
                continue
            if lage_zuordnen(pfad.parent, melden=lambda _t: None):
                versorgt.append(pfad.parent.name)
        except (KalibrierFehler, ValueError, KeyError) as f:
            melden(f"{pfad.parent.name}: nicht zugeordnet ({f})")
    if versorgt:
        melden(f"Lage zugeordnet: {', '.join(versorgt)}")
    return versorgt


def _zeigen(b: dict, melden=print) -> None:
    for name, k in b["kameras"].items():
        melden(f"{name}: Ort {k['ort_m']} m, Blick {k['blick']}")
    for name, wert in b["abstand_m"].items():
        melden(f"Abstand {name}: {wert} m")
    for p in b["paare"]:
        melden(f"{p['a']}–{p['b']}: {p['brauchbar']} von {p['bilder']} Bildern, Fehler im Bild "
               f"{p['fehler_px']['median']} px (90 % unter {p['fehler_px']['p90']}), Seite des Codes "
               f"{p['seite_mm']['p16']}–{p['seite_mm']['p84']} mm (Soll {tafel.CODE_MM:g}), Diagonale "
               f"{p['diagonale_mm']['median']} mm (Soll {p['diagonale_mm']['soll']})"
               + (f", Bodenblatt {p['boden_seite_mm']['median']} mm" if p["boden_seite_mm"] else ""))
    melden(f"Boden: {b['boden']}")
    melden(f"Vom Blatt durchmessener Raum (m): {b['raum_m']}")
    for w in b["warnungen"]:
        melden(f"Warnung: {w}")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] not in ("optik", "lage", "boden", "zuordnen"):
        print("Aufruf: python -m leitstand.kern.kalibrieren optik|lage|boden|zuordnen <Aufnahmeordner>", file=sys.stderr)
        return 2
    try:
        if argv[0] == "optik":
            if not optik_aus_aufnahme(Path(argv[1])):
                return 1
        elif argv[0] == "zuordnen":
            if not lage_zuordnen(Path(argv[1])):
                return 1
        elif argv[0] == "boden":
            boden_aus_aufnahme(Path(argv[1]))
        else:
            _zeigen(lage_aus_aufnahme(Path(argv[1])).bericht)
    except KalibrierFehler as f:
        print(f"Fehler: {f}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
