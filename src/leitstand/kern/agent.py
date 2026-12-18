"""Gegenstelle eines Kamera-Agenten (Handy oder Attrappe), Protokoll 2 und 1.

Protokoll 2: HTTPS mit dem selbst erzeugten Zertifikat des Agenten; geprüft wird sein
Fingerabdruck, nicht eine Kette (protokoll/vertrag.md, „Sicherheit“). Protokoll 1 (App bis
dev-17): HTTP ohne Verschlüsselung und ohne Kopplung.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import ssl
import time
import urllib.parse
from pathlib import Path

from . import protokoll
from .kopplung import KopplungFehler


class AgentFehler(RuntimeError):
    """`status`: HTTP-Status der Antwort; None, wenn es gar keine Antwort gab (Netz, Zeitlimit)."""

    def __init__(self, text: str, status: int | None = None):
        super().__init__(text)
        self.status = status


class NichtGekoppelt(AgentFehler, KopplungFehler):
    """Der Agent hat den Schlüssel des Leitgeräts abgelehnt (401)."""


class _Sicher(http.client.HTTPSConnection):
    """HTTPS ohne Kette und Namen; nach dem Handshake zählt allein der Fingerabdruck."""

    _kontext: ssl.SSLContext | None = None

    @classmethod
    def kontext(cls) -> ssl.SSLContext:
        if cls._kontext is None:    # einmal reicht; die Vorschau fragt mehrmals je Sekunde
            kontext = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            kontext.check_hostname = False
            kontext.verify_mode = ssl.CERT_NONE
            kontext.minimum_version = ssl.TLSVersion.TLSv1_2
            cls._kontext = kontext
        return cls._kontext

    def __init__(self, host: str, port: int, zeitlimit_s: float, erwartet: str | None):
        super().__init__(host, port, timeout=zeitlimit_s, context=self.kontext())
        self.erwartet = erwartet
        self.gesehen: str | None = None

    def connect(self) -> None:
        super().connect()
        zertifikat = self.sock.getpeercert(binary_form=True)
        if not zertifikat:
            self.close()
            raise KopplungFehler(f"{self.host}:{self.port} zeigt kein Zertifikat")
        self.gesehen = protokoll.fingerabdruck(zertifikat)
        if self.erwartet and self.gesehen != self.erwartet:
            self.close()    # bevor irgendetwas gesendet ist, auch nicht der Schlüssel
            raise KopplungFehler(
                f"{self.host}:{self.port} meldet sich mit einem anderen Zertifikat als bei der "
                "Kopplung (App neu eingerichtet, oder ein fremdes Gerät): neu koppeln")


class _Antwort:
    """Antwort samt Verbindung; `with` schließt beide."""

    def __init__(self, verbindung: http.client.HTTPConnection, antwort: http.client.HTTPResponse):
        self._verbindung, self._antwort = verbindung, antwort
        self.status = antwort.status

    def read(self, anzahl: int | None = None) -> bytes:
        return self._antwort.read(anzahl) if anzahl else self._antwort.read()

    def kopf(self, name: str) -> str | None:
        return self._antwort.getheader(name)

    def __enter__(self) -> _Antwort:
        return self

    def __exit__(self, *_fehler) -> None:
        self._verbindung.close()


class Agent:
    def __init__(self, host: str, port: int = protokoll.HTTP_PORT, zeitlimit_s: float = 5.0,
                 nummer: int | None = None):
        """`nummer`: Protokoll des Agenten, wenn schon bekannt (mDNS nennt es); sonst wird probiert."""
        self.host = host
        self.port = port
        self.zeitlimit_s = zeitlimit_s
        self.erwartet: str | None = None        # Fingerabdruck, mit dem gekoppelt ist
        self.fingerabdruck: str | None = None   # zuletzt gesehen
        self.schluessel: str | None = None      # Schlüssel des Leitgeräts für diesen Agenten
        self.nummer = nummer if nummer in protokoll.UNTERSTUETZT else self._erkennen()

    def __repr__(self) -> str:
        return f"Agent({self.host}:{self.port})"

    def _erkennen(self) -> int:
        """Erst unverschlüsselt fragen: Die alte App antwortet sofort, die neue bricht sofort ab.
        Umgekehrt ließe die alte App einen TLS-Handshake bis zu ihrem Zeitlimit von 10 s hängen
        (`HttpServer.kt`: sie wartet auf ein Zeilenende)."""
        self.nummer = 1
        try:
            with self._anfrage("GET", "info", zeitlimit_s=3.0):
                return 1
        except AgentFehler as fehler:
            if fehler.status is not None and fehler.status != 404:
                return 1
        return 2

    # ------------------------------------------------------------------ Anfragen

    def _anfrage(self, methode: str, rest: str, nutzlast: dict | None = None,
                 zeitlimit_s: float | None = None, kopf: dict[str, str] | None = None) -> _Antwort:
        weg = protokoll.weg(self.nummer, rest)
        kopf = dict(kopf or {})
        daten = None
        if nutzlast is not None:
            daten = json.dumps(nutzlast).encode("utf-8")
            kopf["Content-Type"] = "application/json; charset=utf-8"
        grenze = zeitlimit_s or self.zeitlimit_s
        if self.nummer >= 2:
            verbindung: http.client.HTTPConnection = _Sicher(self.host, self.port, grenze, self.erwartet)
            if self.schluessel:
                kopf["Authorization"] = f"Multicam {self.schluessel}"
        else:
            verbindung = http.client.HTTPConnection(self.host, self.port, timeout=grenze)
        try:
            verbindung.request(methode, weg, body=daten, headers=kopf)
            antwort = verbindung.getresponse()
        except KopplungFehler:
            raise
        except (OSError, http.client.HTTPException) as fehler:      # auch ssl.SSLError, Zeitlimit
            verbindung.close()
            raise AgentFehler(f"{self}: {methode} {weg} nicht erreichbar ({fehler})") from None
        if isinstance(verbindung, _Sicher):
            self.fingerabdruck = verbindung.gesehen
        if antwort.status >= 400:
            try:
                text = antwort.read().decode("utf-8", "replace")
            except (OSError, http.client.HTTPException):
                text = ""
            verbindung.close()
            try:
                text = json.loads(text).get("fehler") or text
            except (ValueError, AttributeError):
                pass
            art = NichtGekoppelt if antwort.status == 401 else AgentFehler
            raise art(f"{self}: {methode} {weg} → {antwort.status}: {text}", antwort.status)
        return _Antwort(verbindung, antwort)

    def _json(self, methode: str, rest: str, nutzlast: dict | None = None,
              zeitlimit_s: float | None = None) -> dict:
        with self._anfrage(methode, rest, nutzlast, zeitlimit_s) as antwort:
            try:
                return json.loads(antwort.read().decode("utf-8"))
            except (OSError, http.client.HTTPException) as fehler:
                raise AgentFehler(f"{self}: {rest} bricht ab ({fehler})") from None
            except ValueError as fehler:
                raise AgentFehler(f"{self}: {rest} liefert kein JSON") from fehler

    # ------------------------------------------------------------------ Befehle

    def info(self) -> dict:
        return protokoll.info_pruefen(self._json("GET", "info"))

    def kopplung(self) -> str:
        """Der Beweis des Agenten, dass er den Kopplungscode kennt (nur Protokoll 2)."""
        antwort = protokoll.antwort_pruefen(self._json("GET", "kopplung"))
        return str(antwort.get("beweis", ""))

    def zustand(self) -> dict:
        return protokoll.zustand_pruefen(self._json("GET", "zustand"))

    def einstellen(self, einstellung: dict) -> dict:
        protokoll.einstellen_pruefen(einstellung)
        # öffnet die Kamera und misst rund 3 s; nach der Ruhe eher länger (*ungeprüft*, wie viel)
        antwort = protokoll.antwort_pruefen(self._json("POST", "einstellen", einstellung, 20.0))
        return antwort["einstellung"]

    def start(self, aufnahme_id: str, start_ns: int) -> None:
        nutzlast = protokoll.start_pruefen({"aufnahme_id": aufnahme_id, "start_ns": int(start_ns)})
        protokoll.antwort_pruefen(self._json("POST", "start", nutzlast))

    def stop(self, aufnahme_id: str) -> dict:
        """Der Agent antwortet erst, wenn das Video abgeschlossen ist; das wächst mit der Länge der
        Aufnahme (*ungemessen*, wie stark). Darum 60 s statt der üblichen 5."""
        protokoll.aufnahme_id_pruefen(aufnahme_id)
        return protokoll.antwort_pruefen(
            self._json("POST", "stop", {"aufnahme_id": aufnahme_id}, 60.0))

    def ruhe(self) -> None:
        """Kamera jetzt schließen (nur Protokoll 2)."""
        protokoll.antwort_pruefen(self._json("POST", "ruhe", {}))

    def vorschau(self) -> bytes | None:
        """JPEG oder None, wenn gerade keine Vorschau geht (Ruhe, Aufnahme ohne Vorschau, Netz)."""
        try:
            with self._anfrage("GET", "vorschau.jpg", zeitlimit_s=2.0) as antwort:
                return antwort.read()
        except (AgentFehler, OSError, http.client.HTTPException):
            return None

    def dateien(self) -> list[dict]:
        """Die Liste nennt die Prüfsumme jeder Datei; hat der Agent sie noch nicht gerechnet, rechnet
        er sie jetzt über das ganze Video. Darum 120 s."""
        return protokoll.dateien_pruefen(self._json("GET", "dateien", zeitlimit_s=120.0))

    def holen(self, name: str, ziel: Path, sha256: str, fortschritt=None, versuche: int = 4,
              pause_s: float = 1.0) -> Path:
        """Lädt eine Datei und prüft die Prüfsumme; bei Abweichung bleibt nichts liegen. Bricht die
        Übertragung ab, setzt sie an der Abbruchstelle fort (`Range`, Protokoll 2); kann der Agent
        das nicht, beginnt sie von vorn. Aufgegeben wird nach `versuche` Anläufen."""
        protokoll.dateiname_pruefen(name)
        ziel = Path(ziel)
        teil = ziel.with_name(ziel.name + ".teil")
        teil.unlink(missing_ok=True)
        rest = "dateien/" + urllib.parse.quote(name)
        pruef, gelesen = hashlib.sha256(), 0
        for versuch in range(1, versuche + 1):
            try:
                kopf = {"Range": f"bytes={gelesen}-"} if gelesen else None
                with self._anfrage("GET", rest, zeitlimit_s=60.0, kopf=kopf) as antwort:
                    if gelesen and antwort.status != 206:   # ganze Datei statt des Rests
                        pruef, gelesen = hashlib.sha256(), 0
                    if antwort.status == 206:
                        gesamt = int((antwort.kopf("Content-Range") or "/0").rpartition("/")[2] or 0)
                    else:
                        gesamt = int(antwort.kopf("Content-Length") or 0)
                    with open(teil, "ab" if gelesen else "wb") as f:
                        while block := antwort.read(1 << 20):
                            f.write(block)
                            pruef.update(block)
                            gelesen += len(block)
                            if fortschritt:
                                fortschritt(gelesen)
                # Ein vorzeitiges Ende meldet http.client bei stückweisem Lesen nicht als Fehler
                if gesamt and gelesen < gesamt:
                    raise ConnectionError(f"nur {gelesen} von {gesamt} Bytes")
                break
            except AgentFehler as fehler:
                if fehler.status is not None or versuch == versuche:
                    teil.unlink(missing_ok=True)
                    raise
            except (OSError, http.client.HTTPException) as fehler:
                if versuch == versuche:
                    teil.unlink(missing_ok=True)
                    raise AgentFehler(f"{self}: {name} bricht ab ({fehler}), "
                                      f"{versuche} Anläufe") from None
            time.sleep(pause_s * versuch)
        if pruef.hexdigest() != sha256.lower():
            teil.unlink(missing_ok=True)
            raise AgentFehler(f"{self}: Prüfsumme von {name} stimmt nicht")
        teil.replace(ziel)
        return ziel

    def loeschen(self, name: str) -> None:
        protokoll.dateiname_pruefen(name)
        protokoll.antwort_pruefen(self._json("DELETE", "dateien/" + urllib.parse.quote(name)))
