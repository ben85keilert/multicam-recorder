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
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle, Wedge  # noqa: E402

ZIEL = Path(__file__).parent

# ---- Farben: Text immer in Textfarbe, Reihen in fester Reihenfolge ----
TEXT = "#191919"
NEBEN = "#666666"
GITTER = "#e3e3e3"
BLAU, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
BLAU_STUFEN = ["#9cc4f2", "#5b9fe8", "#257de0", "#154f94"]   # ein Farbton, hell nach dunkel
HELLBLAU, HELLORANGE, HELLGRAU = "#dbe9fa", "#fde3d5", "#f1f1f1"   # Flächen hinter Strahlen und Kästen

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


# ---- Bausteine für die Strahlenbilder ------------------------------------------------------
def leere_achse(ax, xlim: tuple[float, float], ylim: tuple[float, float], gleich: bool = False) -> None:
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    if gleich:
        ax.set_aspect("equal")
    ax.axis("off")


def optische_achse(ax, x0: float, x1: float, y: float = 0.0) -> None:
    ax.plot([x0, x1], [y, y], color=NEBEN, linewidth=0.8, linestyle=(0, (9, 3, 1.5, 3)), zorder=1)


def linse(ax, x: float, halb: float, dicke: float, y: float = 0.0) -> None:
    """Sammellinse als Linsenform; `halb` ist die halbe Höhe, `dicke` die Dicke in der Mitte."""
    h = np.linspace(-halb, halb, 60)
    bauch = dicke / 2 * (0.08 + 0.92 * (1 - (h / halb) ** 2))
    ecken = np.column_stack([np.concatenate([x - bauch, (x + bauch)[::-1]]), np.concatenate([y + h, y + h[::-1]])])
    ax.add_patch(Polygon(ecken, closed=True, facecolor=HELLBLAU, edgecolor=BLAU, linewidth=1.2, zorder=4))


def sensor(ax, x: float, halb: float, y: float = 0.0, farbe: str = TEXT) -> None:
    ax.plot([x, x], [y - halb, y + halb], color=farbe, linewidth=3.5, solid_capstyle="butt", zorder=5)


def mass(ax, p0: tuple[float, float], p1: tuple[float, float], text: str, versatz: tuple[float, float] = (0, 3),
         ha: str = "center", va: str = "bottom", groesse: float = 9) -> None:
    """Maßpfeil von p0 nach p1 mit Beschriftung an der Mitte."""
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="<->", color=NEBEN, linewidth=0.9, shrinkA=0, shrinkB=0))
    ax.annotate(text, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2), textcoords="offset points", xytext=versatz,
                ha=ha, va=va, fontsize=groesse, color=TEXT)


def pfeil(ax, p0: tuple[float, float], p1: tuple[float, float], farbe: str = NEBEN, breite: float = 1.0) -> None:
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", color=farbe, linewidth=breite, shrinkA=0, shrinkB=0))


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
    rechnung_licht_ausfuehrlich()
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


def srgb(linear: float) -> float:
    """sRGB-Kodierung eines linearen Werts zwischen 0 und 1 (Formel in Kapitel 1, Quelle dort)."""
    return 12.92 * linear if linear <= 0.0031308 else 1.055 * linear ** (1 / 2.4) - 0.055


def rechnung_licht_ausfuehrlich() -> None:
    """Zahlen zu den ausführlichen Erklärungen in Kapitel 1."""
    g = GERAETE["Pixel 10"]
    print("Faktor q = (π/4)·T·v·cos⁴θ mit T = 0,9, v = 0,98, θ = 10°:",
          de(math.pi / 4 * 0.9 * 0.98 * math.cos(math.radians(10)) ** 4, 3))
    print("Kette für 150 lx, 5 ms, Pixel 10")
    lux, t_s = 150.0, 0.005
    am_sensor = bild_beleuchtung(lux, g["blende"])
    photonen = am_sensor * t_s * PHOTONEN_JE_LUXSEKUNDE * (g["pixel_um"] * 1e-6) ** 2
    zeile("L", de(0.18 * lux / math.pi, 2), "cd/m²; am Sensor", de(am_sensor, 2), "lx; H", de(am_sensor * t_s, 5), "lx·s; Photonen",
          de(photonen, 1), "; Elektronen", de(0.3 * photonen, 1))
    zeile("Photonen je µm² und Lux-Sekunde:", de(PHOTONEN_JE_LUXSEKUNDE * 1e-12, 0))
    video_um = g["f_mm"] * 1000 / g["f_px"]
    zeile("Kante eines Videopixels auf dem Sensor", de(video_um, 2), "µm; Sensorpixel je Videopixel", de((video_um / g["pixel_um"]) ** 2, 1))
    print("Rauschabstand nur aus Photonenrauschen: Elektronen | Verhältnis | dB (20·log10) | Blendenstufen (log2) | Rauschen in % des Signals")
    for e in (1, 4, 10, 25, 100, 400, 1000, 1600, 5000, 10000, 90000):
        r = math.sqrt(e)
        zeile(e, de(r, 1), de(20 * math.log10(r), 0), de(math.log2(r), 1), de(100 / r, 1))
    print("Rauschabstand mit Ausleserauschen 4,2 e⁻ (Pixel 2, ISO 50): Elektronen | nur Photonen | mit Auslesen")
    for e in (4, 18, 100, 1000):
        zeile(e, de(math.sqrt(e), 1), de(e / math.sqrt(e + KLEIN_AUSLESE**2), 1))
    zeile("gleich groß sind beide Anteile bei", de(KLEIN_AUSLESE**2, 0), "e⁻")
    zeile("Schwelle Rauschabstand 1 nach EMVA 1288, Gl. 27, ohne Quantisierung:", de(math.sqrt(KLEIN_AUSLESE**2 + 0.25) + 0.5, 2), "e⁻;",
          "Dynamikumfang damit", de(math.log2(KLEIN_VOLL / (math.sqrt(KLEIN_AUSLESE**2 + 0.25) + 0.5)), 1), "Blendenstufen")
    print("Zwei Rauschquellen vor und nach dem Verstärker, σ² = σ₁² + σ₂²/g², aus zwei Messpunkten")
    for name, (iso_a, r_a), (iso_b, r_b) in (("Pixel 2", (50, 4.2), (400, 2.0)),):
        g_b = iso_b / iso_a
        s2 = (r_a**2 - r_b**2) / (1 - 1 / g_b**2)
        s1 = r_a**2 - s2
        zeile(name, f"ISO {iso_a} und {iso_b}: σ₂ =", de(math.sqrt(s2), 1), "e⁻, σ₁ =", de(math.sqrt(max(s1, 0)), 1), "e⁻")
    print("sRGB-Wert einer Fläche mit 18 % der Sättigung:", de(255 * srgb(0.18), 0), "; als Potenz 1/2,2:", de(255 * 0.18 ** (1 / 2.2), 0))
    print("Beispiel 17.12.: Lichtmenge des Bildes gegen Mittelgrau 118, Helligkeit hoch 2,2")
    for name, hell, lux in (("Pixel 10", 72, 26.0), ("Xiaomi 11T", 126, 5.9)):
        faktor = (hell / 118) ** 2.2
        zeile(name, "Faktor", de(faktor, 2), "→", de(lux * faktor, 1), "lx")
    zeile("Verhältnis der Lichtmengen", de((126 / 72) ** 2.2, 1), "; der ISO", de(6275 / 1388, 1), "; Unterschied in Blendenstufen",
          de(math.log2(6275 / 1388 / (126 / 72) ** 2.2), 1))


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


def bild_lichtweg() -> None:
    """Schema: vom Licht am Motiv zu den Elektronen eines Pixels, mit den Zahlen eines Beispiels."""
    g = GERAETE["Pixel 10"]
    lux, t_s, rho = 150.0, 0.005, 0.18
    leuchtdichte = rho * lux / math.pi
    am_sensor = bild_beleuchtung(lux, g["blende"], rho)
    belichtung = am_sensor * t_s
    photonen = belichtung * PHOTONEN_JE_LUXSEKUNDE * (g["pixel_um"] * 1e-6) ** 2
    fig, ax = plt.subplots(figsize=(7, 3.5))
    leere_achse(ax, (0, 10.6), (0, 5.2))
    my = 3.3                                              # Höhe der optischen Achse
    # Lampe und Motiv
    ax.add_patch(Circle((2.7, 4.85), 0.2, facecolor=ORANGE, edgecolor="none"))
    for ziel_y in (3.45, 3.8, 4.15):
        pfeil(ax, (2.52, 4.72), (1.2, ziel_y), ORANGE, 0.9)
    ax.add_patch(Rectangle((0.9, 2.3), 0.22, 2.0, facecolor="#9a9a9a", edgecolor="none"))
    for winkel in (-62, -38, 30):
        w = math.radians(winkel)
        pfeil(ax, (1.14, my), (1.14 + 1.0 * math.cos(w), my + 1.0 * math.sin(w) * 0.75), NEBEN, 0.8)
    # Lichtkegel zum Objektiv und zum Sensor
    lx, halb, sx = 5.2, 0.55, 6.9
    ax.add_patch(Polygon([(1.14, my), (lx, my + halb), (lx, my - halb)], closed=True, facecolor=HELLBLAU, edgecolor="none"))
    ax.add_patch(Polygon([(lx, my + halb), (sx, my), (lx, my - halb)], closed=True, facecolor=HELLBLAU, edgecolor="none"))
    for s in (1, -1):
        ax.plot([1.14, lx, sx], [my, my + s * halb, my], color=BLAU, linewidth=1.1)
    linse(ax, lx, halb + 0.12, 0.3, my)
    sensor(ax, sx, 0.8, my)
    # ein Pixel, vergrößert
    px, py, kante = 8.35, my - 0.65, 1.3
    ax.plot([sx, px], [my + 0.04, py + kante], color=NEBEN, linewidth=0.6)
    ax.plot([sx, px], [my - 0.04, py], color=NEBEN, linewidth=0.6)
    ax.add_patch(Rectangle((px, py), kante, kante, facecolor=HELLGRAU, edgecolor=TEXT, linewidth=1.0))
    zufall = np.random.default_rng(3)
    punkte = zufall.uniform(0.1, 0.9, size=(round(photonen * 0.3), 2)) * kante
    ax.plot(px + punkte[:, 0], py + punkte[:, 1], "o", color=BLAU, markersize=2.6)
    texte = (
        (0.9, f"① Licht am Motiv\nE = {de(lux, 0)} lx"),
        (2.92, f"② matte Fläche,\n{de(rho * 100, 0)} % zurück:\nL = ρE/π\n= {de(leuchtdichte)} cd/m²"),
        (4.95, f"③ Objektiv f/{de(g['blende'])}\nbündelt: 0,65·L/N²\n= {de(am_sensor)} lx\nauf dem Sensor"),
        (7.1, f"④ in {de(t_s * 1000, 0)} ms:\nH = {de(belichtung, 4)} lx·s"),
        (9.0, f"⑤ ein Pixel ({de(g['pixel_um'])} µm):\n{de(photonen, 0)} Photonen,\n{de(photonen * 0.3, 0)} Elektronen"),
    )
    for x, text in texte:
        ax.text(x, 1.75, text, ha="center", va="top", fontsize=8.3, color=TEXT, linespacing=1.35)
    ax.set_title("Vom Licht zum Elektron: ein Beispiel in fünf Schritten", loc="left", fontsize=11, color=TEXT)
    speichern(fig, "lichtweg.svg")


def bild_lichtkegel() -> None:
    """Blendenzahl als Lichtkegel: f/2, f/4 und f/2 in doppelter Größe."""
    fig, ax = plt.subplots(figsize=(7, 3.0))
    leere_achse(ax, (-2.6, 27.2), (-6.6, 5.2), gleich=True)
    faelle = (
        (1.0, 4.0, 2.0, 1.35, "f/2", "Blendenzahl\nN = f/A = 2"),
        (9.6, 4.0, 1.0, 1.35, "f/4", "halbe Öffnung:\nein Viertel des Lichts"),
        (17.6, 8.0, 4.0, 2.5, "f/2, doppelt so groß", "gleicher Kegel:\ngleich viel Licht je Fläche,\nviermal so viel insgesamt"),
    )
    for x, f, a, halb, name, text in faelle:
        optische_achse(ax, x - 1.3, x + f + 0.6)
        ax.add_patch(Polygon([(x - 2.2, a / 2), (x, a / 2), (x + f, 0), (x, -a / 2), (x - 2.2, -a / 2)], closed=True,
                             facecolor=HELLBLAU, edgecolor="none", zorder=2))
        for s in (1, -1):
            ax.plot([x - 2.2, x, x + f], [s * a / 2, s * a / 2, 0], color=BLAU, linewidth=1.1, zorder=3)
            ax.add_patch(Rectangle((x - 0.42, s * a / 2), 0.2, s * (halb + 0.35 - a / 2), facecolor=TEXT, edgecolor="none", zorder=6))
        linse(ax, x, halb, 0.22 * halb + 0.2)
        sensor(ax, x + f, halb * 0.85)
        mass(ax, (x - 1.7, -a / 2), (x - 1.7, a / 2), "A", versatz=(-5, 0), ha="right", va="center")
        mass(ax, (x, -halb - 0.75), (x + f, -halb - 0.75), "f", versatz=(0, -3), va="top")
        ax.text(x + f / 2 - 0.6, 4.9, name, ha="center", va="top", fontsize=10.5, color=TEXT, fontweight="bold")
        ax.text(x + f / 2 - 0.6, -4.3, text, ha="center", va="top", fontsize=8.8, color=TEXT, linespacing=1.3)
    speichern(fig, "lichtkegel.svg")


def bild_blendenreihe() -> None:
    """Die Blendenreihe: jede Stufe halbiert die Fläche der Öffnung."""
    fig, ax = plt.subplots(figsize=(7, 2.6))
    reihe = (1.0, 1.4, 2.0, 2.8, 4.0, 5.6, 8.0, 11.0)
    schritt, radius = 2.0, 0.9
    leere_achse(ax, (-1.2, schritt * (len(reihe) - 1) + 1.2), (-3.0, 2.3), gleich=True)
    for i, n in enumerate(reihe):
        genau = math.sqrt(2) ** i                     # die gerundeten Namen stehen für Potenzen von √2
        ax.add_patch(Circle((i * schritt, 0), radius, facecolor=HELLGRAU, edgecolor=NEBEN, linewidth=0.8))
        ax.add_patch(Circle((i * schritt, 0), radius / genau, facecolor=BLAU, edgecolor="none"))
        ax.text(i * schritt, -1.15, f"f/{de(n, 0) if n == int(n) else de(n)}", ha="center", va="top", fontsize=9.5, color=TEXT)
        ax.text(i * schritt, -1.75, "1" if i == 0 else f"1/{2 ** i}", ha="center", va="top", fontsize=9, color=NEBEN)
    ax.text(-1.2, -2.45, "Licht je Fläche, bezogen auf f/1. Jeder Schritt nach rechts: Durchmesser durch √2, Licht halbiert.",
            ha="left", va="top", fontsize=8.8, color=TEXT)
    stelle = 2 * math.log2(GERAETE["Pixel 10"]["blende"]) * schritt
    ax.plot([stelle], [1.25], "v", color=ORANGE, markersize=8)
    ax.text(stelle, 1.5, "Pixel 10: f/1,7 (fest)", ha="center", va="bottom", fontsize=9, color=TEXT)
    speichern(fig, "blendenreihe.svg")


def testmotiv(n: int = 96, kreis_x: float = 26.0) -> np.ndarray:
    """Testmotiv aus Kreis, grauer Fläche und drei Streifenmustern; Werte 0 bis 1, die hellen Flächen sind 1."""
    yy, xx = np.mgrid[0:n, 0:n]
    motiv = np.full((n, n), 0.45)
    motiv[(xx - kreis_x) ** 2 + (yy - 30) ** 2 < 17 ** 2] = 1.0
    for x0, periode in ((54, 12), (54, 6), (54, 3)):
        zeilen = {12: (8, 34), 6: (40, 62), 3: (68, 88)}[periode]
        streifen = ((xx - x0) % periode) < periode / 2
        motiv[(yy >= zeilen[0]) & (yy < zeilen[1]) & (xx >= x0) & (xx < 90) & streifen] = 1.0
    motiv[(yy >= 62) & (yy < 86) & (xx >= 8) & (xx < 44)] = 0.72
    return motiv


def bild_rauschen_bilder() -> None:
    """Wie ein Rauschabstand aussieht: dasselbe Motiv, gezählt mit immer mehr Elektronen."""
    n = 96
    motiv = testmotiv(n)
    stufen = (4, 25, 100, 1600)
    zufall = np.random.default_rng(1)
    fig, achsen = plt.subplots(2, len(stufen), figsize=(7, 3.95))
    for spalte, mittel in enumerate(stufen):
        gezaehlt = zufall.poisson(motiv * mittel).astype(float)
        zusammen = gezaehlt.reshape(n // 2, 2, n // 2, 2).sum(axis=(1, 3))
        for zeile_nr, (bild, e) in enumerate(((gezaehlt, mittel), (zusammen, 4 * mittel))):
            ax = achsen[zeile_nr, spalte]
            ax.imshow(bild / e, cmap="gray", vmin=0, vmax=1.7, interpolation="nearest")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.grid(False)
            for rand in ax.spines.values():
                rand.set_visible(False)
            kopf = f"{e} e⁻ je Pixel" if zeile_nr == 0 else f"vier zusammen: {e} e⁻"
            ax.set_title(f"{kopf}\nRauschabstand {de(math.sqrt(e), 0)}", fontsize=8.3, color=TEXT, linespacing=1.3)
    fig.suptitle("Dasselbe Motiv, nur Photonenrauschen: Elektronen in den hellen Flächen", x=0.02, ha="left",
                 fontsize=10.5, color=TEXT)
    fig.subplots_adjust(hspace=0.38, wspace=0.2, top=0.84)
    speichern(fig, "rauschen_bilder.svg")


def bild_signal_rauschen() -> None:
    """Signal und Rauschen einzeln: woraus Rauschabstand und Dynamikumfang entstehen."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    auslese, voll = KLEIN_AUSLESE, KLEIN_VOLL
    e = np.logspace(0, math.log10(voll), 300)
    ax.plot(e, e, color=BLAU, label="Signal")
    ax.plot(e, np.sqrt(e + auslese**2), color=ORANGE, label="Rauschen gesamt")
    ax.plot(e, np.sqrt(e), color=ORANGE, linewidth=1.1, linestyle=(0, (4, 3)))
    ax.plot(e, np.full_like(e, auslese), color=ORANGE, linewidth=1.1, linestyle=(0, (1, 2)))
    ax.text(500, auslese / 1.25, f"Ausleserauschen {de(auslese)} e⁻", fontsize=9, color=TEXT, va="top", ha="center")
    ax.text(1500, math.sqrt(1500) * 0.62, "Photonenrauschen √N", fontsize=9, color=TEXT, va="top", ha="center", rotation=18)
    ax.text(260, 420, "Signal", fontsize=9, color=TEXT, ha="right", va="bottom", rotation=36)
    ax.text(60, 13.5, "Rauschen gesamt", fontsize=9, color=TEXT, ha="center", va="bottom", rotation=14)
    # Rauschabstand als senkrechter Abstand
    bei = 400.0
    ax.annotate("", xy=(bei, bei), xytext=(bei, math.sqrt(bei + auslese**2)),
                arrowprops=dict(arrowstyle="<->", color=TEXT, linewidth=1.0, shrinkA=0, shrinkB=0))
    ax.text(bei * 1.12, 90, f"Rauschabstand\nbei {de(bei, 0)} e⁻:\n{de(bei, 0)} / {de(math.sqrt(bei + auslese**2), 0)} ≈ {de(bei / math.sqrt(bei + auslese**2), 0)}",
            fontsize=9, color=TEXT, va="center", ha="left", linespacing=1.3)
    # Bereiche
    grenze = auslese**2
    ax.axvline(grenze, color=GITTER, linewidth=1.2)
    ax.text(grenze / 1.15, 0.72, "Auslese-\nrauschen\nüberwiegt", fontsize=8.5, color=NEBEN, ha="right", va="bottom", linespacing=1.25)
    ax.text(grenze * 1.15, 0.72, "Photonenrauschen überwiegt", fontsize=8.5, color=NEBEN, ha="left", va="bottom")
    ax.axvline(voll, color=NEBEN, linewidth=0.9, linestyle=(0, (4, 3)))
    ax.text(voll / 1.12, 420, f"Sättigung\n{voll:,.0f} e⁻".replace(",", " "), fontsize=9, color=TEXT, ha="right", va="bottom", linespacing=1.25)
    # Dynamikumfang: vom Ausleserauschen bis zur Sättigung, auf der Signalachse
    ax.annotate("", xy=(voll, 2.2e4), xytext=(auslese, 2.2e4),
                arrowprops=dict(arrowstyle="<->", color=TEXT, linewidth=1.0, shrinkA=0, shrinkB=0))
    ax.plot([auslese, auslese], [auslese, 2.2e4], color=NEBEN, linewidth=0.6)
    ax.plot([auslese], [auslese], "o", color=BLAU, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=6)
    ax.text(math.sqrt(auslese * voll), 2.7e4, f"Dynamikumfang: {voll:,.0f} / {de(auslese)} ≈ {de(voll / auslese, 0)} ≈ {de(math.log2(voll / auslese))} Blendenstufen".replace(",", " ", 1),
            fontsize=9, color=TEXT, ha="center", va="bottom")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1, 9000)
    ax.set_ylim(0.6, 8e4)
    ax.set_xlabel("Photoelektronen je Pixel und Belichtung (N)")
    ax.set_ylabel("Elektronen")
    ax.set_title("Signal und Rauschen eines Handypixels (Werte des Pixel 2)", loc="left", fontsize=11, color=TEXT)
    speichern(fig, "signal_rauschen.svg")


def bild_verstaerkung() -> None:
    """Schema der Signalkette: wo Rauschen dazukommt und wo analog und digital verstärkt wird."""
    fig, ax = plt.subplots(figsize=(7, 3.4))
    leere_achse(ax, (0, 10), (0, 5.0))
    kaesten = (
        (0.05, "Fotodiode", "Licht\nwird zu\nElektronen", HELLGRAU),
        (2.05, "Auslesen", "Elektronen\nwerden\nSpannung", HELLGRAU),
        (4.05, "Verstärker", "analog, × g\n(ISO bis zur\nanalogen\nGrenze)", HELLBLAU),
        (6.05, "Wandler", "Spannung\nwird Zahl", HELLGRAU),
        (8.05, "Rechnen", "digital, × d\n(ISO darüber,\nBoost)", HELLORANGE),
    )
    breite, unten, hoehe = 1.75, 1.25, 2.05
    for i, (x, kopf, text, farbe) in enumerate(kaesten):
        ax.add_patch(FancyBboxPatch((x + 0.05, unten), breite - 0.1, hoehe, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    facecolor=farbe, edgecolor=NEBEN, linewidth=0.9))
        ax.text(x + breite / 2, unten + hoehe - 0.2, kopf, ha="center", va="top", fontsize=9.2, color=TEXT, fontweight="bold")
        ax.text(x + breite / 2, unten + hoehe - 0.62, text, ha="center", va="top", fontsize=8.2, color=TEXT, linespacing=1.3)
        if i:
            pfeil(ax, (x - 0.22, unten + hoehe / 2), (x + 0.03, unten + hoehe / 2), TEXT, 1.1)
    for x, text in ((0.92, "Photonen-\nrauschen √N"), (2.92, "Rauschen vor\ndem Verstärker: σ₁"), (6.92, "Rauschen nach\ndem Verstärker: σ₂")):
        pfeil(ax, (x, 3.95), (x, unten + hoehe + 0.04), ORANGE, 1.2)
        ax.text(x, 4.02, text, ha="center", va="bottom", fontsize=8.4, color=TEXT, linespacing=1.3)
    ax.text(0.1, 0.95, "Auf den Eingang bezogen, in Elektronen: σ₁ bleibt, σ₂ wird durch g geteilt. Analoge Verstärkung\n"
            "drückt also den Anteil σ₂. Digitale Verstärkung d vergrößert Signal und Rauschen gleich.",
            ha="left", va="top", fontsize=8.4, color=TEXT, linespacing=1.4)
    speichern(fig, "verstaerkung.svg")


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
    print("Beugung und Pixelraster: Kontrast einer fehlerfreien Kreisöffnung am feinsten darstellbaren Muster (Periode = 2 Pixel)")
    for name, g in GERAETE.items():
        grenze = 1 / (0.55 * g["blende"])
        zeile(name, "Grenze", de(grenze, 2), "Perioden/µm = Periode", de(1 / grenze, 2), "µm; Rayleigh-Abstand", de(1.22 * 0.55 * g["blende"], 2), "µm")
        for kante in (g["pixel_um"], g["zusammen"] * g["pixel_um"], g["f_mm"] * 1000 / g["f_px"]):
            zeile("  Pixel", de(kante, 2), "µm: Kontrast", de(100 * float(kontrast_beugung(1 / (2 * kante), g["blende"])), 0), "%")
    for blende in (4, 8, 16):
        zeile(f"Kleinbild 6 µm, f/{blende}: Kontrast", de(100 * float(kontrast_beugung(1 / 12, blende)), 0), "%")
    print("Äquivalenz: gleiche Lichtmenge im ganzen Bild hat Kleinbild bei ISO × Formatfaktor²")
    for name, g in GERAETE.items():
        zeile(name, "Faktor", de(g["crop"] ** 2, 0), "; ISO 100 am Handy ↔ ISO", de(100 * g["crop"] ** 2, 0), "an Kleinbild")
    print("Brennweite in Pixeln als Maßstab: Pixel je Zentimeter in 1, 3 und 4 m Abstand")
    for name, g in GERAETE.items():
        zeile(name, *(de(g["f_px"] * 0.01 / z, 1) for z in (1.0, 3.0, 4.0)))
    print("Perspektive: Größenverhältnis hinten/vorn bei 10 cm Tiefe:", *(f"{z} m: {de(100 * z / (z + 0.1), 0)} %" for z in (0.3, 0.5, 1.0, 1.5, 3.0)))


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


def bild_bildwinkel() -> None:
    """Bildwinkel aus Sensorbreite und Brennweite, drei Fälle."""
    fig, ax = plt.subplots(figsize=(7, 2.9))
    leere_achse(ax, (0.2, 27.0), (-4.6, 3.6), gleich=True)
    faelle = (
        (4.0, 3.0, 4.0, "Sensorbreite w,\nBrennweite f"),
        (13.4, 3.0, 2.0, "halber Sensor,\ngleiche Brennweite:\nkleinerer Winkel"),
        (22.6, 1.5, 2.0, "halber Sensor,\nhalbe Brennweite:\nderselbe Winkel"),
    )
    weit = 3.2
    for x, f, w, text in faelle:
        steigung = w / 2 / f
        optische_achse(ax, x - weit - 0.3, x + f + 0.5)
        ax.add_patch(Polygon([(x, 0), (x - weit, weit * steigung), (x - weit, -weit * steigung)], closed=True,
                             facecolor=HELLBLAU, edgecolor="none", zorder=2))
        for s in (1, -1):
            ax.plot([x - weit, x, x + f], [s * weit * steigung, 0, -s * w / 2], color=BLAU, linewidth=1.1, zorder=3)
        linse(ax, x, 0.75, 0.3)
        sensor(ax, x + f, w / 2)
        halb = math.degrees(math.atan(steigung))
        ax.add_patch(Arc((x, 0), 3.0, 3.0, theta1=180 - halb, theta2=180 + halb, color=TEXT, linewidth=0.9, zorder=6))
        ax.text(x - 1.85, 0.12, "α", ha="right", va="bottom", fontsize=10, color=TEXT)
        mass(ax, (x + f + 0.55, -w / 2), (x + f + 0.55, w / 2), "w", versatz=(4, 0), ha="left", va="center")
        mass(ax, (x, -2.45), (x + f, -2.45), "f", versatz=(0, -3), va="top")
        ax.text(x - 0.2, 3.5, f"α = {de(2 * halb, 0)}°", ha="center", va="top", fontsize=10, color=TEXT, fontweight="bold")
        ax.text(x - 0.2, -3.25, text, ha="center", va="top", fontsize=8.6, color=TEXT, linespacing=1.3)
    speichern(fig, "bildwinkel.svg")


def bild_aequivalenz() -> None:
    """Drei Kameras im selben Maßstab: Handy, Kleinbild mit gleicher Öffnung, Kleinbild mit gleicher Blendenzahl."""
    g = GERAETE["Pixel 10"]
    kb_f = g["kb_mm"]
    faelle = (
        (3.0, g["f_mm"], g["pupille_mm"], g["diag_mm"],
         f"Pixel 10\n{de(g['f_mm'])} mm, f/{de(g['blende'])}\nÖffnung {de(g['pupille_mm'])} mm"),
        (20.0, kb_f, g["pupille_mm"], KB_DIAGONALE,
         f"Kleinbild\n{de(kb_f, 0)} mm, f/{de(g['blende'] * g['crop'])}\nÖffnung {de(g['pupille_mm'])} mm\n"
         "→ gleiches Bild\nwie das Handy"),
        (58.0, kb_f, kb_f / g["blende"], KB_DIAGONALE,
         f"Kleinbild\n{de(kb_f, 0)} mm, f/{de(g['blende'])}\nÖffnung {de(kb_f / g['blende'])} mm\n"
         f"→ {de(g['crop'] ** 2, 0)}-mal so viel Licht,\nweniger Schärfentiefe"),
    )
    fig, ax = plt.subplots(figsize=(7, 4.7))
    leere_achse(ax, (-4, 90), (-44, 25), gleich=True)
    for x, f, a, diag, text in faelle:
        optische_achse(ax, x - 2.5, x + f + 2)
        ax.add_patch(Polygon([(x - 3, a / 2), (x, a / 2), (x + f, 0), (x, -a / 2), (x - 3, -a / 2)], closed=True,
                             facecolor=HELLBLAU, edgecolor="none", zorder=2))
        for s in (1, -1):
            ax.plot([x - 3, x, x + f], [s * a / 2, s * a / 2, 0], color=BLAU, linewidth=1.0, zorder=3)
            ax.plot([x, x + f], [0, s * diag / 2], color=NEBEN, linewidth=0.7, zorder=2)
        linse(ax, x, a / 2 + 0.5, 0.5 + 0.12 * a)
        sensor(ax, x + f, diag / 2)
        ax.text(x + f / 2, -25.5, text, ha="center", va="top", fontsize=8.6, color=TEXT, linespacing=1.35)
    ax.plot([-2, 8], [21, 21], color=TEXT, linewidth=1.5)
    ax.text(3, 22, "10 mm", ha="center", va="bottom", fontsize=9, color=TEXT)
    ax.set_title("Dreimal derselbe Bildwinkel (82°), im selben Maßstab", loc="left", fontsize=11, color=TEXT)
    speichern(fig, "aequivalenz.svg")


def bessel_j1(x: np.ndarray) -> np.ndarray:
    """Bessel-Funktion erster Ordnung über ihr Integral, J₁(x) = (1/π) ∫ cos(τ − x sin τ) dτ von 0 bis π."""
    tau = np.linspace(0, np.pi, 600)
    werte = np.cos(tau[None, :] - np.asarray(x, dtype=float)[:, None] * np.sin(tau)[None, :])
    return (werte[:, :-1] + werte[:, 1:]).sum(axis=1) * (tau[1] - tau[0]) / (2 * np.pi)


def airy(r_um: np.ndarray, blende: float, lam_um: float = 0.55) -> np.ndarray:
    """Helligkeit im Beugungsbild eines Punktes, auf 1 in der Mitte bezogen: (2·J₁(x)/x)², x = π·r/(λ·N)."""
    x = np.maximum(np.pi * np.abs(r_um) / (lam_um * blende), 1e-6)
    return (2 * bessel_j1(x) / x) ** 2


def kontrast_beugung(perioden_je_um: np.ndarray | float, blende: float, lam_um: float = 0.55) -> np.ndarray | float:
    """Kontrastübertragung der fehlerfreien Kreisöffnung: Überdeckung zweier Kreisscheiben (Kapitel 2)."""
    nu = np.clip(np.asarray(perioden_je_um, dtype=float) * lam_um * blende, 0, 1)
    return 2 / np.pi * (np.arccos(nu) - nu * np.sqrt(1 - nu * nu))


def bild_beugung_pixel() -> None:
    g = GERAETE["Pixel 10"]
    blende, lam = g["blende"], 0.55
    video_um = g["f_mm"] * 1000 / g["f_px"]
    raster = ((g["pixel_um"], f"Sensor {de(g['pixel_um'])} µm"), (g["zusammen"] * g["pixel_um"], f"zusammengefasst {de(g['zusammen'] * g['pixel_um'])} µm"),
              (video_um, f"Video 1080p {de(video_um)} µm"))
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.9), gridspec_kw=dict(width_ratios=(1.15, 1), wspace=0.32))
    r = np.linspace(-3.4, 3.4, 681)
    links.plot(r, airy(r, blende, lam), color=BLAU)
    d = 2.44 * lam * blende
    links.annotate("", xy=(d / 2, 0.5), xytext=(-d / 2, 0.5), arrowprops=dict(arrowstyle="<->", color=TEXT, linewidth=0.9, shrinkA=0, shrinkB=0))
    for s in (1, -1):
        links.plot([s * d / 2, s * d / 2], [0, 0.5], color=NEBEN, linewidth=0.7)
    links.text(0.75, 0.84, f"Scheibchen bis zum\nersten Minimum:\n{de(d)} µm", ha="left", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
    for i, (kante, name) in enumerate(raster):
        oben = -0.1 - i * 0.2
        k = np.arange(-math.ceil(3.4 / kante) - 1, math.ceil(3.4 / kante) + 2)
        for j in k:
            links.add_patch(Rectangle((j * kante - kante / 2, oben - 0.085), kante, 0.085, facecolor=HELLBLAU if j % 2 else "#a9cbf3",
                                      edgecolor="white", linewidth=0.6, clip_on=True))
        links.text(-3.3, oben - 0.1, name, ha="left", va="top", fontsize=8.3, color=TEXT)
    links.set_xlim(-3.4, 3.4)
    links.set_ylim(-0.74, 1.06)
    links.set_yticks([0, 0.5, 1.0])
    links.set_yticklabels(["0", "0,5", "1"])
    links.set_xlabel("Ort auf dem Sensor (µm)")
    links.set_ylabel("Helligkeit")
    links.yaxis.set_label_coords(-0.16, 0.7)
    links.grid(False)
    links.set_title("Bild eines Punktes, darunter die Pixelraster", loc="left", fontsize=9.5, color=TEXT)
    grenze = 1 / (lam * blende)
    nu = np.linspace(0, grenze, 300)
    rechts.plot(nu, kontrast_beugung(nu, blende, lam), color=BLAU)
    for (kante, name), versatz in zip(raster, ((6, 8), (6, 8), (8, 4))):
        f_ny = 1 / (2 * kante)
        wert = float(kontrast_beugung(f_ny, blende, lam))
        rechts.plot([f_ny, f_ny], [0, wert], color=NEBEN, linewidth=0.8)
        rechts.plot([f_ny], [wert], "o", color=BLAU, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=5)
        rechts.annotate(f"{name.rsplit(' ', 2)[-2]} µm: {de(wert * 100, 0)} %", (f_ny, wert), textcoords="offset points", xytext=versatz,
                        fontsize=8.6, color=TEXT)
    rechts.set_xlim(0, grenze * 1.02)
    rechts.set_ylim(0, 1.05)
    rechts.set_yticks([0, 0.5, 1.0])
    rechts.set_yticklabels(["0", "0,5", "1"])
    rechts.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    rechts.set_xticklabels(["0", "0,2", "0,4", "0,6", "0,8", "1"])
    rechts.set_xlabel("Feinheit des Musters (Perioden je µm)")
    rechts.set_ylabel("übertragener Kontrast")
    rechts.set_title("Kontrast am feinsten Muster", loc="left", fontsize=9.5, color=TEXT)
    fig.suptitle(f"Beugung an f/{de(blende)} bei 550 nm, fehlerfreies Objektiv", x=0.06, y=1.0, ha="left", fontsize=11, color=TEXT)
    speichern(fig, "beugung_pixel.svg")


def bild_sensorausschnitt() -> None:
    """Welchen Teil des Sensors Foto, Video und Zoom nutzen (Pixel 10, Nenngrößen)."""
    g = GERAETE["Pixel 10"]
    b, h = g["sensor_mm"]
    breite = g["f_mm"] * VIDEO[0] / g["f_px"]
    hoehe = breite * VIDEO[1] / VIDEO[0]
    fig, ax = plt.subplots(figsize=(7, 3.5))
    leere_achse(ax, (-3.4, 8.6), (-2.75, 2.75), gleich=True)
    ax.add_patch(Rectangle((-b / 2, -h / 2), b, h, facecolor=HELLGRAU, edgecolor=NEBEN, linewidth=1.2))
    ax.add_patch(Rectangle((-b / 2, -b * 9 / 32), b, b * 9 / 16, fill=False, edgecolor=NEBEN, linewidth=1.0, linestyle=(0, (4, 3))))
    ax.add_patch(Rectangle((-breite / 2, -hoehe / 2), breite, hoehe, facecolor=BLAU, alpha=0.25, edgecolor="none"))
    ax.add_patch(Rectangle((-breite / 2, -hoehe / 2), breite, hoehe, fill=False, edgecolor=BLAU, linewidth=1.6))
    ax.add_patch(Rectangle((-breite / 4, -hoehe / 4), breite / 2, hoehe / 2, fill=False, edgecolor=ORANGE, linewidth=1.6))
    eintraege = (
        ((b / 2, h / 2 - 0.15), 2.1, f"Sensor, Foto 4:3\n{de(b)} × {de(h)} mm, 82°", NEBEN),
        ((b / 2, b * 9 / 32 - 0.25), 0.9, "16:9 bei voller Breite\n(wären 77°)", NEBEN),
        ((breite / 2, -0.4), -0.35, f"Video 1080p, gemessen:\n{de(breite)} × {de(hoehe)} mm, 73°", BLAU),
        ((breite / 4, -hoehe / 4 + 0.1), -1.75, "Zoom 2: ein Viertel der\nFläche und des Lichts", ORANGE),
    )
    for punkt, y, text, farbe in eintraege:
        ax.annotate(text, xy=punkt, xytext=(4.1, y), fontsize=8.8, color=TEXT, va="center", linespacing=1.3,
                    arrowprops=dict(arrowstyle="-", color=farbe, linewidth=0.9, shrinkB=0))
    ax.set_title("Pixel 10, Hauptkamera: was Foto, Video und Zoom vom Sensor nutzen", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "sensorausschnitt.svg")


def bild_perspektive() -> None:
    """Perspektive hängt am Standort: zwei gleich große Gegenstände, 10 cm hintereinander."""
    fig, achsen = plt.subplots(2, 1, figsize=(7, 3.9), gridspec_kw=dict(hspace=0.3))
    halb = 0.08
    for ax, nah, kopf in zip(achsen, (0.3, 1.5), ("Standort nah: 0,3 m bis zum vorderen Gegenstand",
                                                   "Standort fern: 1,5 m, dafür fünffache Brennweite")):
        fern = nah + 0.1
        leere_achse(ax, (-1.72, 0.78), (-0.24, 0.24), gleich=True)
        ax.plot([-1.72, 0.0], [0, 0], color=NEBEN, linewidth=0.6, linestyle=(0, (9, 3, 1.5, 3)))
        for z, farbe, hell in ((fern, ORANGE, HELLORANGE), (nah, BLAU, HELLBLAU)):
            ax.add_patch(Polygon([(0, 0), (-z, halb), (-z, -halb)], closed=True, facecolor=hell, edgecolor=farbe, linewidth=0.8, alpha=0.85))
            ax.plot([-z, -z], [-halb, halb], color=farbe, linewidth=3.5, solid_capstyle="butt")
        ax.add_patch(Rectangle((0, -0.05), 0.09, 0.1, facecolor=TEXT, edgecolor="none"))
        ax.text(0.045, -0.075, "Kamera", ha="center", va="top", fontsize=8, color=TEXT)
        # das Ergebnis im Bild: Balken, der vordere in beiden Fällen gleich groß
        gross = 0.13
        for x, hoehe, farbe, name in ((0.42, gross, BLAU, "vorn"), (0.58, gross * nah / fern, ORANGE, "hinten")):
            ax.plot([x, x], [-hoehe, hoehe], color=farbe, linewidth=9, solid_capstyle="butt")
            ax.text(x, -0.155, name, ha="center", va="top", fontsize=8, color=TEXT)
        ax.text(0.5, 0.16, "im Bild", ha="center", va="bottom", fontsize=8.6, color=TEXT)
        ax.text(0.68, 0, f"hinten ist\n{de(100 * nah / fern, 0)} % so groß\nwie vorn", ha="left", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
        ax.set_title(kopf, loc="left", fontsize=9.5, color=TEXT)
    speichern(fig, "perspektive.svg")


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
    g = GERAETE["Pixel 10"]
    print("Unschärfe, in die Schärfeebene zurückgerechnet: A · |s0/s − 1| (Pixel 10)")
    for s0, s in ((3.8, 1e9), (3.8, 0.6), (1.25, 1e9), (1.25, 3.0), (0.5, 1e9)):
        zeile(f"Fokus {de(s0, 2)} m, Punkt", "∞" if s > 1e6 else f"{de(s)} m", de(g["pupille_mm"] * abs(s0 / s - 1), 1), "mm")
    print("Exakte Bildweite gegen Näherung f + f²·D (Pixel 10), in µm über f")
    for d in (1, 2, 10):
        f_m = g["f_mm"] / 1000
        zeile(f"{d} dpt", de((1 / (1 / f_m - d) - f_m) * 1e6, 2), "exakt;", de(f_m**2 * d * 1e6, 2), "Näherung")
    zeile("Brechkraft des Objektivs", de(1000 / g["f_mm"], 0), "dpt")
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


def bild_abbildung_linse() -> None:
    """Bildkonstruktion an der dünnen Linse mit den drei ausgezeichneten Strahlen."""
    fig, ax = plt.subplots(figsize=(7, 3.7))
    leere_achse(ax, (-3.75, 2.5), (-1.68, 1.55), gleich=True)
    f, s, hoch = 1.0, 3.0, 1.0
    s_bild = 1 / (1 / f - 1 / s)
    tief = -hoch * s_bild / s
    optische_achse(ax, -3.7, 2.45)
    linse(ax, 0, 1.3, 0.24)
    strahlen = (
        (BLAU, [(-s, hoch), (0, hoch), (s_bild, tief)], "1", (-1.6, hoch + 0.05)),
        (ORANGE, [(-s, hoch), (s_bild, tief)], "2", (-1.6, hoch * 1.6 / 3 + 0.1)),
        (AQUA, [(-s, hoch), (0, tief), (s_bild, tief)], "3", (-1.6, hoch * 0.3 - 0.27)),
    )
    for farbe, punkte, nummer, ort in strahlen:
        ax.plot(*zip(*punkte), color=farbe, linewidth=1.5, zorder=3)
        ax.text(*ort, nummer, color=farbe, fontsize=10, fontweight="bold", ha="center", va="bottom")
    pfeil(ax, (-s, 0), (-s, hoch), TEXT, 2.0)
    pfeil(ax, (s_bild, 0), (s_bild, tief), TEXT, 2.0)
    ax.text(-s - 0.1, hoch / 2, "Gegenstand", ha="right", va="center", fontsize=9, color=TEXT, rotation=90)
    ax.text(s_bild + 0.1, tief / 2, "Bild", ha="left", va="center", fontsize=9, color=TEXT)
    for x in (-f, f):
        ax.plot([x], [0], "o", color=TEXT, markersize=4.5, zorder=6)
        ax.text(x, 0.09, "F", ha="center", va="bottom", fontsize=9, color=TEXT)
    mass(ax, (-f, -0.78), (0, -0.78), "f", versatz=(0, -3), va="top")
    mass(ax, (0, -0.78), (f, -0.78), "f", versatz=(0, -3), va="top")
    mass(ax, (-s, -1.3), (0, -1.3), "Gegenstandsweite s", versatz=(0, -3), va="top")
    mass(ax, (0, -1.3), (s_bild, -1.3), "Bildweite s′", versatz=(0, -3), va="top")
    speichern(fig, "abbildung_linse.svg")


def bild_linsenweg() -> None:
    """Weg der Linse beim Scharfstellen: über dem Abstand in Metern krumm, über Dioptrien gerade."""
    g = GERAETE["Pixel 10"]
    je_dpt = g["f_mm"] ** 2                              # µm je Dioptrie: f² in mm² ist f²·D in µm
    marken = (0.25, 0.5, 1.0, 2.0, 4.0)
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.4), sharey=True, gridspec_kw=dict(wspace=0.1))
    s = np.linspace(0.2, 6, 300)
    links.plot(s, je_dpt / s, color=BLAU)
    links.set_xlabel("Abstand des Motivs (m)")
    links.set_ylabel("Weg der Linse ab Stellung „unendlich“ (µm)")
    links.set_xlim(0, 6)
    links.text(0.96, 0.95, "über dem Abstand in Metern:\ngekrümmt", transform=links.transAxes, ha="right", va="top", fontsize=9, color=TEXT, linespacing=1.3)
    d = np.linspace(0, 5, 10)
    rechts.plot(d, je_dpt * d, color=BLAU)
    rechts.set_xlabel("Abstand des Motivs in Dioptrien (1/m)")
    rechts.set_xlim(0, 5)
    rechts.text(0.04, 0.95, "über den Dioptrien:\neine Gerade", transform=rechts.transAxes, ha="left", va="top", fontsize=9, color=TEXT, linespacing=1.3)
    for m in marken:
        for ax, x in ((links, m), (rechts, 1 / m)):
            ax.plot([x], [je_dpt / m], "o", color=BLAU, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=5)
        links.annotate(f"{de(m, 2).rstrip('0').rstrip(',')} m", (m, je_dpt / m), textcoords="offset points", xytext=(7, 3), fontsize=8.6, color=TEXT)
    rechts.plot([0], [0], "o", color=BLAU, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=5, clip_on=False)
    oben = rechts.secondary_xaxis("top")
    oben.set_xticks([0] + [1 / m for m in marken])
    oben.set_xticklabels(["∞"] + [de(m, 2).rstrip("0").rstrip(",") for m in marken])
    oben.set_xlabel("dieselben Abstände in Metern")
    links.set_ylim(0, 100)
    fig.suptitle(f"Pixel 10 (f ≈ {de(g['f_mm'])} mm): {de(je_dpt, 0)} µm Linsenweg je Dioptrie", x=0.06, y=1.08, ha="left", fontsize=11, color=TEXT)
    speichern(fig, "linsenweg.svg")


def bild_unschaerfekreis() -> None:
    """Strahlenbild zum Unschärfescheibchen; die beiden Hälften der Öffnung sind verschieden gefärbt."""
    f, s0 = 1.0, 3.0
    xs = 1 / (1 / f - 1 / s0)                            # Sensor steht in der Bildweite zur Schärfeebene
    faelle = (
        (1.8, 0.48, "Punkt näher als die Schärfeebene: sein scharfes Bild läge hinter dem Sensor"),
        (9.0, 0.48, "Punkt weiter weg: scharf schon vor dem Sensor, die beiden Hälften tauschen die Seite"),
        (1.8, 0.24, "Wie oben, halbe Öffnung: halbes Scheibchen"),
    )
    fig, achsen = plt.subplots(3, 1, figsize=(7, 6.3), gridspec_kw=dict(hspace=0.22))
    links = -3.55
    for nr, (ax, (s, a, kopf)) in enumerate(zip(achsen, faelle)):
        leere_achse(ax, (links, 2.75), (-0.95, 0.72))
        optische_achse(ax, links, 2.7)
        sb = 1 / (1 / f - 1 / s)                         # hier würde der Punkt scharf
        start = max(-s, links)
        am_sensor = a * (1 - xs / sb)                    # Höhe des Randstrahls der oberen Hälfte auf dem Sensor
        for vz, farbe, hell in ((1, BLAU, HELLBLAU), (-1, ORANGE, HELLORANGE)):
            y_start = vz * a * (1 - start / -s) if start > -s else 0.0
            ax.add_patch(Polygon([(start, y_start), (0, vz * a), (0, 0), (start, 0)], closed=True, facecolor=hell, edgecolor="none", zorder=2))
            ax.plot([start, 0], [y_start, vz * a], color=farbe, linewidth=1.2, zorder=3)
            if sb >= xs:
                ax.add_patch(Polygon([(0, vz * a), (xs, vz * am_sensor), (xs, 0), (0, 0)], closed=True, facecolor=hell, edgecolor="none", zorder=2))
                ax.plot([0, xs], [vz * a, vz * am_sensor], color=farbe, linewidth=1.2, zorder=3)
                ax.plot([xs, sb], [vz * am_sensor, 0], color=farbe, linewidth=1.0, linestyle=(0, (3, 2.5)), zorder=3)
            else:
                ax.add_patch(Polygon([(0, vz * a), (sb, 0), (0, 0)], closed=True, facecolor=hell, edgecolor="none", zorder=2))
                ax.add_patch(Polygon([(sb, 0), (xs, vz * am_sensor), (xs, 0)], closed=True, facecolor=hell, edgecolor="none", zorder=2))
                ax.plot([0, sb, xs], [vz * a, 0, vz * am_sensor], color=farbe, linewidth=1.2, zorder=3)
            ax.add_patch(Rectangle((-0.1, vz * a), 0.055, vz * (0.6 - a), facecolor=TEXT, edgecolor="none", zorder=6))
        linse(ax, 0, 0.56, 0.13)
        sensor(ax, xs, 0.52)
        ax.plot([-s0, -s0], [-0.5, 0.5], color=NEBEN, linewidth=0.9, linestyle=(0, (4, 3)))
        if start == -s:
            ax.plot([-s], [0], "o", color=TEXT, markersize=6, zorder=7)
            ax.text(-s, -0.1, "Punkt", ha="center", va="top", fontsize=8.6, color=TEXT)
        else:
            ax.text(links + 0.05, -0.36, "Punkt weit links\naußerhalb des Bildes", ha="left", va="top", fontsize=8.6, color=TEXT, linespacing=1.3)
        ax.plot([sb], [0], "o", markerfacecolor="white", markeredgecolor=TEXT, markersize=6, zorder=7)
        mass(ax, (xs + 0.13, -abs(am_sensor)), (xs + 0.13, abs(am_sensor)), "", versatz=(0, 0))
        ax.text(xs + 0.13, -abs(am_sensor) - 0.04, "b", ha="center", va="top", fontsize=9, color=TEXT)
        if nr == 0:
            ax.text(-s0, -0.54, "Schärfeebene", ha="center", va="top", fontsize=8.6, color=NEBEN)
            ax.text(xs, 0.56, "Sensor", ha="center", va="bottom", fontsize=8.6, color=TEXT)
            mass(ax, (-0.42, -a), (-0.42, a), "A", versatz=(-5, 0), ha="right", va="center")
            mass(ax, (0, -0.66), (xs, -0.66), "", versatz=(0, 0))
            ax.text(xs + 0.06, -0.66, "s₀′", ha="left", va="center", fontsize=9, color=TEXT)
            mass(ax, (0, -0.86), (sb, -0.86), "", versatz=(0, 0))
            ax.text(sb + 0.06, -0.86, "s′", ha="left", va="center", fontsize=9, color=TEXT)
        ax.set_title(kopf, loc="left", fontsize=9.3, color=TEXT)
    speichern(fig, "unschaerfekreis.svg")


def bild_schaerfebereich() -> None:
    """Schärfebereiche als Balken über einer Dioptrien-Achse; oben dieselbe Achse in Metern."""
    reihen = []
    for name, fokus, text in (("Pixel 10", 0.2651, "0,27 dpt (3,8 m)"), ("Pixel 10", 0.625, "0,63 dpt (1,6 m)"),
                              ("Pixel 10", 0.8, "0,80 dpt (1,25 m)"), ("Xiaomi 11T", 0.625, "0,63 dpt (1,6 m)")):
        g = GERAETE[name]
        halb = 2 / (g["f_px"] * g["pupille_mm"] / 1000)
        reihen.append((f"{name}, Fokus {text}", fokus, halb, BLAU))
    kb_h = 0.028**2 / (2.0 * 0.03e-3)
    reihen.append(("Vollformat 28 mm f/2, Fokus 0,33 dpt (3 m)", 1 / 3, 1 / kb_h, ORANGE))
    fig, ax = plt.subplots(figsize=(7, 3.9))
    for x0, x1, text in ((0.25, 1 / 3, "Raum"), (1 / 1.5, 1.0, "Büro"), (1.0, 1 / 0.6, "Optik-Blatt")):
        ax.axvspan(x0, x1, color=HELLGRAU, zorder=0)
        ax.text((x0 + x1) / 2, len(reihen) - 0.42, text, ha="center", va="center", fontsize=8.6, color=NEBEN)
    for i, (name, fokus, halb, farbe) in enumerate(reihen):
        y = len(reihen) - 1 - i
        ax.barh(y, min(fokus + halb, 2.2) - max(fokus - halb, 0), left=max(fokus - halb, 0), height=0.36, color=farbe, alpha=0.35, zorder=2)
        ax.plot([fokus], [y], "o", color=farbe, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=4)
        nah = 1 / (fokus + halb)
        fern = "∞" if fokus - halb <= 0 else f"{de(1 / (fokus - halb), 1)} m"
        ax.text(2.18, y - 0.3, f"{name}: scharf von {de(nah, 1)} m bis {fern}", ha="right", va="top", fontsize=8.6, color=TEXT)
    ax.set_xlim(0, 2.2)
    ax.set_ylim(-0.75, len(reihen) - 0.15)
    ax.set_yticks([])
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Abstand in Dioptrien (1/m); der Punkt ist der Fokus, der Balken reicht je ±1/H")
    ax.set_xticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xticklabels(["0", "0,5", "1", "1,5", "2"])
    oben = ax.secondary_xaxis("top")
    meter = (0.5, 0.6, 0.8, 1.0, 1.5, 2.0, 3.0, 4.0)
    oben.set_xticks([0] + [1 / m for m in meter][::-1])
    oben.set_xticklabels(["∞"] + [de(m, 1).replace(",0", "") for m in meter][::-1])
    oben.set_xlabel("Abstand (m)")
    oben.spines["top"].set_visible(True)
    speichern(fig, "schaerfebereich.svg")


def bild_fokus_brennweite() -> None:
    """Warum die Brennweite in Pixeln mit dem Fokus wächst: gleicher Winkel, längere Bildweite."""
    fig, ax = plt.subplots(figsize=(7, 3.5))
    leere_achse(ax, (-2.3, 5.6), (-1.35, 2.2), gleich=True)
    winkel = math.radians(20)
    fern, nah = 2.0, 2.55
    optische_achse(ax, -2.2, 3.2)
    ax.plot([-2.2, nah], [2.2 * math.tan(winkel), -nah * math.tan(winkel)], color=BLAU, linewidth=1.5, zorder=3)
    linse(ax, 0, 0.6, 0.2)
    sensor(ax, fern, 1.1, farbe="#9a9a9a")
    sensor(ax, nah, 1.1)
    for x, y in ((0, 1.85), (fern, 1.4), (nah, 1.85)):
        ax.plot([x, x], [0.65 if x == 0 else 1.1, y], color=NEBEN, linewidth=0.6)
    for x, farbe in ((fern, "#9a9a9a"), (nah, TEXT)):
        ax.plot([x], [-x * math.tan(winkel)], "o", color=BLAU, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=7)
    ax.add_patch(Arc((0, 0), 2.2, 2.2, theta1=-20, theta2=0, color=TEXT, linewidth=0.9, zorder=6))
    ax.text(1.2, -0.2, "θ", ha="left", va="center", fontsize=10, color=TEXT)
    mass(ax, (0, 1.32), (fern, 1.32), "s₀′ = f bei Fokus ∞", versatz=(0, 2), groesse=8.6)
    mass(ax, (0, 1.78), (nah, 1.78), "s₀′ = f·(1 + f·D₀) bei Fokus auf die Nähe", versatz=(0, 2), groesse=8.6)
    ax.annotate("Sensor bei Fokus ∞:\nPunkt bei f·tan θ", (fern, -fern * math.tan(winkel)), xytext=(3.25, 0.25), fontsize=8.6, color=TEXT,
                va="center", linespacing=1.3, arrowprops=dict(arrowstyle="-", color=NEBEN, linewidth=0.8))
    ax.annotate("Sensor bei Fokus auf die Nähe:\nPunkt bei s₀′·tan θ, weiter außen", (nah, -nah * math.tan(winkel)), xytext=(3.25, -0.95), fontsize=8.6,
                color=TEXT, va="center", linespacing=1.3, arrowprops=dict(arrowstyle="-", color=NEBEN, linewidth=0.8))
    ax.set_title("Scharfstellen schiebt das Objektiv vom Sensor weg (stark übertrieben)", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "fokus_brennweite.svg")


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


def bild_bewegung_geometrie() -> None:
    """Zentralprojektion eines bewegten Punktes: Weg im Bild = Weg in der Szene mal Bildweite durch Abstand."""
    fig, ax = plt.subplots(figsize=(7, 3.1))
    leere_achse(ax, (-4.5, 3.4), (-1.42, 1.5), gleich=True)
    z, weg, f = 3.4, 1.0, 1.5                            # Abstand, Weg des Punktes, Bildweite (Zeichnungsmaße)
    bild = f * weg / z
    optische_achse(ax, -4.4, f + 0.12)
    ax.add_patch(Polygon([(0, 0), (-z, 0), (-z, weg)], closed=True, facecolor=HELLBLAU, edgecolor="none", zorder=2))
    ax.add_patch(Polygon([(0, 0), (f, 0), (f, -bild)], closed=True, facecolor=HELLORANGE, edgecolor="none", zorder=2))
    ax.plot([-z, f], [weg, -bild], color=BLAU, linewidth=1.4, zorder=3)
    linse(ax, 0, 0.5, 0.15)
    sensor(ax, f, 0.8)
    ax.plot([-z], [0], "o", markerfacecolor="white", markeredgecolor=TEXT, markersize=7, zorder=7)
    ax.plot([-z], [weg], "o", color=TEXT, markersize=7, zorder=7)
    pfeil(ax, (-z - 0.22, 0.04), (-z - 0.22, weg - 0.04), TEXT, 1.4)
    ax.text(-z - 0.34, weg / 2, "Weg in der\nBelichtungszeit:\nv·t", ha="right", va="center", fontsize=9, color=TEXT, linespacing=1.3)
    ax.plot([f], [0], "o", markerfacecolor="white", markeredgecolor=ORANGE, markersize=6, zorder=7)
    ax.plot([f], [-bild], "o", color=ORANGE, markersize=6, zorder=7)
    ax.annotate("Weg auf dem Sensor:\nv·t·f/Z,\nin Pixeln f_px·v·t/Z", (f + 0.05, -bild / 2), xytext=(f + 0.32, -bild / 2 - 0.05), fontsize=9, color=TEXT,
                va="center", linespacing=1.3, arrowprops=dict(arrowstyle="-", color=NEBEN, linewidth=0.8))
    mass(ax, (-z, -0.95), (0, -0.95), "Abstand Z", versatz=(0, -3), va="top")
    mass(ax, (0, -0.95), (f, -0.95), "Bildweite ≈ f", versatz=(0, -3), va="top")
    ax.text(0, 0.6, "Objektiv", ha="center", va="bottom", fontsize=8.6, color=TEXT)
    ax.text(f, 0.86, "Sensor", ha="center", va="bottom", fontsize=8.6, color=TEXT)
    ax.set_title("Ähnliche Dreiecke: Der Weg wird im Verhältnis f : Z verkleinert", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "bewegung_geometrie.svg")


def verwischen(bild: np.ndarray, breite: float) -> np.ndarray:
    """Waagerechte Bewegungsunschärfe: Mittel über ein Fenster von `breite` Pixeln (auch gebrochen)."""
    if breite <= 1:
        return bild
    voll = int(math.floor((breite - 1) / 2))
    rest = (breite - 1 - 2 * voll) / 2
    kern = np.concatenate([[rest], np.ones(2 * voll + 1), [rest]]) / breite
    rand = len(kern) // 2
    gepolstert = np.pad(bild, ((0, 0), (rand, rand)), mode="edge")
    return np.array([np.convolve(z, kern, mode="valid") for z in gepolstert])


def tafel_muster(feld_px: int, spalten: int = 3, zeilen: int = 2) -> np.ndarray:
    """Ausschnitt eines Blatts nach Art der Optik-Tafel: Schachbrett, in den weißen Feldern ein Code aus 6 × 6 Zellen.

    Die Codes sind ausgewürfelt, keine echten ArUco-Marken; es geht nur um die Größe der Zellen.
    """
    zufall = np.random.default_rng(7)
    bild = np.ones((zeilen * feld_px, spalten * feld_px))
    zelle = feld_px * 0.75 / 6
    for zl in range(zeilen):
        for sp in range(spalten):
            y0, x0 = zl * feld_px, sp * feld_px
            if (zl + sp) % 2 == 0:
                bild[y0:y0 + feld_px, x0:x0 + feld_px] = 0.0
                continue
            bits = np.zeros((6, 6))
            bits[1:5, 1:5] = zufall.integers(0, 2, (4, 4))
            rand = feld_px * 0.125
            for i in range(6):
                for j in range(6):
                    ya, yb = (int(round(y0 + rand + k * zelle)) for k in (i, i + 1))
                    xa, xb = (int(round(x0 + rand + k * zelle)) for k in (j, j + 1))
                    bild[ya:yb, xa:xb] = bits[i, j]
    return bild


def bild_bewegung_muster() -> None:
    """Das Optik-Blatt in 0,8 m, mit 0,3 m/s bewegt: so sieht die Verwischung bei vier Belichtungszeiten aus."""
    f_px = GERAETE["Pixel 10"]["f_px"]
    abstand, v = 0.8, 0.3
    feld = int(round(f_px * 0.036 / abstand))            # 36-mm-Feld der Optik-Tafel in Pixeln
    muster = 0.08 + 0.84 * tafel_muster(feld)
    fig, achsen = plt.subplots(1, 4, figsize=(7, 1.95))
    for ax, ms in zip(achsen, (0, 5, 10, 30)):
        breite = f_px * v * ms / 1000 / abstand
        ax.imshow(verwischen(muster, breite), cmap="gray", vmin=0, vmax=1, interpolation="nearest")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for rand in ax.spines.values():
            rand.set_visible(False)
        ax.set_title("ruhig" if ms == 0 else f"{ms} ms: {de(breite)} Pixel", fontsize=9, color=TEXT)
    fig.suptitle(f"Optik-Blatt in 0,8 m, mit 0,3 m/s nach rechts bewegt (Feld {feld} Pixel, Zelle eines Codes {de(feld * 0.125)} Pixel)",
                 x=0.02, ha="left", fontsize=9.6, color=TEXT)
    fig.subplots_adjust(wspace=0.08, top=0.76)
    speichern(fig, "bewegung_muster.svg")


def bild_verschlusswinkel() -> None:
    """Belichtung als Teil der Bilddauer; die Balken sind zugleich die Spur eines gleichmäßig bewegten Punktes."""
    bild = 1000 / 30
    reihen = ((30.0, "30 ms, fast die ganze Bilddauer: lange Striche, kaum Lücken"),
              (bild / 2, "16,7 ms, die halbe Bilddauer: Strich und Lücke gleich lang"),
              (10.0, "10 ms"), (5.0, "5 ms: kurze Striche, lange Lücken"))
    fig, (links, ax) = plt.subplots(1, 2, figsize=(7, 3.5), gridspec_kw=dict(width_ratios=(1, 6.2), wspace=0.02))
    leere_achse(links, (-0.62, 0.62), (-0.55, len(reihen) - 0.45), gleich=True)
    for i, (ms, text) in enumerate(reihen):
        y = len(reihen) - 1 - i
        winkel = 360 * ms / bild
        links.add_patch(Circle((0, y), 0.36, facecolor="#8a8a8a", edgecolor=TEXT, linewidth=0.8))
        links.add_patch(Wedge((0, y), 0.36, 90 - winkel, 90, facecolor="white", edgecolor=TEXT, linewidth=0.8))
        links.plot([0], [y], "o", color=TEXT, markersize=2.5)
        links.text(0, y - 0.4, f"{winkel:.0f}°", ha="center", va="top", fontsize=8.6, color=TEXT)
        for k in range(3):
            ax.add_patch(Rectangle((k * bild, y - 0.13), ms, 0.26, facecolor=BLAU, edgecolor="none", alpha=0.85))
        ax.text(0.6, y + 0.2, text, ha="left", va="bottom", fontsize=8.6, color=TEXT, bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    for k in range(4):
        ax.axvline(k * bild, color=NEBEN, linewidth=0.8, linestyle=(0, (4, 3)), zorder=0)
    ax.set_xlim(-1, 3 * bild + 1)
    ax.set_ylim(-0.55, len(reihen) - 0.45)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xticks([0, bild, 2 * bild, 3 * bild])
    ax.set_xticklabels(["0", "33,3", "66,7", "100"])
    ax.set_xlabel("Zeit (ms) bei 30 Bildern je Sekunde; gestrichelt: Beginn eines Bildes")
    fig.suptitle("Blau: belichtet. Zugleich die Spur eines gleichmäßig bewegten Punktes im Film",
                 x=0.02, y=0.97, ha="left", fontsize=10.5, color=TEXT)
    speichern(fig, "verschlusswinkel.svg")


def bild_scherung() -> None:
    """Rolling Shutter: ein senkrechter Stab, der sich quer bewegt, steht in der Aufnahme schräg."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 2.95), gridspec_kw=dict(wspace=0.32))
    breite, hoehe, stab, schub = 16.0, 9.0, 1.6, 3.2
    for ax in (links, rechts):
        leere_achse(ax, (-3.6, breite + 0.4), (-2.1, hoehe + 0.4), gleich=True)
        ax.add_patch(Rectangle((0, 0), breite, hoehe, facecolor="white", edgecolor=NEBEN, linewidth=1.0))
    x0 = 5.0
    links.add_patch(Rectangle((x0 + schub, 0.6), stab, hoehe - 1.2, facecolor=HELLBLAU, edgecolor=BLAU, linewidth=0.9, linestyle=(0, (3, 2))))
    links.add_patch(Rectangle((x0, 0.6), stab, hoehe - 1.2, facecolor=BLAU, edgecolor="none"))
    pfeil(links, (x0 + stab / 2, hoehe / 2), (x0 + schub + stab / 2, hoehe / 2), TEXT, 1.4)
    links.text(x0 + schub + stab + 0.3, hoehe / 2, "v", ha="left", va="center", fontsize=10, color=TEXT)
    links.text(x0 - 0.3, hoehe - 1.0, "Stab zu\nBeginn", ha="right", va="top", fontsize=8.4, color=TEXT, linespacing=1.3)
    links.text(x0 + schub + stab + 0.3, 1.5, "Stab nach der\nDurchlaufzeit Tᵣ", ha="left", va="center", fontsize=8.4, color=TEXT, linespacing=1.3)
    links.set_title("Szene: Der Stab wandert nach rechts", loc="left", fontsize=9.6, color=TEXT)
    zeilen = 14
    dy = (hoehe - 1.2) / zeilen
    for k in range(zeilen):
        y = hoehe - 0.6 - (k + 1) * dy
        versatz = schub * (hoehe - (y + dy / 2)) / hoehe
        rechts.add_patch(Rectangle((x0 + versatz, y), stab, dy * 0.86, facecolor=BLAU, edgecolor="none"))
    pfeil(rechts, (-0.6, hoehe), (-0.6, 0), NEBEN, 1.0)
    rechts.text(-0.9, hoehe, "erste Zeile:\nZeit 0", ha="right", va="top", fontsize=8.4, color=TEXT, linespacing=1.3)
    rechts.text(-0.9, 0, "letzte Zeile:\nZeit Tᵣ", ha="right", va="bottom", fontsize=8.4, color=TEXT, linespacing=1.3)
    mass(rechts, (x0, -0.7), (x0 + schub, -0.7), "Versatz über die ganze Bildhöhe: f_px·v·Tᵣ/Z", versatz=(0, -3), va="top", groesse=8.4)
    rechts.plot([x0, x0], [-0.7, 0.4], color=NEBEN, linewidth=0.6)
    rechts.plot([x0 + schub, x0 + schub], [-0.7, 0.4], color=NEBEN, linewidth=0.6)
    rechts.set_title("Aufnahme: Jede Zeile sieht ihn etwas später", loc="left", fontsize=9.6, color=TEXT)
    speichern(fig, "scherung.svg")


def flimmer_rest(t_ms: float, hz: float = 100.0) -> float:
    """Anteil der Schwankung einer Lampe, der nach Mittelung über die Belichtungszeit bleibt."""
    x = math.pi * hz * t_ms / 1000
    return abs(math.sin(x) / x)


def bild_flimmern_fenster() -> None:
    """Warum 10 ms nichts vom Flimmern sehen und 5 ms viel: Mittel der Lampenhelligkeit über das Belichtungsfenster."""
    tiefe = 0.5                                           # Schwankung der Lampe: Helligkeit 1 ± 0,5
    tau = np.linspace(0, 45, 900)
    lampe = 1 + tiefe * np.cos(2 * np.pi * tau / 10)
    fig, achsen = plt.subplots(2, 1, figsize=(7, 4.4), sharex=True, gridspec_kw=dict(hspace=0.42))
    for ax, dauer, kopf in zip(achsen, (5.0, 10.0), ("Belichtung 5 ms: Je nach Beginn kommt mehr oder weniger Licht zusammen",
                                                     "Belichtung 10 ms: immer genau eine Periode, immer dasselbe Mittel")):
        ax.plot(tau, lampe, color=NEBEN, linewidth=1.4)
        for mitte, farbe, hell in ((10.0, BLAU, HELLBLAU), (25.0 if dauer == 5 else 27.5, ORANGE, HELLORANGE)):
            t0, t1 = mitte - dauer / 2, mitte + dauer / 2
            innen = (tau >= t0) & (tau <= t1)
            ax.fill_between(tau[innen], 0, lampe[innen], color=hell, zorder=1)
            mittel = 1 + tiefe * math.sin(math.pi * dauer / 10) / (math.pi * dauer / 10) * math.cos(2 * math.pi * mitte / 10)
            ax.plot([t0, t1], [mittel, mittel], color=farbe, linewidth=2.4, zorder=4)
            ax.text(mitte, 0.12, f"Mittel\n{de(mittel, 2)}", ha="center", va="bottom", fontsize=8.8, color=TEXT, linespacing=1.3)
        ax.set_ylim(0, 1.75)
        ax.set_xlim(0, 45)
        ax.set_yticks([0, 0.5, 1.0, 1.5])
        ax.set_yticklabels(["0", "0,5", "1", "1,5"])
        ax.set_ylabel("Helligkeit der Lampe")
        ax.set_title(kopf, loc="left", fontsize=9.8, color=TEXT)
    achsen[1].set_xlabel("Zeit (ms); die Lampe schwankt mit 100 Hz, Periode 10 ms, hier um ±50 %")
    speichern(fig, "flimmern_fenster.svg")


def streifenbild(belichtung_ms: float, durchlauf_ms: float, tiefe: float, phase: float = 0.3, zeilen: int = 90) -> np.ndarray:
    """Gleichmäßige Wand unter einer 100-Hz-Lampe, zeilenweise belichtet: Helligkeit je Zeile."""
    zeit = np.arange(zeilen) / zeilen * durchlauf_ms
    hell = 0.55 * (1 + tiefe * flimmer_rest(belichtung_ms) * np.cos(2 * np.pi * (zeit / 10 + phase))
                   * (1 if math.sin(math.pi * belichtung_ms / 10) >= 0 else -1))
    return np.repeat(hell[:, None], zeilen * 16 // 9, axis=1)


def bild_flimmerstreifen() -> None:
    """Aus dem Flimmern in der Zeit werden Streifen im Bild; ihre Stärke hängt an der Belichtungszeit."""
    tiefe, durchlauf = 0.3, 20.0
    fig, achsen = plt.subplots(1, 4, figsize=(7, 1.75))
    for ax, ms in zip(achsen, (2, 5, 8, 10)):
        ax.imshow(streifenbild(ms, durchlauf, tiefe), cmap="gray", vmin=0, vmax=1, interpolation="bilinear")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for rand in ax.spines.values():
            rand.set_visible(False)
        rest = flimmer_rest(ms)
        ax.set_title(f"{ms} ms: ±{de(100 * tiefe * rest, 0)} %" if rest > 0.005 else f"{ms} ms: keine Streifen", fontsize=9, color=TEXT)
    fig.suptitle("Gleichmäßige Wand, Lampe mit ±30 % Schwankung; angenommen: 20 ms Durchlaufzeit, Zeilen waagerecht",
                 x=0.02, ha="left", fontsize=9.6, color=TEXT)
    fig.subplots_adjust(wspace=0.08, top=0.74)
    speichern(fig, "flimmerstreifen.svg")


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


def bild_lochkamera() -> None:
    """Lochkamera: links der Strahlengang in der Draufsicht, rechts dasselbe in Pixelkoordinaten des Videos."""
    f_px = GERAETE["Pixel 10"]["f_px"]
    X, Y, Z = 0.5, -0.3, 3.0                              # Beispielpunkt in Metern; Y zeigt im Kamerasystem nach unten
    cx, cy = VIDEO[0] / 2, VIDEO[1] / 2
    u, v = f_px * X / Z + cx, f_px * Y / Z + cy
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.0), gridspec_kw=dict(width_ratios=(1.05, 1), wspace=0.1))
    leere_achse(links, (-0.75, 5.0), (-1.5, 1.75), gleich=True)
    f, z, x = 1.3, 4.3, 1.25                              # Zeichnungsmaße
    optische_achse(links, -0.6, 4.9)
    links.add_patch(Polygon([(0, 0), (z, 0), (z, x)], closed=True, facecolor=HELLBLAU, edgecolor="none", zorder=1))
    links.add_patch(Polygon([(0, 0), (f, 0), (f, f * x / z)], closed=True, facecolor=HELLORANGE, edgecolor="none", zorder=2))
    links.plot([0, z], [0, x], color=BLAU, linewidth=1.4, zorder=3)
    links.plot([f, f], [-0.75, 0.95], color=TEXT, linewidth=2.2, zorder=4)
    links.plot([0], [0], "o", color=TEXT, markersize=6, zorder=6)
    links.plot([z], [x], "o", color=BLAU, markersize=7, zorder=6)
    links.plot([f], [f * x / z], "o", color=ORANGE, markersize=6, zorder=6)
    links.text(-0.05, -0.14, "Loch", ha="center", va="top", fontsize=8.6, color=TEXT)
    links.text(f, 1.0, "Bildebene", ha="center", va="bottom", fontsize=8.6, color=TEXT)
    links.text(z + 0.1, x + 0.05, "Punkt (X, Z)", ha="center", va="bottom", fontsize=8.6, color=TEXT)
    mass(links, (z + 0.22, 0), (z + 0.22, x), "X", versatz=(5, 0), ha="left", va="center")
    mass(links, (0, -0.95), (z, -0.95), "Z", versatz=(0, -3), va="top")
    mass(links, (0, -0.5), (f, -0.5), "f", versatz=(0, -3), va="top")
    links.annotate("f·X/Z", (f + 0.04, f * x / z / 2), xytext=(f + 0.5, -0.32), fontsize=9, color=TEXT, va="center",
                   arrowprops=dict(arrowstyle="-", color=NEBEN, linewidth=0.8))
    links.set_title("Draufsicht: Strahl durch das Loch", loc="left", fontsize=9.8, color=TEXT)
    b, h = VIDEO
    leere_achse(rechts, (-330, b + 60), (h + 290, -250), gleich=True)
    rechts.add_patch(Rectangle((0, 0), b, h, facecolor=HELLGRAU, edgecolor=NEBEN, linewidth=1.0))
    pfeil(rechts, (0, 0), (430, 0), TEXT, 1.3)
    pfeil(rechts, (0, 0), (0, 380), TEXT, 1.3)
    rechts.text(460, 0, "u", ha="left", va="center", fontsize=10, color=TEXT)
    rechts.text(-45, 330, "v", ha="right", va="center", fontsize=10, color=TEXT)
    rechts.text(-30, -40, "(0, 0)", ha="center", va="bottom", fontsize=8.4, color=TEXT)
    rechts.plot([cx, u, u], [cy, cy, v], color=NEBEN, linewidth=0.9, linestyle=(0, (4, 3)))
    rechts.plot([cx], [cy], "+", color=TEXT, markersize=11, markeredgewidth=1.4)
    rechts.plot([u], [v], "o", color=ORANGE, markersize=7, zorder=5)
    rechts.text(cx - 60, cy + 60, f"Bildmitte $(c_x, c_y)$\n= ({cx:.0f}, {cy:.0f})", ha="right", va="top", fontsize=8.4, color=TEXT, linespacing=1.3)
    rechts.text((cx + u) / 2, cy + 25, f"{f_px * X / Z:.0f}", ha="center", va="top", fontsize=8.4, color=TEXT)
    rechts.text(u + 30, (cy + v) / 2, f"{-f_px * Y / Z:.0f}", ha="left", va="center", fontsize=8.4, color=TEXT)
    rechts.text(u, v - 45, f"({u:.0f}, {v:.0f})", ha="center", va="bottom", fontsize=8.4, color=TEXT)
    rechts.text(0, h + 60, f"Punkt 0,5 m rechts, 0,3 m über der Achse, 3 m entfernt:\nu = {cx:.0f} + {f_px:.0f} · 0,5/3 = {u:.0f}\n"
                f"v = {cy:.0f} − {f_px:.0f} · 0,3/3 = {v:.0f}", ha="left", va="top", fontsize=8.4, color=TEXT, linespacing=1.35)
    rechts.set_title("Dasselbe im Video 1920 × 1080", loc="left", fontsize=9.8, color=TEXT)
    speichern(fig, "lochkamera.svg")
    print(f"\nKapitel 5: Lochkamera, Beispielpunkt (0,5; −0,3; 3) m → u = {de(u)}, v = {de(v)} (f_px {f_px:.0f}, Mitte {cx:.0f}, {cy:.0f})")


def bild_verzeichnung_kurve() -> None:
    """Radiale Verzeichnung in Zahlen: Verschiebung in Pixeln über dem Abstand von der Bildmitte, und die Monotonie-Probe."""
    f_px = GERAETE["Pixel 10"]["f_px"]
    ecke = math.hypot(VIDEO[0] / 2, VIDEO[1] / 2)
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.5), gridspec_kw=dict(wspace=0.36))
    px = np.linspace(0, ecke, 200)
    r = px / f_px
    for k1, farbe, name in ((0.05, ORANGE, "k₁ = +0,05"), (-0.05, BLAU, "k₁ = −0,05"), (-0.10, BLAU_STUFEN[3], "k₁ = −0,10")):
        links.plot(px, f_px * k1 * r**3, color=farbe, label=name)
    for x, y, text in ((VIDEO[1] / 2, -57, "Rand\noben"), (VIDEO[0] / 2, -57, "Rand\nseitlich"), (ecke, 24, "Ecke")):
        links.axvline(x, color=NEBEN, linewidth=0.8, linestyle=(0, (4, 3)))
        links.text(x - 12, y, text, ha="right", va="bottom", fontsize=8.2, color=NEBEN, linespacing=1.2)
    links.set_xlim(0, ecke + 15)
    links.set_ylim(-62, 34)
    links.set_xlabel("Abstand von der Bildmitte (Pixel)")
    links.set_ylabel("Verschiebung (Pixel); negativ: zur Mitte hin")
    links.legend(loc="upper left", fontsize=8.6)
    links.set_title("Wie weit die Verzeichnung\neinen Punkt verschiebt", loc="left", fontsize=9.8, color=TEXT)
    r = np.linspace(0, 0.8, 200)
    rechts.plot(r, r, color=NEBEN, linewidth=1.0, linestyle=(0, (4, 3)), label="ohne Verzeichnung")
    rechts.plot(r, r * (1 - 0.05 * r**2), color=BLAU, label="k₁ = −0,05: steigt überall")
    rechts.plot(r, r * (1 - 0.9 * r**2), color=ORANGE, label="k₁ = −0,9: kehrt um")
    r_ecke = ecke / f_px
    rechts.axvline(r_ecke, color=NEBEN, linewidth=0.8, linestyle=(0, (4, 3)))
    rechts.text(r_ecke - 0.01, 0.02, "Ecke", ha="right", va="bottom", fontsize=8.2, color=NEBEN)
    for achse in (rechts.xaxis, rechts.yaxis):
        achse.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda wert, _: de(wert)))
    rechts.set_xlim(0, 0.8)
    rechts.set_ylim(0, 0.8)
    rechts.set_xlabel("Abstand r ohne Verzeichnung (x′, y′)")
    rechts.set_ylabel("Abstand mit Verzeichnung")
    rechts.legend(loc="upper left", fontsize=8.6)
    rechts.set_title("Die Probe: Der Abstand muss\nnach außen immer wachsen", loc="left", fontsize=9.8, color=TEXT)
    speichern(fig, "verzeichnung_kurve.svg")
    print("Kapitel 5: radiale Verschiebung f_px·k₁·r³ (Pixel 10, Video)")
    for name, pixel in (("Rand oben", VIDEO[1] / 2), ("Rand seitlich", VIDEO[0] / 2), ("Ecke", ecke)):
        zeile(name, f"r = {de(pixel / f_px, 2)}", *(f"k₁ {de(k, 2)}: {de(f_px * k * (pixel / f_px) ** 3, 1)} px" for k in (-0.05, -0.10)),
              f"{de(100 * 0.05 * (pixel / f_px) ** 2, 1)} % bei k₁ = −0,05")


def blatt_im_bild(f_px: float, abstand: float, kippung_grad: float) -> list[np.ndarray]:
    """Gitterlinien der Optik-Tafel (5 × 7 Felder zu 36 mm), um die senkrechte Achse gekippt, als Linienzüge in Pixeln."""
    feld, spalten, zeilen = 0.036, 5, 7
    w = math.radians(kippung_grad)
    linien = []
    xs = (np.arange(spalten + 1) - spalten / 2) * feld
    ys = (np.arange(zeilen + 1) - zeilen / 2) * feld
    for x in xs:
        linien.append(np.array([(x, ys[0]), (x, ys[-1])]))
    for y in ys:
        linien.append(np.array([(xs[0], y), (xs[-1], y)]))
    bild = []
    for linie in linien:
        tiefe = abstand + linie[:, 0] * math.sin(w)
        bild.append(np.column_stack([f_px * linie[:, 0] * math.cos(w) / tiefe, f_px * linie[:, 1] / tiefe]))
    return bild


def bild_kippen() -> None:
    """Warum das Blatt gekippt werden muss: Gerade gehalten sehen zwei verschiedene Kameras dasselbe."""
    kameras = ((1500.0, 0.5, BLAU, "-", 2.2, "Brennweite 1500 Pixel, Blatt in 0,5 m"), (3000.0, 1.0, ORANGE, (0, (3, 2)), 1.3, "Brennweite 3000 Pixel, Blatt in 1,0 m"))
    fig, achsen = plt.subplots(1, 2, figsize=(7, 3.9), gridspec_kw=dict(wspace=0.05))
    for ax, kippung, kopf in zip(achsen, (0, 45), ("Blatt gerade: beide Bilder gleich", "Blatt um 45° gekippt: verschieden")):
        for f_px, abstand, farbe, strich, dicke, name in kameras:
            for nr, linie in enumerate(blatt_im_bild(f_px, abstand, kippung)):
                ax.plot(linie[:, 0], linie[:, 1], color=farbe, linewidth=dicke, linestyle=strich, label=name if nr == 0 else None)
        ax.set_xlim(-400, 400)
        ax.set_ylim(-470, 470)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(kopf, fontsize=9.8, color=TEXT)
    achsen[0].legend(loc="upper center", bbox_to_anchor=(1.03, 0.02), ncol=2, fontsize=8.8, handlelength=2.4)
    speichern(fig, "kippen.svg")
    print("Kapitel 5: Blatt 45° gekippt, Höhe der nahen und der fernen Kante im Bild (252 mm)")
    for f_px, abstand, *_ in kameras:
        nah, fern = (f_px * 0.252 / (abstand + vz * 0.09 * math.sin(math.radians(45))) for vz in (-1, 1))
        zeile(f"{f_px:.0f} px, {de(abstand)} m", de(nah, 0), "px und", de(fern, 0), "px; Verhältnis", de(nah / fern, 2))


def bild_rueckprojektion() -> None:
    """Rückprojektionsfehler: gefundene gegen gerechnete Ecken, links als Übersicht, rechts eine Ecke im Pixelraster."""
    zufall = np.random.default_rng(3)
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.3), gridspec_kw=dict(wspace=0.3))
    spalten, zeilen, feld = 4, 6, 60.0
    gx, gy = np.meshgrid(np.arange(spalten) * feld, np.arange(zeilen) * feld)
    gefunden = np.column_stack([gx.ravel(), gy.ravel()])
    rest = zufall.normal(0, 0.5, gefunden.shape)
    fehler = math.sqrt(float(np.mean(np.sum(rest**2, axis=1))))
    gross = 30.0
    for p, d in zip(gefunden, rest):
        links.plot([p[0], p[0] + gross * d[0]], [p[1], p[1] + gross * d[1]], color=NEBEN, linewidth=1.0, zorder=2)
    links.plot(gefunden[:, 0], gefunden[:, 1], "o", color=BLAU, markersize=5.5, zorder=3, label="im Bild gefundene Ecke")
    links.plot(gefunden[:, 0] + gross * rest[:, 0], gefunden[:, 1] + gross * rest[:, 1], "x", color=ORANGE, markersize=6, markeredgewidth=1.6,
               zorder=4, label="aus dem Modell gerechnete Ecke")
    links.set_xlim(-45, (spalten - 1) * feld + 45)
    links.set_ylim((zeilen - 1) * feld + 45, -45)
    links.set_aspect("equal")
    links.axis("off")
    links.legend(loc="upper center", bbox_to_anchor=(0.5, -0.01), fontsize=8.6)
    links.set_title(f"Ecken eines Bildes,\nAbweichung {gross:.0f}-fach vergrößert", loc="left", fontsize=9.6, color=TEXT)
    d = np.array([0.55, -0.42])
    rechts.set_xlim(-1.5, 1.5)
    rechts.set_ylim(1.5, -1.5)
    rechts.set_aspect("equal")
    rechts.set_xticks([-1.5, -0.5, 0.5, 1.5])
    rechts.set_yticks([-1.5, -0.5, 0.5, 1.5])
    rechts.set_xticklabels([])
    rechts.set_yticklabels([])
    rechts.tick_params(length=0)
    rechts.grid(True, color="#bdbdbd", linewidth=0.9)
    for rand in rechts.spines.values():
        rand.set_visible(True)
        rand.set_color("#bdbdbd")
    rechts.plot([0, d[0]], [0, d[1]], color=TEXT, linewidth=1.4, zorder=2)
    rechts.plot([0], [0], "o", color=BLAU, markersize=9, zorder=3)
    rechts.plot([d[0]], [d[1]], "x", color=ORANGE, markersize=10, markeredgewidth=2.2, zorder=4)
    rechts.text(d[0] / 2 - 0.08, d[1] / 2 - 0.1, f"{de(float(np.hypot(*d)), 2)} Pixel", ha="right", va="bottom", fontsize=9, color=TEXT)
    rechts.text(0, 1.38, "ein Kästchen = ein Pixel", ha="center", va="bottom", fontsize=8.6, color=NEBEN)
    rechts.set_title(f"Eine Ecke im Pixelraster; Fehler\naller {len(gefunden)} Ecken links: {de(fehler, 2)} Pixel", loc="left", fontsize=9.6, color=TEXT)
    speichern(fig, "rueckprojektion.svg")


def bild_stabilisierung() -> None:
    """Zwei Arten der Stabilisierung und was sie mit der Optik tun."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.0), gridspec_kw=dict(wspace=0.1))
    leere_achse(links, (-1.9, 2.6), (-1.5, 1.6), gleich=True)
    f, schub = 1.6, 0.4
    optische_achse(links, -1.8, 2.0)
    h = np.linspace(-0.62, 0.62, 40)
    bauch = 0.08 * (0.08 + 0.92 * (1 - (h / 0.62) ** 2))
    links.plot(np.concatenate([-bauch, bauch[::-1], [-bauch[0]]]), np.concatenate([h, h[::-1], [h[0]]]), color="#9a9a9a", linewidth=1.0,
               linestyle=(0, (3, 2)), zorder=3)
    for y in (-0.4, 0.0, 0.4):
        links.plot([-1.8, 0, f], [schub + y, schub + y, schub], color=BLAU, linewidth=1.2, zorder=2)
    linse(links, 0, 0.62, 0.16, y=schub)
    sensor(links, f, 0.95)
    links.plot([f], [0], "o", markerfacecolor="white", markeredgecolor="#7a7a7a", markersize=6, zorder=7)
    links.plot([f], [schub], "o", color=BLAU, markersize=6, zorder=7)
    links.text(0, schub + 0.68, "Linse nach oben verschoben", ha="center", va="bottom", fontsize=8.4, color=TEXT)
    links.text(-0.2, -0.3, "gestrichelt:\nRuhelage", ha="right", va="top", fontsize=8.4, color=NEBEN, linespacing=1.3)
    links.annotate("Die Bildmitte wandert mit: $(c_x, c_y)$\nändert sich von Bild zu Bild", (f - 0.05, schub - 0.03), xytext=(0.5, -1.2), fontsize=8.4,
                   color=TEXT, ha="center", va="center", linespacing=1.3, arrowprops=dict(arrowstyle="-", color=NEBEN, linewidth=0.8))
    links.set_title("Optisch: Die Linse (oder der Sensor)\nweicht dem Wackeln aus", loc="left", fontsize=9.6, color=TEXT)
    leere_achse(rechts, (-0.9, 17.2), (12.6, -1.4), gleich=True)
    rechts.add_patch(Rectangle((0, 0), 16, 10, facecolor=HELLGRAU, edgecolor=NEBEN, linewidth=1.0))
    for (x, y), farbe, name in (((0.5, 1.75), BLAU_STUFEN[1], "Bild 1"), ((2.7, 0.35), BLAU_STUFEN[2], "Bild 2"), ((1.6, 1.05), BLAU_STUFEN[3], "Bild 3")):
        rechts.add_patch(Rectangle((x, y), 12.8, 8.0, facecolor="none", edgecolor=farbe, linewidth=1.6))
        rechts.text(x + 0.2, y + 0.12, name, ha="left", va="top", fontsize=8.2, color=farbe)
    rechts.text(8, 10.5, "grau: ganzes Sensorbild; ausgegeben wird\nje Bild ein anderer Ausschnitt", ha="center", va="top", fontsize=8.4, color=TEXT,
                linespacing=1.3)
    rechts.set_title("Elektronisch: Der Ausschnitt wandert\nüber das Sensorbild", loc="left", fontsize=9.6, color=TEXT)
    speichern(fig, "stabilisierung.svg")


def bild_lage() -> None:
    """Draufsicht: zwei Kameras filmen dasselbe Blatt; aus dessen Lage vor jeder Kamera folgt die Lage der Kameras zueinander."""
    fig, ax = plt.subplots(figsize=(7, 3.5))
    leere_achse(ax, (-4.1, 4.1), (-1.1, 3.1), gleich=True)
    blatt = np.array([0.15, 2.35])
    richtung = np.array([math.cos(math.radians(12)), math.sin(math.radians(12))])
    kameras = ((np.array([-2.3, 0.0]), BLAU, HELLBLAU, "Kamera 1"), (np.array([2.2, 0.25]), ORANGE, HELLORANGE, "Kamera 2"))
    for ort, farbe, hell, name in kameras:
        blick = math.atan2(*(blatt - ort)[::-1])
        kegel = [ort] + [ort + 3.6 * np.array([math.cos(blick + w), math.sin(blick + w)]) for w in (-0.4, 0.4)]
        ax.add_patch(Polygon(kegel, closed=True, facecolor=hell, edgecolor="none", alpha=0.6, zorder=1))
        koerper = [ort + 0.2 * np.array([math.cos(blick + w), math.sin(blick + w)]) for w in (0, 2.45, -2.45)]
        ax.add_patch(Polygon(koerper, closed=True, facecolor=farbe, edgecolor="none", zorder=5))
        seite = -1 if ort[0] < 0 else 1
        ax.text(ort[0] + seite * 0.3, ort[1], name, ha="right" if seite < 0 else "left", va="center", fontsize=9, color=TEXT)
        pfeil(ax, tuple(ort + 0.3 * (blatt - ort) / np.linalg.norm(blatt - ort)), tuple(blatt - 0.12 * (blatt - ort) / np.linalg.norm(blatt - ort)), farbe, 1.4)
    ax.plot(*zip(blatt - 0.42 * richtung, blatt + 0.42 * richtung), color=TEXT, linewidth=4, solid_capstyle="butt", zorder=6)
    ax.text(blatt[0], blatt[1] + 0.16, "Blatt mit dem Code, Kantenlänge bekannt", ha="center", va="bottom", fontsize=9, color=TEXT)
    ax.text(-1.75, 1.35, "Lage des Blatts\nvor Kamera 1", ha="right", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
    ax.text(1.8, 1.5, "Lage des Blatts\nvor Kamera 2", ha="left", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
    a, b = kameras[0][0], kameras[1][0]
    ax.annotate("", xy=tuple(b + np.array([-0.3, -0.02])), xytext=tuple(a + np.array([0.3, 0.02])),
                arrowprops=dict(arrowstyle="<->", color=TEXT, linewidth=1.0, linestyle=(0, (4, 3))))
    ax.text(0, -0.32, "daraus: Lage der Kameras zueinander (Drehung R, Verschiebung t);\nden Abstand mit dem Maßband gegenprüfen", ha="center", va="top",
            fontsize=8.6, color=TEXT, linespacing=1.3)
    speichern(fig, "lage.svg")


# ---- Kapitel 6: Vom Sensor zur Datei -------------------------------------------------------
ROT, GRUEN, FARBBLAU = "#e0655a", "#58b877", "#4a86d8"          # Farbfilter in den Mosaikbildern
HELLROT, HELLGRUEN, HELLFARBBLAU = "#f6d3cf", "#cfead8", "#cfdff5"


def bild_kette() -> None:
    """Die Verarbeitungskette als Kästen; die Farbe sagt, wer den Schritt im Projekt bestimmt."""
    schritte = (
        ("Verstärken", "analog, dann\ndigital (ISO)", HELLBLAU), ("Zusammen-\nfassen", "vier oder neun\nPixel zu einem", HELLORANGE),
        ("Weiß-\nabgleich", "ein Faktor\nje Farbkanal", HELLBLAU), ("Farben\nergänzen", "zwei fehlende\nFarben je Pixel", HELLGRAU),
        ("Rauschen\nmindern", "glätten", HELLORANGE), ("Aufhellen", "digital,\nnach den\nRohdaten", HELLBLAU),
        ("Tonwert-\nkurve", "Lichtmenge\nwird Bildwert", HELLORANGE), ("Schärfen", "Kanten\nanheben", HELLORANGE),
        ("Entzerren", "Verzeichnung\nbeheben", HELLORANGE), ("Stabili-\nsieren", "verschieben,\nbeschneiden", "white"),
        ("Verdichten", "H.264,\nDatenrate\nwählbar", HELLBLAU),
    )
    fig, ax = plt.subplots(figsize=(7, 4.3))
    leere_achse(ax, (0, 10.5), (-0.75, 5.6))
    breite, hoehe, schritt = 1.48, 1.72, 1.66
    oben, unten = 3.45, 1.05
    orte = [(1.0 + i * schritt, oben) for i in range(5)] + [(0.12 + i * schritt, unten) for i in range(6)]
    for i, ((kopf, text, farbe), (x, y)) in enumerate(zip(schritte, orte)):
        zweizeilig = "\n" in kopf
        ax.add_patch(FancyBboxPatch((x, y), breite, hoehe, boxstyle="round,pad=0.02,rounding_size=0.1", facecolor=farbe, edgecolor=NEBEN, linewidth=0.9,
                                    linestyle=(0, (3, 2)) if farbe == "white" else "-"))
        ax.text(x + breite / 2, y + hoehe - 0.13, kopf, ha="center", va="top", fontsize=8.3, color=TEXT, fontweight="bold", linespacing=1.15)
        ax.text(x + breite / 2, y + hoehe - (0.92 if zweizeilig else 0.55), text, ha="center", va="top", fontsize=7.3, color=TEXT, linespacing=1.3)
        if i not in (0, 5):
            pfeil(ax, (x - (schritt - breite) + 0.02, y + hoehe / 2), (x - 0.02, y + hoehe / 2), TEXT, 1.1)
    pfeil(ax, (0.3, oben + hoehe / 2), (0.98, oben + hoehe / 2), TEXT, 1.1)
    ax.text(0.05, oben + hoehe / 2 + 0.16, "Sensor", ha="left", va="bottom", fontsize=8.8, color=TEXT)
    x_ende = orte[4][0] + breite
    ax.plot([x_ende + 0.02, x_ende + 0.3, x_ende + 0.3, 0.0, 0.0], [oben + hoehe / 2, oben + hoehe / 2, 3.1, 3.1, unten + hoehe / 2], color=TEXT, linewidth=1.1)
    pfeil(ax, (0.0, unten + hoehe / 2), (0.1, unten + hoehe / 2), TEXT, 1.1)
    x_ende = orte[10][0] + breite
    pfeil(ax, (x_ende + 0.02, unten + hoehe / 2), (x_ende + 0.5, unten + hoehe / 2), TEXT, 1.1)
    ax.text(x_ende + 0.26, unten + hoehe / 2 + 0.16, "Datei", ha="center", va="bottom", fontsize=8.8, color=TEXT)
    for (x, y), farbe, strich, text in (((0.12, 0.3), HELLBLAU, "-", "vom Agenten gesetzt oder gesperrt"), ((5.1, 0.3), HELLORANGE, "-", "Vorgabe des Geräts, nicht festgelegt"),
                                        ((0.12, -0.3), HELLGRAU, "-", "fest eingebaut"), ((5.1, -0.3), "white", (0, (3, 2)), "vom Agenten ausgeschaltet")):
        ax.add_patch(Rectangle((x, y - 0.17), 0.34, 0.34, facecolor=farbe, edgecolor=NEBEN, linewidth=0.9, linestyle=strich))
        ax.text(x + 0.48, y, text, ha="left", va="center", fontsize=8.4, color=TEXT)
    ax.set_title("Vom Sensor zur Datei; die Reihenfolge ist von Gerät zu Gerät verschieden", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "kette.svg")


def mosaik(ax, n: int, gruppe: int, schrift: bool = False) -> None:
    """Farbfilter-Mosaik aus n × n Pixeln; `gruppe` gleichfarbige Pixel je Richtung (1 = Bayer, 2 = Quad, 3 = neun)."""
    farben = ((ROT, GRUEN), (GRUEN, FARBBLAU))
    namen = (("R", "G"), ("G", "B"))
    for zl in range(n):
        for sp in range(n):
            i, j = (zl // gruppe) % 2, (sp // gruppe) % 2
            ax.add_patch(Rectangle((sp, zl), 1, 1, facecolor=farben[i][j], edgecolor="white", linewidth=0.6))
            if schrift:
                ax.text(sp + 0.5, zl + 0.5, namen[i][j], ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
    if gruppe > 1:
        for k in range(0, n + 1, gruppe):
            ax.plot([k, k], [0, n], color="white", linewidth=2.2)
            ax.plot([0, n], [k, k], color="white", linewidth=2.2)
    ax.set_xlim(-0.1, n + 0.1)
    ax.set_ylim(n + 0.1, -0.1)
    ax.set_aspect("equal")
    ax.axis("off")


def bild_bayer() -> None:
    """Bayer-Muster und das einfachste Ergänzen der fehlenden Farben an einem Pixel."""
    fig, (links, mitte, rechts) = plt.subplots(1, 3, figsize=(7, 2.75), gridspec_kw=dict(width_ratios=(1, 1, 1.25), wspace=0.16))
    mosaik(links, 6, 1, schrift=True)
    links.set_title("Farbfilter\nnach Bayer", loc="left", fontsize=9.2, color=TEXT)
    werte = ((40, 84, 44), (80, 120, 86), (42, 90, 46))
    farben = ((HELLFARBBLAU, HELLGRUEN, HELLFARBBLAU), (HELLGRUEN, HELLROT, HELLGRUEN), (HELLFARBBLAU, HELLGRUEN, HELLFARBBLAU))
    for zl in range(3):
        for sp in range(3):
            mitte.add_patch(Rectangle((sp, zl), 1, 1, facecolor=farben[zl][sp], edgecolor="white", linewidth=1.5))
            mitte.text(sp + 0.5, zl + 0.5, str(werte[zl][sp]), ha="center", va="center", fontsize=11, color=TEXT)
    mitte.add_patch(Rectangle((1, 1), 1, 1, facecolor="none", edgecolor=TEXT, linewidth=1.6))
    mitte.set_xlim(-0.1, 3.1)
    mitte.set_ylim(3.1, -0.1)
    mitte.set_aspect("equal")
    mitte.axis("off")
    mitte.set_title("Gemessen: rotes Pixel\nund seine Nachbarn", loc="left", fontsize=9.2, color=TEXT)
    leere_achse(rechts, (0, 1), (0, 1))
    g = (84 + 80 + 86 + 90) / 4
    b = (40 + 44 + 42 + 46) / 4
    for y, farbe, text in ((0.82, HELLROT, "Rot = 120\ngemessen"), (0.5, HELLGRUEN, f"Grün = (84 + 80 + 86 + 90)/4\n= {g:.0f}, geschätzt"),
                           (0.18, HELLFARBBLAU, f"Blau = (40 + 44 + 42 + 46)/4\n= {b:.0f}, geschätzt")):
        rechts.add_patch(Rectangle((0.02, y - 0.1), 0.13, 0.2, facecolor=farbe, edgecolor="none"))
        rechts.text(0.2, y, text, ha="left", va="center", fontsize=8.8, color=TEXT, linespacing=1.3)
    rechts.set_title("Ergänzt für die Mitte: Mittel\nder Nachbarn gleicher Farbe", loc="left", fontsize=9.2, color=TEXT)
    speichern(fig, "bayer.svg")


def bild_pixelgruppen() -> None:
    """Bayer, Vierergruppen und Neunergruppen im selben Maßstab der Gruppen."""
    fig, achsen = plt.subplots(1, 3, figsize=(7, 2.9), gridspec_kw=dict(wspace=0.1))
    for ax, gruppe, kopf in zip(achsen, (1, 2, 3), ("Bayer:\njedes Pixel einzeln", "Vierergruppen (Pixel 10):\n48 MP werden 12 MP",
                                                    "Neunergruppen (Xiaomi 11T):\n108 MP werden 12 MP")):
        mosaik(ax, 12, gruppe)
        ax.set_title(kopf, loc="left", fontsize=9.2, color=TEXT)
    fig.text(0.125, 0.17, "Weiß umrandet: die Pixel, die zu einem zusammengefasst werden. Aus den Gruppen entsteht wieder ein Bayer-Muster,\n"
             "nur gröber.", ha="left", va="top", fontsize=8.4, color=TEXT, linespacing=1.35)
    speichern(fig, "pixelgruppen.svg")


def planck(lam_nm: np.ndarray | float, kelvin: float) -> np.ndarray | float:
    """Spektrale Strahldichte des schwarzen Strahlers über der Wellenlänge (Plancksches Gesetz), ohne Vorfaktor-Einheiten."""
    h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
    lam = np.asarray(lam_nm, dtype=float) * 1e-9
    return 2 * h * c**2 / lam**5 / (np.exp(h * c / (lam * k * kelvin)) - 1)


def bild_farbtemperatur() -> None:
    """Spektren schwarzer Strahler: warmes Licht enthält wenig Blau, kaltes viel."""
    fig, ax = plt.subplots(figsize=(7, 3.7))
    lam = np.linspace(400, 700, 300)
    for x0, x1, name in ((430, 490, "Blau"), (510, 570, "Grün"), (600, 660, "Rot")):
        ax.axvspan(x0, x1, color=HELLGRAU, zorder=0)
        ax.text((x0 + x1) / 2, 2.36, name, ha="center", va="top", fontsize=9, color=NEBEN)
    reihen = ((2700, ORANGE, "2700 K, LED warmweiß"), (3200, "#f9a97f", "3200 K, Studiolampe"), (5500, NEBEN, "5500 K, Tageslicht am Mittag"),
              (6500, BLAU, "6500 K, bedeckter Himmel"))
    for kelvin, farbe, name in reihen:
        ax.plot(lam, planck(lam, kelvin) / planck(540, kelvin), color=farbe, label=name)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda wert, _: de(wert)))
    ax.set_xlim(400, 700)
    ax.set_ylim(0, 2.45)
    ax.set_xlabel("Wellenlänge (nm)")
    ax.set_ylabel("Strahlung, bezogen auf 540 nm (Grün)")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.88), fontsize=8.8)
    ax.set_title("Schwarzer Strahler: Je niedriger die Farbtemperatur, desto weniger Blau", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "farbtemperatur.svg")
    print("\nKapitel 6: schwarzer Strahler, Strahlung bei 460 nm (Blau) und 630 nm (Rot), bezogen auf 540 nm (Grün)")
    for kelvin, *_ in reihen:
        blau, rot = (float(planck(x, kelvin) / planck(540, kelvin)) for x in (460, 630))
        zeile(f"{kelvin} K", "Blau", de(blau, 2), "Rot", de(rot, 2), "Rot/Blau", de(rot / blau, 1),
              "Faktoren für Weiß (Grün = 1): Rot", de(1 / rot, 2), "Blau", de(1 / blau, 2))


def rec709(linear: float) -> float:
    """Kodierung nach ITU-R BT.709 (Kapitel 6, Quelle dort)."""
    return 4.5 * linear if linear < 0.018 else 1.099 * linear**0.45 - 0.099


def bild_tonwertkurve() -> None:
    """Tonwertkurve: links Bildwert über Lichtmenge, rechts wie viele der 256 Stufen auf jede Blendenstufe entfallen."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.6), gridspec_kw=dict(wspace=0.32))
    x = np.linspace(0, 1, 400)
    links.plot(x, 255 * x, color=NEBEN, linewidth=1.2, linestyle=(0, (4, 3)), label="linear (wie der Sensor)")
    links.plot(x, [255 * srgb(v) for v in x], color=BLAU, label="sRGB (Foto)")
    links.plot(x, [255 * rec709(v) for v in x], color=ORANGE, linewidth=1.4, label="Rec. 709 (Video)")
    grau = 255 * srgb(0.18)
    links.plot([0.18, 0.18, 0], [0, grau, grau], color=NEBEN, linewidth=0.8)
    links.plot([0.18], [grau], "o", color=BLAU, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=5)
    links.annotate(f"Mittelgrau: 18 % Licht\nwird Wert {grau:.0f}", (0.18, grau), textcoords="offset points", xytext=(14, -30), fontsize=8.6, color=TEXT, linespacing=1.3)
    links.set_xlim(0, 1)
    links.set_ylim(0, 260)
    links.set_xticks([0, 0.18, 0.5, 1.0])
    links.set_xticklabels(["0", "0,18", "0,5", "1"])
    links.set_yticks([0, 64, 128, 192, 255])
    links.set_xlabel("Lichtmenge, bezogen auf Weiß")
    links.set_ylabel("Wert in der Datei (8 Bit)")
    links.legend(loc="lower right", fontsize=8.4)
    links.set_title("Die Kurve hebt die dunklen Töne", loc="left", fontsize=9.8, color=TEXT)
    stufen = np.arange(1, 9)
    linear = [255 * (2.0 ** -(k - 1) - 2.0 ** -k) for k in stufen]
    kodiert = [255 * (srgb(2.0 ** -(k - 1)) - srgb(2.0 ** -k)) for k in stufen]
    rechts.bar(stufen - 0.2, linear, width=0.38, color="#b5b5b5", label="linear")
    rechts.bar(stufen + 0.2, kodiert, width=0.38, color=BLAU, label="sRGB")
    for k, wert in zip(stufen, kodiert):
        rechts.text(k + 0.2, wert + 2, f"{wert:.0f}", ha="center", va="bottom", fontsize=7.8, color=TEXT)
    rechts.set_xticks(stufen)
    rechts.set_xticklabels([f"{k}." for k in stufen])
    rechts.grid(axis="x", visible=False)
    rechts.set_xlabel("Blendenstufe unter Weiß (jede halb so hell)")
    rechts.set_ylabel("Zahl der Werte in dieser Stufe")
    rechts.legend(loc="upper right", fontsize=8.4)
    rechts.set_title("Wie die 256 Werte verteilt sind", loc="left", fontsize=9.8, color=TEXT)
    speichern(fig, "tonwertkurve.svg")
    print("Kapitel 6: sRGB, Werte (8 Bit) je Blendenstufe unter Weiß; linear zum Vergleich")
    zeile("Stufe", *stufen)
    zeile("sRGB", *(de(v, 0) for v in kodiert))
    zeile("linear", *(de(v, 0) for v in linear))
    zeile("Mittelgrau 18 %:", de(grau, 1), "; 9 %:", de(255 * srgb(0.09), 1), "; 36 %:", de(255 * srgb(0.36), 1),
          "; Rec. 709 für 18 %:", de(255 * rec709(0.18), 1))


def glaetten(werte: np.ndarray, sigma: float) -> np.ndarray:
    halb = int(math.ceil(4 * sigma))
    kern = np.exp(-0.5 * (np.arange(-halb, halb + 1) / sigma) ** 2)
    return np.convolve(np.pad(werte, halb, mode="edge"), kern / kern.sum(), mode="valid")


def bild_schaerfen() -> None:
    """Rauschminderung und Schärfung an einer Kante, als Helligkeitsverlauf längs einer Bildzeile."""
    zufall = np.random.default_rng(5)
    x = np.arange(120)
    kante = glaetten(np.where(x < 60, 0.3, 0.7), 1.2)
    roh = kante + zufall.normal(0, 0.035, x.size)
    glatt = glaetten(roh, 2.5)
    scharf = glatt + 1.5 * (glatt - glaetten(glatt, 3.0))
    fig, achsen = plt.subplots(1, 3, figsize=(7, 2.75), sharey=True, gridspec_kw=dict(wspace=0.08))
    for ax, werte, kopf in zip(achsen, (roh, glatt, scharf), ("vom Sensor:\nKante mit Rauschen", "Rauschen gemindert:\nruhiger, Kante weicher",
                                                             "danach geschärft:\nKante steiler, mit Saum")):
        ax.plot(x, kante, color=NEBEN, linewidth=1.0, linestyle=(0, (4, 3)))
        ax.plot(x, werte, color=BLAU, linewidth=1.5)
        ax.set_xlim(0, 119)
        ax.set_ylim(0.15, 0.85)
        ax.set_xticks([0, 60, 119])
        ax.set_xticklabels(["0", "60", "120"])
        ax.set_yticks([0.3, 0.7])
        ax.set_yticklabels(["dunkel", "hell"])
        ax.set_title(kopf, loc="left", fontsize=9.2, color=TEXT)
    achsen[1].set_xlabel("Ort längs einer Bildzeile (Pixel); gestrichelt: die wahre Kante")
    achsen[2].annotate("Überschwinger:\nheller Saum", (64, float(scharf[62:70].max())), textcoords="offset points", xytext=(8, -46), fontsize=8.2,
                       color=TEXT, linespacing=1.3, arrowprops=dict(arrowstyle="-", color=NEBEN, linewidth=0.8))
    speichern(fig, "schaerfen.svg")
    flach = slice(5, 45)
    print("Kapitel 6: Kante mit Rauschen (gewürfelt): Schwankung in der Fläche roh", de(float(roh[flach].std()), 3), "geglättet",
          de(float(glatt[flach].std()), 3), "geschärft", de(float(scharf[flach].std()), 3), "; Überschwinger", de(float(scharf.max() - 0.7), 3))


def bild_stapeln() -> None:
    """Mehrere Aufnahmen mitteln: Das Rauschen sinkt mit der Wurzel der Zahl, solange sich nichts bewegt."""
    n, mittel = 96, 25
    zufall = np.random.default_rng(2)
    fig, achsen = plt.subplots(1, 4, figsize=(7, 2.25))
    faelle = ((1, False, "1 Aufnahme:\nRauschabstand 5"), (4, False, "4 gemittelt:\nRauschabstand 10"), (16, False, "16 gemittelt:\nRauschabstand 20"),
              (16, True, "16 gemittelt, der Kreis\nwandert: verwischt"))
    for ax, (zahl, bewegt, kopf) in zip(achsen, faelle):
        summe = np.zeros((n, n))
        for k in range(zahl):
            summe += zufall.poisson(testmotiv(n, 26.0 + (k * 1.2 if bewegt else 0.0)) * mittel)
        ax.imshow(summe / (zahl * mittel), cmap="gray", vmin=0, vmax=1.7, interpolation="nearest")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for rand in ax.spines.values():
            rand.set_visible(False)
        ax.set_title(kopf, fontsize=8.3, color=TEXT, linespacing=1.3)
    fig.suptitle(f"Jede Aufnahme mit {mittel} Elektronen je Pixel in den hellen Flächen, nur Photonenrauschen", x=0.02, ha="left", fontsize=10, color=TEXT)
    fig.subplots_adjust(wspace=0.12, top=0.74)
    speichern(fig, "stapeln.svg")


def bild_verdichtung() -> None:
    """Zwei Sparwege der Videoverdichtung: Farbe gröber abtasten, und nur Unterschiede zum Vorbild speichern."""
    fig, (links, rechts) = plt.subplots(1, 2, figsize=(7, 3.1), gridspec_kw=dict(width_ratios=(1, 1.75), wspace=0.2))
    leere_achse(links, (-0.3, 4.3), (5.75, -0.3), gleich=True)
    for zl in range(4):
        for sp in range(4):
            links.add_patch(Rectangle((sp, zl), 1, 1, facecolor=HELLGRAU, edgecolor="white", linewidth=1.4))
            links.plot([sp + 0.5], [zl + 0.5], "o", color=TEXT, markersize=4.5)
    for zl in (1, 3):
        for sp in (1, 3):
            links.plot([sp - 0.12], [zl], "s", color=FARBBLAU, markersize=7.5)
            links.plot([sp + 0.12], [zl], "s", color=ROT, markersize=7.5)
    for k in (0, 2, 4):
        links.plot([k, k], [0, 4], color=NEBEN, linewidth=1.0)
        links.plot([0, 4], [k, k], color=NEBEN, linewidth=1.0)
    links.plot([0.2], [4.55], "o", color=TEXT, markersize=4.5)
    links.text(0.45, 4.55, "Helligkeit: je Pixel ein Wert", ha="left", va="center", fontsize=8.2, color=TEXT)
    links.plot([0.08], [5.2], "s", color=FARBBLAU, markersize=7.5)
    links.plot([0.32], [5.2], "s", color=ROT, markersize=7.5)
    links.text(0.57, 5.2, "Farbe: zwei Werte je vier Pixel", ha="left", va="center", fontsize=8.2, color=TEXT)
    links.set_title("4:2:0: Farbe gröber", loc="left", fontsize=9.6, color=TEXT)
    leere_achse(rechts, (-0.3, 9.6), (-2.7, 3.3))
    arten = "IPPPPPPI"
    groesse = {"I": 1.0, "P": 0.22}
    for k, art in enumerate(arten):
        x = 0.1 + k * 1.15
        rechts.add_patch(Rectangle((x, 1.2), 0.9, 1.3, facecolor=HELLBLAU if art == "I" else "white", edgecolor=BLAU if art == "I" else NEBEN, linewidth=1.2))
        rechts.text(x + 0.45, 1.85, art, ha="center", va="center", fontsize=11, color=TEXT, fontweight="bold")
        rechts.add_patch(Rectangle((x + 0.15, -1.55), 0.6, 1.6 * groesse[art], facecolor=BLAU if art == "I" else "#9a9a9a", edgecolor="none"))
        if art == "P":
            rechts.annotate("", xy=(x - 0.23, 2.62), xytext=(x + 0.4, 2.62), arrowprops=dict(arrowstyle="-|>", color=TEXT, linewidth=0.9,
                                                                                         connectionstyle="arc3,rad=0.55", shrinkA=0, shrinkB=0))
    rechts.text(0.1, 0.95, "Bilder in der Reihenfolge der Aufnahme; Pfeil: wird aus diesem Bild vorhergesagt", ha="left", va="top", fontsize=8.2, color=TEXT)
    rechts.text(0.1, -1.75, "Datenmenge je Bild (Schema): I-Bilder stehen für sich und sind groß,\nP-Bilder speichern nur, was die Vorhersage nicht trifft",
                ha="left", va="top", fontsize=8.2, color=TEXT, linespacing=1.3)
    rechts.set_title("Vorhersage aus dem vorigen Bild", loc="left", fontsize=9.6, color=TEXT)
    speichern(fig, "verdichtung.svg")
    print("Kapitel 6: Rohdatenmenge 1080p30 bei 4:2:0 und 8 Bit:", de(1920 * 1080 * 30 * 12 / 1e6, 0), "Mbit/s;", de(1920 * 1080 * 30 / 1e6, 1),
          "Millionen Pixel je Sekunde")


# ---- Kapitel 7: Handy gegen Kamera ---------------------------------------------------------
def tele_oeffnung_mm() -> float:
    """Öffnung des Tele am Pixel 10 aus Diagonale 5,68 mm, 104 mm Kleinbild und f/3,1 (Kapitel 2)."""
    return 104.0 / (KB_DIAGONALE / 5.68) / 3.1


def bild_oeffnungen() -> None:
    """Die Öffnungen der Objektive im selben Maßstab: Darin steckt der Unterschied zwischen Handy und Kamera."""
    reihen = (("Pixel 10\nHauptkamera", GERAETE["Pixel 10"]["pupille_mm"], BLAU), ("Xiaomi 11T\nHauptkamera", GERAETE["Xiaomi 11T"]["pupille_mm"], BLAU),
              ("Pixel 10\nTele", tele_oeffnung_mm(), BLAU), ("Kleinbild\n28 mm, f/2", 28 / 2.0, ORANGE), ("Kleinbild\n100 mm, f/2,8", 100 / 2.8, ORANGE))
    fig, ax = plt.subplots(figsize=(7, 3.6))
    x = 0.0
    bezug = reihen[0][1]
    for name, d, farbe in reihen:
        mitte = x + max(d, 15) / 2
        ax.add_patch(Circle((mitte, d / 2), d / 2, facecolor=farbe, edgecolor="none", alpha=0.85))
        ax.text(mitte, -2.5, f"{name}\n{de(d)} mm", ha="center", va="top", fontsize=8.6, color=TEXT, linespacing=1.3)
        ax.text(mitte, -15.5, "Fläche 1" if d == bezug else f"Fläche × {de((d / bezug) ** 2, 0 if d > 2 * bezug else 1)}", ha="center", va="top", fontsize=8.6, color=NEBEN)
        x += max(d, 15) + 4.5
    ax.plot([0, x - 4.5], [0, 0], color=NEBEN, linewidth=0.8)
    leere_achse(ax, (-2, x - 2), (-19, 38), gleich=True)
    ax.set_title("Öffnungen im selben Maßstab; die Fläche bezogen auf die Hauptkamera des Pixel 10", loc="left", fontsize=10, color=TEXT)
    speichern(fig, "oeffnungen.svg")
    print("\nKapitel 7: Öffnungen (mm) und Flächen bezogen auf das Pixel 10")
    for name, d, _ in reihen:
        zeile(name.replace("\n", " "), de(d, 2), "mm; Fläche ×", de((d / bezug) ** 2, 1))
    zeile("100 mm f/2,8 gegen Pixel-Tele: Fläche ×", de((100 / 2.8 / tele_oeffnung_mm()) ** 2, 0))


def bild_helles_licht() -> None:
    """Ohne Blende bleibt bei viel Licht nur die kurze Zeit: Belichtungszeit über der Beleuchtungsstärke, mit und ohne Graufilter."""
    blende = GERAETE["Pixel 10"]["blende"]
    fig, ax = plt.subplots(figsize=(7, 4.0))
    lux = np.logspace(math.log10(200), math.log10(150000), 100)
    for stufen, farbe, name in ((0, BLAU, "ohne Filter"), (4, BLAU_STUFEN[1], "Graufilter, 4 Blendenstufen (ND16)"), (7, BLAU_STUFEN[0], "Graufilter, 7 Blendenstufen (ND128)")):
        ax.plot(lux, 1000 * MESSKONSTANTE_C * blende**2 / (lux * 50) * 2**stufen, color=farbe, label=name)
    ax.axhspan(1000 / 60, 1000 / 48, color=HELLORANGE, zorder=0)
    ax.text(1300, 18.6, "halbe Bilddauer (24 bis 30 Bilder/s)", ha="left", va="center", fontsize=8.6, color=TEXT)
    for x, name in ((500, "Büro"), (1000, "bedeckter\nTag"), (10000, "Tageslicht\nohne Sonne"), (100000, "Sonne")):
        ax.axvline(x, color=NEBEN, linewidth=0.8, linestyle=(0, (4, 3)))
        ax.text(x * 1.08, 0.058, name, ha="left", va="bottom", fontsize=8.4, color=NEBEN, linespacing=1.25)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(200, 150000)
    ax.set_ylim(0.05, 4000)
    ax.set_xticks([200, 500, 1000, 10000, 100000])
    ax.set_xticklabels(["200", "500", "1000", "10 000", "100 000"])
    ax.set_yticks([0.1, 1, 10, 100, 1000])
    ax.set_yticklabels(["0,1", "1", "10", "100", "1000"])
    ax.minorticks_off()
    ax.set_xlabel("Beleuchtungsstärke am Motiv (lx)")
    ax.set_ylabel("Belichtungszeit für richtige Helligkeit (ms)")
    ax.legend(loc="upper right", fontsize=8.6)
    ax.set_title("Pixel 10, f/1,7 fest, ISO 50 angenommen: Draußen wird die Zeit sehr kurz", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "helles_licht.svg")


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


def bild_lichtskala() -> None:
    """Beleuchtungsstärken auf einer logarithmischen Achse, mit dem Ziel für den Aufnahmeort."""
    orte = ((50, "Wohnzimmer-\nlampen", -1), (200, "Pausenraum,\nTrainingshalle", 1), (500, "Büro-\narbeitsplatz", -1), (1000, "bedeckter\nTag", 1),
            (10000, "Tageslicht\nohne Sonne,\nab 10 000", -1), (100000, "direkte Sonne,\nbis 100 000", 1))
    fig, ax = plt.subplots(figsize=(7, 2.9))
    ax.axvspan(300, 500, color=HELLBLAU, zorder=0)
    ax.text(math.sqrt(300 * 500), 1.72, "Ziel für den\nAufnahmeort", ha="center", va="top", fontsize=8.6, color=TEXT, linespacing=1.25)
    ax.plot([20, 200000], [0, 0], color=NEBEN, linewidth=1.0, zorder=1)
    for lux, name, seite in orte:
        ax.plot([lux, lux], [0, 0.32 * seite], color=NEBEN, linewidth=0.8, zorder=1)
        ax.plot([lux], [0], "o", color=BLAU, markersize=8, markeredgecolor="white", markeredgewidth=1.5, zorder=3)
        ax.text(lux, 0.38 * seite, name, ha="center", va="bottom" if seite > 0 else "top", fontsize=8.6, color=TEXT, linespacing=1.25)
    ax.set_xscale("log")
    ax.set_xlim(20, 200000)
    ax.set_ylim(-1.45, 1.8)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xticks([100, 1000, 10000, 100000])
    ax.set_xticklabels(["100", "1000", "10 000", "100 000"])
    ax.minorticks_off()
    ax.set_xlabel("Beleuchtungsstärke (lx); jeder Teilstrich ist das Zehnfache")
    speichern(fig, "lichtskala.svg")


def bild_halbschatten() -> None:
    """Halbschatten hinter einer Kante: klein bei kleiner Lichtquelle, breit bei großer."""
    fig, achsen = plt.subplots(2, 1, figsize=(7, 4.9), gridspec_kw=dict(hspace=0.3))
    d, a = 3.0, 1.3
    for nr, (ax, gross, kopf) in enumerate(zip(achsen, (0.16, 1.3), ("Kleine Lichtquelle: schmaler Halbschatten, harte Schattenkante",
                                                                      "Große Lichtquelle im selben Abstand: breiter Halbschatten, weicher Übergang"))):
        leere_achse(ax, (-4.0, 3.3), (-1.22, 0.95), gleich=True)
        w = gross * a / d
        ax.add_patch(Polygon([(-d, -gross / 2), (0, 0), (-d, gross / 2)], closed=True, facecolor=HELLORANGE, edgecolor="none", zorder=1))
        ax.add_patch(Polygon([(0, 0), (a, w / 2), (a, -w / 2)], closed=True, facecolor=HELLORANGE, edgecolor="none", zorder=1))
        ax.plot([-d, a], [gross / 2, -w / 2], color=ORANGE, linewidth=1.1, zorder=2)
        ax.plot([-d, a], [-gross / 2, w / 2], color=ORANGE, linewidth=1.1, zorder=2)
        ax.plot([-d, -d], [-gross / 2, gross / 2], color=ORANGE, linewidth=5, solid_capstyle="butt", zorder=4)
        ax.add_patch(Rectangle((-0.05, -0.95), 0.1, 0.95, facecolor=TEXT, edgecolor="none", zorder=5))
        ax.plot([a, a], [w / 2, 0.9], color="#d9d9d9", linewidth=5, solid_capstyle="butt", zorder=3)
        ax.plot([a, a], [-w / 2, w / 2], color="#8a8a8a", linewidth=5, solid_capstyle="butt", zorder=3)
        ax.plot([a, a], [-0.95, -w / 2], color=TEXT, linewidth=5, solid_capstyle="butt", zorder=3)
        ax.text(a + 0.15, 0.62, "Licht", ha="left", va="center", fontsize=8.6, color=TEXT)
        ax.text(a + 0.15, 0.0, "Halbschatten,\nBreite w", ha="left", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
        ax.text(a + 0.15, -0.72, "Kernschatten", ha="left", va="center", fontsize=8.6, color=TEXT)
        ax.text(-d - 0.15, 0, "Lichtquelle,\nDurchmesser D", ha="right", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
        if nr == 0:
            ax.text(0.12, -0.5, "Kante", ha="left", va="center", fontsize=8.6, color=TEXT)
            ax.text(a, -1.0, "Wand", ha="center", va="top", fontsize=8.6, color=TEXT)
            mass(ax, (-d, -0.72), (0, -0.72), "Abstand d", versatz=(0, -3), va="top")
            mass(ax, (0.05, -0.92), (a, -0.92), "a", versatz=(0, 2), va="bottom")
        ax.set_title(kopf, loc="left", fontsize=9.6, color=TEXT)
    speichern(fig, "halbschatten.svg")
    print("Kapitel 8: Halbschatten w = D·a/d")
    for name, gross, ab, hinten in (("Lampe 6 cm in 2 m, Wand 0,5 m hinter der Kante", 0.06, 2.0, 0.5), ("angestrahlte Decke 2 m in 2 m, Wand 0,5 m", 2.0, 2.0, 0.5),
                                    ("Sonne (D/d = 1/107), Boden 1 m unter der Hand", 1 / 107, 1.0, 1.0), ("Fenster 1,2 m in 1,5 m, Nase 3 cm über der Wange", 1.2, 1.5, 0.03)):
        zeile(name, de(100 * gross * hinten / ab, 1), "cm")


def bild_abstand_licht() -> None:
    """Abfall der Beleuchtungsstärke mit dem Abstand: Punktquelle gegen leuchtende Fläche."""
    fig, ax = plt.subplots(figsize=(7, 3.8))
    d = np.linspace(0.5, 5, 300)
    reihen = ((0.0, ORANGE, "kleine Lampe (Punktquelle): 1/d²"), (1.0, BLAU, "leuchtende Fläche, 2 m Durchmesser"), (2.0, BLAU_STUFEN[3], "leuchtende Fläche, 4 m Durchmesser"))
    for radius, farbe, name in reihen:
        ax.plot(d, (radius**2 + 4) / (radius**2 + d**2), color=farbe, label=name)
    ax.axvline(2, color=NEBEN, linewidth=0.8, linestyle=(0, (4, 3)))
    ax.text(2.06, 2.6, "Person in 2 m: hier ist\ndie Belichtung gesperrt", ha="left", va="top", fontsize=8.6, color=TEXT, linespacing=1.3)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda wert, _: de(wert)))
    ax.set_xlim(0.5, 5)
    ax.set_ylim(0, 3.5)
    ax.set_xlabel("Abstand von der Lichtquelle (m)")
    ax.set_ylabel("Beleuchtungsstärke, bezogen auf 2 m")
    ax.legend(loc="upper right", fontsize=8.6)
    ax.set_title("Je größer die Quelle, desto weniger ändert ein Schritt die Helligkeit", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "abstand_licht.svg")
    print("Kapitel 8: Beleuchtungsstärke bezogen auf 2 m; Fläche auf der Achse: E ~ R²/(R² + d²)")
    zeile("Quelle", *(f"{de(x)} m" for x in (1.0, 1.5, 2.0, 3.0, 4.0)), "von 1,5 auf 3 m in Blendenstufen")
    for radius, _, name in reihen:
        werte = [(radius**2 + 4) / (radius**2 + x**2) for x in (1.0, 1.5, 2.0, 3.0, 4.0)]
        zeile(name, *(de(w, 2) for w in werte), de(math.log2(werte[1] / werte[3]), 1))


def figur(ax, x: float, farbe: str = TEXT) -> None:
    """Strichfigur von 1,7 m Höhe, in Metern."""
    ax.add_patch(Circle((x, 1.58), 0.12, facecolor=farbe, edgecolor="none", zorder=6))
    ax.plot([x, x], [1.46, 0.85], color=farbe, linewidth=2.4, zorder=6)
    ax.plot([x - 0.22, x, x + 0.22], [1.05, 1.35, 1.05], color=farbe, linewidth=2.0, zorder=6)
    ax.plot([x - 0.16, x, x + 0.16], [0.0, 0.85, 0.0], color=farbe, linewidth=2.0, zorder=6)


def bild_licht_aufbau() -> None:
    """Seitenansicht des Raums: Lampe direkt auf die Person gegen Strahler an die Decke."""
    fig, achsen = plt.subplots(1, 2, figsize=(7, 3.0), gridspec_kw=dict(wspace=0.06))
    breite, hoehe, person = 4.6, 2.5, 3.0
    for nr, ax in enumerate(achsen):
        leere_achse(ax, (-0.25, breite + 0.25), (-0.55, hoehe + 0.5), gleich=True)
        ax.add_patch(Rectangle((0, 0), breite, hoehe, facecolor="white", edgecolor=TEXT, linewidth=1.4))
        figur(ax, person)
        ax.add_patch(Rectangle((0.12, 1.12), 0.22, 0.13, facecolor=NEBEN, edgecolor="none", zorder=6))
        ax.plot([0.23, 0.23], [0, 1.12], color=NEBEN, linewidth=1.0, zorder=5)
        ax.text(0.23, -0.08, "Kamera", ha="center", va="top", fontsize=8.2, color=TEXT)
        if nr == 0:
            lampe = (1.0, 1.9)
            ax.plot([lampe[0], lampe[0]], [0, lampe[1]], color=NEBEN, linewidth=1.0)
            ax.plot(*lampe, "o", color=ORANGE, markersize=9, zorder=7)
            for ziel in ((person, 1.7), (person, 0.9), (person, 0.1)):
                ax.plot([lampe[0], ziel[0]], [lampe[1], ziel[1]], color=ORANGE, linewidth=1.0, zorder=3)
            oben = lampe[1] + (1.7 - lampe[1]) * (breite - lampe[0]) / (person - lampe[0])
            ax.add_patch(Polygon([(person, 1.7), (breite, oben), (breite, 0), (person, 0)], closed=True, facecolor="#cfcfcf", edgecolor="none", zorder=1))
            ax.text(3.82, 0.75, "harter\nSchatten", ha="center", va="center", fontsize=8.2, color=TEXT, linespacing=1.25)
            ax.text(lampe[0] + 0.12, lampe[1] + 0.12, "Lampe", ha="left", va="bottom", fontsize=8.2, color=TEXT)
            ax.set_title("Lampe direkt: kleine Quelle, nah", loc="left", fontsize=9.6, color=TEXT)
        else:
            strahler = (0.9, 1.3)
            ax.plot([strahler[0], strahler[0]], [0, strahler[1]], color=NEBEN, linewidth=1.0)
            ax.plot(*strahler, "o", color=ORANGE, markersize=9, zorder=7)
            ax.add_patch(Polygon([strahler, (0.5, hoehe), (2.5, hoehe)], closed=True, facecolor=HELLORANGE, edgecolor="none", zorder=1))
            ax.plot([0.5, 2.5], [hoehe, hoehe], color=ORANGE, linewidth=5, solid_capstyle="butt", zorder=5)
            for x in (0.6, 1.2, 1.8, 2.4):
                for ziel in (1.6, 0.6):
                    ax.plot([x, person], [hoehe, ziel], color=ORANGE, linewidth=0.7, alpha=0.8, zorder=3)
            ax.text(1.5, hoehe + 0.12, "angestrahlte Decke: 2 m breite Quelle", ha="center", va="bottom", fontsize=8.2, color=TEXT)
            ax.text(strahler[0] + 0.12, strahler[1] - 0.1, "Strahler", ha="left", va="top", fontsize=8.2, color=TEXT)
            ax.plot([person + 0.05, person + 0.8], [0.03, 0.03], color="#cfcfcf", linewidth=4, solid_capstyle="round", zorder=2)
            ax.text(3.9, 0.22, "weicher\nSchatten", ha="center", va="bottom", fontsize=8.2, color=TEXT, linespacing=1.25)
            ax.set_title("Strahler an die Decke: große Quelle", loc="left", fontsize=9.6, color=TEXT)
    speichern(fig, "licht_aufbau.svg")


# ---- Kapitel 9: Praxis ---------------------------------------------------------------------
def bild_bildaufbau() -> None:
    """Zwei Bildaufbauten desselben Motivs: mittig mit schiefem Horizont, und nach der Drittelregel."""
    fig, achsen = plt.subplots(1, 2, figsize=(7, 2.75), gridspec_kw=dict(wspace=0.08))
    for nr, ax in enumerate(achsen):
        leere_achse(ax, (0, 4), (0, 3), gleich=True)
        schief = 0.14 if nr == 0 else 0.0
        horizont = 1.5 if nr == 0 else 1.0
        ax.add_patch(Rectangle((0, 0), 4, 3, facecolor=HELLBLAU, edgecolor="none", zorder=0))
        ax.add_patch(Polygon([(0, 0), (4, 0), (4, horizont + schief), (0, horizont - schief)], closed=True, facecolor="#d9d9d9", edgecolor="none", zorder=1))
        x = 2.0 if nr == 0 else 4 / 3
        kopf = 1.72 if nr == 0 else 2.0
        ax.add_patch(Circle((x, kopf), 0.24, facecolor=TEXT, edgecolor="none", zorder=4))
        ax.add_patch(Polygon([(x - 0.5, 0), (x - 0.42, kopf - 0.62), (x - 0.18, kopf - 0.32), (x + 0.18, kopf - 0.32), (x + 0.42, kopf - 0.62), (x + 0.5, 0)],
                             closed=True, facecolor=TEXT, edgecolor="none", zorder=4))
        if nr == 1:
            for k in (1, 2):
                ax.plot([4 * k / 3, 4 * k / 3], [0, 3], color="white", linewidth=1.1, linestyle=(0, (4, 3)), zorder=5)
                ax.plot([0, 4], [k, k], color="white", linewidth=1.1, linestyle=(0, (4, 3)), zorder=5)
        ax.add_patch(Rectangle((0, 0), 4, 3, facecolor="none", edgecolor=NEBEN, linewidth=1.0, zorder=7, clip_on=False))
        ax.set_title(("Motiv in der Mitte, Horizont schief\nund quer durch die Bildmitte", "Motiv und Horizont auf den Drittellinien,\nHorizont gerade")[nr],
                     loc="left", fontsize=9.4, color=TEXT)
    speichern(fig, "bildaufbau.svg")


def bild_erklaervideo_aufbau() -> None:
    """Draufsicht auf einen Aufbau für ein Erklärvideo mit Fensterlicht."""
    fig, ax = plt.subplots(figsize=(7, 3.9))
    leere_achse(ax, (-1.9, 6.0), (-0.3, 4.15), gleich=True)
    ax.add_patch(Rectangle((0, 0), 5.2, 3.6, facecolor="white", edgecolor=TEXT, linewidth=1.4))
    person, kamera = np.array([1.7, 2.5]), np.array([1.7, 0.6])
    ax.plot([0, 0], [0.2, 1.4], color=BLAU, linewidth=6, solid_capstyle="butt", zorder=5)
    ax.text(-0.15, 0.8, "Fenster ohne\ndirekte Sonne:\nHauptlicht", ha="right", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
    ax.add_patch(Polygon([(0, 0.2), (0, 1.4), tuple(person + (0.2, 0.2)), tuple(person + (-0.2, -0.3))], closed=True, facecolor=HELLBLAU, edgecolor="none", zorder=1))
    ax.add_patch(Circle(tuple(person), 0.2, facecolor=TEXT, edgecolor="none", zorder=6))
    ax.add_patch(Polygon([tuple(person + (-0.08, -0.18)), tuple(person + (0.08, -0.18)), tuple(person + (0, -0.32))], closed=True, facecolor=TEXT, edgecolor="none", zorder=6))
    ax.text(person[0] + 0.3, person[1] + 0.12, "Person", ha="left", va="bottom", fontsize=8.6, color=TEXT)
    ax.add_patch(Rectangle((kamera[0] - 0.16, kamera[1] - 0.1), 0.32, 0.2, facecolor=NEBEN, edgecolor="none", zorder=6))
    ax.add_patch(Polygon([tuple(kamera + (-0.07, 0.1)), tuple(kamera + (0.07, 0.1)), tuple(kamera + (0.11, 0.24)), tuple(kamera + (-0.11, 0.24))], closed=True,
                         facecolor=NEBEN, edgecolor="none", zorder=6))
    ax.text(kamera[0] + 0.3, kamera[1], "Kamera auf Stativ,\n1,5 m und mehr entfernt", ha="left", va="center", fontsize=8.6, color=TEXT, linespacing=1.3)
    ax.plot([kamera[0], person[0]], [kamera[1] + 0.26, person[1] - 0.34], color=NEBEN, linewidth=0.8, linestyle=(0, (4, 3)), zorder=2)
    fenster_mitte = np.array([0.0, 0.8])
    ax.plot([fenster_mitte[0], person[0] - 0.22], [fenster_mitte[1], person[1] - 0.08], color=BLAU, linewidth=1.0, zorder=2)
    winkel_licht = math.degrees(math.atan2(fenster_mitte[1] - person[1], fenster_mitte[0] - person[0]))
    ax.add_patch(Arc(tuple(person), 1.5, 1.5, theta1=winkel_licht, theta2=270, color=TEXT, linewidth=0.9, zorder=3))
    ax.text(person[0] - 0.36, person[1] - 0.95, f"rund {abs(270 - (winkel_licht % 360)):.0f}°", ha="center", va="top", fontsize=8.6, color=TEXT)
    ax.plot([4.25, 4.45], [1.75, 3.15], color="#9a9a9a", linewidth=6, solid_capstyle="butt", zorder=5)
    ax.text(4.05, 1.55, "helle Fläche (Wand,\nKarton) hellt die\nSchattenseite auf", ha="center", va="top", fontsize=8.6, color=TEXT, linespacing=1.3)
    ax.text(2.6, 3.7, "Hintergrund: ruhig, mit Abstand zur Person, kein Fenster", ha="center", va="bottom", fontsize=8.6, color=TEXT)
    ax.plot([person[0] + 0.12], [person[1] - 0.42], "o", color=ORANGE, markersize=6, zorder=7)
    ax.text(person[0] + 0.26, person[1] - 0.48, "Mikrofon nah am Mund", ha="left", va="center", fontsize=8.6, color=TEXT)
    ax.set_title("Draufsicht: ein Erklärvideo mit Fensterlicht", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "erklaervideo_aufbau.svg")


# ---- Kapitel 10: Versuche ------------------------------------------------------------------
def bild_versuch_bildwinkel() -> None:
    """Versuch 2 in der Draufsicht: sichtbare Strecke an der Wand aus Abstand und Brennweite in Pixeln."""
    f_px = GERAETE["Pixel 10"]["f_px"]
    fig, ax = plt.subplots(figsize=(7, 3.3))
    d = 2.0
    w = VIDEO[0] * d / f_px
    leere_achse(ax, (-2.9, 2.9), (-0.45, 2.55), gleich=True)
    ax.add_patch(Polygon([(0, 0), (-w / 2, d), (w / 2, d)], closed=True, facecolor=HELLBLAU, edgecolor="none", zorder=1))
    ax.plot([-w / 2, 0, w / 2], [d, 0, d], color=BLAU, linewidth=1.2, zorder=2)
    ax.plot([-2.6, 2.6], [d, d], color=TEXT, linewidth=3.5, solid_capstyle="butt", zorder=4)
    ax.text(-2.6, d + 0.08, "Wand mit Maßband", ha="left", va="bottom", fontsize=8.6, color=TEXT)
    ax.add_patch(Rectangle((-0.16, -0.2), 0.32, 0.2, facecolor=NEBEN, edgecolor="none", zorder=6))
    ax.text(0.26, -0.1, "Handy, Linse an der Spitze", ha="left", va="center", fontsize=8.6, color=TEXT)
    mass(ax, (-w / 2, d + 0.32), (w / 2, d + 0.32), f"sichtbare Strecke W = 1920 · d / f_px = {de(w, 2)} m", versatz=(0, 2), va="bottom")
    mass(ax, (0, 0.02), (0, d - 0.03), f"Abstand d = {de(d, 0)} m", versatz=(5, 0), ha="left", va="center")
    ax.set_title(f"Versuch 2 von oben, Pixel 10 mit f_px = {f_px:.0f}", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "versuch_bildwinkel.svg")


def bild_versuch_rauschen() -> None:
    """Versuch 1: was die Messung zeigen sollte und wie die beiden typischen Abweichungen aussehen."""
    fig, ax = plt.subplots(figsize=(7, 3.8))
    zeiten = np.array([2.0, 5.0, 10.0, 30.0])
    t = np.logspace(math.log10(2), math.log10(30), 100)
    ax.plot(t, np.sqrt(t / 2), color=BLAU, label="Erwartung: Wurzel aus der Belichtungszeit")
    ax.plot(zeiten, np.sqrt(zeiten / 2), "o", color=BLAU, markersize=8, markeredgecolor="white", markeredgewidth=1.5, zorder=5)
    for ms in zeiten:
        ax.annotate(de(math.sqrt(ms / 2)), (ms, math.sqrt(ms / 2)), textcoords="offset points", xytext=(-6, 7), ha="right", fontsize=8.6, color=TEXT)
    ax.plot(t, (t / 2) ** 0.12, color=NEBEN, linewidth=1.4, linestyle=(0, (4, 3)), label="Schema: fast flach – das Handy glättet über die Zeit")
    ax.plot(t, np.sqrt(t / 2) * np.sqrt(t / (t + 6)) / math.sqrt(30 / 36), color=ORANGE, linewidth=1.4, linestyle=(0, (4, 3)),
            label="Schema: Knick nach unten bei kurzer Zeit – Ausleserauschen")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(zeiten)
    ax.set_xticklabels(["2", "5", "10", "30"])
    ax.set_yticks([0.5, 1, 2, 4])
    ax.set_yticklabels(["0,5", "1", "2", "4"])
    ax.minorticks_off()
    ax.set_xlim(1.7, 36)
    ax.set_ylim(0.4, 5.5)
    ax.set_xlabel("Belichtungszeit (ms)")
    ax.set_ylabel("Mittel/Rauschen, bezogen auf die\nErwartung bei 2 ms")
    ax.legend(loc="upper left", fontsize=8.4)
    ax.set_title("Versuch 1: Erwartung und zwei mögliche Abweichungen", loc="left", fontsize=10.5, color=TEXT)
    speichern(fig, "versuch_rauschen.svg")


def bild_versuch_streifen() -> None:
    """Versuch 4: Aus der Zahl der Streifen folgt die Durchlaufzeit des Sensors."""
    fig, achsen = plt.subplots(1, 4, figsize=(7, 1.75))
    for ax, durchlauf in zip(achsen, (5, 10, 20, 30)):
        ax.imshow(streifenbild(2, durchlauf, 0.3), cmap="gray", vmin=0, vmax=1, interpolation="bilinear")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for rand in ax.spines.values():
            rand.set_visible(False)
        zahl = durchlauf / 10
        ax.set_title(f"{de(zahl, 1).replace(',0', '')} {'Periode' if zahl <= 1 else 'Perioden'}: {durchlauf} ms", fontsize=9, color=TEXT)
    fig.suptitle("2 ms Belichtung, flimmernde Lampe: Perioden über die Bildhöhe mal 10 ms = Durchlaufzeit",
                 x=0.02, ha="left", fontsize=9.6, color=TEXT)
    fig.subplots_adjust(wspace=0.08, top=0.74)
    speichern(fig, "versuch_streifen.svg")


if __name__ == "__main__":
    rechnung_licht()
    rechnung_format()
    rechnung_fokus()
    rechnung_zeit()
    rechnung_licht_setzen()
    bild_lichtweg()
    bild_lichtkegel()
    bild_rauschen_bilder()
    bild_signal_rauschen()
    bild_rauschabstand()
    bild_verstaerkung()
    bild_blendenreihe()
    bild_iso_bedarf()
    bild_bildwinkel()
    bild_sensorgroessen()
    bild_aequivalenz()
    bild_beugung_pixel()
    bild_sensorausschnitt()
    bild_perspektive()
    bild_abbildung_linse()
    bild_linsenweg()
    bild_unschaerfekreis()
    bild_unschaerfe_fokus()
    bild_schaerfebereich()
    bild_fokus_brennweite()
    bild_bewegung_geometrie()
    bild_bewegung_muster()
    bild_verschlusswinkel()
    bild_flimmern()
    bild_flimmern_fenster()
    bild_flimmerstreifen()
    bild_rolling_shutter()
    bild_scherung()
    bild_verzeichnung()
    bild_lochkamera()
    bild_verzeichnung_kurve()
    bild_kippen()
    bild_rueckprojektion()
    bild_stabilisierung()
    bild_lage()
    bild_kette()
    bild_bayer()
    bild_pixelgruppen()
    bild_farbtemperatur()
    bild_tonwertkurve()
    bild_schaerfen()
    bild_stapeln()
    bild_verdichtung()
    bild_oeffnungen()
    bild_helles_licht()
    bild_lichtskala()
    bild_halbschatten()
    bild_abstand_licht()
    bild_licht_aufbau()
    bild_bildaufbau()
    bild_erklaervideo_aufbau()
    bild_versuch_bildwinkel()
    bild_versuch_rauschen()
    bild_versuch_streifen()
    print("\nDiagramme geschrieben nach", ZIEL)
