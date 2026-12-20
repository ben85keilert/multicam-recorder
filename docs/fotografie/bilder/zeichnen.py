"""Rechnungen und Diagramme zum Fotografie-Tutorial (docs/fotografie/).

Aufruf, vom Wurzelordner des Repos:

    uv run --with matplotlib python docs/fotografie/bilder/zeichnen.py

Schreibt die SVG-Dateien neben sich und druckt die Zahlen, die in den Kapiteln als „eigene
Rechnung“ stehen. matplotlib ist bewusst keine Abhängigkeit des Projekts; der Leitstand braucht es
nicht. Woher die Gerätedaten stammen, steht in `../02-brennweite-sensorgroesse.md`.
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

ZIEL = Path(__file__).parent

# ---- Farben: Text immer in Textfarbe, Reihen in fester Reihenfolge ----
TEXT = "#191919"
NEBEN = "#666666"
GITTER = "#e3e3e3"
BLAU, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
BLAU_STUFEN = ["#9cc4f2", "#5b9fe8", "#257de0", "#154f94"]   # ein Farbton, hell nach dunkel

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT,
    "axes.edgecolor": NEBEN, "axes.labelcolor": TEXT, "axes.linewidth": 0.8,
    "xtick.color": NEBEN, "ytick.color": NEBEN, "xtick.labelcolor": TEXT, "ytick.labelcolor": TEXT,
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GITTER, "grid.linewidth": 0.8, "axes.grid": True, "axes.axisbelow": True,
    "lines.linewidth": 2, "figure.facecolor": "white", "axes.facecolor": "white",
    "svg.hashsalt": "fotografie", "legend.frameon": False,
})


def speichern(fig, name: str) -> None:
    fig.savefig(ZIEL / name, format="svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)


def de(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def zeile(*teile: object) -> None:
    print("  " + " | ".join(str(t) for t in teile))


# ---- Geräte und Formate -------------------------------------------------------------------
# Sensorformate (Breite, Höhe in mm); Quellen in Kapitel 2.
FORMATE = {
    "Vollformat": (36.0, 24.0),
    "APS-C": (23.5, 15.6),
    "Micro Four Thirds": (17.3, 13.0),
    "1-Zoll-Typ": (13.2, 8.8),
}
KB_DIAGONALE = math.hypot(36.0, 24.0)   # 43,27 mm


def aus_diagonale(diag_mm: float, seiten: tuple[int, int] = (4, 3)) -> tuple[float, float]:
    a, b = seiten
    k = diag_mm / math.hypot(a, b)
    return a * k, b * k


def zoll_typ(nenner: float) -> float:
    """Diagonale in mm aus dem Typ 1/nenner Zoll nach der Faustregel 16 mm je Zoll (Kapitel 2)."""
    return 16.0 / nenner


# Hauptkameras. typ: Sensor vom Typ 1/typ Zoll; blende: Blendenzahl; kb_mm: Brennweite auf
# Kleinbild umgerechnet; pixel_um: Pixelabstand unverrechnet; zusammen: so viele Pixel je Richtung
# fasst der Sensor zu einem zusammen; f_px: kalibrierte Brennweite in Pixeln des Videos
# 1920 × 1080 (android/README.md, Prüfliste 14, 20.12.2026). Quellen der übrigen Werte: Kapitel 2.
GERAETE = {
    "Pixel 10": dict(typ=2.0, blende=1.70, kb_mm=25.0, pixel_um=0.8, zusammen=2, f_px=1498.0),
    "Xiaomi 11T": dict(typ=1.52, blende=1.75, kb_mm=26.0, pixel_um=0.7, zusammen=3, f_px=1754.0),
}
VIDEO = (1920, 1080)

for g in GERAETE.values():
    g["diag_mm"] = zoll_typ(g["typ"])
    g["sensor_mm"] = aus_diagonale(g["diag_mm"])
    g["crop"] = KB_DIAGONALE / g["diag_mm"]
    g["f_mm"] = g["kb_mm"] / g["crop"]              # wahre Brennweite aus der Kleinbild-Angabe
    g["pupille_mm"] = g["f_mm"] / g["blende"]       # Durchmesser der Eintrittspupille


# ---- Kapitel 1: Licht, Rauschen, ISO ------------------------------------------------------
PHOTONEN_JE_LUXSEKUNDE = 1.14e16   # je m², weißes Licht 400–700 nm gleichmäßig; Herleitung in Kapitel 1
MESSKONSTANTE_C = 250.0            # Lichtmessung, ISO 2720 (Kapitel 1)


def bild_beleuchtung(lux: float, blende: float, reflexion: float = 0.18) -> float:
    """Beleuchtungsstärke auf dem Sensor (lx) für eine matte Fläche in `lux` Umgebungslicht.

    Leuchtdichte L = Reflexion · E / π, auf dem Sensor q · L / N² mit q = 0,65 (ISO 12232, Kapitel 1).
    """
    return 0.65 * reflexion * lux / (math.pi * blende**2)


def elektronen(lux: float, blende: float, t_s: float, pixel_um: float, ausbeute: float = 0.3) -> float:
    """Elektronen je Pixel; `ausbeute` fasst Farbfilter und Quantenausbeute zusammen (Annahme)."""
    flaeche = (pixel_um * 1e-6) ** 2
    return bild_beleuchtung(lux, blende) * t_s * flaeche * PHOTONEN_JE_LUXSEKUNDE * ausbeute


def iso_bedarf(lux: float, blende: float, t_s: float) -> float:
    """ISO aus der Gleichung der Lichtmessung N²/t = E·S/C."""
    return MESSKONSTANTE_C * blende**2 / (lux * t_s)


def rechnung_licht() -> None:
    print("\nKapitel 1: Elektronen je Pixel (18 % Reflexion, Ausbeute 0,3)")
    zeile("Gerät", "lx", "ms", "e⁻ je Pixel", "SNR", "e⁻ zusammengefasst", "SNR", "e⁻ je Videopixel", "SNR")
    for name, g in GERAETE.items():
        for lux in (50, 150, 500):
            for ms in (5, 30):
                e = elektronen(lux, g["blende"], ms / 1000, g["pixel_um"])
                k = g["zusammen"] ** 2
                v = e * (g["f_mm"] * 1000 / g["f_px"] / g["pixel_um"]) ** 2    # Fläche eines Videopixels
                zeile(name, lux, ms, de(e, 0), de(math.sqrt(e)), de(k * e, 0), de(math.sqrt(k * e)),
                      de(v, 0), de(math.sqrt(v)))
    print("Vollformat, 6 µm, f/2,8 und f/1,8")
    for blende in (2.8, 1.8):
        for lux in (50, 150, 500):
            e = elektronen(lux, blende, 0.005, 6.0)
            zeile(f"f/{blende}", lux, 5, de(e, 0), de(math.sqrt(e)))
    print("Grund-ISO aus der Sättigung: S_sat = 78 / H_sat (Ausbeute 0,3)")
    for name, voll, um in (("0,8 µm, 5000 e⁻", 5000, 0.8), ("6 µm, 93 703 e⁻", 93703, 6.0)):
        h_sat = voll / ((um * 1e-6) ** 2 * PHOTONEN_JE_LUXSEKUNDE * 0.3)
        zeile(name, "H_sat", de(h_sat, 2), "lx·s; S_sat", de(78 / h_sat, 0))
    print("Dynamikumfang in Blendenstufen: log2(Sättigung / Ausleserauschen)")
    for name, voll, r in (("Pixel 2, ISO 50", 5638, 4.2), ("α7 III, ISO 100", 93703, 6.4), ("OmniVision 0,8 µm, 16×", 5000, 1.2)):
        zeile(name, de(math.log2(voll / r), 1))
    print("Messkonstante, die zu SOS gehört: N²/t = E·S/C mit H = 0,65·0,18·E·t/(π·N²) = 10/S")
    zeile("C =", de(10 * math.pi / (0.65 * 0.18), 0))
    print("\nKapitel 1: nötige ISO nach N²/t = E·S/250")
    zeile("Gerät", "lx", *(f"{ms} ms" for ms in (30, 10, 5, 2)))
    for name, g in GERAETE.items():
        for lux in (50, 100, 150, 300, 500, 1000, 10000):
            zeile(name, lux, *(de(iso_bedarf(lux, g["blende"], ms / 1000), 0) for ms in (30, 10, 5, 2)))
    print("\nKapitel 1/8: Beleuchtungsstärke, die zu gemessenen Werten gehört (E = C·N²/(S·t))")
    for name, blende, ms, iso in (("Pixel 10, 20.12. (5 ms, ISO 1654 × 1,45)", GERAETE["Pixel 10"]["blende"], 5, 1654 * 1.45),
                                  ("Xiaomi, 20.12. (10 ms, ISO 6355)", GERAETE["Xiaomi 11T"]["blende"], 10, 6355),
                                  ("Pixel 10, 17.12. (20 ms, ISO 482 × 2,88)", GERAETE["Pixel 10"]["blende"], 20, 482 * 2.88),
                                  ("Xiaomi, 17.12. (20 ms, ISO 6275)", GERAETE["Xiaomi 11T"]["blende"], 20, 6275)):
        zeile(name, "≈", de(MESSKONSTANTE_C * blende**2 / (iso * ms / 1000), 0), "lx")


def bild_rauschabstand() -> None:
    """Rauschabstand über der Zahl der Photoelektronen: Photonenrauschen und Ausleserauschen."""
    fig, ax = plt.subplots(figsize=(7, 4.4))
    n = np.logspace(0, 5.1, 400)
    ax.plot(n, np.sqrt(n), color=NEBEN, linewidth=1.2, linestyle=(0, (4, 3)))
    ax.text(1.5, 1.75, "nur Photonenrauschen: √N", color=NEBEN, ha="left", va="bottom", fontsize=9, rotation=24)

    def snr(e: float | np.ndarray, auslese: float) -> float | np.ndarray:
        return e / np.sqrt(e + auslese**2)

    for farbe, name, auslese, voll, versatz, ha, va, z in (
            (ORANGE, "Vollformat (Sony α7 III)", GROSS_AUSLESE, GROSS_VOLL, (-10, 6), "right", "bottom", 3),
            (BLAU, "Handysensor (Pixel 2)", KLEIN_AUSLESE, KLEIN_VOLL, (10, -8), "left", "top", 4)):
        m = np.append(n[n < voll], voll)
        ax.plot(m, snr(m, auslese), color=farbe, zorder=z)
        ax.plot([voll], [snr(voll, auslese)], "s", color=farbe, markersize=7, markeredgecolor="white",
                markeredgewidth=1.5, zorder=z + 2)
        ax.annotate(f"{name}\nvoll bei {voll:,.0f} e⁻".replace(",", " "), (voll, snr(voll, auslese)),
                    textcoords="offset points", xytext=versatz, ha=ha, va=va, color=TEXT, fontsize=9)
    # dieselbe Szene: 150 lx, 5 ms, Blende des Pixel 10
    g = GERAETE["Pixel 10"]
    e1 = elektronen(150, g["blende"], 0.005, g["pixel_um"])
    for farbe, e, auslese, text, versatz, ha in (
            (BLAU, e1, KLEIN_AUSLESE, f"ein Pixel 0,8 µm:\n{e1:.0f} e⁻", (10, -26), "left"),
            (BLAU, 4 * e1, KLEIN_AUSLESE, f"vier zusammen:\n{4 * e1:.0f} e⁻", (10, -26), "left"),
            (ORANGE, e1 * (6 / g["pixel_um"]) ** 2, GROSS_AUSLESE,
             f"ein Pixel 6 µm:\n{e1 * (6 / g['pixel_um']) ** 2:.0f} e⁻", (-10, 12), "right")):
        ax.plot([e], [snr(e, auslese)], "o", color=farbe, markersize=8, markeredgecolor="white", markeredgewidth=2, zorder=7)
        ax.annotate(text, (e, snr(e, auslese)), textcoords="offset points", xytext=versatz, ha=ha, color=TEXT, fontsize=9)
    ax.axhline(1, color=NEBEN, linewidth=0.8)
    ax.text(9e4, 1.08, "Signal = Rauschen", color=NEBEN, fontsize=9, va="bottom", ha="right")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1, 2e5)
    ax.set_ylim(0.15, 1500)
    ax.set_xlabel("Photoelektronen je Pixel und Belichtung")
    ax.set_ylabel("Rauschabstand (Signal / Rauschen)")
    ax.set_title("Rauschabstand: dieselbe Szene (150 lx, 5 ms, f/1,7) auf drei Pixelgrößen (Punkte)",
                 loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "rauschabstand.svg")


# Pixel 10, aus `diagnose` der Aufnahme vom 17.12.2026 (android/README.md, Prüfliste 10)
ISO_ANALOG, ISO_MAX = 1927, 7518

# Gemessene Sensoren bei niedrigster ISO (PhotonsToPhotos, Quelle in Kapitel 1): Ausleserauschen
# in Elektronen, Sättigung in Elektronen. Google Pixel 2 (ISO 50), Sony ILCE-7M3 (ISO 100).
KLEIN_AUSLESE, KLEIN_VOLL = 4.2, 5638.0
GROSS_AUSLESE, GROSS_VOLL = 6.4, 93703.0


def bild_iso_bedarf() -> None:
    g = GERAETE["Pixel 10"]
    fig, ax = plt.subplots(figsize=(7, 4.4))
    lux = np.logspace(math.log10(20), math.log10(20000), 200)
    zeiten = (2, 5, 10, 30)
    for farbe, ms in zip(BLAU_STUFEN, zeiten):
        iso = iso_bedarf(lux, g["blende"], ms / 1000)
        ax.plot(lux, iso, color=farbe)
        ax.text(lux[-1] * 1.08, iso[-1], f"{ms} ms", color=TEXT, va="center", fontsize=9, clip_on=False)
    for wert, text in ((ISO_ANALOG, f"Pixel 10: analog bis ISO {ISO_ANALOG}"), (ISO_MAX, f"Pixel 10: ISO bis {ISO_MAX}")):
        ax.axhline(wert, color=NEBEN, linewidth=0.9, linestyle=(0, (4, 3)))
        ax.text(19000, wert * 1.1, text, color=NEBEN, fontsize=9, va="bottom", ha="right")
    for x, text in ((50, "Wohnzimmer-\nlampen"), (500, "Büro-\narbeitsplatz"), (10000, "Tageslicht\nohne Sonne")):
        ax.axvline(x, color=GITTER, linewidth=1.2)
        ax.text(x, 2.2e5, text, color=NEBEN, fontsize=8.5, ha="center", va="top")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(1, 3e5)
    ax.set_xlim(20, 20000)
    ax.set_xlabel("Beleuchtungsstärke am Motiv (lx)")
    ax.set_ylabel("nötige ISO")
    ax.set_title(f"Nötige ISO bei Blende f/{de(g['blende'], 2).rstrip('0').rstrip(',')}, je Belichtungszeit",
                 loc="left", fontsize=11, color=TEXT)
    speichern(fig, "iso_bedarf.svg")


# ---- Kapitel 2: Brennweite, Sensorgröße ---------------------------------------------------
def rechnung_format() -> None:
    print("\nKapitel 2: Hauptkameras")
    zeile("Gerät", "Diagonale mm", "Sensor mm", "Crop", "f mm", "Pupille mm", "Blende äquiv.", "Lichtmenge gegen KB (Stufen)")
    for name, g in GERAETE.items():
        b, h = g["sensor_mm"]
        zeile(name, de(g["diag_mm"], 2), f"{de(b, 2)} × {de(h, 2)}", de(g["crop"], 2), de(g["f_mm"], 2),
              de(g["pupille_mm"], 2), de(g["blende"] * g["crop"], 1), de(-2 * math.log2(g["crop"]), 1))
    print("Kapitel 7: Sensorfläche, Öffnung, Licht je Bild (Fläche / N²) bezogen auf das Pixel 10")
    bezug = None
    for name, (bb, hh), blende, f in ([(n, g["sensor_mm"], g["blende"], g["f_mm"]) for n, g in GERAETE.items()]
                                      + [("Kleinbild 28 mm f/2", (36.0, 24.0), 2.0, 28.0)]):
        licht = bb * hh / blende**2
        bezug = bezug or licht
        zeile(name, de(bb * hh, 1), "mm²; Öffnung", de(f / blende, 1), "mm; Licht", de(licht / bezug, 1))
    print("Tele: Kleinbild 100 mm f/2,8 gegen Pixel-Tele, Verhältnis der Öffnungsflächen:",
          de((100 / 2.8 / 4.40) ** 2, 0))
    print("Nebenkameras des Pixel 10 (Nenndiagonale nach Wikipedia, Kleinbild-Brennweite nach Notebookcheck)")
    for name, diag, kb, blende in (("Weitwinkel", 5.82, 13.0, 2.2), ("Tele", 5.68, 104.0, 3.1)):
        crop = KB_DIAGONALE / diag
        zeile(name, "Crop", de(crop, 2), "f", de(kb / crop, 2), "mm; Öffnung", de(kb / crop / blende, 2),
              "mm; Blende äquiv.", de(blende * crop, 0))
    print("Kleinbild 25 mm f/1,7: Öffnung", de(25 / 1.7, 1), "mm")
    print("Bildwinkel 16:9 bei voller Sensorbreite aus dem Foto-Bildwinkel (4:3), Diagonale")
    for name, g in GERAETE.items():
        halb = math.atan(KB_DIAGONALE / 2 / g["kb_mm"])
        voll = 2 * math.degrees(math.atan(math.tan(halb) * math.hypot(16, 9) / math.hypot(16, 12)))
        gemessen = math.hypot(*VIDEO) / 2 / g["f_px"]
        zeile(name, de(voll), "°; gemessen/erwartet (Tangens):", de(gemessen / (math.tan(halb) * math.hypot(16, 9) / 20), 2))
    print("Bildwinkel aus der kalibrierten Brennweite (Video 1920 × 1080)")
    zeile("Gerät", "f px", "lange Seite °", "kurze Seite °", "Diagonale °", "KB-äquiv. mm (16:9, über die Diagonale)",
          "genutzte Sensorbreite mm", "Anteil der Sensorbreite")
    for name, g in GERAETE.items():
        f = g["f_px"]
        lang = 2 * math.degrees(math.atan(VIDEO[0] / 2 / f))
        kurz = 2 * math.degrees(math.atan(VIDEO[1] / 2 / f))
        diag_px = math.hypot(*VIDEO)
        diag = 2 * math.degrees(math.atan(diag_px / 2 / f))
        kb = f * KB_DIAGONALE / diag_px
        breite = g["f_mm"] * VIDEO[0] / f
        zeile(name, de(f, 0), de(lang), de(kurz), de(diag), de(kb), de(breite, 2), de(breite / g["sensor_mm"][0], 2))
    print("Bildwinkel aus der Kleinbild-Angabe (Foto 4:3, Diagonale)")
    for name, g in GERAETE.items():
        zeile(name, de(2 * math.degrees(math.atan(KB_DIAGONALE / 2 / g["kb_mm"]))))
    print("Beugung: Durchmesser des Airy-Scheibchens 2,44·λ·N bei 550 nm")
    for name, g in GERAETE.items():
        zeile(name, de(2.44 * 0.55 * g["blende"], 2), "µm; Pixel", de(g["pixel_um"], 2), "µm, zusammengefasst",
              de(g["zusammen"] * g["pixel_um"], 2), "µm; Videopixel",
              de(g["f_mm"] * 1000 / g["f_px"], 2), "µm")
    for blende in (4, 8, 16):
        zeile(f"f/{blende}", de(2.44 * 0.55 * blende, 1), "µm")


def bild_sensorgroessen() -> None:
    fig, ax = plt.subplots(figsize=(7, 4.6))
    eintraege = list(FORMATE.items()) + [(f"{n} (Hauptkamera)", g["sensor_mm"]) for n, g in GERAETE.items()]
    eintraege.sort(key=lambda e: -e[1][0])
    for i, (name, (b, h)) in enumerate(eintraege):
        handy = "Hauptkamera" in name
        ax.add_patch(Rectangle((0, 0), b, h, fill=handy, facecolor=BLAU if handy else "none",
                               alpha=0.28 if handy else 1, edgecolor="none"))
        ax.add_patch(Rectangle((0, 0), b, h, fill=False, edgecolor=BLAU if handy else NEBEN,
                               linewidth=1.6 if handy else 1.1))
    # Beschriftung: große Formate unter der oberen Kante, kleine rechts daneben mit Linie
    for name, (b, h) in eintraege:
        if name == "Micro Four Thirds":
            ax.text(b - 0.5, h - 0.5, f"{name}\n{de(b)} × {de(h)} mm", ha="right", va="top", fontsize=8.5, color=TEXT)
        elif name in ("Vollformat", "APS-C"):
            ax.text(b - 0.5, h - 0.5, f"{name} · {de(b)} × {de(h)} mm", ha="right", va="top", fontsize=8.5, color=TEXT)
    y = 15.0
    for name, (b, h) in eintraege:
        handy = "Hauptkamera" in name
        if not handy and name != "1-Zoll-Typ":
            continue
        ax.annotate(f"{name}\n{de(b)} × {de(h)} mm", xy=(b, h * 0.6), xytext=(39, y), fontsize=9, color=TEXT,
                    va="center", arrowprops=dict(arrowstyle="-", color=BLAU if handy else NEBEN, linewidth=0.9))
        y -= 6
    ax.set_xlim(-0.5, 58)
    ax.set_ylim(-0.5, 25)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Sensorformate im selben Maßstab", loc="left", fontsize=11, color=TEXT)
    speichern(fig, "sensorgroessen.svg")


# ---- Kapitel 3: Fokus und Schärfentiefe ---------------------------------------------------
def unschaerfe_px(g: dict, fokus_dpt: float, abstand_m: np.ndarray | float) -> np.ndarray | float:
    """Durchmesser des Unschärfescheibchens in Videopixeln: f_px · Pupille · |1/s − Fokus|."""
    return g["f_px"] * g["pupille_mm"] / 1000 * np.abs(1 / np.asarray(abstand_m, dtype=float) - fokus_dpt)


def rechnung_fokus() -> None:
    print("\nKapitel 3: Unschärfe in Videopixeln je Dioptrie Fehlfokus (f_px · Pupille)")
    for name, g in GERAETE.items():
        je_dpt = g["f_px"] * g["pupille_mm"] / 1000
        zeile(name, de(je_dpt, 2), "px je dpt; ±1 px Scheibchen ↔ ±", de(1 / je_dpt, 3), "dpt; ±2 px ↔ ±", de(2 / je_dpt, 3), "dpt")
        zeile("  hyperfokal für 2 px:", de(je_dpt / 2, 2), "m; für 1 px:", de(je_dpt, 2), "m")
    g = GERAETE["Pixel 10"]
    print("Pixel 10, Unschärfe (px) je Fokus und Abstand")
    abstaende = (0.4, 0.6, 0.8, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 1e9)
    zeile("Fokus dpt", *(("∞" if a > 1e6 else f"{de(a)} m") for a in abstaende))
    for fokus in (0.2651, 0.33, 0.625, 0.8, 1.25):
        zeile(de(fokus, 3), *(de(float(unschaerfe_px(g, fokus, a))) for a in abstaende))
    print("Schärfebereich bei 2 px, Pixel 10")
    je_dpt = g["f_px"] * g["pupille_mm"] / 1000
    for fokus in (0.2651, 0.625, 0.8):
        nah = fokus + 2 / je_dpt
        fern = fokus - 2 / je_dpt
        zeile(de(fokus, 3), "dpt: von", de(1 / nah, 2), "m bis", "∞" if fern <= 0 else f"{de(1 / fern, 2)} m")
    print("Vergleich Vollformat, Scheibchen 0,03 mm, Fokus 3 m")
    for f, n in ((0.028, 2.0), (0.050, 1.8)):
        c, s = 0.03e-3, 3.0
        h = f * f / (n * c) + f
        zeile(f"{f * 1000:.0f} mm f/{n}", "hyperfokal", de(h, 1), "m; nah", de(h * s / (h + s), 2), "m; fern",
              de(h * s / (h - s), 2), "m; Öffnung", de(f * 1000 / n, 1), "mm")
    g = GERAETE["Pixel 10"]
    c = g["diag_mm"] / 1500
    h = g["f_mm"] ** 2 / (g["blende"] * c) / 1000
    zeile("Pixel 10, c = Diagonale/1500 =", de(c * 1000, 1), "µm =", de(c * 1000 / (g["f_mm"] * 1000 / g["f_px"]), 1),
          "Videopixel; hyperfokal", de(h, 2), "m; Fokus 3 m: nah", de(1 / (1 / 3 + 1 / h), 2), "m")
    print("Fokus ändert die Brennweite: f · ΔD")
    for name, g in GERAETE.items():
        zeile(name, de(g["f_mm"] / 10, 2), "% je dpt =", de(g["f_px"] * g["f_mm"] / 1000, 1), "px je dpt; Linsenweg",
              de(g["f_mm"] ** 2, 0), "µm je dpt")


def bild_unschaerfe_fokus() -> None:
    g = GERAETE["Pixel 10"]
    fig, ax = plt.subplots(figsize=(7, 4.4))
    s = np.logspace(math.log10(0.35), math.log10(8), 400)
    for x0, x1, text in ((0.6, 1.0, "Optik-Blatt"), (1.0, 1.5, "Büro"), (3.0, 4.0, "Raum")):
        ax.axvspan(x0, x1, color="#f1f1f1", zorder=0)
        ax.text(math.sqrt(x0 * x1), 11.4, text, ha="center", va="top", fontsize=9, color=NEBEN)
    reihen = ((BLAU, 0.2651, "Fokus 0,27 dpt (3,8 m)"), (ORANGE, 0.625, "Fokus 0,63 dpt (1,6 m)"),
              (AQUA, 0.8, "Fokus 0,80 dpt (1,25 m)"))
    for farbe, fokus, name in reihen:
        ax.plot(s, unschaerfe_px(g, fokus, s), color=farbe, label=name)
    ax.axhline(2, color=NEBEN, linewidth=0.9, linestyle=(0, (4, 3)))
    ax.text(0.37, 2.15, "2 Pixel", color=NEBEN, fontsize=9, ha="left", va="bottom")
    ax.set_xscale("log")
    ax.set_xticks([0.4, 0.6, 1, 1.5, 2, 3, 4, 6, 8])
    ax.set_xticklabels(["0,4", "0,6", "1", "1,5", "2", "3", "4", "6", "8"])
    ax.minorticks_off()
    ax.set_ylim(0, 12)
    ax.set_xlim(0.35, 8)
    ax.set_xlabel("Abstand des Motivs (m)")
    ax.set_ylabel("Unschärfescheibchen (Pixel im Video 1080p)")
    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.86), fontsize=9)
    ax.set_title("Pixel 10: Unschärfe je nach festem Fokus", loc="left", fontsize=11, color=TEXT)
    speichern(fig, "unschaerfe_fokus.svg")


# ---- Kapitel 4: Zeit -----------------------------------------------------------------------
def rechnung_zeit() -> None:
    print("\nKapitel 4: Bewegungsunschärfe in Pixeln = f_px · v · t / Abstand (Pixel 10, 1498 px)")
    f = GERAETE["Pixel 10"]["f_px"]
    zeiten = (30, 16.7, 10, 5, 2, 1)
    zeile("Bewegung", *(f"{de(t)} ms" for t in zeiten))
    for name, v, z in (("Tafel 0,3 m/s in 0,8 m", 0.3, 0.8), ("Qigong, Hand 0,5 m/s in 3 m", 0.5, 3.0),
                       ("Gehen, Fuß 3 m/s in 3 m", 3.0, 3.0), ("schneller Arm 8 m/s in 3 m", 8.0, 3.0)):
        zeile(name, *(de(f * v * t / 1000 / z) for t in zeiten))
    print("Flimmern 100 Hz: Rest der Modulation |sin(πft)/(πft)|")
    for t in (1, 2, 5, 8, 10, 15, 20, 30):
        x = math.pi * 100 * t / 1000
        zeile(f"{t} ms", de(abs(math.sin(x) / x), 2))
    print("Schwebung: 100 Hz gegen die Bildrate")
    for rate in (29.995, 30.016, 30.0, 25.0, 60.0):
        rest = 100 % rate
        rest = min(rest, rate - rest)
        zeile(f"{rate} Bilder/s", de(rest, 3), "Hz")
    print("Datenmenge")
    for mbit in (10, 20):
        zeile(f"{mbit} Mbit/s", de(mbit * 60 / 8, 0), "MB je Minute;", de(mbit * 1e6 / (1920 * 1080 * 30), 2),
              "bit je Pixel; Verdichtung gegen 12 bit je Pixel", de(12 / (mbit * 1e6 / (1920 * 1080 * 30)), 0))


def bild_flimmern() -> None:
    fig, ax = plt.subplots(figsize=(7, 3.8))
    t = np.linspace(0.05, 35, 700)
    x = np.pi * 100 * t / 1000
    ax.plot(t, np.abs(np.sin(x) / x), color=BLAU)
    for ms in (5, 10, 20, 30):
        y = abs(math.sin(math.pi * ms / 10) / (math.pi * ms / 10))
        ax.plot([ms], [y], "o", color=BLAU, markersize=8, markeredgecolor="white", markeredgewidth=2, clip_on=False,
                zorder=5)
    ax.annotate("5 ms: 64 % bleiben", (5, 0.637), textcoords="offset points", xytext=(8, 6), color=TEXT, fontsize=9)
    ax.text(20, 0.36, "bei 10, 20 und 30 ms bleibt nichts:\ndie Belichtung überdeckt ganze Perioden",
            color=TEXT, fontsize=9, ha="center", va="bottom")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: de(v)))
    ax.set_xlim(0, 35)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Belichtungszeit (ms)")
    ax.set_ylabel("Rest der Helligkeitsschwankung")
    ax.set_title("100-Hz-Flimmern: was nach der Belichtung davon übrig bleibt", loc="left", fontsize=11, color=TEXT)
    speichern(fig, "flimmern.svg")


def bild_rolling_shutter() -> None:
    """Schema: Zeilen über der Zeit; jede Zeile belichtet gleich lang, aber später."""
    fig, ax = plt.subplots(figsize=(7, 3.6))
    belichtung, auslesen, bild = 5.0, 20.0, 33.3
    for k in range(2):
        t0 = k * bild
        ax.add_patch(Polygon([(t0, 1), (t0 + belichtung, 1), (t0 + auslesen + belichtung, 0), (t0 + auslesen, 0)],
                             closed=True, facecolor=BLAU, alpha=0.3, edgecolor=BLAU, linewidth=1.5))
    ax.annotate("", xy=(belichtung, 1.06), xytext=(0, 1.06), arrowprops=dict(arrowstyle="<->", color=NEBEN))
    ax.text(belichtung / 2, 1.1, "Belichtung", ha="center", va="bottom", fontsize=9)
    ax.annotate("", xy=(auslesen, -0.07), xytext=(0, -0.07), arrowprops=dict(arrowstyle="<->", color=NEBEN))
    ax.text(auslesen / 2, -0.11, "Durchlauf von der ersten zur letzten Zeile", ha="center", va="top", fontsize=9)
    ax.annotate("", xy=(bild, 0.5), xytext=(0.5 * auslesen, 0.5), arrowprops=dict(arrowstyle="<->", color=NEBEN))
    ax.text((bild + 0.5 * auslesen) / 2 + 2.5, 0.55, "Bilddauer", ha="center", va="bottom", fontsize=9)
    ax.plot([0], [1], "o", color=ORANGE, markersize=8, markeredgecolor="white", markeredgewidth=2)
    ax.annotate("Zeit des Bildes\n(SENSOR_TIMESTAMP)", (0, 1), textcoords="offset points", xytext=(-12, -4),
                ha="right", va="top", fontsize=9, color=TEXT)
    ax.set_xlim(-34, 2 * bild + 12)
    ax.set_ylim(-0.25, 1.25)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["letzte Zeile", "erste Zeile"])
    ax.set_xlabel("Zeit (ms); Zahlen nur als Beispiel")
    ax.grid(False)
    ax.set_title("Rolling Shutter: jede Zeile belichtet später", loc="left", fontsize=11, color=TEXT)
    speichern(fig, "rolling_shutter.svg")


# ---- Kapitel 5: Verzeichnung ---------------------------------------------------------------
def bild_verzeichnung() -> None:
    fig, achsen = plt.subplots(1, 3, figsize=(7, 2.9))
    linien = np.linspace(-1, 1, 9)
    lauf = np.linspace(-1, 1, 80)
    for ax, k1, name in zip(achsen, (-0.18, 0.0, 0.18), ("tonnenförmig, k₁ < 0", "ohne Verzeichnung", "kissenförmig, k₁ > 0")):
        for c in linien:
            for x, y in ((np.full_like(lauf, c), lauf), (lauf, np.full_like(lauf, c))):
                x, y = x * 0.75, y * 0.75
                faktor = 1 + k1 * (x * x + y * y)
                ax.plot(x * faktor, y * faktor, color=BLAU if k1 else NEBEN, linewidth=1)
        ax.set_xlim(-1, 1)
        ax.set_ylim(-1, 1)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(name, fontsize=9.5, color=TEXT)
    speichern(fig, "verzeichnung.svg")


# ---- Kapitel 8: Licht ----------------------------------------------------------------------
def rechnung_licht_setzen() -> None:
    print("\nKapitel 8: nötige Beleuchtungsstärke E = C·N²/(S·t)")
    zeile("Gerät", "ISO", *(f"{ms} ms" for ms in (30, 10, 5, 2)))
    for name, g in GERAETE.items():
        for iso in (100, 400, 800, 1600, 3200):
            zeile(name, iso, *(de(MESSKONSTANTE_C * g["blende"] ** 2 / (iso * ms / 1000), 0) for ms in (30, 10, 5, 2)))
    print("Helles Licht: Belichtungszeit bei ISO 50 und nötiges Graufilter für 20 ms (Pixel 10)")
    blende = GERAETE["Pixel 10"]["blende"]
    for lux in (10000, 100000):
        t = MESSKONSTANTE_C * blende**2 / (lux * 50)
        zeile(f"{lux} lx", de(t * 1000, 2), "ms; Filter", de(math.log2(0.020 / t), 1), "Blendenstufen")
    print("Abstandsgesetz: Verlust in Blendenstufen von 2 m auf 4 m:", de(math.log2((4 / 2) ** 2), 0))
    print("Lampe: Lichtstrom für E lx auf einer Fläche (E·A, ohne Verluste; mit Wirkungsgrad 0,5)")
    for e in (150, 500, 1000):
        for a in (6, 12, 20):
            zeile(f"{e} lx auf {a} m²", e * a, "lm;", e * a * 2, "lm")


if __name__ == "__main__":
    rechnung_licht()
    rechnung_format()
    rechnung_fokus()
    rechnung_zeit()
    rechnung_licht_setzen()
    bild_rauschabstand()
    bild_iso_bedarf()
    bild_sensorgroessen()
    bild_unschaerfe_fokus()
    bild_flimmern()
    bild_rolling_shutter()
    bild_verzeichnung()
    print("\nDiagramme geschrieben nach", ZIEL)
