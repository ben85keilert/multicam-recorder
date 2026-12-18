"""Kopplungen des Leitstands mit Kamera-Agenten (protokoll/vertrag.md, „Sicherheit“).

Je Gerät (Kennung aus `info`): Name, Fingerabdruck des Zertifikats, Kopplungscode. Die Datei
liegt beim Benutzer, nicht in der Ablage der Aufnahmen und nie im Repo: Wer sie hat, kann die
Handys steuern.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path


class KopplungFehler(RuntimeError):
    """Die Gegenstelle ist nicht die, mit der gekoppelt wurde, oder der Code stimmt nicht."""


class KopplungNoetig(KopplungFehler):
    """Der Leitstand braucht den Kopplungscode des Geräts: zum ersten Mal, oder weil es sich mit
    einem anderen Zertifikat meldet als bei der Kopplung."""

    def __init__(self, name: str, kennung: str, grund: str | None = None):
        super().__init__(f"{name}: " + (grund or "noch nicht gekoppelt, Kopplungscode aus der App eingeben"))
        self.name, self.kennung = name, kennung


def standard_datei() -> Path:
    """`MULTICAM_KOPPLUNGEN`, sonst im Einstellungsordner des Benutzers."""
    if os.environ.get("MULTICAM_KOPPLUNGEN"):
        return Path(os.environ["MULTICAM_KOPPLUNGEN"])
    if os.name == "nt":     # *ungeprüft* unter Windows
        grund = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        grund = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return grund / "multicam-recorder" / "kopplungen.json"


class Kopplungen:
    def __init__(self, datei: Path | None = None):
        self.datei = Path(datei) if datei else standard_datei()
        self._sperre = threading.Lock()

    def _lesen(self) -> dict[str, dict]:
        try:
            inhalt = json.loads(self.datei.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return inhalt if isinstance(inhalt, dict) else {}

    def holen(self, kennung: str) -> dict | None:
        with self._sperre:
            return self._lesen().get(kennung)

    def merken(self, kennung: str, name: str, fingerabdruck: str, code: str) -> None:
        with self._sperre:
            alle = self._lesen()
            alle[kennung] = {"name": name, "fingerabdruck": fingerabdruck, "code": code}
            self.datei.parent.mkdir(parents=True, exist_ok=True)
            teil = self.datei.with_name(self.datei.name + ".teil")
            # erst mit engen Rechten anlegen, dann füllen: der Code steht nie lesbar für andere da
            with os.fdopen(os.open(teil, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w",
                           encoding="utf-8") as f:
                json.dump(alle, f, ensure_ascii=False, indent=2)
            teil.replace(self.datei)

    def vergessen(self, kennung: str) -> None:
        with self._sperre:
            alle = self._lesen()
            if alle.pop(kennung, None) is not None:
                self.datei.write_text(json.dumps(alle, ensure_ascii=False, indent=2), encoding="utf-8")
