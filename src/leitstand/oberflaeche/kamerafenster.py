"""Einstellungen je Kamera: was die Kopplung der Kameras nicht stört.

Gemeinsam bleiben Auflösung, Bildrate, Datenrate und der Start: Daran hängen der gemeinsame Takt
und der Zuschnitt. Je Kamera wählbar sind

- die längste Belichtung (jede Kamera misst ohnehin selbst; hier nur die Grenze),
- die Helligkeit gegenüber der Automatik, in Blendenstufen (`belichtung_korrektur`),
- die Obergrenze der Verstärkung (`iso_max`, ISO × Boost/100),
- der Fokus, der für den Ort gemerkt ist (kern/fokus.py).

Belichtung, Helligkeit und Verstärkung ändern die Geometrie des Bilds nicht; Optik und Lage
gelten weiter. Der Fokus ändert die Brennweite ein wenig mit: Ein von Hand gesetzter Wert zählt
wie ein neu gemessener, Optik und Lage des Orts stehen danach auf „wiederholen“
(kalibrieren.stand).

Das Eigene wird je Handy in der Geräteliste gemerkt und gilt ab dem nächsten Einstellen, auch im
Kalibrierfenster (dort mit höchstens 5 ms als Ausgang, siehe kalibrierfenster.py).

**Stand 20.12.2026:** an Attrappen geprüft (`tests/test_kamerafenster.py`); die Rechnung der App
auf der JVM (`BelichtungTest`). An keinem Handy gelaufen.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ..kern import fokus as fokus_ablage
from ..kern import kalibrieren, orte

HELL_GENUG = 0.7    # Anteil der Soll-Helligkeit (Antwort `helligkeit`), ab dem ein Bild nicht als zu dunkel gilt

BELICHTUNGEN = (("wie alle", None), ("messen (bis 0,9 Bilddauer)", 0), ("höchstens 20 ms", 20_000_000),
                ("höchstens 10 ms", 10_000_000), ("höchstens 5 ms", 5_000_000), ("höchstens 2 ms", 2_000_000))
ISO_GRENZEN = (("ohne Grenze", None), ("ISO 6400", 6400), ("ISO 3200", 3200), ("ISO 1600", 1600),
               ("ISO 800", 800), ("ISO 400", 400))


def stufen_text(stufen: float) -> str:
    if not stufen:
        return "wie gemessen"
    text = f"{stufen:+g}".replace(".", ",").replace("-", "−")
    return text + {1.0: " (doppelt so hell)", -1.0: " (halb so hell)", 2.0: " (viermal so hell)"}.get(stufen, "")


def ist_text(r: dict | None) -> str:
    """Was die Kamera nach dem letzten Einstellen gemeldet hat, kurz."""
    if not r:
        return "noch nicht eingestellt"
    teile = []
    if isinstance(r.get("belichtung_ns"), (int, float)):
        teile.append(f"{r['belichtung_ns'] / 1e6:g} ms")
    if r.get("iso") is not None:
        teile.append(f"ISO {r['iso']}" + (f" × Boost {r['boost'] / 100:g}" if r.get("boost") not in (None, 100) else ""))
    if isinstance(r.get("helligkeit"), (int, float)):
        teile.append(f"Helligkeit {r['helligkeit']:.0%}" + (" — zu dunkel" if r["helligkeit"] < HELL_GENUG else ""))
    if isinstance(r.get("fokus_dioptrien"), (int, float)):
        teile.append(f"Fokus {r['fokus_dioptrien']:.3f}")
    return " · ".join(teile) or "eingestellt"


class Kamerafenster(QWidget):
    def __init__(self, fenster):
        """`fenster`: das Hauptfenster; von ihm kommen Kameras, Ort und Ablage."""
        super().__init__(fenster, Qt.Window)
        self.f = fenster
        self.zeilen: dict[str, dict] = {}       # je Kamera (Schlüssel): die Felder der Zeile
        self.kopf = QLabel()
        self.kopf.setWordWrap(True)
        feld = QWidget()
        self.raster = QGridLayout(feld)
        self.raster.setColumnStretch(5, 1)
        self.hinweis = QLabel()
        self.hinweis.setWordWrap(True)
        self.k_uebernehmen = QPushButton("Übernehmen und einstellen")
        self.k_uebernehmen.setToolTip("Merkt die Werte und stellt alle gewählten Kameras neu ein; nach "
                                      "wenigen Sekunden zeigt die Vorschau das Ergebnis.")
        self.k_uebernehmen.clicked.connect(self.uebernehmen)
        unten = QHBoxLayout()
        unten.addWidget(self.k_uebernehmen)
        unten.addStretch(1)
        spalte = QVBoxLayout(self)
        spalte.addWidget(self.kopf)
        spalte.addWidget(feld)
        spalte.addWidget(self.hinweis, 1)
        spalte.addLayout(unten)
        self.resize(980, 300)
        self.auffrischen()

    def _platz(self) -> Path:
        return orte.ordner(Path(self.f.ziel.text()), self.f.gewaehlter_ort())

    def auffrischen(self) -> None:
        """Baut die Zeilen neu: die gewählten Kameras des Hauptfensters mit dem, was gemerkt ist."""
        while (stueck := self.raster.takeAt(0)) is not None:
            if stueck.widget() is not None:
                stueck.widget().hide()
                stueck.widget().deleteLater()
        self.zeilen = {}
        f, ort = self.f, self.f.gewaehlter_ort()
        self.setWindowTitle("Einstellungen je Kamera")
        self.kopf.setText(
            "Was hier steht, gilt nur für die eine Kamera. <b>Auflösung, Bildrate und Start bleiben für "
            "alle gleich</b>, sonst passen die Bilder nicht mehr zueinander. Belichtung, Helligkeit und "
            "Verstärkung ändern nichts an Optik und Lage. <b>Ein geänderter Fokus schon:</b> Danach Optik "
            "und Lage " + (f"für den Ort „{ort}“ " if ort else "") + "wiederholen.")
        for spalte, text in enumerate(("Kamera", "Belichtung", "Helligkeit", "Verstärkung", "Fokus", "zuletzt eingestellt")):
            self.raster.addWidget(QLabel(f"<b>{text}</b>"), 0, spalte)
        try:
            gemerkt = fokus_ablage.laden(self._platz())
        except (OSError, ValueError, KeyError):
            gemerkt = {}
        for nummer, k in enumerate(f.gewaehlt(), start=1):
            s = k.schluessel()
            self.raster.addWidget(QLabel(k.name), nummer, 0)
            if k.art != "agent" or not k.gesichert:
                self.raster.addWidget(QLabel("Webcam: nichts einzustellen" if k.art != "agent" else
                                             "alte App (Protokoll 1): erst aktualisieren"), nummer, 1, 1, 5)
                continue
            eigen = f.eigenes(s)
            belichtung, helligkeit, iso = QComboBox(), QComboBox(), QComboBox()
            for text, wert in BELICHTUNGEN:
                belichtung.addItem(text, wert)
            belichtung.setCurrentIndex(max(0, belichtung.findData(eigen.get("belichtung_max_ns"))))
            belichtung.setToolTip("Längste Belichtung dieser Kamera. Kürzer: weniger verwischt, dafür mehr "
                                  "Verstärkung (Rauschen) oder ein dunkleres Bild. Beim Kalibrieren gelten "
                                  "höchstens 5 ms; reicht das nicht, verlängert der Leitstand von selbst.")
            for halbe in range(-4, 5):
                helligkeit.addItem(stufen_text(halbe / 2), halbe / 2)
            helligkeit.setCurrentIndex(max(0, helligkeit.findData(float(eigen.get("belichtung_korrektur") or 0.0))))
            helligkeit.setToolTip("Heller oder dunkler als die Automatik des Handys gemessen hat, in "
                                  "Blendenstufen: +1 ist doppelt so hell. Erst die Verstärkung, dann längere "
                                  "Belichtung bis zur Grenze links.")
            for text, wert in ISO_GRENZEN:
                iso.addItem(text, wert)
            iso.setCurrentIndex(max(0, iso.findData(eigen.get("iso_max"))))
            iso.setToolTip("Obergrenze der Verstärkung (ISO × Boost): weniger Rauschen. Was fehlt, holt "
                           "längere Belichtung, bis zur Grenze links; danach wird das Bild dunkler.")
            fokus = QDoubleSpinBox()
            fokus.setDecimals(3)
            fokus.setSingleStep(0.05)
            fokus.setRange(0.0, float(k.kamera_info().get("fokus_naechster") or 20.0))
            eintrag = gemerkt.get(k.fokus_schluessel() or "")
            fokus.setValue(float(eintrag["fokus_dioptrien"]) if eintrag else 0.0)
            einheit = k.kamera_info().get("fokus_kalibrierung")
            fokus.setToolTip(
                ("Gemerkter Fokus" + (f" für den Ort „{ort}“" if ort else "") + ", in der Einheit des Handys. "
                 + ("Dioptrien (1/m): 0 = unendlich, 0,5 = 2 m, 2 = 0,5 m. " if einheit in ("APPROXIMATE", "CALIBRATED")
                    else "Ohne physikalische Einheit (UNCALIBRATED): größer = näher. ")
                 + ("Gemerkt " + kalibrieren.datum_text(eintrag.get("gemessen")) + ". " if eintrag else "Noch nichts gemerkt. ")
                 + "Ein geänderter Wert gilt wie neu gemessen: Optik und Lage wiederholen."))
            fokus.setEnabled(k.fokus_schluessel() is not None)
            ist = QLabel()
            ist.setWordWrap(True)
            for spalte, feld in enumerate((belichtung, helligkeit, iso, fokus, ist), start=1):
                self.raster.addWidget(feld, nummer, spalte)
            self.zeilen[s] = {"belichtung": belichtung, "helligkeit": helligkeit, "iso": iso, "fokus": fokus,
                              "fokus_gemerkt": float(eintrag["fokus_dioptrien"]) if eintrag else None, "ist": ist}
        if not self.zeilen:
            self.hinweis.setText("Keine Kamera gewählt, die sich einstellen lässt (Haken im Hauptfenster).")
        self.ist_zeigen()

    def ist_zeigen(self) -> None:
        """Trägt ein, was die Kameras nach dem letzten Einstellen gemeldet haben."""
        for s, zeile in self.zeilen.items():
            k = self.f.kameras.get(s)
            zeile["ist"].setText(ist_text(getattr(k, "einstellung_ist", None)) if k is not None else "")

    def uebernehmen(self) -> None:
        """Merkt das Eigene jeder Kamera, schreibt geänderten Fokus zum Ort und stellt alle neu ein."""
        f = self.f
        if f.laeuft or f._beschaeftigt:
            self.hinweis.setText("Gerade läuft etwas (Aufnahme, Einsammeln oder ein Schritt des "
                                 "Kalibrierens): danach noch einmal.")
            return
        fokus_neu = []
        for s, zeile in self.zeilen.items():
            k = f.kameras.get(s)
            if k is None:
                continue
            f.eigenes_setzen(s, {"belichtung_max_ns": zeile["belichtung"].currentData(),
                                 "belichtung_korrektur": zeile["helligkeit"].currentData(),
                                 "iso_max": zeile["iso"].currentData()})
            wert, gemerkt = round(zeile["fokus"].value(), 3), zeile["fokus_gemerkt"]
            if k.fokus_schluessel() is not None and (wert != round(gemerkt, 3) if gemerkt is not None else wert > 0):
                fokus_ablage.setzen(self._platz(), k.fokus_schluessel(), wert, k.kamera_info().get("fokus_kalibrierung"))
                zeile["fokus_gemerkt"] = wert
                fokus_neu.append(f"{k.name} {wert:.3f}")
        if fokus_neu:
            ort = f.gewaehlter_ort()
            f.fokus.setCurrentIndex(f.fokus.findData("fest"))       # sonst misst das Einstellen ihn gleich wieder neu
            f.melden("Fokus von Hand gesetzt" + (f" (Ort „{ort}“)" if ort else "") + ": " + ", ".join(fokus_neu)
                     + ". Optik und Lage, die mit einem anderen Fokus gerechnet sind, wiederholen.", "Einstellen")
            f.kalibrierung_zeigen()
        self.hinweis.setText("Übernommen; die Kameras werden neu eingestellt. Die Vorschau zeigt gleich das Ergebnis."
                             + (" Fokus geändert: Optik und Lage wiederholen." if fokus_neu else ""))
        f.einstellen()
