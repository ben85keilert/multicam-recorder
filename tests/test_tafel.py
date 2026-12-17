"""Vorlagen zum Ausdrucken: Die Maße stimmen mit dem überein, was OpenCV beim Erkennen erwartet."""

import cv2
import numpy as np

from leitstand.kern import kalibrieren, tafel


def test_optik_tafel_wird_vollstaendig_und_massgenau_erkannt():
    blatt = tafel.optik_blatt()
    px_je_mm = 4.0
    ecken, nummern = kalibrieren.tafel_finden(blatt.bild(px_je_mm))
    assert len(nummern) == (tafel.OPTIK_SPALTEN - 1) * (tafel.OPTIK_ZEILEN - 1) == 24
    soll = tafel.optik_tafel().getChessboardCorners()[nummern][:, :2] * 1000 + [blatt.links_mm, blatt.oben_mm]
    # + 0,5: OpenCV zählt ab der Mitte des ersten Pixels, das Blatt ab seiner Kante
    assert np.abs((ecken + 0.5) / px_je_mm - soll).max() < 0.15


def test_blaetter_fuer_lage_und_boden():
    assert tafel.CODE_LAGE != tafel.CODE_BODEN
    # die Optik-Tafel belegt die ersten Nummern; die Blätter dürfen damit nicht verwechselt werden
    assert min(tafel.CODE_LAGE, tafel.CODE_BODEN) > int(tafel.optik_tafel().getIds().max())
    for nummer in (tafel.CODE_LAGE, tafel.CODE_BODEN):
        blatt = tafel.code_blatt(nummer)
        gefunden = kalibrieren.codes_finden(blatt.bild(4.0))
        assert list(gefunden) == [nummer]
        soll = tafel.code_ecken_mm()[:, :2] + [blatt.links_mm, blatt.oben_mm]
        assert np.abs((gefunden[nummer] + 0.5) / 4.0 - soll).max() < 0.2
        assert blatt.links_mm >= 20 and blatt.zelle_mm * 6 == tafel.CODE_MM      # weißer Rand bleibt


def test_optik_tafel_stoert_die_blaetter_nicht():
    assert kalibrieren.codes_finden(tafel.optik_blatt().bild(4.0)) == {}


def test_pdf(tmp_path):
    dateien = tafel.schreiben(tmp_path)
    assert [d.name for d in dateien] == ["tafel_optik.pdf", "tafel_lage.pdf", "tafel_boden.pdf"]
    for datei in dateien:
        roh = datei.read_bytes()
        assert roh.startswith(b"%PDF-1.4") and roh.rstrip().endswith(b"%%EOF")
        assert b"/MediaBox [0 0 595.276 841.890]" in roh              # A4 in Punkt
        stelle = int(roh.rsplit(b"startxref", 1)[1].split()[0])
        assert roh[stelle:stelle + 4] == b"xref"
    # das Raster der Tafel steht maßgenau im PDF: erstes schwarzes Feld oben links, 36 mm breit
    blatt = tafel.optik_blatt()
    erstes = f"{blatt.links_mm:.4f} {297 - blatt.oben_mm - blatt.zelle_mm - 0.02:.4f} {36:.4f}".encode()
    assert erstes in dateien[0].read_bytes()
    assert cv2.aruco.DICT_4X4_50 == tafel.WOERTERBUCH


def test_vorlagen_im_repo_sind_aktuell():
    """`docs/tafeln/` ist zum Drucken da und muss dem entsprechen, was erkannt wird."""
    from pathlib import Path
    ordner = Path(__file__).parent.parent / "docs" / "tafeln"
    for blatt in tafel.blaetter():
        assert (ordner / f"{blatt.name}.pdf").read_bytes() == tafel.pdf(blatt), \
            f"{blatt.name}.pdf veraltet: uv run python -m leitstand.kern.tafel docs/tafeln"
