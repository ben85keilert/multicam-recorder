"""Alle Kameras auf ein gemeinsames Bildraster bringen (Ordner `videos/` für Pose2Sim).

Raster: Beginn = spätestes erstes Bild aller Kameras, Ende = frühestes letztes Bild, Takt =
Ziel-Bildrate. Je Rasterpunkt nimmt jede Kamera ihr zeitlich nächstes Bild. So haben alle
Videos dieselbe Bildzahl und feste Bildrate, wie Pose2Sim sie verlangt (simulation-research,
`mocap/mehrkamera/anforderungen.md`, Abschnitt 6: „Eine gemeinsame, feste Bildrate“,
„Restversatz ≤ ½ Bild“). Der Rest je Bild ist höchstens ein halber Abstand der Kamera selbst
plus die Unsicherheit der Uhr; er steht im Bericht. Ein Bild, das zweimal genommen wird, weil
daneben eines fehlt, wird gezählt.
"""

from __future__ import annotations

import bisect
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

import cv2


@dataclass
class Plan:
    beginn_ns: int
    bilder: int
    bildrate: float
    auswahl: dict[str, list[int]]          # Kamera → Bildnummer je Rasterpunkt
    rest_max_ms: dict[str, float]          # größter Abstand Rasterpunkt ↔ gewähltes Bild
    doppelt: dict[str, int]                # Bilder, die mehr als einmal genommen werden

    def als_dict(self) -> dict:
        d = asdict(self)
        d.pop("auswahl")
        return d


def planen(zeiten: dict[str, list[int]], bildrate: float) -> Plan:
    if not zeiten or any(len(z) < 2 for z in zeiten.values()):
        raise ValueError("jede Kamera braucht mindestens zwei Bilder")
    beginn = max(z[0] for z in zeiten.values())
    ende = min(z[-1] for z in zeiten.values())
    if ende <= beginn:
        raise ValueError("die Aufnahmen überlappen sich nicht")
    takt = 1e9 / bildrate
    bilder = int((ende - beginn) // takt) + 1
    auswahl, rest, doppelt = {}, {}, {}
    for name, z in zeiten.items():
        wahl, groesster = [], 0.0
        for k in range(bilder):
            t = beginn + k * takt
            i = bisect.bisect_left(z, t)
            if i == len(z) or (i > 0 and t - z[i - 1] <= z[i] - t):
                i -= 1
            wahl.append(i)
            groesster = max(groesster, abs(z[i] - t))
        auswahl[name] = wahl
        rest[name] = round(groesster / 1e6, 3)
        doppelt[name] = len(wahl) - len(set(wahl))
    return Plan(beginn, bilder, bildrate, auswahl, rest, doppelt)


def _encoder() -> list[str]:
    lauf = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True)
    if " libx264 " in lauf.stdout:
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"]
    return ["-c:v", "mpeg4", "-q:v", "2"]


def schreiben(quelle: Path, ziel: Path, auswahl: list[int], bildrate: float,
              fortschritt=None) -> int:
    """Liest `quelle` einmal von vorn und schreibt die gewählten Bilder (auch doppelte) nach `ziel`.
    `fortschritt(geschrieben, gesamt)` wird je Bild gerufen."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg fehlt")
    cap = cv2.VideoCapture(str(quelle))
    if not cap.isOpened():
        raise RuntimeError(f"{quelle} lässt sich nicht lesen")
    # Größe aus dem ersten Bild: Handy-Videos tragen eine Drehung in den Metadaten, die OpenCV beim
    # Lesen anwendet; das Ergebnis ist dann hochkant ohne Drehung (tests/test_zuschnitt.py, an einem
    # erzeugten Video mit -display_rotation 90; an echten Handy-Videos *ungeprüft*).
    ok, bild = cap.read()
    if not ok:
        cap.release()
        raise RuntimeError(f"{quelle}: kein Bild")
    hoehe, breite = bild.shape[:2]
    befehl = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
              "-s", f"{breite}x{hoehe}", "-framerate", f"{bildrate:g}", "-i", "-",
              *_encoder(), "-an", str(ziel)]
    prozess = subprocess.Popen(befehl, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    geschrieben, nummer = 0, 0
    try:
        for gesucht in auswahl:
            while nummer < gesucht:
                ok, neu = cap.read()
                if not ok:
                    raise RuntimeError(f"{quelle}: Bild {nummer + 1} fehlt im Video")
                nummer, bild = nummer + 1, neu
            prozess.stdin.write(bild.tobytes())
            geschrieben += 1
            if fortschritt:
                fortschritt(geschrieben, len(auswahl))
    finally:
        cap.release()
        prozess.stdin.close()
        fehler = prozess.stderr.read().decode("utf-8", "replace")
        if prozess.wait() != 0:
            raise RuntimeError(f"ffmpeg: {fehler.strip()}")
    return geschrieben
