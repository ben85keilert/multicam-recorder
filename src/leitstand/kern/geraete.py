"""Gemeinsame Schnittstelle aller Kameras im Leitstand: Webcam am Rechner oder Agent im Netz.

Alle Zeiten, die hier hinein- und hinausgehen, sind in der Uhr des Leitstands (`uhr.jetzt_ns`).
"""

from __future__ import annotations

import abc
import hmac
from dataclasses import dataclass, field
from pathlib import Path

from . import protokoll, uhr
from .agent import Agent, AgentFehler, NichtGekoppelt
from .kopplung import KopplungFehler, KopplungNoetig, Kopplungen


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
    # ab Protokoll 2 (protokoll/vertrag.md, freiwillige Felder); Webcams und alte Apps lassen sie liegen
    belichtung_max_ns: int | None = None    # Obergrenze der Belichtung; None = 0,9 Bilddauer
    vorschau_breite: int = 640              # Mindestbreite des Vorschaubilds
    vorschau_aufnahme_jedes: int = 0        # jedes N-te Bild auch in die Vorschau; 0 = keine
    ruhe_nach_s: int = 900                  # Kamera schließt nach so langer Pause; 0 = nie
    # Eigenes je Kamera (Kamera.schluessel), nur was die Kopplung nicht stört: `belichtung_max_ns`
    # (0 = messen bis 0,9 Bilddauer, fehlt = wie alle), `belichtung_korrektur` (Blendenstufen
    # heller oder dunkler als die Automatik), `iso_max` (Obergrenze der Verstärkung). Bildrate,
    # Auflösung und Start gelten immer für alle. Webcams und alte Apps lassen es liegen.
    je_kamera: dict[str, dict] = field(default_factory=dict)

    def fuer(self, schluessel: str) -> dict:
        """Was für diese Kamera gilt: das Eigene, sonst das Gemeinsame."""
        eigen = self.je_kamera.get(schluessel) or {}
        grenze = eigen.get("belichtung_max_ns")
        return {"belichtung_max_ns": self.belichtung_max_ns if grenze is None else (int(grenze) or None),
                "belichtung_korrektur": float(eigen.get("belichtung_korrektur") or 0.0),
                "iso_max": int(eigen["iso_max"]) if eigen.get("iso_max") else None}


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

    def vorschau_in_aufnahme(self) -> bool:
        """Liefert die Kamera, so wie sie eingestellt ist, auch während der Aufnahme Vorschaubilder?"""
        return False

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

    def ruhe(self) -> None:
        """Abgewählt: die Kamera jetzt schließen, das Gerät bleibt erreichbar."""
        self.schliessen()

    def wahlen(self) -> list[tuple[str, str, float]]:
        """Kameras zur Auswahl: (Anzeige, Kamera, Zoom); leer, wenn es nichts zu wählen gibt."""
        return []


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
                 udp_port: int | None = None, kopplungen: Kopplungen | None = None,
                 code: str | None = None, nummer: int | None = None):
        """`code`: Kopplungscode, wie die App ihn zeigt; nur beim ersten Mal oder zum neu Koppeln
        nötig. Ohne Code und ohne gemerkte Kopplung: `KopplungNoetig`. `nummer`: Protokoll, wenn
        schon bekannt (mDNS)."""
        self.agent = Agent(host, port, nummer=nummer)
        self._info = self.agent.info()
        super().__init__(name or self._info["geraet"]["name"])
        self.kennung: str | None = self._info["geraet"].get("kennung")
        self.gesichert = self.agent.nummer >= 2
        if self.gesichert:
            self._koppeln(kopplungen or Kopplungen(), code)
        self._schluessel = f"agent:{host}:{port}"   # bleibt, auch wenn sich die Adresse ändert
        self.udp_port = udp_port or self._info["uhr_udp_port"]
        self.vorher: uhr.Messung | None = None
        self.nachher: uhr.Messung | None = None
        self.kamera_id = self._info["kameras"][0]["id"] if self._info["kameras"] else "0"
        self.zoom = 1.0

    def _koppeln(self, kopplungen: Kopplungen, code: str | None) -> None:
        abdruck = self.agent.fingerabdruck
        gemerkt = kopplungen.holen(self.kennung)
        if code is None:
            if gemerkt is None:
                raise KopplungNoetig(self.name, self.kennung)
            if gemerkt["fingerabdruck"] != abdruck:
                # Der gemerkte Code wird nicht benutzt: Nur wer den Code neu vom Bildschirm des
                # Handys abliest, bestätigt, dass es wirklich dieses Gerät ist.
                raise KopplungNoetig(
                    self.name, self.kennung, "anderes Zertifikat als bei der Kopplung (App neu "
                    "eingerichtet, oder ein fremdes Gerät gibt sich als dieses aus). Neu koppeln mit "
                    "dem Code, den die App jetzt zeigt")
            code = gemerkt["code"]
        self.agent.erwartet = abdruck
        self.agent.schluessel = protokoll.schluessel_leitgeraet(code, abdruck)
        try:
            beweis = self.agent.kopplung()
        except NichtGekoppelt:
            raise KopplungFehler(f"{self.name}: der Kopplungscode stimmt nicht") from None
        if not hmac.compare_digest(beweis, protokoll.beweis_agent(code, abdruck)):
            raise KopplungFehler(f"{self.name} kennt den Kopplungscode nicht: nicht das Gerät, "
                                 "das ihn anzeigt")
        kopplungen.merken(self.kennung, self.name, abdruck, protokoll.code_normal(code))

    def schluessel(self) -> str:
        return self._schluessel

    def schluessel_aendern(self, schluessel: str) -> None:
        """Für die Liste des Leitstands: wenn ein anderes Gerät den Schlüssel schon trägt (es ist
        unter dieser Adresse zuerst gesehen worden und inzwischen umgezogen)."""
        self._schluessel = schluessel

    def adresse(self) -> str:
        return f"{self.agent.host}:{self.agent.port}"

    def erreichbar(self, zeitlimit_s: float = 2.0) -> bool:
        """Antwortet dieses Gerät unter seiner Adresse? Ein anderes Zertifikat dort ist ein anderes
        Gerät, also nein."""
        try:
            self.agent._json("GET", "zustand", zeitlimit_s=zeitlimit_s)
        except NichtGekoppelt:
            return True
        except KopplungFehler:
            return False
        except AgentFehler as fehler:
            return fehler.status is not None
        return True

    def adresse_aendern(self, host: str, port: int, udp_port: int | None = None) -> None:
        """Dasselbe Gerät unter neuer Adresse (WLAN neu verbunden). Kopplung und Zertifikat bleiben
        geprüft: Der nächste Kontakt verlangt denselben Fingerabdruck."""
        self.agent.host, self.agent.port = host, port
        if udp_port:
            self.udp_port = udp_port

    def wahlen(self) -> list[tuple[str, str, float]]:
        wahl = []
        for k in self._info["kameras"]:
            richtung = k.get("richtung") or f"Kamera {k['id']}"
            wahl.append((richtung, k["id"], 1.0))
            bereich = k.get("zoom_bereich")
            if bereich and bereich[0] < 0.99:   # darunter schaltet das Handy aufs Weitwinkel
                wahl.append((f"{richtung} weit ({bereich[0]:g}×)", k["id"], float(bereich[0])))
        return wahl

    def waehlen(self, kamera_id: str, zoom: float = 1.0) -> None:
        self.kamera_id, self.zoom = kamera_id, float(zoom)

    def fokus_schluessel(self) -> str:
        # Weitwinkel ist eine andere Optik: eigener Fokus, eigene Kalibrierung
        return f"{self.name}/{self.kamera_id}" + ("" if self.zoom == 1.0 else f"z{self.zoom:g}")

    def kamera_info(self) -> dict:
        return next((k for k in self._info["kameras"] if k["id"] == self.kamera_id), {})

    def beschreibung(self) -> dict:
        g = self._info["geraet"]
        return {"art": self.art, "name": self.name, "adresse": self.adresse(),
                "protokoll": self.agent.nummer, "geraet": g, "kameras": self._info["kameras"]}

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
        if self.gesichert:      # die alte App kennt diese Felder nicht
            befehl.update({"zoom": self.zoom, "vorschau_breite": e.vorschau_breite,
                           "vorschau_aufnahme_jedes": e.vorschau_aufnahme_jedes,
                           "ruhe_nach_s": e.ruhe_nach_s})
            eigen = e.fuer(self.schluessel())
            if eigen["belichtung_max_ns"]:
                befehl["belichtung_max_ns"] = eigen["belichtung_max_ns"]
            if eigen["belichtung_korrektur"]:
                befehl["belichtung_korrektur"] = eigen["belichtung_korrektur"]
            if eigen["iso_max"]:
                befehl["iso_max"] = eigen["iso_max"]
        elif self.zoom != 1.0:
            raise RuntimeError("Weitwinkel braucht die neue App (Protokoll 2)")
        ist = self.agent.einstellen(befehl)
        # Was die App nicht zurückmeldet, hat sie nicht angewandt (ältere App, oder das Handy
        # lässt Belichtung und ISO nicht von Hand setzen)
        fehlt = [feld for feld in ("belichtung_korrektur", "iso_max") if feld in befehl and feld not in ist]
        if fehlt:
            ist["nicht_angewandt"] = fehlt
        self.einstellung_ist = ist
        return self.einstellung_ist

    def zustand(self) -> dict:
        return self.agent.zustand()

    def vorschau_in_aufnahme(self) -> bool:
        return bool(self.gesichert and (self.einstellung_ist or {}).get("vorschau_aufnahme_jedes"))

    def ruhe(self) -> None:
        if self.gesichert:
            self.agent.ruhe()

    def uhr_vorher(self) -> None:
        self.vorher = uhr.messen(self.agent.host, self.udp_port)
        self.nachher = None

    def starten(self, aufnahme_id: str, start_ns: int) -> None:
        if self.vorher is None:
            self.uhr_vorher()
        umrechnung = uhr.Umrechnung(self.vorher)
        self.agent.start(aufnahme_id, umrechnung.zum_agenten(start_ns))

    def stoppen(self, aufnahme_id: str) -> None:
        try:
            self.agent.stop(aufnahme_id)
        finally:
            # auch wenn die Antwort auf den Stopp ausblieb: Ohne diese Messung fehlt der Aufnahme
            # die Driftkorrektur, und das Handy nimmt dann meist trotzdem nicht mehr auf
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
