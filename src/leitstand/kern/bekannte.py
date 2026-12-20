"""Handys, die der Leitstand schon einmal verbunden hatte: Name, letzte Adresse, Haken, Objektiv.

Damit stehen sie beim nächsten Start wieder in der Liste, auch die von Hand eingegebenen, und
werden unter der letzten Adresse gesucht. Die Datei liegt beim Benutzer neben den Kopplungen
(`kopplung.py`), nie im Repo. Ein Gerät ist seine Kennung (Protokoll 2); die alte App hat keine,
dort gilt ersatzweise der Name (`alt:<Name>`).
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from . import kopplung


def standard_datei() -> Path:
    """`MULTICAM_GERAETE`, sonst neben den Kopplungen."""
    if os.environ.get("MULTICAM_GERAETE"):
        return Path(os.environ["MULTICAM_GERAETE"])
    return kopplung.standard_datei().with_name("geraete.json")


def ausweis(kennung: str | None, name: str) -> str:
    """Woran ein Handy wiedererkannt wird, wenn sich seine Adresse ändert."""
    return kennung or f"alt:{name}"


class Bekannte:
    def __init__(self, datei: Path | None = None):
        self.datei = Path(datei) if datei else standard_datei()
        self._sperre = threading.Lock()

    def _lesen(self) -> dict[str, dict]:
        try:
            inhalt = json.loads(self.datei.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(inhalt, dict):
            return {}
        return {a: e for a, e in inhalt.items()
                if isinstance(e, dict) and isinstance(e.get("host"), str) and isinstance(e.get("port"), int)}

    def _schreiben(self, alle: dict[str, dict]) -> None:
        self.datei.parent.mkdir(parents=True, exist_ok=True)
        teil = self.datei.with_name(self.datei.name + ".teil")
        teil.write_text(json.dumps(alle, ensure_ascii=False, indent=2), encoding="utf-8")
        teil.replace(self.datei)

    def alle(self) -> dict[str, dict]:
        with self._sperre:
            return self._lesen()

    def holen(self, wer: str) -> dict | None:
        return self.alle().get(wer)

    def merken(self, wer: str, **angaben) -> None:
        """Ergänzt den Eintrag; was nicht genannt ist, bleibt. Ein neuer Eintrag braucht `host` und `port`."""
        with self._sperre:
            alle = self._lesen()
            eintrag = {**alle.get(wer, {}), **angaben}
            if not isinstance(eintrag.get("host"), str) or not isinstance(eintrag.get("port"), int):
                return
            if alle.get(wer) != eintrag:
                alle[wer] = eintrag
                self._schreiben(alle)

    def vergessen(self, wer: str) -> None:
        with self._sperre:
            alle = self._lesen()
            if alle.pop(wer, None) is not None:
                self._schreiben(alle)
