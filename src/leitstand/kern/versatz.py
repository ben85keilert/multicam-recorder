"""Prüfen, ob die zugeschnittenen Videos wirklich gleichzeitig sind (Prüfliste Punkt 8).

Je Video die Bewegung von Bild zu Bild (mittlerer Betrag der Differenz, verkleinert, grau). Ein
Klatschen oder ein fallender Arm gibt in allen Kameras eine Spitze. Der Versatz zwischen zwei
Kameras ist die Verschiebung, bei der die beiden Verläufe am besten übereinanderliegen
(normierte Kreuzkorrelation), mit Parabel auf Bruchteile eines Bildes verfeinert. Erwartet:
0 Bilder, wenn Uhrenabgleich und Zuschnitt stimmen.

    uv run python -m leitstand.kern.versatz ~/Videos/multicam-recorder/<aufnahme>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def bewegung(video: Path, breite: int = 160) -> np.ndarray:
    cap = cv2.VideoCapture(str(video))
    vorher, werte = None, []
    while True:
        ok, bild = cap.read()
        if not ok:
            break
        h, b = bild.shape[:2]
        grau = cv2.cvtColor(cv2.resize(bild, (breite, max(1, int(breite * h / b)))),
                            cv2.COLOR_BGR2GRAY).astype(np.float32)
        if vorher is not None:
            werte.append(float(np.mean(np.abs(grau - vorher))))
        vorher = grau
    cap.release()
    return np.asarray(werte)


def versatz(a: np.ndarray, b: np.ndarray, hoechstens: int = 15) -> tuple[float, float]:
    """(Versatz in Bildern, Korrelation): positiv heißt, b zeigt dasselbe später als a."""
    n = min(len(a), len(b))
    a = (a[:n] - a[:n].mean()) / (a[:n].std() or 1)
    b = (b[:n] - b[:n].mean()) / (b[:n].std() or 1)
    verschiebungen = range(-hoechstens, hoechstens + 1)
    werte = []
    for v in verschiebungen:
        if v >= 0:
            x, y = a[: n - v], b[v:]
        else:
            x, y = a[-v:], b[: n + v]
        werte.append(float(np.mean(x * y)))
    i = int(np.argmax(werte))
    fein = 0.0
    if 0 < i < len(werte) - 1:  # Parabel durch die drei Punkte um das Maximum
        l, m, r = werte[i - 1], werte[i], werte[i + 1]
        nenner = l - 2 * m + r
        fein = 0.5 * (l - r) / nenner if nenner else 0.0
    return verschiebungen[i] + fein, werte[i]


def pruefen(ordner: Path) -> dict:
    videos = sorted((Path(ordner) / "videos").glob("cam*.mp4"))
    if len(videos) < 2:
        raise SystemExit(f"{ordner}/videos: weniger als zwei Videos")
    kurven = {v.stem: bewegung(v) for v in videos}
    bezug = videos[0].stem
    ergebnis = {"bezug": bezug, "kameras": {}}
    for name, kurve in kurven.items():
        spitze = int(np.argmax(kurve))
        eintrag = {"bilder": len(kurve) + 1, "staerkste_bewegung_bei_bild": spitze + 1}
        if name != bezug:
            v, r = versatz(kurven[bezug], kurve)
            eintrag.update({"versatz_bilder": round(v, 2), "korrelation": round(r, 3)})
        ergebnis["kameras"][name] = eintrag
    return ergebnis


def main() -> None:
    p = argparse.ArgumentParser(description="Versatz zwischen den Videos einer Aufnahme")
    p.add_argument("ordner", type=Path)
    print(json.dumps(pruefen(p.parse_args().ordner), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
