"""HTTP-Gegenstelle eines Kamera-Agenten (Handy oder Attrappe), Protokoll 1."""

from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import protokoll


class AgentFehler(RuntimeError):
    pass


class Agent:
    def __init__(self, host: str, port: int = protokoll.HTTP_PORT, zeitlimit_s: float = 5.0):
        self.host = host
        self.port = port
        self.zeitlimit_s = zeitlimit_s

    def __repr__(self) -> str:
        return f"Agent({self.host}:{self.port})"

    @property
    def basis(self) -> str:
        host = f"[{self.host}]" if ":" in self.host else self.host
        return f"http://{host}:{self.port}"

    def _anfrage(self, methode: str, weg: str, nutzlast: dict | None = None,
                 zeitlimit_s: float | None = None):
        daten = None
        kopf = {}
        if nutzlast is not None:
            daten = json.dumps(nutzlast).encode("utf-8")
            kopf["Content-Type"] = "application/json; charset=utf-8"
        anfrage = urllib.request.Request(self.basis + weg, data=daten, headers=kopf, method=methode)
        try:
            return urllib.request.urlopen(anfrage, timeout=zeitlimit_s or self.zeitlimit_s)
        except urllib.error.HTTPError as fehler:
            text = fehler.read().decode("utf-8", "replace")
            try:
                text = json.loads(text).get("fehler") or text
            except (ValueError, AttributeError):
                pass
            raise AgentFehler(f"{self}: {methode} {weg} → {fehler.code}: {text}") from None
        except (urllib.error.URLError, OSError) as fehler:
            raise AgentFehler(f"{self}: {methode} {weg} nicht erreichbar ({fehler})") from None

    def _json(self, methode: str, weg: str, nutzlast: dict | None = None) -> dict:
        with self._anfrage(methode, weg, nutzlast) as antwort:
            try:
                return json.loads(antwort.read().decode("utf-8"))
            except ValueError as fehler:
                raise AgentFehler(f"{self}: {weg} liefert kein JSON") from fehler

    def info(self) -> dict:
        return protokoll.info_pruefen(self._json("GET", "/v1/info"))

    def zustand(self) -> dict:
        return protokoll.zustand_pruefen(self._json("GET", "/v1/zustand"))

    def einstellen(self, einstellung: dict) -> dict:
        protokoll.einstellen_pruefen(einstellung)
        antwort = protokoll.antwort_pruefen(self._json("POST", "/v1/einstellen", einstellung))
        return antwort["einstellung"]

    def start(self, aufnahme_id: str, start_ns: int) -> None:
        nutzlast = protokoll.start_pruefen({"aufnahme_id": aufnahme_id, "start_ns": int(start_ns)})
        protokoll.antwort_pruefen(self._json("POST", "/v1/start", nutzlast))

    def stop(self, aufnahme_id: str) -> dict:
        protokoll.aufnahme_id_pruefen(aufnahme_id)
        return protokoll.antwort_pruefen(
            self._json("POST", "/v1/stop", {"aufnahme_id": aufnahme_id}))

    def vorschau(self) -> bytes | None:
        """JPEG oder None, wenn gerade keine Vorschau geht (Aufnahme)."""
        try:
            with self._anfrage("GET", "/v1/vorschau.jpg", zeitlimit_s=2.0) as antwort:
                return antwort.read()
        except AgentFehler:
            return None

    def dateien(self) -> list[dict]:
        return protokoll.dateien_pruefen(self._json("GET", "/v1/dateien"))

    def holen(self, name: str, ziel: Path, sha256: str, fortschritt=None) -> Path:
        """Lädt eine Datei, prüft die Prüfsumme; bei Abweichung bleibt nichts liegen."""
        protokoll.dateiname_pruefen(name)
        ziel = Path(ziel)
        teil = ziel.with_name(ziel.name + ".teil")
        pruef = hashlib.sha256()
        weg = "/v1/dateien/" + urllib.parse.quote(name)
        with self._anfrage("GET", weg, zeitlimit_s=60.0) as antwort, open(teil, "wb") as f:
            gelesen = 0
            while block := antwort.read(1 << 20):
                f.write(block)
                pruef.update(block)
                gelesen += len(block)
                if fortschritt:
                    fortschritt(gelesen)
        if pruef.hexdigest() != sha256.lower():
            teil.unlink(missing_ok=True)
            raise AgentFehler(f"{self}: Prüfsumme von {name} stimmt nicht")
        teil.replace(ziel)
        return ziel

    def loeschen(self, name: str) -> None:
        protokoll.dateiname_pruefen(name)
        protokoll.antwort_pruefen(self._json("DELETE", "/v1/dateien/" + urllib.parse.quote(name)))
