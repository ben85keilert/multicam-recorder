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
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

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


def bild_rauschen_bilder() -> None:
    """Wie ein Rauschabstand aussieht: dasselbe Motiv, gezählt mit immer mehr Elektronen."""
    n = 96
    yy, xx = np.mgrid[0:n, 0:n]
    motiv = np.full((n, n), 0.45)
    motiv[(xx - 26) ** 2 + (yy - 30) ** 2 < 17 ** 2] = 1.0
    for x0, periode in ((54, 12), (54, 6), (54, 3)):
        zeilen = {12: (8, 34), 6: (40, 62), 3: (68, 88)}[periode]
        streifen = ((xx - x0) % periode) < periode / 2
        motiv[(yy >= zeilen[0]) & (yy < zeilen[1]) & (xx >= x0) & (xx < 90) & streifen] = 1.0
    motiv[(yy >= 62) & (yy < 86) & (xx >= 8) & (xx < 44)] = 0.72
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
    bild_flimmern()
    bild_rolling_shutter()
    bild_verzeichnung()
    print("\nDiagramme geschrieben nach", ZIEL)
