"""Fokus je Handy merken, damit er bei jeder Aufnahme derselbe ist.

Pose2Sim kalibriert die Optik jeder Kamera einmal. Ändert sich der Fokus von Sitzung zu Sitzung,
ändert sich die Brennweite ein wenig mit, und die Kalibrierung passt nicht mehr (*Deutung*,
docs/plan.md, M2b). Darum: einmal messen und merken, danach den gemerkten Wert fest vorgeben.

Der Wert ist das, was das Handy als `fokus_dioptrien` meldet. Bei `fokus_kalibrierung`
UNCALIBRATED ist das keine physikalische Einheit (Android-Doku zu
LENS_INFO_FOCUS_DISTANCE_CALIBRATION); als derselbe Wert für dasselbe Gerät taugt er trotzdem.

Die Datei liegt in der Ablage, nicht im Repo: je Ort in `<Ziel>/orte/<Ort>/fokus.json` (orte.py),
ohne Ort in `<Ziel>/fokus.json`.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

DATEI = "fokus.json"


def laden(ziel: Path) -> dict[str, dict]:
    pfad = Path(ziel) / DATEI
    if not pfad.is_file():
        return {}
    return json.loads(pfad.read_text(encoding="utf-8"))


def werte(ziel: Path) -> dict[str, float]:
    """Je Fokus-Schlüssel der gemerkte Wert für `fokus_dioptrien`."""
    return {k: float(v["fokus_dioptrien"]) for k, v in laden(ziel).items()}


def merken(ziel: Path, schluessel: str, ist: dict, kalibrierung: str | None = None) -> float | None:
    """Merkt den gemessenen Fokus aus der Antwort auf `einstellen`; None, wenn keiner gemeldet ist."""
    if ist.get("fokus") != "fest" or not isinstance(ist.get("fokus_dioptrien"), (int, float)):
        return None
    alle = laden(ziel)
    alle[schluessel] = {"fokus_dioptrien": float(ist["fokus_dioptrien"]),
                        "fokus_kalibrierung": kalibrierung or "?",
                        "gemessen": dt.datetime.now().isoformat(timespec="seconds")}
    Path(ziel).mkdir(parents=True, exist_ok=True)
    (Path(ziel) / DATEI).write_text(json.dumps(alle, ensure_ascii=False, indent=2), encoding="utf-8")
    return alle[schluessel]["fokus_dioptrien"]


def setzen(ziel: Path, schluessel: str, wert: float, kalibrierung: str | None = None) -> float:
    """Merkt einen von Hand gewählten Fokus. Wie ein neu gemessener: Optik und Lage, die mit
    einem anderen Wert gerechnet sind, gelten danach als überholt (kalibrieren.stand)."""
    alle = laden(ziel)
    alle[schluessel] = {"fokus_dioptrien": float(wert),
                        "fokus_kalibrierung": kalibrierung or alle.get(schluessel, {}).get("fokus_kalibrierung", "?"),
                        "gemessen": dt.datetime.now().isoformat(timespec="seconds"), "von_hand": True}
    Path(ziel).mkdir(parents=True, exist_ok=True)
    (Path(ziel) / DATEI).write_text(json.dumps(alle, ensure_ascii=False, indent=2), encoding="utf-8")
    return alle[schluessel]["fokus_dioptrien"]
