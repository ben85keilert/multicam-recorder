"""Vorlagen zum Ausdrucken für das Kalibrieren (docs/plan.md, M4a), alle auf A4.

- **Optik** (einmal je Handy): ChArUco-Tafel, 5 × 7 Felder zu 36 mm. Sie wird nah vor der Kamera
  bewegt; die vielen Ecken bestimmen Brennweite und Verzeichnung.
- **Lage** (bei jedem Aufbau): ein einziger großer Code (168 mm). Er wird durch den Raum
  getragen, alle Kameras filmen gleichzeitig. Ein Schachbrett auf A4 wäre dafür zu fein:
  künstlich erzeugte Bilder (1080 × 1920, 0,75 mm je Pixel und Meter Abstand, leichte Unschärfe)
  erkennt OpenCV 5.1 bei 38-mm-Feldern bis etwa 2 m, den einen Code bis 4–5 m (17.12.2026,
  *nur simuliert, an keinem Handy geprüft*). Pose2Sim empfiehlt für diesen Weg dasselbe
  (`Config.toml`, `[calibration.calculate.extrinsics.charuco]`: „The markers need to be large,
  but don't need to be numerous. Even one works.“).
- **Boden**: derselbe Code mit anderer Nummer. Er liegt nur auf dem Boden und legt damit
  Nullpunkt und Senkrechte fest.

Die PDF-Dateien sind von Hand geschrieben (nur Rechtecke und eine Schrift, die jeder Betrachter
mitbringt), damit die Maße genau stimmen und nichts skaliert wird. Auf jedem Blatt steht ein
Strich von 100 mm zum Nachmessen.

    uv run python -m leitstand.kern.tafel <Ordner>
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

WOERTERBUCH = cv2.aruco.DICT_4X4_50
A4_MM = (210.0, 297.0)

# Optik: ChArUco, Code = 0,75 × Feld wie bei Pose2Sim (calibration.py: marker_size = square_size * 0.75)
OPTIK_SPALTEN, OPTIK_ZEILEN, OPTIK_FELD_MM = 5, 7, 36.0
# Lage und Boden: ein Code, 6 × 6 Zellen zu 28 mm
CODE_MM = 168.0
# Nummern 40 und 41: die Optik-Tafel belegt 0–16; liegt sie mit im Bild, wird nichts verwechselt
CODE_LAGE, CODE_BODEN = 40, 41


def woerterbuch():
    return cv2.aruco.getPredefinedDictionary(WOERTERBUCH)


def optik_tafel() -> cv2.aruco.CharucoBoard:
    """Die Tafel, wie OpenCV sie beim Erkennen erwartet (Maße in Metern)."""
    return cv2.aruco.CharucoBoard((OPTIK_SPALTEN, OPTIK_ZEILEN), OPTIK_FELD_MM / 1000,
                                  OPTIK_FELD_MM * 0.75 / 1000, woerterbuch())


def code_ecken_mm() -> np.ndarray:
    """Die vier Ecken eines Codes in seinem eigenen Maß (mm), Reihenfolge wie OpenCV sie meldet:
    oben links, oben rechts, unten rechts, unten links."""
    s = CODE_MM
    return np.array([[0, 0, 0], [s, 0, 0], [s, s, 0], [0, s, 0]], dtype=np.float64)


@dataclass
class Blatt:
    """Ein A4-Blatt als Raster aus Zellen: True = schwarz."""

    name: str
    titel: str
    zellen: np.ndarray          # [Zeile, Spalte]
    zelle_mm: float
    links_mm: float             # linke obere Ecke des Rasters auf dem Blatt, von oben links
    oben_mm: float

    def bild(self, px_je_mm: float = 4.0) -> np.ndarray:
        """Das ganze Blatt als Graubild (weiß 255), zum Prüfen und für die Vorschau."""
        breite, hoehe = (int(round(a * px_je_mm)) for a in A4_MM)
        bild = np.full((hoehe, breite), 255, np.uint8)
        z = self.zelle_mm * px_je_mm
        for (zeile, spalte), schwarz in np.ndenumerate(self.zellen):
            if schwarz:
                x0 = int(round(self.links_mm * px_je_mm + spalte * z))
                y0 = int(round(self.oben_mm * px_je_mm + zeile * z))
                x1 = int(round(self.links_mm * px_je_mm + (spalte + 1) * z))
                y1 = int(round(self.oben_mm * px_je_mm + (zeile + 1) * z))
                bild[y0:y1, x0:x1] = 0
        return bild


def _code_zellen(nummer: int) -> np.ndarray:
    # mit Seitenlänge = Bits + Rand liefert OpenCV genau eine Zelle je Pixel
    return cv2.aruco.generateImageMarker(woerterbuch(), nummer, 6) == 0


def optik_blatt() -> Blatt:
    """ChArUco-Tafel aus der Geometrie von OpenCV: Codes in den weißen Feldern, der Rest schwarz."""
    tafel = optik_tafel()
    einheit = OPTIK_FELD_MM / 8                       # Feld = 8 Zellen, Code = 6, Rand = 1
    zellen = np.zeros((OPTIK_ZEILEN * 8, OPTIK_SPALTEN * 8), bool)
    mit_code = set()
    for nummer, ecken in zip(tafel.getIds().flatten(), tafel.getObjPoints()):
        spalte = int(round(float(ecken[0][0]) * 1000 / einheit))
        zeile = int(round(float(ecken[0][1]) * 1000 / einheit))
        zellen[zeile:zeile + 6, spalte:spalte + 6] = _code_zellen(int(nummer))
        mit_code.add((zeile // 8, spalte // 8))
    for zeile in range(OPTIK_ZEILEN):
        for spalte in range(OPTIK_SPALTEN):
            if (zeile, spalte) not in mit_code:
                zellen[zeile * 8:zeile * 8 + 8, spalte * 8:spalte * 8 + 8] = True
    breite = OPTIK_SPALTEN * OPTIK_FELD_MM
    return Blatt("tafel_optik",
                 f"Optik: ChArUco {OPTIK_SPALTEN} x {OPTIK_ZEILEN} Felder zu {OPTIK_FELD_MM:g} mm",
                 zellen, einheit, (A4_MM[0] - breite) / 2, 12.0)


def code_blatt(nummer: int) -> Blatt:
    art = {CODE_LAGE: "Lage (durch den Raum tragen)", CODE_BODEN: "Boden (flach hinlegen)"}
    return Blatt(f"tafel_{'lage' if nummer == CODE_LAGE else 'boden' if nummer == CODE_BODEN else nummer}",
                 f"{art.get(nummer, 'Code')}: Code {nummer}, Seite {CODE_MM:g} mm",
                 _code_zellen(nummer), CODE_MM / 6, (A4_MM[0] - CODE_MM) / 2, (A4_MM[1] - CODE_MM) / 2 - 6)


def blaetter() -> list[Blatt]:
    return [optik_blatt(), code_blatt(CODE_LAGE), code_blatt(CODE_BODEN)]


def _pdf_text(text: str) -> bytes:
    roh = text.encode("cp1252")
    return b"(" + roh.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"


def pdf(blatt: Blatt) -> bytes:
    """Ein A4-Blatt als PDF. Gezeichnet wird in mm, von unten links (PDF), Rechtecke je Zeile gebündelt."""
    mm = 72 / 25.4
    hoehe = A4_MM[1]
    z = blatt.zelle_mm
    teile = [f"{mm:.6f} 0 0 {mm:.6f} 0 0 cm", "0 g"]
    for zeile in range(blatt.zellen.shape[0]):
        spalte = 0
        while spalte < blatt.zellen.shape[1]:
            if not blatt.zellen[zeile, spalte]:
                spalte += 1
                continue
            ende = spalte
            while ende < blatt.zellen.shape[1] and blatt.zellen[zeile, ende]:
                ende += 1
            x = blatt.links_mm + spalte * z
            y = hoehe - (blatt.oben_mm + (zeile + 1) * z)
            # 0,02 mm Überlappung, damit zwischen den Zeilen keine Haarlinie bleibt
            teile.append(f"{x:.4f} {y - 0.02:.4f} {(ende - spalte) * z:.4f} {z + 0.04:.4f} re f")
            spalte = ende
    # Strich von 100 mm mit Enden, zum Nachmessen
    x0, y0 = (A4_MM[0] - 100) / 2, 19.0
    teile += ["0.3 w", f"{x0:.3f} {y0:.3f} m {x0 + 100:.3f} {y0:.3f} l S",
              f"{x0:.3f} {y0 - 2:.3f} m {x0:.3f} {y0 + 2:.3f} l S",
              f"{x0 + 100:.3f} {y0 - 2:.3f} m {x0 + 100:.3f} {y0 + 2:.3f} l S"]
    zeilen = [(25.0, 4.2, blatt.titel + " - multicam-recorder"),
              (12.5, 3.4, "Dieser Strich muss 100 mm messen. In 100 % drucken, nicht \"an Seite anpassen\"."),
              (8.0, 3.4, "Matt drucken, glatt auf festen Karton kleben, weißen Rand lassen.")]
    for y, groesse, text in zeilen:
        teile.append(b"BT /F1 %.2f Tf %.2f %.2f Td " % (groesse, 20.0, y) + _pdf_text(text) + b" Tj ET")
    inhalt = b"\n".join(t if isinstance(t, bytes) else t.encode("ascii") for t in teile)
    objekte = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.3f %.3f] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>" % (A4_MM[0] * mm, A4_MM[1] * mm),
        b"<< /Length %d >>\nstream\n" % len(inhalt) + inhalt + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    aus = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    stellen = []
    for nr, objekt in enumerate(objekte, 1):
        stellen.append(len(aus))
        aus += b"%d 0 obj\n" % nr + objekt + b"\nendobj\n"
    xref = len(aus)
    aus += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objekte) + 1)
    for stelle in stellen:
        aus += b"%010d 00000 n \n" % stelle
    aus += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objekte) + 1, xref)
    return bytes(aus)


def schreiben(ordner: Path) -> list[Path]:
    ordner = Path(ordner)
    ordner.mkdir(parents=True, exist_ok=True)
    dateien = []
    for blatt in blaetter():
        pfad = ordner / f"{blatt.name}.pdf"
        pfad.write_bytes(pdf(blatt))
        dateien.append(pfad)
    return dateien


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Aufruf: python -m leitstand.kern.tafel <Ordner>")
    for datei in schreiben(Path(sys.argv[1])):
        print(datei)
