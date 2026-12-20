"""Kalibrieren in Schritten: Fokus, Optik je Kamera, Lage, Boden – je ein Knopf (docs/kalibrieren.md).

Hinter jedem Knopf für Optik, Lage und Boden macht der Leitstand selbst eine kurze Aufnahme,
sammelt sie ein, rechnet (`kern/kalibrieren.schritt_rechnen`) und löscht das Video wieder. Das
Ergebnis liegt beim Ort; das Fenster zeigt je Schritt, ob er erledigt ist. Aufnehmen geht im
Hauptfenster auch ohne Kalibrierung.

Vor dem ersten Schritt stellt das Fenster die Kameras selbst ein: gemerkter Fokus und kurze
Belichtung (`BELICHTUNG_NS`), damit das bewegte Blatt nicht verwischt. Danach verlangt das
Hauptfenster vor einer Aufnahme wieder „Einstellen“.

Liefert eine Kamera während der Aufnahme kein Vorschaubild (alte App mit Protokoll 1, oder das
Handy lehnt die Vorschau neben dem Video ab), sagt das Fenster es vorher und führt den Schritt
ohne Bild: Die Optik läuft dann `OPTIK_BLIND_S`, das große Bild bleibt zu.

**Stand 20.12.2026:** mit Attrappen und gezeichneten Videos geprüft
(`tests/test_kalibrierfenster.py`). An Handys (Ben, 20.12.2026, Pixel 10 und Xiaomi 21081111RG):
Optik gelaufen, Lage und Boden misslungen (Befund in `android/README.md`, Prüfliste 14 und 15);
Abbrechen und das Nachregeln der Belichtung sind dort noch nicht gelaufen. Dauer und Schwellen
unten sind Vorgaben aus `docs/kalibrieren.md`, keine Messwerte.

Belichtung: Alle Kameras gehen von höchstens 5 ms aus (`BELICHTUNG_NS`). Meldet ein Handy danach
weniger als `HELL_GENUG` der Helligkeit, die seine Automatik gemessen hatte (Antwort `helligkeit`,
App ab `belichtung_korrektur`), bekommt nur dieses Handy eine längere Belichtung, so lang wie
nötig und höchstens `NACHREGELN_BIS_NS` (Ben, 20.12.2026: Das Xiaomi war bei 5 ms zu dunkel, das
Blatt wurde dort kaum erkannt, die Lage kam falsch heraus). Länger belichtet verwischt das bewegte
Blatt mehr; die Grenze ist eine Vorgabe, an keinem Handy gemessen.

„Abbrechen“ geht in jedem Teil eines Schritts: Die kurze Aufnahme wird auf den Handys gelöscht,
nichts gerechnet oder gemerkt, der bisherige Stand des Orts gilt weiter. Eine Rechnung hört an
der nächsten Stelle auf, an der sie ihren Stand meldet (kern/ablauf.py, `Abbruch`); die Optik
selbst (`cv2.calibrateCamera`) läuft bis dahin zu Ende.
"""

from __future__ import annotations

import math
import shutil
import threading
import time
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QGridLayout, QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from ..kern import fokus as fokus_ablage
from ..kern import kalibrieren, kalibrierhilfe, orte, tafel
from ..kern.ablauf import Abbruch, Sitzung, neue_aufnahme_id
from .kamerafenster import HELL_GENUG

BELICHTUNG_NS = 5_000_000       # höchstens so lange belichten, wie „kurz“ im Hauptfenster
NACHREGELN_BIS_NS = 20_000_000  # … außer das Bild einer Kamera bliebe zu dunkel: dann nur dort bis hierher
OPTIK_ABDECKUNG = 0.8           # Anteil der Felder im Vorschaubild, ab dem die Optik von selbst endet
OPTIK_FRUEHESTENS_S = 30        # … aber nicht vorher: Das Kippen der Tafel zählt die Abdeckung nicht mit
OPTIK_HOECHSTENS_S = 90
OPTIK_BLIND_S = 45              # Optik ohne Vorschaubild während der Aufnahme: feste Dauer
LAGE_S = 60
BODEN_S = 45
ZUGLEICH_S = 0.7                # so alt darf das Vorschaubild der anderen Kamera sein, um als „zugleich“ zu zählen

TITEL = {"optik": "Optik", "lage": "Lage", "boden": "Boden"}
ANLEITUNG = {
    "optik": "Optik-Blatt 0,6–1 m vor die Kamera halten, langsam in alle Bildecken führen und dabei "
             "deutlich kippen (30–45°).",
    "lage": "Lage-Blatt (ein großer Code) langsam durch den ganzen Raum tragen, vom Boden bis über "
            "Kopf, Vorderseite zu den Kameras.",
    "boden": "Boden-Blatt an drei Stellen im Dreieck flach hinlegen, je 3 s liegen lassen und zur "
             "Seite treten. Danach mit der Rückseite nach oben aus dem Bild nehmen.",
}
ZEICHEN = {"gut": "✓", "warnung": "!", "offen": "○"}
FARBE = {"gut": "#2e7d32", "warnung": "#b26a00", "offen": "#888888"}


class Kalibrierfenster(QWidget):
    def __init__(self, fenster):
        """`fenster`: das Hauptfenster; von ihm kommen Ort, Ablage, Kameras, Einstellung, Protokoll
        und die Hintergrundaufgaben."""
        super().__init__(fenster, Qt.Window)
        self.f = fenster
        self.schritt: dict | None = None        # der laufende Schritt; `phase`: start, aufnahme, rechnen
        self._eingestellt: tuple | None = None  # wofür die Kameras zuletzt kurz belichtet eingestellt wurden
        self._gesehen: dict[str, tuple[float, bool]] = {}   # je Kamera: wann zuletzt, Blatt im Vorschaubild?
        self._sucht: set[str] = set()
        self._zugleich = 0
        self.knoepfe: dict[tuple[str, str | None], QPushButton] = {}
        self.status: dict[tuple[str, str | None], QLabel] = {}

        self.kopf = QLabel()
        self.kopf.setWordWrap(True)
        feld = QWidget()
        self.raster = QGridLayout(feld)
        self.raster.setColumnStretch(3, 1)
        self.anleitung = QLabel()
        schrift = self.anleitung.font()
        schrift.setPointSizeF(schrift.pointSizeF() * 1.5)    # aus zwei, drei Metern lesbar
        self.anleitung.setFont(schrift)
        self.anleitung.setWordWrap(True)
        self.anleitung.setMinimumHeight(5 * self.anleitung.fontMetrics().lineSpacing())
        self.anleitung.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.k_beenden = QPushButton("■ Schritt beenden und rechnen")
        self.k_beenden.setToolTip("Beendet die laufende Aufnahme des Schritts gleich. Lage und Boden "
                                  "enden sonst nach ihrer Zeit, die Optik bei genug Abdeckung.")
        self.k_beenden.clicked.connect(self.beenden)
        self.k_abbrechen = QPushButton("✕ Abbrechen")
        self.k_abbrechen.setToolTip("Bricht den laufenden Schritt ab, auch während gerechnet wird: Die kurze "
                                    "Aufnahme wird verworfen, nichts gemerkt; was vorher gerechnet war, gilt weiter.")
        self.k_abbrechen.clicked.connect(self.abbrechen)
        self.behalten = QCheckBox("Videos der Schritte behalten")
        self.behalten.setToolTip("Sonst wird die kurze Aufnahme eines Schritts nach dem Rechnen gelöscht, "
                                 "auch wenn die Rechnung scheitert. Behalten hilft, wenn ein Schritt "
                                 "nicht gelingt: Die Aufnahme liegt dann als …_kal_… in der Ablage.")
        unten = QHBoxLayout()
        unten.addWidget(self.k_beenden)
        unten.addWidget(self.k_abbrechen)
        unten.addWidget(self.behalten)
        unten.addStretch(1)
        spalte = QVBoxLayout(self)
        spalte.addWidget(self.kopf)
        spalte.addWidget(feld)
        spalte.addWidget(self.anleitung, 1)
        spalte.addLayout(unten)
        self.resize(820, 520)
        self.uhr = QTimer(self)
        self.uhr.timeout.connect(self._tick)
        self.uhr.start(250)
        self.auffrischen()

    # ------------------------------------------------------------------ Anzeige

    def auffrischen(self) -> None:
        """Baut die Zeilen neu: Kameras und Ort wie im Hauptfenster, Stand aus der Ablage."""
        while (stueck := self.raster.takeAt(0)) is not None:
            if stueck.widget() is not None:
                stueck.widget().hide()
                stueck.widget().deleteLater()
        self.knoepfe, self.status = {}, {}
        f = self.f
        ort, kameras = f.gewaehlter_ort(), f.gewaehlt()
        self.setWindowTitle("Kalibrieren" + (f" – Ort „{ort}“" if ort else ""))
        if ort is None:
            self.kopf.setText("<b>Kein Ort gewählt.</b> Fokus, Optik und Lage gelten je Ort: im "
                              "Hauptfenster einen Ort wählen oder mit „neuer Ort …“ anlegen.")
            return
        if not kameras:
            self.kopf.setText(f"<b>Ort „{ort}“</b> – keine Kamera gewählt (Haken im Hauptfenster).")
            return
        self.kopf.setText(
            f"<b>Ort „{ort}“</b>, {f.aufloesung.currentText()}. Die Schritte der Reihe nach; jeder "
            "macht selbst eine kurze Aufnahme und rechnet. Kameras so aufstellen, wie sie später "
            "filmen; <b>ab der Lage nicht mehr berühren</b>. Zum Aufnehmen danach im Hauptfenster "
            "„Einstellen“, dann Start.")
        alt = [k.name for k in kameras if k.art == "agent" and not k.gesichert]
        if alt:
            self.kopf.setText(self.kopf.text() + (
                f"<br><b>{', '.join(alt)}: alte App (Protokoll 1).</b> Sie liefert während der Aufnahme "
                "kein Vorschaubild und kennt die kurze Belichtung nicht: Das Blatt lässt sich dort nicht "
                "am Bildschirm führen und verwischt leichter. Besser erst die App aktualisieren."))
        try:
            stand = f.kalibrier_stand()
            gemerkt = fokus_ablage.laden(orte.ordner(Path(f.ziel.text()), ort))
        except (OSError, ValueError, KeyError) as fehler:
            self.kopf.setText(f"<b>Ort „{ort}“</b>: Die Ablage des Orts ist nicht lesbar ({fehler}).")
            return

        def zeile(nummer: int, kopf: str, name: str, knopf: str, tun, art: str, schluessel: str | None,
                  schritt: kalibrieren.Schritt, hinweis: str) -> None:
            self.raster.addWidget(QLabel(f"<b>{kopf}</b>"), nummer, 0)
            self.raster.addWidget(QLabel(name), nummer, 1)
            k = QPushButton(knopf)
            k.setToolTip(hinweis)
            k.clicked.connect(tun)
            self.raster.addWidget(k, nummer, 2)
            text = QLabel(f"{ZEICHEN[schritt.zustand]} {schritt.text}")
            text.setStyleSheet(f"color:{FARBE[schritt.zustand]}")
            text.setWordWrap(True)
            self.raster.addWidget(text, nummer, 3)
            self.knoepfe[(art, schluessel)], self.status[(art, schluessel)] = k, text

        teile, fehlt = [], False
        for k in kameras:
            wert = gemerkt.get(k.fokus_schluessel() or "")
            if k.fokus_schluessel() is None:
                teile.append(f"{k.name}: nicht stellbar")
            elif wert is None:
                teile.append(f"{k.name}: offen")
                fehlt = True
            else:
                teile.append(f"{k.name}: {wert['fokus_dioptrien']:.3f} ({kalibrieren.datum_text(wert.get('gemessen'))})")
        zeile(0, "1  Fokus", "alle", "messen und merken", self._fokus_fragen, "fokus", None,
              kalibrieren.Schritt("offen" if fehlt else "gut", " · ".join(teile)),
              "Vorher ein Ziel an den Platz stellen, an dem später die Bewegung ist. Der Wert wird je "
              "Handy für diesen Ort gemerkt und gilt für alle weiteren Aufnahmen hier.")
        for nummer, k in enumerate(kameras, start=1):
            zeile(nummer, "2  Optik" if nummer == 1 else "", k.name, "aufnehmen",
                  lambda _an=False, s=k.schluessel(): self.starten("optik", s), "optik", k.schluessel(),
                  stand["optik"][k.name], ANLEITUNG["optik"] + " Einmal je Handy, Auflösung und Ort.")
        n = len(kameras)
        zeile(n + 1, "3  Lage", "alle zugleich", "aufnehmen", lambda _an=False: self.starten("lage"),
              "lage", None, stand["lage"], ANLEITUNG["lage"] + f" {LAGE_S} s. Bei jedem neuen Aufbau.")
        zeile(n + 2, "4  Boden", "alle zugleich", "aufnehmen", lambda _an=False: self.starten("boden"),
              "boden", None, stand["boden"], ANLEITUNG["boden"] + f" {BODEN_S} s. Die erste Stelle ist "
              "der Nullpunkt. Die Kameras seit der Lage nicht bewegen.")
        self._tick()

    def _sagen(self, text: str, auch_ins_protokoll: bool = True) -> None:
        self.anleitung.setText(text)
        if auch_ins_protokoll:
            self.f.melden(text, "Kalibrieren")

    def _tick(self) -> None:
        """Knöpfe frei oder gesperrt; während einer Aufnahme die Anleitung mit der Zeit, und das Ende von selbst."""
        s = self.schritt
        frei = s is None and not self.f.laeuft and not self.f._beschaeftigt
        for knopf in self.knoepfe.values():
            knopf.setEnabled(frei)
        self.k_beenden.setEnabled(s is not None and s["phase"] == "aufnahme" and not s["abbruch"].is_set())
        self.k_abbrechen.setEnabled(s is not None and not s["abbruch"].is_set())
        if s is None or s["phase"] != "aufnahme":
            return
        seit = max(0.0, time.monotonic() - s["beginn"])
        if s["art"] == "optik" and s["gross"] is None:
            text = (f"noch {max(0.0, OPTIK_BLIND_S - seit):.0f} s · {s['blind'][0]} liefert während der "
                    "Aufnahme kein Vorschaubild: Die Abdeckung lässt sich nicht mitzählen")
            ende = seit >= OPTIK_BLIND_S
        elif s["art"] == "optik":
            abdeckung = s["gross"].abdeckung
            text = (f"{int(abdeckung.raster.sum())} von {abdeckung.raster.size} Feldern abgedeckt · seit "
                    f"{seit:.0f} s · endet von selbst ab {OPTIK_ABDECKUNG:.0%}, frühestens nach "
                    f"{OPTIK_FRUEHESTENS_S} s, spätestens nach {OPTIK_HOECHSTENS_S} s")
            ende = seit >= OPTIK_HOECHSTENS_S or (seit >= OPTIK_FRUEHESTENS_S and abdeckung.anteil >= OPTIK_ABDECKUNG)
        else:
            dauer = LAGE_S if s["art"] == "lage" else BODEN_S
            text = (f"noch {max(0.0, dauer - seit):.0f} s · Blatt in zwei Kameras zugleich gesehen: "
                    f"{self._zugleich} Vorschaubilder"
                    + (f" (ohne {', '.join(s['blind'])}: kein Vorschaubild während der Aufnahme)"
                       if s["blind"] else ""))
            ende = seit >= dauer
        self.anleitung.setText(f"● {s['titel']}: {ANLEITUNG[s['art']]}\n{text}")
        if ende:
            self.beenden()

    def vorschau(self, s: str, daten: bytes) -> None:
        """Vorschaubild einer Kamera (vom Hauptfenster): Bei Lage und Boden zählen, wie oft zwei
        Kameras das Blatt zugleich sehen. Eine Hilfe, keine Messung: Die Rechnung nimmt das Video."""
        schritt = self.schritt
        if schritt is None or schritt["phase"] != "aufnahme" or schritt["art"] == "optik" or s in self._sucht:
            return
        nummer = tafel.CODE_LAGE if schritt["art"] == "lage" else tafel.CODE_BODEN
        self._sucht.add(s)

        def fertig(gefunden) -> None:
            self._sucht.discard(s)
            if self.schritt is not schritt or gefunden is None:
                return
            jetzt, da = time.monotonic(), nummer in gefunden
            if da and any(andere != s and auch and jetzt - wann <= ZUGLEICH_S
                          for andere, (wann, auch) in self._gesehen.items()):
                self._zugleich += 1
            self._gesehen[s] = (jetzt, da)

        self.f.rechnen(kalibrierhilfe.codes, daten, fertig)

    # ------------------------------------------------------------------ Fokus

    def _fokus_fragen(self) -> None:
        ort = self.f.gewaehlter_ort()
        if ort is None:
            return
        inhalt = orte.inhalt(Path(self.f.ziel.text()), ort)
        if (inhalt["optik"] or inhalt["lagen"]) and QMessageBox.question(
                self, "Fokus neu messen", f"Für den Ort „{ort}“ sind schon Optik oder Lage gerechnet.\n\n"
                "Weicht der neu gemessene Fokus vom gemerkten ab, müssen Optik und Lage wiederholt "
                "werden. Trotzdem neu messen?") != QMessageBox.Yes:
            return
        self.fokus_messen()

    def fokus_messen(self) -> None:
        """Stellt alle gewählten Kameras mit „Fokus messen und merken“ ein; danach steht das
        Hauptfenster auf „gemerkten Wert nehmen“."""
        f = self.f
        ort, alle = f.gewaehlter_ort(), f.gewaehlt()
        if self.schritt is not None or f.laeuft or f._beschaeftigt:
            return
        grund = self._hindernis("fokus", None, ort, alle)
        if grund:
            self._sagen(grund)
            return
        ziel = Path(f.ziel.text())
        e = f._einstellung()
        e.fokus = "messen_dann_fest"
        sitzung = Sitzung(ziel, alle, ort=ort)
        f.abschnitt("Kalibrieren: Fokus messen")
        f.melden(f"Ort „{ort}“: Fokus messen und merken …")

        def fertig(ergebnis) -> None:
            self._eingestellt = None
            gut = f.eingestellt_zeigen(alle, ergebnis, ort)
            f.fokus.setCurrentIndex(f.fokus.findData("fest"))
            self.auffrischen()
            self._sagen("Fokus gemessen und gemerkt. Im Hauptfenster steht jetzt „gemerkten Wert nehmen“. "
                        "Weiter mit der Optik." if gut else
                        "Fokus messen: nicht bei allen Kameras gelungen (Protokoll im Hauptfenster).")

        f._hintergrund(lambda: sitzung.einstellen(e, melden=f._melde, stand=f._stand_senden),
                       fertig=fertig, was="Kalibrieren: Fokus messen", ablauf=True)

    # ------------------------------------------------------------------ Optik, Lage, Boden

    def _hindernis(self, art: str, schluessel: str | None, ort: str | None, alle: list) -> str | None:
        """Warum der Schritt jetzt nicht geht; None, wenn er geht."""
        f = self.f
        if ort is None:
            return "Erst im Hauptfenster einen Ort wählen oder anlegen."
        if not alle:
            return "Keine Kamera gewählt (Haken im Hauptfenster)."
        fort = [k.name for k in alle if k.schluessel() in f._weg]
        if fort:
            return f"{', '.join(fort)}: nicht erreichbar. Den Haken wegnehmen oder warten, bis das Handy wieder da ist."
        if art == "fokus":
            return None
        if art != "optik" and len(alle) < 2:
            return f"{TITEL[art]} braucht mindestens zwei Kameras (Haken im Hauptfenster)."
        gemerkt = fokus_ablage.werte(orte.ordner(Path(f.ziel.text()), ort))
        ohne = [k.name for k in alle if k.fokus_schluessel() is not None and k.fokus_schluessel() not in gemerkt]
        if ohne:
            return f"Für {', '.join(ohne)} ist an diesem Ort kein Fokus gemerkt: erst Schritt 1, Fokus."
        if art == "optik":
            return None if any(k.schluessel() == schluessel for k in alle) else "Diese Kamera ist nicht mehr gewählt."
        stand = f.kalibrier_stand()
        offen = [name for name, schritt in stand["optik"].items() if schritt.zustand == "offen"]
        if offen:
            return f"Erst die Optik von {', '.join(offen)} (Schritt 2)."
        if art == "boden" and stand["lage"].zustand == "offen":
            return "Erst die Lage (Schritt 3): Der Boden wird ihr nachgetragen."
        return None

    def starten(self, art: str, schluessel: str | None = None) -> None:
        """Beginnt den Schritt: wenn nötig kurz belichtet einstellen, dann die Aufnahme starten."""
        f = self.f
        if self.schritt is not None or f.laeuft or f._beschaeftigt:
            return
        ort, alle = f.gewaehlter_ort(), f.gewaehlt()
        try:
            grund = self._hindernis(art, schluessel, ort, alle)
        except (OSError, ValueError, KeyError) as fehler:
            grund = f"Die Ablage des Orts ist nicht lesbar ({fehler})."
        if grund:
            self._sagen(grund)
            return
        kameras = [k for k in alle if k.schluessel() == schluessel] if art == "optik" else alle
        ziel = Path(f.ziel.text())
        ziel.mkdir(parents=True, exist_ok=True)
        e = f._einstellung(vorschau=True)
        e.fokus = "fest"
        e.fokus_werte = fokus_ablage.werte(orte.ordner(ziel, ort))
        e.belichtung_max_ns = min(e.belichtung_max_ns or BELICHTUNG_NS, BELICHTUNG_NS)
        e.je_kamera = {}
        for k in alle:      # das Eigene der Kamera gilt auch hier, die Belichtung aber nie länger als für alle
            eigen = f.eigenes(k.schluessel())
            eigen["belichtung_max_ns"] = min(eigen.get("belichtung_max_ns") or e.belichtung_max_ns, e.belichtung_max_ns)
            e.je_kamera[k.schluessel()] = eigen
        marke = (ort, e.breite, e.hoehe, e.bildrate, e.bitrate, e.ruhe_nach_s,
                 tuple(sorted(k.schluessel() for k in alle)), tuple(sorted(e.fokus_werte.items())),
                 tuple(sorted((s, tuple(sorted(eigen.items()))) for s, eigen in e.je_kamera.items())))
        neu_einstellen = not (f._fuer_kalibrierung and self._eingestellt == marke
                              and not any(k.schluessel() in f._neu_einstellen for k in alle))
        titel = TITEL[art] + (f" {kameras[0].name}" if art == "optik" else "")
        aufnahme_id = f"{neue_aufnahme_id()}_kal_{art}"
        sitzung = Sitzung(ziel, kameras, ort=ort)
        sitzung.einstellung = e
        self.schritt = s = {"art": art, "phase": "start", "titel": titel, "sitzung": sitzung,
                            "abbruch": threading.Event()}
        self._tick()
        f._knoepfe()
        f.abschnitt(f"Kalibrieren: {titel}")
        f.melden(f"Ort „{ort}“, kurze Aufnahme {aufnahme_id}"
                 + (", vorher einstellen: gemerkter Fokus, Belichtung höchstens "
                    f"{e.belichtung_max_ns / 1e6:g} ms …" if neu_einstellen else " …"))
        self.anleitung.setText(f"{titel}: gleich geht es los …\n{ANLEITUNG[art]}")

        def gescheitert(text: str) -> None:
            self.schritt, self._eingestellt = None, None
            f._knoepfe()
            self._sagen(f"{titel}: Fehler beim Start: {text.splitlines()[0]}")

        def los() -> None:
            if s["abbruch"].is_set():       # abgebrochen, bevor die Aufnahme begonnen hat
                self.schritt = None
                f._knoepfe()
                self._sagen(f"{titel}: abgebrochen, bevor die Aufnahme begonnen hat.")
                return
            f._hintergrund(lambda: sitzung.starten(aufnahme_id, stand=f._stand_senden),
                           fertig=lambda _id: self._laeuft(), fehler=gescheitert,
                           was=f"Kalibrieren: {titel} starten", ablauf=True)

        def einstellen(kameras: list, fertig) -> None:
            f._hintergrund(lambda: Sitzung(ziel, kameras, ort=ort).einstellen(
                e, melden=f._melde, stand=f._stand_senden), fertig=fertig, fehler=gescheitert,
                was=f"Kalibrieren: für {titel} einstellen", ablauf=True)

        def eingestellt(ergebnis) -> None:
            if not f.eingestellt_zeigen(alle, ergebnis, ort, fuer_kalibrierung=True):
                gescheitert("Einstellen ist nicht bei allen Kameras gelungen")
                return
            # Zu dunkel bei kurzer Belichtung: nur diese Kamera länger belichten, so lang wie nötig
            bis = min(NACHREGELN_BIS_NS, 900_000_000 // e.bildrate)
            dunkel = {}
            for k in alle:
                hell, grenze = ergebnis[k.schluessel()].get("helligkeit"), e.fuer(k.schluessel())["belichtung_max_ns"]
                if isinstance(hell, (int, float)) and 0 < hell < HELL_GENUG and grenze and grenze < bis:
                    dunkel[k.schluessel()] = (k, hell, min(bis, math.ceil(grenze / hell / 1e6) * 1_000_000))
            if not dunkel or s["abbruch"].is_set():
                self._eingestellt = marke
                los()
                return
            for k, hell, neu in dunkel.values():
                f.melden(f"{k.name}: bei {e.fuer(k.schluessel())['belichtung_max_ns'] / 1e6:g} ms nur {hell:.0%} der "
                         f"gemessenen Helligkeit; nur diese Kamera belichtet jetzt bis {neu / 1e6:g} ms. Das Blatt "
                         "dort langsamer bewegen; mehr Licht hilft.")
                e.je_kamera[k.schluessel()]["belichtung_max_ns"] = neu

            def nachgeregelt(zweites) -> None:
                if not f.eingestellt_zeigen([k for k, _, _ in dunkel.values()], zweites, ort, fuer_kalibrierung=True):
                    gescheitert("Einstellen ist nicht bei allen Kameras gelungen")
                    return
                for k, _, neu in dunkel.values():
                    hell = zweites[k.schluessel()].get("helligkeit")
                    if isinstance(hell, (int, float)) and hell < HELL_GENUG:
                        f.melden(f"{k.name}: bleibt auch bei {neu / 1e6:g} ms zu dunkel ({hell:.0%}): Das Blatt wird "
                                 "dort schlechter erkannt. Mehr Licht, oder unter „je Kamera …“ die Helligkeit anheben.")
                self._eingestellt = marke
                los()

            einstellen([k for k, _, _ in dunkel.values()], nachgeregelt)

        if neu_einstellen:
            einstellen(alle, eingestellt)
        else:
            los()

    def _laeuft(self) -> None:
        f, s = self.f, self.schritt
        if s["abbruch"].is_set():       # abgebrochen, während der Start unterwegs war
            self._verwerfen()
            return
        f.laeuft = True
        f._aufnahme_seit = time.monotonic()
        f._knoepfe()
        for k in s["sitzung"].kameras:
            f._zustand(k.schluessel(), "Aufnahme")
        self._gesehen, self._zugleich = {}, 0
        s["blind"], s["gross"] = [k.name for k in s["sitzung"].kameras if not k.vorschau_in_aufnahme()], None
        for k in s["sitzung"].kameras:
            if not k.vorschau_in_aufnahme():
                f.melden(f"{k.name}: kein Vorschaubild während der Aufnahme" + (
                    " (alte App, Protokoll 1; auch die kurze Belichtung gilt dort nicht). App aktualisieren."
                    if k.art == "agent" and not k.gesichert else
                    " (das Handy liefert neben dem Video keine Vorschau)."))
        if s["art"] == "optik" and not s["blind"]:
            gross = f.grossbild_zeigen(s["sitzung"].kameras[0].schluessel())
            gross.hilfe.setChecked(True)
            gross.zuruecksetzen()
            s["gross"] = gross
        s.update(phase="aufnahme", beginn=time.monotonic() + 2.0)     # Start in 2 s (Sitzung.starten)
        f.melden("Aufnahme läuft (Start in 2 s).")
        self._tick()

    def _ende(self, sitzung) -> None:
        self.schritt = None
        for k in sitzung.kameras:
            self.f._zustand(k.schluessel(), "eingestellt")
        self.f._knoepfe()
        self.f.kalibrierung_zeigen()
        self.auffrischen()

    def abbrechen(self) -> None:
        """Bricht den laufenden Schritt ab: Die Aufnahme wird verworfen, nichts gerechnet oder gemerkt."""
        s = self.schritt
        if s is None or s["abbruch"].is_set():
            return
        s["abbruch"].set()
        self.f.melden(f"{s['titel']}: Abbrechen …")
        if s["phase"] == "aufnahme":
            self._verwerfen()
        else:       # Start oder Rechnung laufen im Hintergrund und hören an ihrer nächsten Stelle auf
            self.anleitung.setText(f"{s['titel']}: wird abgebrochen …")
            self._tick()

    def _verwerfen(self) -> None:
        """Beendet die Aufnahme des Schritts und löscht sie auf den Geräten, ohne sie zu holen."""
        s = self.schritt
        f, sitzung, titel = self.f, s["sitzung"], s["titel"]
        s["phase"] = "rechnen"
        f.laeuft = False
        f._aufnahme_seit = None
        for k in sitzung.kameras:
            f._zustand(k.schluessel(), "verwerfen")
        self.anleitung.setText(f"{titel}: abgebrochen, die Aufnahme wird verworfen …")
        self._tick()

        def fertig(_ergebnis) -> None:
            self._ende(sitzung)
            self._sagen(f"{titel}: abgebrochen. Die kurze Aufnahme ist verworfen, nichts gerechnet; "
                        "was vorher gerechnet war, gilt weiter.")

        def gescheitert(text: str) -> None:
            self._ende(sitzung)
            self._sagen(f"{titel}: abgebrochen, aber das Verwerfen ist gescheitert: {text.splitlines()[0]}\n"
                        "Die Aufnahme liegt vielleicht noch auf einem Handy; das nächste „Einstellen“ meldet es.")

        f._hintergrund(lambda: sitzung.verwerfen(f._melde), fertig=fertig, fehler=gescheitert,
                       was=f"Kalibrieren: {titel} verwerfen", ablauf=True)

    def beenden(self) -> None:
        """Stoppt die Aufnahme des Schritts, sammelt ein, rechnet und löscht die Aufnahme wieder."""
        s = self.schritt
        if s is None or s["phase"] != "aufnahme":
            return
        f, sitzung, art, titel, abbruch = self.f, s["sitzung"], s["art"], s["titel"], s["abbruch"]
        behalten = self.behalten.isChecked()
        ordner = sitzung.ziel / sitzung.aufnahme_id
        s["phase"] = "rechnen"
        f.laeuft = False
        f._aufnahme_seit = None
        for k in sitzung.kameras:
            f._zustand(k.schluessel(), "einsammeln")
        self.anleitung.setText(f"{titel}: Video holen und rechnen … (Fortschritt im Hauptfenster)")
        self._tick()

        def stand(text: str, anteil: float | None = None) -> None:
            if abbruch.is_set():        # jede Meldung des Stands ist eine Stelle zum Aufhören
                raise Abbruch()
            f._stand_senden(text, anteil)

        def ablauf():
            try:
                stand("Stopp: die Kameras schließen ihr Video ab")
                for name, r in sitzung.stoppen().items():
                    if isinstance(r, Exception):
                        f._melde(f"{name}: Stopp: Fehler: {r}")
                bericht = sitzung.einsammeln(auf_geraet_loeschen=True, zuschneiden=False, zuordnen=False,
                                             melden=f._melde, stand=stand)
                fehler = [f"{k['name']}: {k['fehler']}" for k in bericht["kameras"] if "fehler" in k]
                if fehler:
                    raise kalibrieren.KalibrierFehler("Einsammeln: " + "; ".join(fehler))
            except Exception as fehler:
                if isinstance(fehler, Abbruch):
                    sitzung.verwerfen(f._melde)     # noch nicht oder nur halb geholt: auf den Handys löschen
                if not behalten or isinstance(fehler, Abbruch):
                    shutil.rmtree(ordner, ignore_errors=True)
                raise
            kalibrieren.schritt_rechnen(art, ordner, behalten, melden=f._melde, stand=stand)

        def ende() -> None:
            self._ende(sitzung)

        def fertig(_ergebnis) -> None:
            ende()
            stand = f.kalibrier_stand()
            schritt = stand["optik"].get(sitzung.kameras[0].name) if art == "optik" else stand[art]
            text = f"{titel}: {ZEICHEN[schritt.zustand]} {schritt.text}" if schritt else f"{titel}: gerechnet"
            offen = ([f"Optik {n}" for n, o in stand["optik"].items() if o.zustand == "offen"]
                     + [TITEL[a] for a in ("lage", "boden") if stand[a].zustand == "offen" and len(stand["optik"]) > 1])
            self._sagen(text + (f"\nAls Nächstes: {offen[0]}." if offen else
                                "\nAlle Schritte sind erledigt. Zum Aufnehmen im Hauptfenster „Einstellen“, dann Start.")
                        + (f"\nDie Aufnahme des Schritts liegt in {ordner}." if behalten else ""))

        def gescheitert(text: str) -> None:
            ende()
            if abbruch.is_set():
                self._sagen(f"{titel}: abgebrochen. Nichts gerechnet oder gemerkt; was vorher gerechnet war, gilt weiter."
                            + (f"\nDie Aufnahme des Schritts liegt in {ordner}." if ordner.is_dir() else ""))
                return
            self._sagen(f"{titel}: Fehler: {text.splitlines()[0]}\nSchritt wiederholen."
                        + (f" Die Aufnahme liegt in {ordner}." if behalten else
                           " Mit „Videos der Schritte behalten“ bleibt die Aufnahme zum Nachsehen liegen."))

        f.melden("Stopp, einsammeln, rechnen …")
        f._hintergrund(ablauf, fertig=fertig, fehler=gescheitert, was=f"Kalibrieren: {titel}", ablauf=True)

    def closeEvent(self, ereignis) -> None:
        if self.schritt is not None and self.schritt["phase"] == "aufnahme" and not self.f._schliesst:
            self.anleitung.setText("Die Aufnahme des Schritts läuft noch: erst „Schritt beenden und rechnen“ "
                                   "oder „Abbrechen“.")
            ereignis.ignore()
            return
        super().closeEvent(ereignis)
