"""Orte mit Namen: Fokus, Optik und Lage je Aufnahmeort (docs/plan.md, M4a).

An zwei Orten mit verschiedenem Abstand zur Kamera (Büro 1–1,5 m, Raum 3–4 m) passt nicht
derselbe feste Fokus, und mit dem Fokus ändert sich die Brennweite ein wenig mit (*Deutung*,
kern/fokus.py). Darum hat jeder Ort seinen eigenen Ordner in der Ablage:

    <Ablage>/orte/<Ort>/fokus.json     gemerkter Fokus je Handy (kern/fokus.py)
    <Ablage>/orte/<Ort>/optik.json     Optik je Handy und Auflösung (kern/kalibrieren.py)
    <Ablage>/orte/<Ort>/lagen/<aufnahme_id>.json   jede gerechnete Lage, je Handy abgelegt
    <Ablage>/orte/zuletzt              der zuletzt gewählte Ort

Ohne Ort (`None`) liegt alles wie zuvor direkt in der Ablage; solche Aufnahmen bekommen keine
Lage zugeordnet.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from . import fokus

ORDNER = "orte"
ZULETZT = "zuletzt"
OPTIK_DATEI = "optik.json"      # gefüllt von kern/kalibrieren.py
LAGEN_ORDNER = "lagen"
_NAME = re.compile(r"[A-Za-z0-9ÄÖÜäöüß][A-Za-z0-9ÄÖÜäöüß _-]{0,39}")


class OrtFehler(ValueError):
    pass


def name_pruefen(name: str) -> str:
    name = name.strip()
    if not _NAME.fullmatch(name):
        raise OrtFehler("Ort: 1 bis 40 Zeichen aus Buchstaben, Ziffern, Leerzeichen, _ und -, "
                        "vorn ein Buchstabe oder eine Ziffer")
    return name


def ordner(ziel: Path, ort: str | None) -> Path:
    """Wo Fokus, Optik und Lagen dieses Orts liegen; ohne Ort die Ablage selbst."""
    return Path(ziel) / ORDNER / name_pruefen(ort) if ort else Path(ziel)


def liste(ziel: Path) -> list[str]:
    wurzel = Path(ziel) / ORDNER
    if not wurzel.is_dir():
        return []
    return sorted((p.name for p in wurzel.iterdir() if p.is_dir() and _NAME.fullmatch(p.name)),
                  key=str.casefold)


def anlegen(ziel: Path, name: str, fokus_uebernehmen: bool = False) -> str:
    """Legt den Ort an. `fokus_uebernehmen`: den Fokus, der bisher ohne Ort gemerkt war, kopieren."""
    name = name_pruefen(name)
    if name.casefold() in (n.casefold() for n in liste(ziel)):
        raise OrtFehler(f"Den Ort „{name}“ gibt es schon")
    pfad = ordner(ziel, name)
    pfad.mkdir(parents=True)
    alt = Path(ziel) / fokus.DATEI
    if fokus_uebernehmen and alt.is_file():
        shutil.copyfile(alt, pfad / fokus.DATEI)
    return name


def zuletzt(ziel: Path) -> str | None:
    """Der zuletzt gewählte Ort, wenn es ihn noch gibt."""
    pfad = Path(ziel) / ORDNER / ZULETZT
    if not pfad.is_file():
        return None
    name = pfad.read_text(encoding="utf-8").strip()
    return name if name in liste(ziel) else None


def zuletzt_merken(ziel: Path, ort: str | None) -> None:
    wurzel = Path(ziel) / ORDNER
    if ort is None and not wurzel.is_dir():
        return
    wurzel.mkdir(parents=True, exist_ok=True)
    (wurzel / ZULETZT).write_text(ort or "", encoding="utf-8")


def inhalt(ziel: Path, name: str) -> dict:
    """Was an diesem Ort gemerkt ist und beim Löschen verloren geht, und welche Aufnahmen in der
    Ablage den Ort tragen (sie bleiben)."""
    pfad = ordner(ziel, name_pruefen(name))

    def eintraege(datei: Path) -> int:
        try:
            return len(json.loads(datei.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            return 0

    aufnahmen = []
    for bericht in sorted(Path(ziel).glob("*/aufnahme.json")):
        try:
            if json.loads(bericht.read_text(encoding="utf-8")).get("ort") == name:
                aufnahmen.append(bericht.parent.name)
        except (OSError, ValueError, AttributeError):
            continue
    lagen = pfad / LAGEN_ORDNER
    return {"fokus": eintraege(pfad / fokus.DATEI), "optik": eintraege(pfad / OPTIK_DATEI),
            "lagen": len(list(lagen.glob("*.json"))) if lagen.is_dir() else 0, "aufnahmen": aufnahmen}


def loeschen(ziel: Path, name: str) -> None:
    """Löscht den Ordner des Orts mit Fokus, Optik und Lagen. Aufnahmen, die den Ort tragen,
    bleiben, auch die Kalibrierdatei, die ihnen schon zugeordnet ist."""
    name = name_pruefen(name)
    if name not in liste(ziel):
        raise OrtFehler(f"Den Ort „{name}“ gibt es nicht")
    war_zuletzt = zuletzt(ziel) == name
    shutil.rmtree(ordner(ziel, name))
    if war_zuletzt:
        zuletzt_merken(ziel, None)
