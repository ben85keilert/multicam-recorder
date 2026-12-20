"""Hilfe beim Aufnehmen der Optik: wo die Tafel im Vorschaubild liegt und welche Teile der
Bildfläche schon abgedeckt sind.

Nur eine Hilfe am Bildschirm. Gerechnet wird die Optik nach der Aufnahme aus dem Video
(`kalibrieren.optik_aus_aufnahme`), und nur dessen Abdeckung zählt. Das Vorschaubild ist kleiner
als das Video; die Tafel wird darin seltener erkannt, die Hilfe zeigt also eher zu wenig als zu
viel. Probe mit gezeichneten Bildern (18.12.2026, Tafel 0,6 bis 1,3 m, Brennweite 1400 Pixel bei
1920 breit angenommen): bei 320 Pixel Breite höchstens 26 % der Ecken, bei 640 Pixel 94 % in
0,6 und 0,8 m, 66 % in 1 m, 16 % in 1,3 m; bei 960 Pixel 94, 100, 94 und 72 %. Darum verlangt der
Leitstand 960 Pixel. An keinem echten Vorschaubild geprüft.
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from . import kalibrieren


@dataclass
class Sicht:
    bild: np.ndarray        # BGR, wie die Kamera es als Vorschau liefert
    ecken: np.ndarray       # N × 2 Pixel in diesem Bild; leer, wenn die Tafel nicht erkannt ist

    @property
    def zaehlt(self) -> bool:
        """Genug Ecken, dass ein solches Bild in die Rechnung der Optik einginge."""
        return len(self.ecken) >= kalibrieren.MINDEST_ECKEN


def sicht(jpeg: bytes) -> Sicht | None:
    bild = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if bild is None:
        return None
    ecken, _ = kalibrieren.tafel_finden(cv2.cvtColor(bild, cv2.COLOR_BGR2GRAY))
    return Sicht(bild, ecken)


def codes(jpeg: bytes) -> set[int]:
    """Welche der Blätter für Lage und Boden im Vorschaubild zu sehen sind (ihre Nummern)."""
    bild = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_GRAYSCALE)
    return set() if bild is None else set(kalibrieren.codes_finden(bild))


class Abdeckung:
    """Zählt mit, in welchen Feldern der Bildfläche die Tafel schon lag (Raster wie `Optik.abdeckung`)."""

    def __init__(self) -> None:
        self.raster = np.zeros((6, 4), bool)
        self.bilder = 0

    def aufnehmen(self, s: Sicht) -> None:
        if s.zaehlt:
            h, b = s.bild.shape[:2]
            self.raster |= kalibrieren.felder(s.ecken, (b, h))
            self.bilder += 1

    @property
    def anteil(self) -> float:
        return float(self.raster.mean())

    def text(self, s: Sicht | None) -> str:
        if s is None or not len(s.ecken):
            jetzt = "Tafel nicht erkannt"
        elif not s.zaehlt:
            jetzt = f"Tafel: nur {len(s.ecken)} Ecken (zu weit weg, verwischt oder angeschnitten)"
        else:
            jetzt = f"Tafel erkannt, {len(s.ecken)} Ecken"
        return (f"{jetzt}  ·  abgedeckt {int(self.raster.sum())} von {self.raster.size} Feldern "
                f"({self.anteil:.0%})  ·  {self.bilder} Bilder mit Tafel")


def zeichnen(s: Sicht, raster: np.ndarray, spiegeln: bool = False) -> np.ndarray:
    """Vorschaubild mit Raster: abgedeckte Felder grün getönt, erkannte Ecken als Punkte. Gespiegelt
    bewegt sich die Tafel im Bild so, wie man sie vor der Kamera bewegt."""
    bild = s.bild.copy()
    h, b = bild.shape[:2]
    zeilen, spalten = raster.shape
    gruen = np.zeros_like(bild)
    gruen[:] = (60, 200, 60)
    for z in range(zeilen):
        for sp in range(spalten):
            if raster[z, sp]:
                y0, y1 = z * h // zeilen, (z + 1) * h // zeilen
                x0, x1 = sp * b // spalten, (sp + 1) * b // spalten
                bild[y0:y1, x0:x1] = cv2.addWeighted(bild[y0:y1, x0:x1], 0.65, gruen[y0:y1, x0:x1], 0.35, 0)
    for z in range(1, zeilen):
        cv2.line(bild, (0, z * h // zeilen), (b, z * h // zeilen), (255, 255, 255), 1)
    for sp in range(1, spalten):
        cv2.line(bild, (sp * b // spalten, 0), (sp * b // spalten, h), (255, 255, 255), 1)
    farbe = (0, 230, 255) if s.zaehlt else (0, 120, 255)
    for x, y in s.ecken:
        cv2.circle(bild, (int(round(x)), int(round(y))), max(3, b // 200), farbe, -1)
    return bild[:, ::-1].copy() if spiegeln else bild
