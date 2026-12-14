"""Gemeinsame Schnittstelle aller Kameras im Leitstand: Webcam am Rechner oder Agent im Netz.

Alle Zeiten, die hier hinein- und hinausgehen, sind in der Uhr des Leitstands (`uhr.jetzt_ns`).
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from pathlib import Path

from . import protokoll, uhr
from .agent import Agent


@dataclass
class Einstellung:
    breite: int = 1280
    hoehe: int = 720
    bildrate: int = 30
    bitrate: int = 20_000_000
    fokus: str = "messen_dann_fest"
    belichtung: str = "messen_dann_fest"


@dataclass
class Ergebnis:
    """Was eine Kamera nach der Aufnahme abliefert."""

    video: Path
    zeiten_ns: list[int]                 # je Bild, Uhr des Leitstands
    einstellung: dict = field(default_factory=dict)
    uhr: dict = field(default_factory=dict)       # Messungen, Drift
    warnungen: list[str] = field(default_factory=list)


class Kamera(abc.ABC):
    art = "?"

    def __init__(self, name: str):
        self.name = name
        self.einstellung_ist: dict = {}

    @abc.abstractmethod
    def schluessel(self) -> str:
        """Eindeutig je Gerät (für Listen und aufnahme.json)."""

    @abc.abstractmethod
    def beschreibung(self) -> dict: ...

    @abc.abstractmethod
    def einstellen(self, e: Einstellung) -> dict: ...

    def uhr_vorher(self) -> None:
        """Uhrversatz vor dem Start messen (Agenten); Webcams teilen die Uhr des Leitstands."""

    @abc.abstractmethod
    def starten(self, aufnahme_id: str, start_ns: int) -> None: ...

    @abc.abstractmethod
    def stoppen(self, aufnahme_id: str) -> None: ...

    @abc.abstractmethod
    def vorschau_jpeg(self) -> bytes | None: ...

    @abc.abstractmethod
    def einsammeln(self, aufnahme_id: str, ziel_video: Path, fortschritt=None) -> Ergebnis: ...

    def aufraeumen(self, aufnahme_id: str) -> None:
        """Nach geprüftem Einsammeln: Dateien auf dem Gerät löschen."""

    def schliessen(self) -> None:
        pass


class AgentKamera(Kamera):
    """Ein Kamera-Agent im Netz (Android-App oder Attrappe)."""

    art = "agent"

    def __init__(self, host: str, port: int = protokoll.HTTP_PORT, name: str | None = None,
                 udp_port: int | None = None):
        self.agent = Agent(host, port)
        self._info = self.agent.info()
        super().__init__(name or self._info["geraet"]["name"])
        self.udp_port = udp_port or self._info["uhr_udp_port"]
        self.vorher: uhr.Messung | None = None
        self.nachher: uhr.Messung | None = None
        self.kamera_id = self._info["kameras"][0]["id"] if self._info["kameras"] else "0"

    def schluessel(self) -> str:
        return f"agent:{self.agent.host}:{self.agent.port}"

    def beschreibung(self) -> dict:
        g = self._info["geraet"]
        return {"art": self.art, "name": self.name, "adresse": f"{self.agent.host}:{self.agent.port}",
                "geraet": g, "kameras": self._info["kameras"]}

    def zeitquelle(self) -> str:
        for k in self._info["kameras"]:
            if k["id"] == self.kamera_id:
                return k.get("zeitquelle", "?")
        return "?"

    def einstellen(self, e: Einstellung) -> dict:
        self.einstellung_ist = self.agent.einstellen({
            "kamera": self.kamera_id, "breite": e.breite, "hoehe": e.hoehe,
            "bildrate": e.bildrate, "bitrate": e.bitrate,
            "fokus": e.fokus, "belichtung": e.belichtung})
        return self.einstellung_ist

    def uhr_vorher(self) -> None:
        self.vorher = uhr.messen(self.agent.host, self.udp_port)
        self.nachher = None

    def starten(self, aufnahme_id: str, start_ns: int) -> None:
        if self.vorher is None:
            self.uhr_vorher()
        umrechnung = uhr.Umrechnung(self.vorher)
        self.agent.start(aufnahme_id, umrechnung.zum_agenten(start_ns))

    def stoppen(self, aufnahme_id: str) -> None:
        self.agent.stop(aufnahme_id)
        try:
            self.nachher = uhr.messen(self.agent.host, self.udp_port)
        except uhr.UhrFehler:
            self.nachher = None

    def vorschau_jpeg(self) -> bytes | None:
        return self.agent.vorschau()

    def einsammeln(self, aufnahme_id: str, ziel_video: Path, fortschritt=None) -> Ergebnis:
        liste = {d["name"]: d for d in self.agent.dateien()}
        video_name, zeiten_name = f"{aufnahme_id}.mp4", f"{aufnahme_id}_zeiten.csv"
        for n in (video_name, zeiten_name):
            if n not in liste:
                raise RuntimeError(f"{self.name}: {n} fehlt auf dem Gerät")
        ziel_video = Path(ziel_video)
        roh_csv = ziel_video.with_name(ziel_video.stem + "_zeiten_agent.csv")
        self.agent.holen(zeiten_name, roh_csv, liste[zeiten_name]["sha256"])
        self.agent.holen(video_name, ziel_video, liste[video_name]["sha256"], fortschritt)
        zeiten_agent = protokoll.zeiten_lesen(roh_csv.read_text(encoding="utf-8"))
        umrechnung = uhr.Umrechnung(self.vorher, self.nachher)
        warnungen = []
        if self.zeitquelle() != "REALTIME":
            warnungen.append(f"Zeitquelle {self.zeitquelle()}: Zeiten je Bild nicht sicher "
                             "auf die Uhr des Agenten bezogen")
        if self.nachher is None:
            warnungen.append("keine Uhrmessung nach dem Stopp: Drift nicht berücksichtigt")
        return Ergebnis(
            video=ziel_video,
            zeiten_ns=[umrechnung.zum_leitgeraet(t) for t in zeiten_agent.zeit_ns],
            einstellung=self.einstellung_ist,
            uhr={"vorher": self.vorher.als_dict(),
                 "nachher": self.nachher.als_dict() if self.nachher else None,
                 "drift_ppm": umrechnung.drift_ppm()},
            warnungen=warnungen,
        )

    def aufraeumen(self, aufnahme_id: str) -> None:
        for name in (f"{aufnahme_id}.mp4", f"{aufnahme_id}_zeiten.csv"):
            self.agent.loeschen(name)
