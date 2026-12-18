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
    # bei fokus = "fest": je Kamera (Kamera.fokus_schluessel) der Wert für fokus_dioptrien,
    # in der Einheit des Geräts (info: fokus_kalibrierung); siehe kern/fokus.py
    fokus_werte: dict[str, float] = field(default_factory=dict)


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

    def fokus_schluessel(self) -> str | None:
        """Unter diesem Namen merkt sich der Leitstand den Fokus (kern/fokus.py); None = nicht stellbar."""
        return None

    def kamera_info(self) -> dict:
        """Fähigkeiten der gewählten Kamera, wie der Agent sie in `info` meldet; leer bei Webcams."""
        return {}

    def uhr_vorher(self) -> None:
        """Uhrversatz vor dem Start messen (Agenten); Webcams teilen die Uhr des Leitstands."""

    @abc.abstractmethod
    def starten(self, aufnahme_id: str, start_ns: int) -> None: ...

    @abc.abstractmethod
    def stoppen(self, aufnahme_id: str) -> None: ...

    @abc.abstractmethod
    def vorschau_jpeg(self) -> bytes | None: ...

    @abc.abstractmethod
    def einsammeln(self, aufnahme_id: str, ziel_video: Path, fortschritt=None) -> Ergebnis:
        """Legt das Video nach `ziel_video`. `fortschritt(geholt, gesamt)` in Bytes, solange geholt wird."""

    def aufraeumen(self, aufnahme_id: str) -> None:
        """Nach geprüftem Einsammeln: Dateien auf dem Gerät löschen."""

    def reste(self) -> list[Rest]:
        """Aufnahmen, die noch auf dem Gerät liegen (nicht eingesammelt oder abgebrochen)."""
        return []

    def rest_loeschen(self, rest: Rest) -> None:
        pass

    def schliessen(self) -> None:
        pass


@dataclass
class Rest:
    """Dateien einer früheren Aufnahme auf dem Gerät."""

    aufnahme_id: str
    dateien: list[str]
    groesse: int       # Bytes zusammen
    leer: bool         # kein brauchbares Bild: Video fehlt oder hat 0 Byte, oder Zeiten ohne Zeile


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

    def fokus_schluessel(self) -> str:
        return f"{self.name}/{self.kamera_id}"

    def kamera_info(self) -> dict:
        return next((k for k in self._info["kameras"] if k["id"] == self.kamera_id), {})

    def beschreibung(self) -> dict:
        g = self._info["geraet"]
        return {"art": self.art, "name": self.name, "adresse": f"{self.agent.host}:{self.agent.port}",
                "geraet": g, "kameras": self._info["kameras"]}

    def zeitquelle(self) -> str:
        return self.kamera_info().get("zeitquelle", "?")

    def einstellen(self, e: Einstellung) -> dict:
        befehl = {"kamera": self.kamera_id, "breite": e.breite, "hoehe": e.hoehe,
                  "bildrate": e.bildrate, "bitrate": e.bitrate,
                  "fokus": e.fokus, "belichtung": e.belichtung}
        if e.fokus == "fest":
            wert = e.fokus_werte.get(self.fokus_schluessel())
            if wert is None:
                raise RuntimeError("kein gemerkter Fokus — erst einmal mit „Fokus messen und merken“ "
                                   "einstellen")
            befehl["fokus_dioptrien"] = wert
        self.einstellung_ist = self.agent.einstellen(befehl)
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
        groesse = int(liste[video_name].get("groesse") or 0)
        self.agent.holen(video_name, ziel_video, liste[video_name]["sha256"],
                         (lambda geholt: fortschritt(geholt, groesse)) if fortschritt else None)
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

    def reste(self) -> list[Rest]:
        gruppen: dict[str, dict[str, int]] = {}
        for d in self.agent.dateien():
            for endung in ("_zeiten.csv", ".mp4"):
                if d["name"].endswith(endung):
                    gruppen.setdefault(d["name"][: -len(endung)], {})[endung] = int(d["groesse"])
                    break
        nur_kopf = len(protokoll.zeiten_schreiben([]).encode("utf-8"))
        return [Rest(aufnahme_id=aid,
                     dateien=[aid + endung for endung in sorted(teile)],
                     groesse=sum(teile.values()),
                     leer=teile.get(".mp4", 0) == 0 or teile.get("_zeiten.csv", 0) <= nur_kopf)
                for aid, teile in sorted(gruppen.items())]

    def rest_loeschen(self, rest: Rest) -> None:
        for name in rest.dateien:
            self.agent.loeschen(name)
