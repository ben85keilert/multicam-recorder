"""Webcams am Rechner (OpenCV) und eine Testbild-Quelle für Prüfungen ohne Kamera.

Zeit je Bild: unter Linux liefert V4L2 die Zeit des Treibers in CLOCK_MONOTONIC
(`CAP_PROP_POS_MSEC`), also in der Uhr des Leitstands (`time.monotonic_ns`). Geprüft am
14.12.2026 an der Laptop-Kamera: Abstand der Werte 32,1 ms im Median, erster Wert passend zur
Uhr (docs/plan.md, „Webcam-Probe“). Ist der Wert nicht plausibel (andere Systeme),
gilt die Zeit des Lesens.
"""

from __future__ import annotations

import abc
import platform
import queue
import shutil
import threading
import time
from pathlib import Path

import cv2
import numpy as np

from . import protokoll, uhr
from .geraete import Einstellung, Ergebnis, Kamera

# --------------------------------------------------------------------------- Quellen


class Bildquelle(abc.ABC):
    @abc.abstractmethod
    def oeffnen(self, breite: int, hoehe: int, bildrate: int) -> dict: ...

    @abc.abstractmethod
    def lesen(self) -> tuple[np.ndarray | None, int]:
        """(Bild BGR, Zeit in ns, Uhr des Leitstands); Bild None, wenn nichts kam."""

    def festlegen(self, fokus: str, belichtung: str) -> dict:
        return {"fokus": "unbekannt", "belichtung": "unbekannt"}

    @abc.abstractmethod
    def schliessen(self) -> None: ...


def _backend() -> int:
    system = platform.system()
    if system == "Linux":
        return cv2.CAP_V4L2
    if system == "Windows":
        return cv2.CAP_MSMF
    return cv2.CAP_ANY


class OpenCVQuelle(Bildquelle):
    def __init__(self, index: int):
        self.index = index
        self.cap: cv2.VideoCapture | None = None
        self._treiberzeit = platform.system() == "Linux"

    def oeffnen(self, breite: int, hoehe: int, bildrate: int) -> dict:
        self.cap = cv2.VideoCapture(self.index, _backend())
        if not self.cap.isOpened():
            raise RuntimeError(f"Webcam {self.index} lässt sich nicht öffnen")
        # MJPEG: YUYV in 720p/1080p ist für USB 2.0 zu viel (simulation-research,
        # mocap/mehrkamera/README.md, „Last“)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter.fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, breite)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, hoehe)
        self.cap.set(cv2.CAP_PROP_FPS, bildrate)
        return {"breite": int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "hoehe": int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "bildrate_angabe": self.cap.get(cv2.CAP_PROP_FPS)}

    def lesen(self) -> tuple[np.ndarray | None, int]:
        assert self.cap is not None
        if not self.cap.grab():
            return None, uhr.jetzt_ns()
        jetzt = uhr.jetzt_ns()
        zeit = jetzt
        if self._treiberzeit:
            ms = self.cap.get(cv2.CAP_PROP_POS_MSEC)
            treiber = int(ms * 1e6)
            if 0 < jetzt - treiber < 1_000_000_000:
                zeit = treiber
        ok, bild = self.cap.retrieve()
        return (bild if ok else None), zeit

    def festlegen(self, fokus: str, belichtung: str) -> dict:
        """Belichtung, Weißabgleich und (falls vorhanden) Fokus auf den gemessenen Wert sperren.

        Werte für V4L2: AUTO_EXPOSURE 1 = manuell, 3 = automatisch (an der Laptop-Kamera am
        14.12.2026 so angenommen). Unter Windows (MSMF) sind die Werte andere: *ungeprüft*.
        """
        assert self.cap is not None
        cap, ergebnis = self.cap, {}
        if belichtung == "messen_dann_fest":
            for _ in range(15):  # Automatik ein halbe Sekunde arbeiten lassen
                cap.grab()
        wert = cap.get(cv2.CAP_PROP_EXPOSURE)
        if cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1) and cap.set(cv2.CAP_PROP_EXPOSURE, wert):
            ergebnis["belichtung"] = "fest"
            ergebnis["belichtung_wert"] = cap.get(cv2.CAP_PROP_EXPOSURE)
        else:
            ergebnis["belichtung"] = "nicht sperrbar"
        wb = cap.get(cv2.CAP_PROP_WB_TEMPERATURE)
        if cap.set(cv2.CAP_PROP_AUTO_WB, 0) and wb > 0 and cap.set(cv2.CAP_PROP_WB_TEMPERATURE, wb):
            ergebnis["weissabgleich"] = "fest"
            ergebnis["weissabgleich_k"] = cap.get(cv2.CAP_PROP_WB_TEMPERATURE)
        else:
            ergebnis["weissabgleich"] = "nicht sperrbar"
        if cap.get(cv2.CAP_PROP_AUTOFOCUS) < 0:
            ergebnis["fokus"] = "kein Autofokus"
        elif cap.set(cv2.CAP_PROP_AUTOFOCUS, 0):
            ergebnis["fokus"] = "fest"
        else:
            ergebnis["fokus"] = "nicht sperrbar"
        return ergebnis

    def schliessen(self) -> None:
        if self.cap is not None:
            try:  # Automatik zurück, damit andere Programme die Kamera wie gewohnt vorfinden
                self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 3)
                self.cap.set(cv2.CAP_PROP_AUTO_WB, 1)
            finally:
                self.cap.release()
                self.cap = None


class TestbildQuelle(Bildquelle):
    """Erzeugt Bilder im Takt, mit Bildnummer und wanderndem Balken; für Tests ohne Kamera.

    `bildrate_ist` darf von der angefragten abweichen (wie die Laptop-Kamera: 31,15 statt 30),
    `fehlende` sind Bildnummern, die übersprungen werden (verlorene Bilder).
    """

    __test__ = False  # für pytest: keine Testklasse

    def __init__(self, bildrate_ist: float | None = None, fehlende: set[int] | None = None):
        self.bildrate_ist = bildrate_ist
        self.fehlende = fehlende or set()
        self._n = 0
        self._t0 = 0
        self._groesse = (320, 240)

    def oeffnen(self, breite: int, hoehe: int, bildrate: int) -> dict:
        self._groesse = (breite, hoehe)
        self.bildrate_ist = self.bildrate_ist or float(bildrate)
        self._t0 = uhr.jetzt_ns()
        self._n = 0
        return {"breite": breite, "hoehe": hoehe, "bildrate_angabe": float(bildrate)}

    def lesen(self) -> tuple[np.ndarray | None, int]:
        abstand = 1e9 / self.bildrate_ist
        while self._n in self.fehlende:
            self._n += 1
        zeit = self._t0 + int(self._n * abstand)
        warten = (zeit - uhr.jetzt_ns()) / 1e9
        if warten > 0:
            time.sleep(warten)
        b, h = self._groesse
        bild = np.full((h, b, 3), 40, np.uint8)
        x = int((self._n * 7) % b)
        bild[:, x:x + 4] = (0, 200, 255)
        cv2.putText(bild, str(self._n), (10, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 1.0,
                    (255, 255, 255), 2)
        self._n += 1
        return bild, zeit

    def festlegen(self, fokus: str, belichtung: str) -> dict:
        return {"fokus": "fest", "belichtung": "fest", "weissabgleich": "fest"}

    def schliessen(self) -> None:
        pass


def webcams_finden() -> list[tuple[int, str]]:
    """(Index, Name) der Webcams. Linux: aus /sys ohne die Kamera einzuschalten."""
    if platform.system() == "Linux":
        gefunden = []
        for knoten in sorted(Path("/sys/class/video4linux").glob("video*"),
                             key=lambda p: int(p.name[5:])):
            try:
                if (knoten / "index").read_text().strip() != "0":
                    continue  # Metadaten-Knoten derselben Kamera
                name = (knoten / "name").read_text().strip()
            except OSError:
                continue
            gefunden.append((int(knoten.name[5:]), name))
        return gefunden
    gefunden = []
    for index in range(5):  # Windows: Probieren; *ungeprüft*, wie lange das dauert
        cap = cv2.VideoCapture(index, _backend())
        if cap.isOpened():
            gefunden.append((index, f"Webcam {index}"))
        cap.release()
    return gefunden


# --------------------------------------------------------------------------- Kamera


class WebcamKamera(Kamera):
    """Liest dauernd (Vorschau); zwischen Start und Stopp gehen die Bilder in eine Datei."""

    art = "webcam"

    def __init__(self, quelle: Bildquelle, name: str, arbeitsordner: Path, schluessel: str):
        super().__init__(name)
        self.quelle = quelle
        self.arbeitsordner = Path(arbeitsordner)
        self._schluessel = schluessel
        self._sperre = threading.Lock()
        self._letztes: np.ndarray | None = None
        self._lauf: threading.Thread | None = None
        self._halt = threading.Event()
        self._start_ns: int | None = None
        self._stop_ns: int | None = None
        self._aufnahme_id: str | None = None
        self._schlange: queue.Queue | None = None
        self._schreiber: threading.Thread | None = None
        self._zeiten: list[int] = []
        self._bildrate_gemessen: float | None = None
        self._fehler: str | None = None

    @classmethod
    def opencv(cls, index: int, name: str, arbeitsordner: Path) -> WebcamKamera:
        return cls(OpenCVQuelle(index), name, arbeitsordner, f"webcam:{index}")

    def schluessel(self) -> str:
        return self._schluessel

    def beschreibung(self) -> dict:
        return {"art": self.art, "name": self.name, "schluessel": self._schluessel,
                "system": platform.system()}

    # -- Lesen

    def _schleife(self) -> None:
        while not self._halt.is_set():
            bild, zeit = self.quelle.lesen()
            if bild is None:
                time.sleep(0.01)
                continue
            with self._sperre:
                self._letztes = bild
                start, stop, schlange = self._start_ns, self._stop_ns, self._schlange
            if schlange is not None and start is not None and zeit >= start and (
                    stop is None or zeit < stop):
                schlange.put((bild, zeit))

    def _lesen_starten(self) -> None:
        if self._lauf is None:
            self._halt.clear()
            self._lauf = threading.Thread(target=self._schleife, name=f"lesen-{self.name}",
                                          daemon=True)
            self._lauf.start()

    def _lesen_halten(self) -> None:
        if self._lauf is not None:
            self._halt.set()
            self._lauf.join(timeout=3)
            self._lauf = None

    def vorschau_in_aufnahme(self) -> bool:
        return True

    def einstellen(self, e: Einstellung) -> dict:
        self._vorschau_breite = max(160, min(e.vorschau_breite, e.breite))
        self._lesen_halten()
        self.quelle.schliessen()
        ist = self.quelle.oeffnen(e.breite, e.hoehe, e.bildrate)
        ist.update(self.quelle.festlegen(e.fokus, e.belichtung))
        # Tatsächliche Bildrate messen: Laptop-Kameras liefern nicht immer, was sie angeben
        zeiten = []
        for _ in range(int(e.bildrate) + 1):
            bild, zeit = self.quelle.lesen()
            if bild is not None:
                zeiten.append(zeit)
                self._letztes = bild
        if len(zeiten) < 3:
            raise RuntimeError(f"{self.name}: keine Bilder")
        # Mittel, nicht Median: Die Laptop-Kamera liefert ungleiche Abstände (Median 32,0 ms,
        # Mittel 33,3 ms; Probe 14.12.2026 in docs/plan.md). Der Median ergäbe 31,2 statt 30.
        self._bildrate_gemessen = float((len(zeiten) - 1) * 1e9 / (zeiten[-1] - zeiten[0]))
        ist["bildrate"] = round(self._bildrate_gemessen, 3)
        ist["bildrate_gewuenscht"] = e.bildrate
        self.einstellung_ist = ist
        self._lesen_starten()
        return ist

    # -- Aufnahme

    def _schreiben(self, pfad: Path, groesse: tuple[int, int], bildrate: float,
                   schlange: queue.Queue) -> None:
        schreiber = cv2.VideoWriter(str(pfad), cv2.VideoWriter.fourcc(*"mp4v"), bildrate, groesse)
        try:
            if not schreiber.isOpened():
                self._fehler = f"{self.name}: Video lässt sich nicht schreiben ({pfad})"
                return
            while True:
                eintrag = schlange.get()
                if eintrag is None:
                    break
                bild, zeit = eintrag
                if (bild.shape[1], bild.shape[0]) != groesse:
                    bild = cv2.resize(bild, groesse)
                schreiber.write(bild)
                self._zeiten.append(zeit)
        finally:
            schreiber.release()

    def starten(self, aufnahme_id: str, start_ns: int) -> None:
        protokoll.aufnahme_id_pruefen(aufnahme_id)
        if self._bildrate_gemessen is None:
            raise RuntimeError(f"{self.name}: erst einstellen")
        self.arbeitsordner.mkdir(parents=True, exist_ok=True)
        pfad = self._arbeitsvideo(aufnahme_id)
        groesse = (int(self.einstellung_ist["breite"]), int(self.einstellung_ist["hoehe"]))
        self._zeiten = []
        self._fehler = None
        schlange: queue.Queue = queue.Queue(maxsize=600)
        self._schreiber = threading.Thread(
            target=self._schreiben, args=(pfad, groesse, self._bildrate_gemessen, schlange),
            name=f"schreiben-{self.name}", daemon=True)
        self._schreiber.start()
        with self._sperre:
            self._aufnahme_id = aufnahme_id
            self._stop_ns = None
            self._start_ns = start_ns
            self._schlange = schlange
        self._lesen_starten()

    def stoppen(self, aufnahme_id: str) -> None:
        with self._sperre:
            if self._aufnahme_id != aufnahme_id or self._schlange is None:
                raise RuntimeError(f"{self.name}: keine Aufnahme {aufnahme_id}")
            self._stop_ns = uhr.jetzt_ns()
            schlange = self._schlange
            self._schlange = None
            self._start_ns = None
        schlange.put(None)
        if self._schreiber is not None:
            self._schreiber.join(timeout=60)
            self._schreiber = None

    def _arbeitsvideo(self, aufnahme_id: str) -> Path:
        return self.arbeitsordner / f"{aufnahme_id}_{self._schluessel.replace(':', '_')}.mp4"

    def vorschau_jpeg(self) -> bytes | None:
        with self._sperre:
            bild = self._letztes
        if bild is None:
            return None
        h, b = bild.shape[:2]
        breite = min(b, getattr(self, "_vorschau_breite", 320))
        klein = cv2.resize(bild, (breite, max(1, int(breite * h / b))))
        ok, daten = cv2.imencode(".jpg", klein, [cv2.IMWRITE_JPEG_QUALITY, 70])
        return daten.tobytes() if ok else None

    def aufraeumen(self, aufnahme_id: str) -> None:
        self._arbeitsvideo(aufnahme_id).unlink(missing_ok=True)     # liegt nur noch da, wenn nicht eingesammelt

    def einsammeln(self, aufnahme_id: str, ziel_video: Path, fortschritt=None) -> Ergebnis:
        if self._fehler:
            raise RuntimeError(self._fehler)
        quelle = self._arbeitsvideo(aufnahme_id)
        ziel_video = Path(ziel_video)
        shutil.move(quelle, ziel_video)
        warnungen = []
        if not self._zeiten:
            warnungen.append("keine Bilder in der Aufnahme")
        return Ergebnis(video=ziel_video, zeiten_ns=list(self._zeiten),
                        einstellung=self.einstellung_ist,
                        uhr={"art": "Uhr des Leitstands"}, warnungen=warnungen)

    def schliessen(self) -> None:
        """Gibt die Kamera frei (Leitstand: abgewählt oder Fenster zu). Danach erst wieder einstellen:
        Ohne das nähme `starten` aus einer geschlossenen Quelle auf, also nichts."""
        self._lesen_halten()
        self.quelle.schliessen()
        with self._sperre:
            self._letztes = None
        self._bildrate_gemessen = None
