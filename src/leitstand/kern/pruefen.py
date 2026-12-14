"""Prüfen einer Aufnahme: Bildrate, Lücken, Bildzahl im Video gegen die Zeiten je Bild."""

from __future__ import annotations

import json
import shutil
import statistics
import subprocess
from dataclasses import asdict, dataclass, field
from fractions import Fraction
from pathlib import Path


@dataclass
class Befund:
    bilder_zeiten: int
    bilder_video: int | None
    bildrate_gemessen: float | None      # Mittel über die Aufnahme, Lücken mitgezählt
    abstand_median_ms: float | None
    abstand_max_ms: float | None
    luecken: int                          # Abstände über 1,5 × Median
    fehlende_bilder: int                  # geschätzt aus den Lücken
    bildrate_container: str | None        # r_frame_rate laut ffprobe
    bildrate_mittel_container: str | None  # avg_frame_rate laut ffprobe
    warnungen: list[str] = field(default_factory=list)

    def als_dict(self) -> dict:
        return asdict(self)


def zeiten_pruefen(zeiten_ns: list[int]) -> dict:
    if len(zeiten_ns) < 2:
        return {"bildrate": None, "median_ms": None, "max_ms": None, "luecken": 0, "fehlend": 0}
    abstaende = [b - a for a, b in zip(zeiten_ns, zeiten_ns[1:])]
    median = statistics.median(abstaende)
    luecken = [a for a in abstaende if a > 1.5 * median]
    fehlend = sum(round(a / median) - 1 for a in luecken)
    dauer = zeiten_ns[-1] - zeiten_ns[0]
    # Bildrate aus dem Mittel über die Bilder, die da sind (Lücken herausgerechnet); der Median
    # der Abstände täuscht bei ungleichen Abständen (Laptop-Kamera: 32,0 ms Median, 33,3 ms Mittel)
    bilder_mit_luecken = len(zeiten_ns) - 1 + fehlend
    bildrate = bilder_mit_luecken * 1e9 / dauer if dauer > 0 else None
    return {"bildrate": bildrate, "median_ms": median / 1e6,
            "max_ms": max(abstaende) / 1e6, "luecken": len(luecken), "fehlend": fehlend,
            "rueckwaerts": sum(1 for a in abstaende if a <= 0)}


def ffprobe(video: Path) -> dict | None:
    if shutil.which("ffprobe") is None:
        return None
    befehl = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
              "-show_entries", "stream=nb_read_frames,r_frame_rate,avg_frame_rate,width,height,codec_name",
              "-of", "json", str(video)]
    lauf = subprocess.run(befehl, capture_output=True, text=True, timeout=300)
    if lauf.returncode != 0:
        return {"fehler": lauf.stderr.strip()}
    stroeme = json.loads(lauf.stdout).get("streams") or [{}]
    return stroeme[0]


def pruefen(video: Path, zeiten_ns: list[int], bildrate_soll: float | None = None) -> Befund:
    z = zeiten_pruefen(zeiten_ns)
    probe = ffprobe(Path(video))
    warnungen = []
    bilder_video = None
    r_rate = avg_rate = None
    if probe is None:
        warnungen.append("ffprobe fehlt: Video nicht geprüft")
    elif "fehler" in probe:
        warnungen.append(f"ffprobe: {probe['fehler']}")
    else:
        bilder_video = int(probe.get("nb_read_frames") or 0)
        r_rate, avg_rate = probe.get("r_frame_rate"), probe.get("avg_frame_rate")
        if bilder_video != len(zeiten_ns):
            warnungen.append(f"Video hat {bilder_video} Bilder, die Zeitenliste {len(zeiten_ns)}")
        if r_rate and avg_rate and r_rate != avg_rate:
            try:
                if abs(float(Fraction(r_rate)) - float(Fraction(avg_rate))) > 0.01 * float(
                        Fraction(r_rate)):
                    warnungen.append(f"Bildrate nicht fest (r {r_rate}, Mittel {avg_rate})")
            except (ValueError, ZeroDivisionError):
                pass
    if z["luecken"]:
        warnungen.append(f"{z['luecken']} Lücken, etwa {z['fehlend']} Bilder fehlen")
    if z.get("rueckwaerts"):
        warnungen.append(f"{z['rueckwaerts']} Zeiten laufen rückwärts oder doppelt")
    if bildrate_soll and z["bildrate"] and abs(z["bildrate"] - bildrate_soll) > 0.02 * bildrate_soll:
        warnungen.append(f"Bildrate {z['bildrate']:.2f} statt {bildrate_soll}")
    return Befund(
        bilder_zeiten=len(zeiten_ns), bilder_video=bilder_video,
        bildrate_gemessen=round(z["bildrate"], 3) if z["bildrate"] else None,
        abstand_median_ms=round(z["median_ms"], 3) if z["median_ms"] else None,
        abstand_max_ms=round(z["max_ms"], 3) if z["max_ms"] else None,
        luecken=z["luecken"], fehlende_bilder=z["fehlend"],
        bildrate_container=r_rate, bildrate_mittel_container=avg_rate, warnungen=warnungen)
