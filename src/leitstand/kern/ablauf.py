"""Eine Aufnahme mit mehreren Kameras: einstellen, gemeinsam starten, stoppen, einsammeln, ablegen.

Ohne Oberfläche; der Leitstand (PySide6) und Tests rufen dasselbe auf. Später läuft dieselbe
Abfolge auf einem Handy als Leitgerät in Kotlin (M6), gegen protokoll/vertrag.md.
"""

from __future__ import annotations

import datetime as dt
import json
import platform
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import fokus, kalibrieren, orte, protokoll, pruefen, uhr, zuschnitt
from .geraete import Einstellung, Ergebnis, Kamera


def neue_aufnahme_id(jetzt: dt.datetime | None = None) -> str:
    return (jetzt or dt.datetime.now()).strftime("%Y-%m-%d_%H%M%S")


def _alle(kameras: list[Kamera], aufgabe) -> dict[str, object]:
    """Führt `aufgabe(kamera)` für alle zugleich aus; Ergebnis oder Ausnahme je Kamera."""
    if not kameras:
        return {}
    with ThreadPoolExecutor(max_workers=len(kameras)) as pool:
        zukunft = {k.schluessel(): pool.submit(aufgabe, k) for k in kameras}
    ergebnis = {}
    for schluessel, z in zukunft.items():
        try:
            ergebnis[schluessel] = z.result()
        except Exception as fehler:  # noqa: BLE001 — je Kamera melden, nicht abbrechen
            ergebnis[schluessel] = fehler
    return ergebnis


class AblaufFehler(RuntimeError):
    pass


class Abbruch(Exception):
    """Ein Mensch hat abgebrochen. `stand` darf sie werfen: Jeder Aufruf von `stand` ist eine
    Stelle, an der eine lange Aufgabe aufhören kann (Holen, Suchen in den Videos, vor dem Merken
    eines Ergebnisses)."""

    def __init__(self, text: str = "abgebrochen"):
        super().__init__(text)


def _still(text: str, anteil: float | None = None) -> None:
    """Ersatz für `stand`, wenn niemand zusieht."""


# Wirft `stand` einen `Abbruch`, hört die Aufgabe dort auf (siehe Abbruch).
# `melden(text)` nimmt, was im Protokoll stehen bleibt. `stand(text, anteil)` nimmt, was gerade
# geschieht und gleich wieder überholt ist (Bild 300 von 1800); `anteil` 0…1 oder None, wenn
# sich kein Anteil nennen lässt. `stand` wird oft gerufen, auch aus mehreren Fäden zugleich.


class Sitzung:
    def __init__(self, ziel: Path, kameras: list[Kamera] | None = None, ort: str | None = None):
        """`ort`: Name des Aufnahmeorts (kern/orte.py). Fokus, Optik und Lage gelten je Ort;
        ohne Ort liegt der Fokus wie zuvor direkt in der Ablage."""
        self.ziel = Path(ziel)
        self.ort = orte.name_pruefen(ort) if ort else None
        self.platz = orte.ordner(self.ziel, self.ort)
        self.begonnen: str | None = None
        self.kameras: list[Kamera] = list(kameras or [])
        self.einstellung = Einstellung()
        self.aufnahme_id: str | None = None
        self.start_ns: int | None = None
        self.stop_ns: int | None = None

    def einstellen(self, e: Einstellung, melden=print, stand=_still) -> dict[str, object]:
        """Stellt alle Kameras ein. Fokus „messen_dann_fest“: den gemessenen Wert je Handy und Ort
        merken (kern/fokus.py); „fest“: den für diesen Ort gemerkten Wert vorgeben."""
        if e.fokus == "fest" and not e.fokus_werte:
            e.fokus_werte = fokus.werte(self.platz)
        self.einstellung = e
        stand("Kameras einstellen" + (", Fokus messen" if e.fokus == "messen_dann_fest" else ""))
        ergebnis = _alle(self.kameras, lambda k: k.einstellen(e))
        for k in self.kameras:
            r, schluessel = ergebnis[k.schluessel()], k.fokus_schluessel()
            if isinstance(r, Exception) or schluessel is None:
                continue
            kalibrierung = k.kamera_info().get("fokus_kalibrierung")
            if e.fokus == "messen_dann_fest":
                wert = fokus.merken(self.platz, schluessel, r, kalibrierung)
                if wert is not None:
                    melden(f"{k.name}: Fokus {wert:.3f} gemerkt ({kalibrierung or '?'}"
                           + (f", Ort „{self.ort}“)" if self.ort else ")"))
            if kalibrierung == "UNCALIBRATED":
                melden(f"{k.name}: Fokus ohne Einheit (UNCALIBRATED) — Schärfe in der Vorschau prüfen")
        return ergebnis

    def starten(self, aufnahme_id: str | None = None, vorlauf_s: float = 2.0, stand=_still) -> str:
        if not self.kameras:
            raise AblaufFehler("keine Kamera gewählt")
        aufnahme_id = protokoll.aufnahme_id_pruefen(aufnahme_id or neue_aufnahme_id())
        if (self.ziel / aufnahme_id).exists():
            raise AblaufFehler(f"{self.ziel / aufnahme_id} gibt es schon")
        stand("Uhren abgleichen")
        fehler = {s: f for s, f in _alle(self.kameras, lambda k: k.uhr_vorher()).items()
                  if isinstance(f, Exception)}
        if fehler:
            raise AblaufFehler("Uhrenabgleich: " + "; ".join(f"{s}: {f}" for s, f in fehler.items()))
        # Der Vorlauf deckt die Befehle an alle ab; jeder Agent wartet selbst bis start_ns
        stand("Start an alle Kameras senden")
        start_ns = uhr.jetzt_ns() + int(vorlauf_s * 1e9)
        fehler = {s: f for s, f in _alle(self.kameras, lambda k: k.starten(aufnahme_id, start_ns)).items()
                  if isinstance(f, Exception)}
        if fehler:
            # Die Geräte, die angenommen haben, stoppen und ihre (leeren) Dateien gleich löschen;
            # sonst bleiben sie auf dem Handy liegen (Pixel 10, 14.12.2026: 0-Byte-Video von 18:11)
            _alle(self.kameras, lambda k: k.stoppen(aufnahme_id))
            _alle(self.kameras, lambda k: k.aufraeumen(aufnahme_id))
            raise AblaufFehler("Start: " + "; ".join(f"{s}: {f}" for s, f in fehler.items()))
        self.aufnahme_id, self.start_ns, self.stop_ns = aufnahme_id, start_ns, None
        self.begonnen = dt.datetime.now().isoformat(timespec="seconds")
        return aufnahme_id

    def stoppen(self) -> dict[str, object]:
        if self.aufnahme_id is None:
            raise AblaufFehler("keine Aufnahme läuft")
        self.stop_ns = uhr.jetzt_ns()
        aufnahme_id = self.aufnahme_id
        return _alle(self.kameras, lambda k: k.stoppen(aufnahme_id))

    def verwerfen(self, melden=print) -> None:
        """Beendet die Aufnahme, falls sie noch läuft, und löscht sie auf den Geräten, ohne sie zu
        holen. Was schon im Ordner der Aufnahme liegt, räumt der Aufrufer weg."""
        if self.aufnahme_id is None:
            return
        aufnahme_id = self.aufnahme_id

        def je_kamera(k: Kamera) -> None:
            try:
                k.stoppen(aufnahme_id)
            except Exception:  # noqa: BLE001 — war schon gestoppt, oder der Start kam nie an
                pass
            k.aufraeumen(aufnahme_id)

        for k in self.kameras:
            r = _alle([k], je_kamera)[k.schluessel()]
            if isinstance(r, Exception):
                melden(f"{k.name}: verwerfen: {r}")
        self.aufnahme_id = None

    def einsammeln(self, auf_geraet_loeschen: bool = True, zuschneiden: bool = True,
                   melden=print, stand=_still, zuordnen: bool = True,
                   ohne_zuschnitt: threading.Event | None = None) -> dict:
        """Holt alle Dateien, prüft, schneidet zu und schreibt aufnahme.json. Gibt deren Inhalt zurück.
        `zuordnen=False`: der Aufnahme keine Lage ihres Orts geben (Aufnahmen, aus denen die
        Kalibrierung erst gerechnet wird). `ohne_zuschnitt`: einmal gesetzt, entfällt der Zuschnitt
        oder bricht ab; die Rohvideos und aufnahme.json bleiben, alles Übrige läuft zu Ende.
        Wirft `stand` beim Holen einen `Abbruch`, kommt er hier heraus: Dann ist nichts gelöscht
        und nichts geschrieben, der Aufrufer verwirft (`verwerfen`) und räumt den Ordner weg."""
        if self.aufnahme_id is None:
            raise AblaufFehler("keine Aufnahme")
        aufnahme_id = self.aufnahme_id
        ordner = self.ziel / aufnahme_id
        roh = ordner / "roh"
        roh.mkdir(parents=True, exist_ok=False)
        namen = {k.schluessel(): f"cam{i:02d}" for i, k in enumerate(self.kameras, start=1)}

        geholt: dict[str, tuple[int, int]] = {}     # je Kamera: Bytes geholt, Bytes gesamt
        sperre = threading.Lock()

        def holen(k: Kamera) -> Ergebnis:
            melden(f"{k.name}: einsammeln …")

            def fortschritt(bytes_geholt: int, bytes_gesamt: int) -> None:
                with sperre:
                    geholt[k.name] = (bytes_geholt, bytes_gesamt)
                    teile = [f"{n} {a / 1e6:.0f} von {b / 1e6:.0f} MB" for n, (a, b) in geholt.items()]
                    summe = sum(b for _, b in geholt.values())
                    anteil = sum(a for a, _ in geholt.values()) / summe if summe else None
                stand("Videos holen: " + ", ".join(teile), anteil)

            ergebnis = k.einsammeln(aufnahme_id, roh / f"{namen[k.schluessel()]}.mp4", fortschritt)
            melden(f"{k.name}: geholt als {namen[k.schluessel()]}, "
                   f"{ergebnis.video.stat().st_size / 1e6:.1f} MB, {len(ergebnis.zeiten_ns)} Bilder")
            return ergebnis

        stand("Videos holen")
        ergebnisse = _alle(self.kameras, holen)
        for e in ergebnisse.values():
            if isinstance(e, Abbruch):
                raise e
        bericht: dict = {
            "aufnahme_id": aufnahme_id,
            "ort": self.ort,
            "begonnen": self.begonnen,
            "protokoll": protokoll.PROTOKOLL,
            "leitstand": {"system": platform.system(), "uhr": "time.monotonic_ns"},
            "start_ns": self.start_ns, "stop_ns": self.stop_ns,
            "einstellung": asdict(self.einstellung),
            "kameras": [],
        }
        zeiten: dict[str, list[int]] = {}
        for k in self.kameras:
            s, name = k.schluessel(), namen[k.schluessel()]
            eintrag = {"name": name, "geraet": k.beschreibung()}
            e = ergebnisse[s]
            if isinstance(e, Exception):
                eintrag["fehler"] = str(e)
                melden(f"{k.name}: Fehler beim Einsammeln: {e}")
            else:
                (roh / f"{name}_zeiten.csv").write_text(
                    protokoll.zeiten_schreiben(e.zeiten_ns), encoding="utf-8")
                stand(f"{k.name}: Video prüfen (Bilder zählen)")
                befund = pruefen.pruefen(e.video, e.zeiten_ns, self.einstellung.bildrate)
                eintrag.update({"einstellung": e.einstellung, "uhr": e.uhr,
                                "pruefung": befund.als_dict(),
                                "warnungen": e.warnungen + befund.warnungen})
                for w in eintrag["warnungen"]:
                    melden(f"{k.name}: {w}")
                if len(e.zeiten_ns) >= 2:
                    zeiten[name] = e.zeiten_ns
            bericht["kameras"].append(eintrag)

        entfaellt = ohne_zuschnitt is not None and ohne_zuschnitt.is_set()
        if zuschneiden and entfaellt:
            bericht["zuschnitt"] = {"fehler": "abgebrochen"}
            melden("Zuschnitt abgebrochen: Die Rohvideos liegen in roh/.")
        elif zuschneiden and len(zeiten) >= 1 and len(zeiten) == len(self.kameras):
            try:
                plan = zuschnitt.planen(zeiten, self.einstellung.bildrate)
                videos = ordner / "videos"
                videos.mkdir()
                for nummer, (name, auswahl) in enumerate(plan.auswahl.items()):
                    melden(f"{name}: zuschneiden ({plan.bilder} Bilder) …")

                    def fortschritt(bilder: int, gesamt: int, name=name, nummer=nummer) -> None:
                        if ohne_zuschnitt is not None and ohne_zuschnitt.is_set():
                            raise Abbruch()
                        stand(f"zuschneiden: {name} ({nummer + 1} von {len(plan.auswahl)}), "
                              f"Bild {bilder} von {gesamt}",
                              (nummer + bilder / max(1, gesamt)) / len(plan.auswahl))

                    zuschnitt.schreiben(roh / f"{name}.mp4", videos / f"{name}.mp4", auswahl,
                                        plan.bildrate, fortschritt)
                bericht["zuschnitt"] = plan.als_dict()
                bericht["pose2sim"] = {"frame_rate": self.einstellung.bildrate,
                                       "hinweis": "Config.toml: frame_rate fest eintragen statt 'auto'"}
            except (ValueError, RuntimeError, Abbruch) as fehler:
                if ohne_zuschnitt is not None and ohne_zuschnitt.is_set():
                    fehler = Abbruch()      # ffmpeg meldet das abgeschnittene Ende sonst als eigenen Fehler
                elif isinstance(fehler, Abbruch):
                    raise
                bericht["zuschnitt"] = {"fehler": str(fehler)}
                melden("Zuschnitt abgebrochen: Die Rohvideos liegen in roh/." if isinstance(fehler, Abbruch)
                       else f"Zuschnitt: {fehler}")
                shutil.rmtree(ordner / "videos", ignore_errors=True)
        elif zuschneiden:
            bericht["zuschnitt"] = {"fehler": "nicht alle Kameras haben geliefert"}

        (ordner / "aufnahme.json").write_text(
            json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
        if self.ort and zuordnen:
            stand("Kalibrierung des Orts zuordnen")
            try:    # die letzte Lage dieses Orts, falls schon eine gerechnet ist
                kalibrieren.lage_zuordnen(ordner, melden)
            except Exception as fehler:  # noqa: BLE001 — die Aufnahme ist da, auch wenn das Zuordnen scheitert
                melden(f"Kalibrierung: nicht zugeordnet ({fehler})")

        if auf_geraet_loeschen:
            stand("Auf den Geräten löschen")
            for k in self.kameras:
                if not isinstance(ergebnisse[k.schluessel()], Exception):
                    try:
                        k.aufraeumen(aufnahme_id)
                    except Exception as fehler:  # noqa: BLE001
                        melden(f"{k.name}: löschen auf dem Gerät: {fehler}")
        self.aufnahme_id = None
        if auf_geraet_loeschen:
            self.reste_abraeumen(melden)
        return bericht

    def reste_abraeumen(self, melden=print) -> dict[str, object]:
        """Löscht leere Reste abgebrochener Aufnahmen auf den Geräten. Aufnahmen mit Bildern
        bleiben liegen und werden nur gemeldet: Sie sind vielleicht noch nicht eingesammelt."""
        def je_kamera(k: Kamera) -> list[str]:
            liegen = []
            for rest in k.reste():
                if rest.aufnahme_id == self.aufnahme_id:
                    continue
                if rest.leer:
                    k.rest_loeschen(rest)
                    melden(f"{k.name}: leeren Rest {rest.aufnahme_id} gelöscht ({', '.join(rest.dateien)})")
                else:
                    liegen.append(rest.aufnahme_id)
                    melden(f"{k.name}: Aufnahme {rest.aufnahme_id} ({rest.groesse / 1e6:.1f} MB) "
                           "liegt noch auf dem Gerät, nicht eingesammelt")
            return liegen

        ergebnis = _alle(self.kameras, je_kamera)
        for k in self.kameras:
            if isinstance(ergebnis[k.schluessel()], Exception):
                melden(f"{k.name}: Reste prüfen: {ergebnis[k.schluessel()]}")
        return ergebnis
