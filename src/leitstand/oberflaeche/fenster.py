"""Leitstand-Fenster (PySide6): Kameras wählen, einstellen, Vorschau, Start/Stopp, Einsammeln.

Alles, was warten kann (Netz, Kamera öffnen, Einsammeln), läuft im Hintergrund; das Fenster
bekommt die Ergebnisse über Signale. Was im Hintergrund läuft, steht mit Dauer und Fortschritt
in der Zeile über dem Protokoll: Daran ist zu sehen, dass das Fenster arbeitet und nicht hängt.
"""

from __future__ import annotations

import datetime as dt
import sys
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QStandardPaths, Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QFontMetricsF, QPixmap, QTextBlockFormat, QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QProgressBar,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from ..kern import fokus as fokus_ablage
from ..kern import orte, protokoll
from ..kern.ablauf import Sitzung, neue_aufnahme_id
from ..kern.geraete import AgentKamera, Einstellung, Kamera
from ..kern.kopplung import KopplungNoetig
from ..kern.webcam import WebcamKamera, webcams_finden
from .grossbild import Grossbild

AUFLOESUNGEN = [(1920, 1080), (1280, 720), (640, 480)]
BILDRATEN = [30, 60]
NEUER_ORT = "\0neu"     # Eintrag „neuer Ort …“ in der Liste der Orte; kein gültiger Name
ZEITSPALTE = "  00:00:00  "   # so breit ist die Uhrzeit vor jeder Zeile des Protokolls
BILD_AN = "background:#222;color:#ccc"
BILD_AUS = "background:#111;color:#666"
VORSCHAU_BREITE = 960   # darunter erkennt die Kalibrierhilfe die Tafel schlecht (kern/kalibrierhilfe.py)
VORSCHAU_JE_S = 3       # so viele Vorschaubilder je Sekunde sollen während der Aufnahme kommen
HITZE = 3               # ab dieser Wärmestufe warnen: THERMAL_STATUS_SEVERE (android.jar API 36, javap PowerManager)


def _senden(signal, *werte) -> None:
    """Sendet aus einem Hintergrundfaden ans Fenster. Ist das Fenster schon zu, gibt es den
    Empfänger nicht mehr („Signal source has been deleted“); dann geht nur die Meldung verloren.
    Ohne das brach die Ausnahme das Einsammeln ab, bevor aufnahme.json geschrieben war
    (18.12.2026: Fenster während des Zuschnitts geschlossen)."""
    try:
        signal.emit(*werte)
    except RuntimeError:
        pass


def dauer_text(sekunden: float) -> str:
    return f"{int(sekunden) // 60}:{int(sekunden) % 60:02d}"


def einstellung_text(r: dict) -> str:
    """Was eine Kamera nach dem Einstellen meldet, in einer Zeile. Alles Übrige (Diagnose,
    Bitrate, Stabilisierung, Ton) steht nach der Aufnahme in aufnahme.json."""
    teile = [f"{r.get('breite', '?')}×{r.get('hoehe', '?')}", f"{r.get('bildrate', '?')} Bilder/s"]
    if r.get("bildrate_gewuenscht") not in (None, r.get("bildrate")):
        teile[-1] += f" (gewünscht {r['bildrate_gewuenscht']})"
    if r.get("fokus"):
        wert = r.get("fokus_dioptrien")
        teile.append(f"Fokus {r['fokus']}" + (f" {wert:g}" if isinstance(wert, (int, float)) else ""))
    if r.get("belichtung"):
        ns = r.get("belichtung_ns")
        teile.append(f"Belichtung {r['belichtung']}"
                     + (f" {ns / 1e6:g} ms" if isinstance(ns, (int, float)) else ""))
    if r.get("iso") is not None:
        teile.append(f"ISO {r['iso']}")
    if r.get("boost") not in (None, 100):
        teile.append(f"Boost {r['boost']}")
    if r.get("weissabgleich"):
        teile.append(f"Weißabgleich {r['weissabgleich']}")
    if r.get("zoom") not in (None, 1, 1.0):
        teile.append(f"Zoom {r['zoom']:g}×")
    if r.get("vorschau_aufnahme_jedes"):
        teile.append(f"Vorschau in der Aufnahme: jedes {r['vorschau_aufnahme_jedes']}. Bild")
    return ", ".join(teile)


class _Bild(QLabel):
    """Vorschaubild; ein Klick zeigt es groß."""

    geklickt = Signal()

    def mousePressEvent(self, ereignis) -> None:
        self.geklickt.emit()
        super().mousePressEvent(ereignis)


class _Signale(QObject):
    fertig = Signal(object)
    fehler = Signal(str)


class _Aufgabe(QRunnable):
    def __init__(self, fn, *args):
        super().__init__()
        self.fn, self.args = fn, args
        self.signale = _Signale()

    def run(self) -> None:
        try:
            ergebnis = self.fn(*self.args)
        except Exception as f:  # noqa: BLE001 — jede Ausnahme gehört ins Protokoll des Fensters
            _senden(self.signale.fehler, f"{f}\n{traceback.format_exc(limit=3)}")
        else:
            _senden(self.signale.fertig, ergebnis)


class Fenster(QMainWindow):
    _gefunden = Signal(object)    # aus dem Faden der mDNS-Suche
    _meldung = Signal(str)        # aus Hintergrundaufgaben: bleibt im Protokoll stehen
    _stand = Signal(str, float)   # aus Hintergrundaufgaben: was gerade geschieht, Anteil 0…1 oder −1

    def __init__(self, ziel: Path | None = None, suchen: bool = True):
        super().__init__()
        self.setWindowTitle("Leitstand – multicam-recorder")
        self.pool = QThreadPool.globalInstance()
        self.kameras: dict[str, Kamera] = {}
        self.vorschauen: dict[str, QLabel] = {}
        self._vorschau_unterwegs: set[str] = set()
        self._zustand_unterwegs: set[str] = set()
        self._gross: dict[str, Grossbild] = {}
        self._ungekoppelt: dict[str, tuple] = {}    # Kennung → (Name, Host, Port, UDP-Port)
        self._verbindet: set[tuple[str, int]] = set()
        self._hitze_gemeldet: set[str] = set()
        self._laufende: set[_Aufgabe] = set()
        self.laeuft = False
        self._beschaeftigt = 0
        self._im_ablauf = 0                     # Einstellen, Start, Stopp: solange bleibt die Auswahl
        self._taetig: list[tuple[str, float]] = []   # was im Hintergrund läuft, seit wann
        self._stand_text, self._stand_anteil = "", None
        self._stand_zuletzt = 0.0
        self._aufnahme_seit: float | None = None
        self._schliesst = False                 # Fenster soll zu, sobald der Hintergrund fertig ist
        self._an: dict[str, bool] = {}          # Haken je Kamera, wie zuletzt verarbeitet
        self._zustand_vorher: dict[str, str] = {}
        self._neu_einstellen: set[str] = set()  # ausgeschaltet gewesen: vor dem Start einstellen
        self._abschnitt: str | None = None
        self._eingestellt_fuer: str | None | bool = False   # Ort beim letzten Einstellen; False = noch nie
        standard = Path(QStandardPaths.writableLocation(QStandardPaths.MoviesLocation)
                        or Path.home()) / "multicam-recorder"
        self._bauen(ziel or standard)
        self._gefunden.connect(self._fund_aufnehmen)
        self._meldung.connect(self.melden)
        self._stand.connect(self._stand_setzen)
        self.tafel.itemChanged.connect(self._haken_geaendert)
        self.suche = None
        if suchen:
            try:
                from ..kern.suche import Suche
                self.suche = Suche(lambda fund: _senden(self._gefunden, fund))
                self.melden("Suche nach Handys im Netz läuft (mDNS).", "Kameras")
            except Exception as f:  # noqa: BLE001
                self.melden(f"mDNS-Suche nicht möglich: {f}. Handys über „Adresse …“ hinzufügen.",
                            "Kameras")
        self.takt = QTimer(self)
        self.takt.timeout.connect(self._vorschau_holen)
        self.takt.start(1000 // VORSCHAU_JE_S)
        self.puls = QTimer(self)                # Akku, Wärme und Ruhe der Handys
        self.puls.timeout.connect(self._zustand_holen)
        self.puls.start(5000)
        self.uhr = QTimer(self)                 # Dauer in der Standzeile weiterzählen
        self.uhr.timeout.connect(self._stand_zeigen)
        self.uhr.start(250)
        self._knoepfe()
        self._stand_zeigen()

    # ------------------------------------------------------------------ Aufbau

    def _bauen(self, ziel: Path) -> None:
        links = QWidget()
        spalte = QVBoxLayout(links)

        self.tafel = QTableWidget(0, 5)
        self.tafel.setHorizontalHeaderLabels(["Kamera", "Objektiv", "Adresse", "Zustand", "Akku"])
        kopf = self.tafel.horizontalHeader()
        kopf.setSectionResizeMode(0, QHeaderView.Stretch)
        kopf.setMinimumSectionSize(70)
        for spalte_ in range(1, 5):
            kopf.setSectionResizeMode(spalte_, QHeaderView.ResizeToContents)
        self.tafel.verticalHeader().hide()
        self.tafel.setSelectionMode(QTableWidget.NoSelection)
        spalte.addWidget(QLabel("<b>Kameras</b> (Haken = nimmt teil)"))
        spalte.addWidget(self.tafel)
        reihe = QHBoxLayout()
        b = QPushButton("Webcams suchen")
        b.clicked.connect(self.webcams_suchen)
        reihe.addWidget(b)
        b = QPushButton("Adresse …")
        b.setToolTip("Handy von Hand hinzufügen: IP:Port, wie die App sie anzeigt")
        b.clicked.connect(self.adresse_eingeben)
        reihe.addWidget(b)
        self.k_koppeln = QPushButton("Koppeln …")
        self.k_koppeln.setToolTip("Ein gefundenes Handy zum ersten Mal verbinden: den Kopplungscode "
                                  "eingeben, den die App anzeigt")
        self.k_koppeln.clicked.connect(self.koppeln)
        self.k_koppeln.setEnabled(False)
        reihe.addWidget(self.k_koppeln)
        spalte.addLayout(reihe)

        einst = QGroupBox("Einstellung (für alle gleich)")
        raster = QGridLayout(einst)
        self.aufloesung = QComboBox()
        for b_, h_ in AUFLOESUNGEN:
            self.aufloesung.addItem(f"{b_} × {h_}", (b_, h_))
        self.aufloesung.setCurrentIndex(1)
        self.bildrate = QComboBox()
        for r in BILDRATEN:
            self.bildrate.addItem(f"{r} Bilder/s", r)
        raster.addWidget(QLabel("Auflösung"), 0, 0)
        raster.addWidget(self.aufloesung, 0, 1)
        raster.addWidget(QLabel("Bildrate"), 1, 0)
        raster.addWidget(self.bildrate, 1, 1)
        self.fokus = QComboBox()
        self.fokus.addItem("messen und merken", "messen_dann_fest")
        self.fokus.addItem("gemerkten Wert nehmen", "fest")
        self.fokus.setToolTip("Für Kalibrierung mit Pose2Sim: einmal je Ort messen (Person am Platz), "
                              "danach immer den gemerkten Wert. Gemerkt wird je Handy und Ort in "
                              "<Ablage>/orte/<Ort>/fokus.json.")
        raster.addWidget(QLabel("Fokus"), 5, 0)
        raster.addWidget(self.fokus, 5, 1)
        self.ziel = QLineEdit(str(ziel))
        self.ziel.editingFinished.connect(self._orte_laden)
        self.ort = QComboBox()
        self.ort.setToolTip("Fokus, Optik und Lage der Kameras gelten je Ort. Jede Aufnahme bekommt "
                            "die letzte Lage ihres Orts als Kalibrierung für Pose2Sim.")
        self.ort.activated.connect(self._ort_gewaehlt)
        raster.addWidget(QLabel("Ort"), 3, 0)
        raster.addWidget(self.ort, 3, 1)
        self._orte_laden()
        wahl = QPushButton("…")
        wahl.clicked.connect(self._ziel_waehlen)
        raster.addWidget(QLabel("Ablage"), 2, 0)
        zeile = QHBoxLayout()
        zeile.addWidget(self.ziel)
        zeile.addWidget(wahl)
        raster.addLayout(zeile, 2, 1)
        self.name = QLineEdit()
        self.name.setPlaceholderText("leer = Datum und Uhrzeit")
        raster.addWidget(QLabel("Name"), 4, 0)
        raster.addWidget(self.name, 4, 1)
        self.belichtung = QComboBox()
        self.belichtung.addItem("messen (bis 0,9 Bilddauer)", None)
        self.belichtung.addItem("kurz, höchstens 5 ms (Kalibrieren)", 5_000_000)
        self.belichtung.addItem("sehr kurz, höchstens 2 ms", 2_000_000)
        self.belichtung.setToolTip("Für Aufnahmen mit bewegter Tafel: Bei langer Belichtung verwischen "
                                   "die Codes. Kürzer belichtet rauscht das Bild mehr (höhere ISO). "
                                   "Wirkt nur bei Handys mit der neuen App.")
        raster.addWidget(QLabel("Belichtung"), 6, 0)
        raster.addWidget(self.belichtung, 6, 1)
        self.bitrate = QComboBox()
        self.bitrate.addItem("20 Mbit/s", 20_000_000)
        self.bitrate.addItem("10 Mbit/s (halbe Dateigröße)", 10_000_000)
        raster.addWidget(QLabel("Datenrate"), 7, 0)
        raster.addWidget(self.bitrate, 7, 1)
        self.ruhe = QComboBox()
        for text, sekunden in (("nach 5 min", 300), ("nach 15 min", 900), ("nach 60 min", 3600), ("nie", 0)):
            self.ruhe.addItem(text, sekunden)
        self.ruhe.setCurrentIndex(1)
        self.ruhe.setToolTip("Handys schließen ihre Kamera, wenn so lange kein Befehl kam; das spart "
                             "Akku und Wärme. Danach „Einstellen“ drücken.")
        raster.addWidget(QLabel("Ruhe"), 8, 0)
        raster.addWidget(self.ruhe, 8, 1)
        self.vorschau_an = QCheckBox("Vorschau auch während der Aufnahme")
        self.vorschau_an.setChecked(True)
        self.vorschau_an.setToolTip(f"Etwa {VORSCHAU_JE_S} Bilder je Sekunde, klein. Zum Kalibrieren nötig, "
                                    "um die Tafel im Bild zu führen. Abschalten, wenn die Prüfung nach "
                                    "der Aufnahme Lücken im Bildtakt meldet.")
        raster.addWidget(self.vorschau_an, 9, 0, 1, 2)
        self.loeschen = QCheckBox("nach dem Einsammeln auf den Handys löschen")
        self.loeschen.setChecked(True)
        raster.addWidget(self.loeschen, 10, 0, 1, 2)
        spalte.addWidget(einst)

        reihe = QHBoxLayout()
        self.k_einstellen = QPushButton("Einstellen")
        self.k_einstellen.clicked.connect(self.einstellen)
        self.k_start = QPushButton("● Start")
        self.k_start.clicked.connect(self.starten)
        self.k_stopp = QPushButton("■ Stopp")
        self.k_stopp.clicked.connect(self.stoppen)
        for k in (self.k_einstellen, self.k_start, self.k_stopp):
            reihe.addWidget(k)
        spalte.addLayout(reihe)

        self.balken = QProgressBar()
        self.balken.setTextVisible(False)
        self.balken.setFixedHeight(8)
        self.stand = QLabel()
        self.stand.setWordWrap(True)
        self.stand.setMinimumHeight(2 * self.stand.fontMetrics().lineSpacing())
        self.stand.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        spalte.addWidget(self.balken)
        spalte.addWidget(self.stand)
        spalte.addStretch(1)

        self.protokoll = QTextEdit()
        self.protokoll.setReadOnly(True)
        schrift = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        self.protokoll.setFont(schrift)
        self._zeitspalte = QFontMetricsF(schrift).horizontalAdvance(ZEITSPALTE)
        dunkel = self.protokoll.palette().base().color().lightness() < 128
        self._farbe_fehler = QColor("#ff8a80" if dunkel else "#b00020")
        # Das Protokoll bleibt am Ende, bis jemand hochblättert; wer wieder ganz unten ist, folgt wieder.
        leiste = self.protokoll.verticalScrollBar()
        self._folgt = True
        leiste.valueChanged.connect(lambda wert: setattr(self, "_folgt", wert >= leiste.maximum() - 2))
        leiste.rangeChanged.connect(lambda _anfang, ende: self._folgt and leiste.setValue(ende))

        bilder = QWidget()
        self.raster = QGridLayout(bilder)
        self.raster.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        rechts = QSplitter(Qt.Vertical)     # Protokoll unter den Bildern: dort ist Platz für lange Zeilen
        rechts.addWidget(bilder)
        rechts.addWidget(self.protokoll)
        rechts.setSizes([420, 280])

        teiler = QSplitter()
        teiler.addWidget(links)
        teiler.addWidget(rechts)
        teiler.setSizes([600, 700])
        self.setCentralWidget(teiler)
        self.resize(1300, 820)

    def _ziel_waehlen(self) -> None:
        pfad = QFileDialog.getExistingDirectory(self, "Ablage wählen", self.ziel.text())
        if pfad:
            self.ziel.setText(pfad)
            self._orte_laden()

    # ------------------------------------------------------------------ Orte

    def _orte_laden(self, waehlen: str | None = None) -> None:
        """Füllt die Liste aus der Ablage; gewählt ist `waehlen`, sonst der zuletzt benutzte Ort."""
        ziel = Path(self.ziel.text())
        self.ort.clear()
        self.ort.addItem("(ohne Ort)", None)
        for name in orte.liste(ziel):
            self.ort.addItem(name, name)
        self.ort.addItem("neuer Ort …", NEUER_ORT)
        self.ort.setCurrentIndex(max(0, self.ort.findData(waehlen or orte.zuletzt(ziel))))

    def gewaehlter_ort(self) -> str | None:
        ort = self.ort.currentData()
        return None if ort == NEUER_ORT else ort

    def _ort_gewaehlt(self, _index: int) -> None:
        ziel = Path(self.ziel.text())
        if self.ort.currentData() != NEUER_ORT:
            orte.zuletzt_merken(ziel, self.gewaehlter_ort())
            return
        name, ok = QInputDialog.getText(self, "Neuer Ort", "Name des Orts (z. B. Buero, Raum, Garten)")
        if not ok or not name.strip():
            self._orte_laden()
            return
        uebernehmen = (ziel / fokus_ablage.DATEI).is_file() and QMessageBox.question(
            self, "Fokus übernehmen", "Den Fokus, der bisher ohne Ort gemerkt ist, für diesen Ort "
            "übernehmen?\n\nJa, wenn er an diesem Ort gemessen wurde.") == QMessageBox.Yes
        self.ort_anlegen(name, uebernehmen)

    def ort_anlegen(self, name: str, fokus_uebernehmen: bool = False) -> None:
        ziel = Path(self.ziel.text())
        try:
            name = orte.anlegen(ziel, name, fokus_uebernehmen)
        except orte.OrtFehler as f:
            self.melden(str(f), "Ort")
            self._orte_laden()
            return
        orte.zuletzt_merken(ziel, name)
        self._orte_laden(name)
        self.melden(f"Ort „{name}“ angelegt" + (", Fokus übernommen." if fokus_uebernehmen else
                    ". Fokus hier einmal „messen und merken“, dann Optik und Lage aufnehmen."), "Ort")

    # ------------------------------------------------------------------ Hilfen

    def _block(self, text: str, kopf: bool = False) -> None:
        """Hängt einen Absatz ans Protokoll. Zeilen unter einer Überschrift sind so eingerückt,
        dass umbrochener Text unter dem Text weiterläuft, nicht unter der Uhrzeit."""
        absatz, zeichen = QTextBlockFormat(), QTextCharFormat()
        if kopf:
            zeichen.setFontWeight(QFont.Bold)
        else:
            absatz.setLeftMargin(self._zeitspalte)
            absatz.setTextIndent(-self._zeitspalte)
            if "fehler" in text.lower():
                zeichen.setForeground(self._farbe_fehler)
        zeiger = QTextCursor(self.protokoll.document())
        zeiger.movePosition(QTextCursor.End)
        if self.protokoll.document().isEmpty():
            zeiger.setBlockFormat(absatz)
        else:
            zeiger.insertBlock(absatz)
        zeiger.insertText(text, zeichen)

    def abschnitt(self, titel: str, neu: bool = True) -> None:
        """Beginnt im Protokoll einen Abschnitt: Leerzeile, dann Datum, Uhrzeit und Titel.
        `neu=False`: nur, wenn der laufende Abschnitt anders heißt."""
        if not neu and titel == self._abschnitt:
            return
        if self._abschnitt is not None:
            self._block("", kopf=True)
        self._abschnitt = titel
        self._block(f"{dt.datetime.now():%d.%m.%Y %H:%M:%S} — {titel}", kopf=True)

    @Slot(str)
    def melden(self, text: str, abschnitt: str | None = None) -> None:
        """Eine Zeile ins Protokoll, mit Uhrzeit. `abschnitt`: gehört unter diese Überschrift;
        ohne Angabe in den laufenden Abschnitt."""
        if abschnitt is not None or self._abschnitt is None:
            self.abschnitt(abschnitt or "Leitstand", neu=False)
        zeit = f"  {dt.datetime.now():%H:%M:%S}  "
        for nummer, zeile in enumerate(text.splitlines() or [""]):
            self._block((zeit if nummer == 0 else " " * len(zeit)) + zeile)

    def _melde(self, text: str) -> None:
        """`melden` für Hintergrundfäden."""
        _senden(self._meldung, text)

    def _stand_senden(self, text: str, anteil: float | None = None) -> None:
        """`stand` für Hintergrundfäden (kern/ablauf.py). Fortschritt kommt je Bild und je
        Megabyte; mehr als zehnmal je Sekunde braucht das Fenster davon nicht."""
        jetzt = time.monotonic()
        if anteil is not None and jetzt - self._stand_zuletzt < 0.1:
            return
        self._stand_zuletzt = jetzt
        _senden(self._stand, text, -1.0 if anteil is None else float(anteil))

    @Slot(str, float)
    def _stand_setzen(self, text: str, anteil: float) -> None:
        self._stand_text, self._stand_anteil = text, (None if anteil < 0 else anteil)
        self._stand_zeigen()

    def _stand_zeigen(self) -> None:
        """Zeile über dem Protokoll: was läuft, wie weit, wie lange schon."""
        if self._taetig:
            was, beginn = self._taetig[0]
            text = was + (f" – {self._stand_text}" if self._stand_text else "")
            if self._stand_anteil is None:
                self.balken.setRange(0, 0)      # läuft hin und her: arbeitet, Anteil unbekannt
            else:
                self.balken.setRange(0, 1000)
                self.balken.setValue(int(1000 * min(1.0, self._stand_anteil)))
                text += f" ({100 * min(1.0, self._stand_anteil):.0f} %)"
            text += f"  ·  seit {dauer_text(time.monotonic() - beginn)}"
            if self._schliesst:
                text += "  ·  danach schließt das Fenster"
        else:
            self.balken.setRange(0, 1000)
            self.balken.setValue(0)
            if self.laeuft and self._aufnahme_seit is not None:
                text = f"● Aufnahme läuft  ·  seit {dauer_text(time.monotonic() - self._aufnahme_seit)}"
            else:
                text = "bereit"
        if text != self.stand.text():
            self.stand.setText(text)

    def _ausfuehren(self, aufgabe: _Aufgabe) -> None:
        """Startet im Pool und hält die Aufgabe fest, bis sie gemeldet hat: Ohne Verweis räumt
        Python das Signal-Objekt sonst ab, bevor es ankommt (beobachtet 14.12.2026 bei der Vorschau)."""
        self._laufende.add(aufgabe)
        aufgabe.signale.fertig.connect(lambda _e: self._laufende.discard(aufgabe))
        aufgabe.signale.fehler.connect(lambda _t: self._laufende.discard(aufgabe))
        aufgabe.setAutoDelete(False)
        self.pool.start(aufgabe)

    def _hintergrund(self, fn, *args, fertig=None, fehler=None, was: str | None = None,
                     ablauf: bool = False) -> None:
        """`was`: steht in der Standzeile, solange die Aufgabe läuft. `ablauf`: Einstellen, Start
        oder Stopp; solange lassen sich keine Kameras an- oder abwählen."""
        aufgabe = _Aufgabe(fn, *args)
        self._beschaeftigt += 1
        self._im_ablauf += ablauf
        eintrag = (was, time.monotonic()) if was else None
        if eintrag:
            self._taetig.append(eintrag)
            self._stand_text, self._stand_anteil = "", None

        def ende():
            self._beschaeftigt -= 1
            self._im_ablauf -= ablauf
            if eintrag:
                self._taetig.remove(eintrag)
                self._stand_text, self._stand_anteil = "", None
            self._knoepfe()
            self._stand_zeigen()
            if self._schliesst and self._beschaeftigt == 0:
                QTimer.singleShot(0, self.close)

        def ok(ergebnis):
            ende()
            if fertig:
                fertig(ergebnis)

        def schlecht(text):
            ende()
            (fehler or (lambda t: self.melden("Fehler: " + t.splitlines()[0])))(text)

        aufgabe.signale.fertig.connect(ok)
        aufgabe.signale.fehler.connect(schlecht)
        self._knoepfe()
        self._stand_zeigen()
        self._ausfuehren(aufgabe)

    def _knoepfe(self) -> None:
        frei = self._beschaeftigt == 0
        self.k_einstellen.setEnabled(frei and not self.laeuft)
        self.k_start.setEnabled(frei and not self.laeuft)
        self.k_stopp.setEnabled(self.laeuft)
        for zeile in range(self.tafel.rowCount()):      # Objektiv nicht mitten im Ablauf wechseln
            wahl = self.tafel.cellWidget(zeile, 1)
            if wahl is not None:
                wahl.setEnabled(frei and not self.laeuft)

    def gewaehlt(self) -> list[Kamera]:
        auswahl = []
        for zeile in range(self.tafel.rowCount()):
            feld = self.tafel.item(zeile, 0)
            if feld.checkState() == Qt.Checked:
                auswahl.append(self.kameras[feld.data(Qt.UserRole)])
        return auswahl

    def _zeile(self, schluessel: str) -> int | None:
        for zeile in range(self.tafel.rowCount()):
            if self.tafel.item(zeile, 0).data(Qt.UserRole) == schluessel:
                return zeile
        return None

    def kamera_hinzufuegen(self, k: Kamera, adresse: str) -> None:
        s = k.schluessel()
        kennung = getattr(k, "kennung", None)
        if s in self.kameras or (kennung and any(
                getattr(andere, "kennung", None) == kennung for andere in self.kameras.values())):
            return
        self.kameras[s] = k
        self._an[s] = True
        zeile = self.tafel.rowCount()
        self.tafel.insertRow(zeile)
        feld = QTableWidgetItem(k.name)
        feld.setData(Qt.UserRole, s)
        feld.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        feld.setCheckState(Qt.Checked)
        self.tafel.setItem(zeile, 0, feld)
        for spalte, text in ((1, "Handy" if k.art == "agent" else "Webcam"), (2, adresse),
                             (3, "gefunden"), (4, "")):
            self.tafel.setItem(zeile, spalte, QTableWidgetItem(text))
        wahlen = k.wahlen()
        if len(wahlen) > 1:     # vorn, hinten, Weitwinkel
            wahl = QComboBox()
            for text, kamera_id, zoom in wahlen:
                wahl.addItem(text, (kamera_id, zoom))
            wahl.activated.connect(lambda _index, s=s, wahl=wahl: self._objektiv_gewaehlt(s, wahl))
            self.tafel.setCellWidget(zeile, 1, wahl)
        bild = _Bild(k.name)
        bild.setFixedSize(320, 200)
        bild.setAlignment(Qt.AlignCenter)
        bild.setStyleSheet(BILD_AN)
        bild.setToolTip("Klick: groß zeigen, mit Hilfe für die Optik-Tafel")
        bild.geklickt.connect(lambda s=s: self.grossbild_zeigen(s))
        n = len(self.vorschauen)
        self.raster.addWidget(bild, n // 2, n % 2)
        self.vorschauen[s] = bild
        self.melden(f"{k.name} ({adresse}) hinzugefügt.", "Kameras")
        if k.art == "agent" and not k.gesichert:
            self.melden(f"{k.name} spricht noch Protokoll 1: Verbindung unverschlüsselt und ohne "
                        "Kopplung, jeder im selben WLAN kann das Handy steuern. App aktualisieren.")

    def _objektiv_gewaehlt(self, s: str, wahl: QComboBox) -> None:
        kamera_id, zoom = wahl.currentData()
        k = self.kameras[s]
        if (kamera_id, zoom) == (k.kamera_id, k.zoom):
            return
        k.waehlen(kamera_id, zoom)
        self._neu_einstellen.add(s)
        if self._an.get(s):
            self._zustand(s, "nicht eingestellt")
        self.melden(f"{k.name}: {wahl.currentText()} gewählt: vor dem Start „Einstellen“. Fokus und "
                    "Optik gelten je Objektiv.", "Kameras")

    def grossbild_zeigen(self, s: str) -> Grossbild:
        gross = self._gross.get(s)
        if gross is None:
            def rechnen(fn, wert, fertig):
                aufgabe = _Aufgabe(fn, wert)
                aufgabe.signale.fertig.connect(fertig)
                aufgabe.signale.fehler.connect(lambda _t: fertig(None))
                self._ausfuehren(aufgabe)

            gross = self._gross[s] = Grossbild(self.kameras[s].name, rechnen, self)
        gross.show()
        gross.raise_()
        return gross

    def _zustand(self, s: str, text: str) -> None:
        zeile = self._zeile(s)
        if zeile is not None:
            self.tafel.item(zeile, 3).setText(text)

    def _haken_geaendert(self, feld: QTableWidgetItem) -> None:
        """Haken weg: Die Kamera ist aus. Kein Bild, keine Anfragen; eine Webcam wird freigegeben,
        ein Handy schließt seine Kamera (Befehl `ruhe`). Mit der alten App (Protokoll 1) bleibt die
        Kamera im Handy offen: Dort gibt es den Befehl nicht."""
        s = feld.data(Qt.UserRole)
        if feld.column() != 0 or s not in self.kameras:
            return
        an = feld.checkState() == Qt.Checked
        if an == self._an[s]:
            return
        k, bild = self.kameras[s], self.vorschauen[s]
        if self.laeuft or self._im_ablauf:
            # die laufende Sitzung hält diese Kamera; ausgeschaltet nähme sie nichts mehr auf
            self.tafel.blockSignals(True)
            feld.setCheckState(Qt.Checked if self._an[s] else Qt.Unchecked)
            self.tafel.blockSignals(False)
            self.melden("Kameras lassen sich erst nach der Aufnahme an- oder abwählen."
                        if self.laeuft else "Kameras lassen sich gleich wieder an- oder abwählen.")
            return
        self._an[s] = an
        bild.clear()
        if not an:
            self._zustand_vorher[s] = self.tafel.item(self._zeile(s), 3).text()
            bild.setText(f"{k.name}\naus")
            bild.setStyleSheet(BILD_AUS)
            self._zustand(s, "aus")
            if k.art == "webcam":
                self._neu_einstellen.add(s)
                self._hintergrund(k.schliessen, was=f"{k.name} ausschalten")
                self.melden(f"{k.name} ausgeschaltet, Kamera freigegeben.", "Kameras")
            elif k.gesichert:
                self._neu_einstellen.add(s)
                self._hintergrund(k.ruhe, was=f"{k.name} in die Ruhe schicken",
                                  fehler=lambda t, k=k: self.melden(f"{k.name}: Ruhe: {t.splitlines()[0]}"))
                self.melden(f"{k.name} abgewählt: Das Handy schließt seine Kamera.", "Kameras")
            else:
                self.melden(f"{k.name} abgewählt: kein Bild, keine Anfragen mehr. Die Kamera im Handy "
                            "bleibt in der App offen (alte App).", "Kameras")
        else:
            bild.setText(k.name)
            bild.setStyleSheet(BILD_AN)
            neu = s in self._neu_einstellen
            self._zustand(s, "nicht eingestellt" if neu else self._zustand_vorher.get(s, "gefunden"))
            self.melden(f"{k.name} wieder dabei" + (": vor dem Start „Einstellen“." if neu else "."),
                        "Kameras")

    # ------------------------------------------------------------------ Kameras finden

    def webcams_suchen(self) -> None:
        arbeit = Path(self.ziel.text()) / ".arbeit"

        def fertig(funde):
            neu = [(index, name) for index, name in funde if f"webcam:{index}" not in self.kameras]
            for index, name in neu:
                self.kamera_hinzufuegen(WebcamKamera.opencv(index, name, arbeit), f"/dev/video{index}"
                                        if sys.platform.startswith("linux") else f"Index {index}")
            if not neu:
                self.melden("Keine weitere Webcam gefunden." if funde else "Keine Webcam gefunden.",
                            "Kameras")

        # unter Windows wird jede Nummer probiert; das kann dauern
        self._hintergrund(webcams_finden, fertig=fertig, was="Webcams suchen")

    @Slot(object)
    def _fund_aufnehmen(self, fund) -> None:
        if fund.kennung:
            for s, k in self.kameras.items():
                if getattr(k, "kennung", None) != fund.kennung:
                    continue
                if (k.agent.host, k.agent.port) != (fund.host, fund.port):
                    # Dasselbe Handy unter neuer Adresse (WLAN neu verbunden). Das Zertifikat wird
                    # beim nächsten Kontakt wieder verlangt; eine falsche Ankündigung bekäme nichts.
                    alt = k.adresse()
                    k.adresse_aendern(fund.host, fund.port, fund.udp_port)
                    zeile = self._zeile(s)
                    if zeile is not None:
                        self.tafel.item(zeile, 2).setText(k.adresse())
                    self.melden(f"{k.name}: neue Adresse {k.adresse()} (vorher {alt}).", "Kameras")
                return
            if fund.kennung in self._ungekoppelt:
                name = self._ungekoppelt[fund.kennung][0]
                self._ungekoppelt[fund.kennung] = (name, fund.host, fund.port, fund.udp_port)
                return
        if f"agent:{fund.host}:{fund.port}" in self.kameras:
            return
        nummer = int(fund.protokoll) if fund.protokoll and fund.protokoll.isdigit() else None
        if nummer is not None and nummer not in protokoll.UNTERSTUETZT:
            self.melden(f"{fund.name}: Protokoll {fund.protokoll}, der Leitstand kann "
                        f"{' und '.join(map(str, protokoll.UNTERSTUETZT))}", "Kameras")
            return
        self._agent_verbinden(fund.host, fund.port, fund.udp_port, nummer=nummer)

    def adresse_eingeben(self) -> None:
        text, ok = QInputDialog.getText(self, "Handy hinzufügen", "IP:Port (wie in der App angezeigt)",
                                        text=f"192.168.0.10:{protokoll.HTTP_PORT}")
        if not ok or not text.strip():
            return
        host, _, port = text.strip().rpartition(":")
        if not host:
            host, port = port, str(protokoll.HTTP_PORT)
        if not port.isdigit():
            self.melden(f"Ungültige Adresse: {text}", "Kameras")
            return
        self._agent_verbinden(host, int(port), None, gleich_koppeln=True)

    def _agent_verbinden(self, host: str, port: int, udp_port: int | None, code: str | None = None,
                         nummer: int | None = None, gleich_koppeln: bool = False) -> None:
        """`gleich_koppeln`: Fehlt die Kopplung, sofort nach dem Code fragen (Adresse von Hand).
        Bei Funden aus dem Netz nicht: Ein Dialog soll nicht ungefragt aufgehen, etwa mitten in
        einer Aufnahme; dafür gibt es den Knopf „Koppeln …“."""
        if (host, port) in self._verbindet:
            return
        self._verbindet.add((host, port))

        def verbinden():
            try:
                return AgentKamera(host, port, udp_port=udp_port, code=code, nummer=nummer)
            except KopplungNoetig as noetig:
                return noetig

        def fertig(k):
            self._verbindet.discard((host, port))
            if isinstance(k, KopplungNoetig):
                self._ungekoppelt[k.kennung] = (k.name, host, port, udp_port)
                self._koppeln_knopf()
                self.melden(f"{host}:{port}: {k} („Koppeln …“).", "Kameras")
                if gleich_koppeln:
                    self.koppeln()
                return
            self._ungekoppelt.pop(getattr(k, "kennung", None), None)
            self._koppeln_knopf()
            self.kamera_hinzufuegen(k, f"{host}:{port}")

        def fehler(text):
            self._verbindet.discard((host, port))
            self.melden(f"{host}:{port}: {text.splitlines()[0]}", "Kameras")

        self._hintergrund(verbinden, fertig=fertig, fehler=fehler, was=f"Verbinden mit {host}:{port}")

    def _koppeln_knopf(self) -> None:
        anzahl = len(self._ungekoppelt)
        self.k_koppeln.setEnabled(anzahl > 0)
        self.k_koppeln.setText(f"Koppeln … ({anzahl})" if anzahl else "Koppeln …")

    def code_erfragen(self, name: str) -> str | None:
        text, ok = QInputDialog.getText(
            self, "Koppeln", f"Kopplungscode von {name}\n(steht in der App auf dem Handy, 16 Zeichen):")
        if not ok or not text.strip():
            return None
        try:
            return protokoll.code_normal(text)
        except protokoll.ProtokollFehler as f:
            self.melden(f"{name}: {f}.", "Kameras")
            return None

    def koppeln(self) -> None:
        """Fragt für jedes gefundene, noch nicht gekoppelte Handy nach dem Code und verbindet."""
        for _kennung, (name, host, port, udp_port) in list(self._ungekoppelt.items()):
            code = self.code_erfragen(name)
            if code:
                self._agent_verbinden(host, port, udp_port, code=code)

    # ------------------------------------------------------------------ Ablauf

    def _einstellung(self) -> Einstellung:
        b, h = self.aufloesung.currentData()
        rate = self.bildrate.currentData()
        return Einstellung(breite=b, hoehe=h, bildrate=rate, bitrate=self.bitrate.currentData(),
                           fokus=self.fokus.currentData(),
                           belichtung_max_ns=self.belichtung.currentData(),
                           vorschau_breite=VORSCHAU_BREITE,
                           vorschau_aufnahme_jedes=max(1, round(rate / VORSCHAU_JE_S))
                           if self.vorschau_an.isChecked() else 0,
                           ruhe_nach_s=self.ruhe.currentData())

    def einstellen(self) -> None:
        kameras = self.gewaehlt()
        if not kameras:
            self.melden("Keine Kamera gewählt.", "Einstellen")
            return
        sitzung = Sitzung(Path(self.ziel.text()), kameras, ort=self.gewaehlter_ort())
        e = self._einstellung()
        self.abschnitt("Einstellen")
        self.melden(f"{e.breite}×{e.hoehe}, {e.bildrate} Bilder/s"
                    + (f", Ort „{sitzung.ort}“ …" if sitzung.ort else ", ohne Ort …"))

        def fertig(ergebnis):
            self._eingestellt_fuer = sitzung.ort
            for k in kameras:
                r = ergebnis[k.schluessel()]
                if isinstance(r, Exception):
                    self._zustand(k.schluessel(), "Fehler")
                    self.melden(f"{k.name}: Fehler: {r}")
                else:
                    self._neu_einstellen.discard(k.schluessel())
                    self._zustand(k.schluessel(), f"eingestellt, {r.get('bildrate')} Bilder/s")
                    self.melden(f"{k.name}: {einstellung_text(r)}")

        def reste_dann_einstellen(e):
            self._stand_senden("Reste früherer Aufnahmen auf den Geräten prüfen")
            sitzung.reste_abraeumen(melden=self._melde)
            return sitzung.einstellen(e, melden=self._melde, stand=self._stand_senden)

        self._hintergrund(reste_dann_einstellen, e, fertig=fertig, was="Einstellen", ablauf=True)

    def starten(self) -> None:
        kameras = self.gewaehlt()
        if not kameras:
            self.melden("Keine Kamera gewählt.", "Aufnahme")
            return
        if self._eingestellt_fuer is not False and self._eingestellt_fuer != self.gewaehlter_ort():
            # sonst nähme das Handy mit dem Fokus des vorigen Orts auf
            self.melden("Der Ort ist seit dem Einstellen gewechselt: erst „Einstellen“, dann Start.",
                        "Aufnahme")
            return
        aus_gewesen = [k.name for k in kameras if k.schluessel() in self._neu_einstellen]
        if aus_gewesen:
            self.melden(f"{', '.join(aus_gewesen)} war ausgeschaltet: erst „Einstellen“, dann Start.",
                        "Aufnahme")
            return
        ziel = Path(self.ziel.text())
        ziel.mkdir(parents=True, exist_ok=True)
        self.sitzung = Sitzung(ziel, kameras, ort=self.gewaehlter_ort())
        self.sitzung.einstellung = self._einstellung()
        if self.sitzung.einstellung.fokus == "fest":  # für aufnahme.json: welche Werte vorgegeben waren
            self.sitzung.einstellung.fokus_werte = fokus_ablage.werte(self.sitzung.platz)
        name = self.name.text().strip()
        aufnahme_id = f"{neue_aufnahme_id()}_{name}" if name else neue_aufnahme_id()
        try:
            protokoll.aufnahme_id_pruefen(aufnahme_id)
        except protokoll.ProtokollFehler:
            self.melden("Name: nur Buchstaben A–Z, Ziffern, _ und - (keine Umlaute, keine Leerzeichen).",
                        "Aufnahme")
            return
        sitzung = self.sitzung

        def fertig(aufnahme_id):
            self.laeuft = True
            self._aufnahme_seit = time.monotonic()
            self._knoepfe()
            for k in kameras:
                self._zustand(k.schluessel(), "Aufnahme")
            self.melden(f"Aufnahme läuft (Start in 2 s), {len(kameras)} "
                        + ("Kamera." if len(kameras) == 1 else "Kameras."))

        self.abschnitt(f"Aufnahme {aufnahme_id}")
        self.melden("Uhren abgleichen, Start …")
        self._hintergrund(lambda: sitzung.starten(aufnahme_id, stand=self._stand_senden),
                          fertig=fertig, was="Start", ablauf=True)

    def stoppen(self) -> None:
        if not self.laeuft:
            return
        sitzung = self.sitzung
        loeschen = self.loeschen.isChecked()
        self.laeuft = False

        self._aufnahme_seit = None
        for k in sitzung.kameras:
            self._zustand(k.schluessel(), "einsammeln")

        def ablauf():
            # Ein Handy antwortet erst, wenn sein Video abgeschlossen ist; je länger die Aufnahme,
            # desto länger (*ungemessen*)
            self._stand_senden("Stopp: die Kameras schließen ihr Video ab")
            ergebnis = sitzung.stoppen()
            for s, r in ergebnis.items():
                if isinstance(r, Exception):
                    self._melde(f"{s}: Stopp: Fehler: {r}")
            return sitzung.einsammeln(auf_geraet_loeschen=loeschen, melden=self._melde,
                                      stand=self._stand_senden)

        def fertig(bericht):
            for k in sitzung.kameras:
                self._zustand(k.schluessel(), "eingestellt")
            ordner = sitzung.ziel / bericht["aufnahme_id"]
            z = bericht.get("zuschnitt", {})
            if "fehler" in z:
                self.melden(f"Fertig, aber ohne Zuschnitt ({z['fehler']}): {ordner}")
            else:
                self.melden(f"Fertig: {ordner} — {z.get('bilder')} Bilder je Kamera, "
                            f"Rest höchstens {max(z.get('rest_max_ms', {0: 0}).values())} ms")

        self.abschnitt(f"Aufnahme {sitzung.aufnahme_id}", neu=False)
        self.melden("Stopp, einsammeln …")
        self._hintergrund(ablauf, fertig=fertig, was="Einsammeln", ablauf=True)

    # ------------------------------------------------------------------ Vorschau

    def _vorschau_holen(self) -> None:
        for k in self.gewaehlt():
            s = k.schluessel()
            if self.laeuft and not k.vorschau_in_aufnahme():
                continue
            if s in self._neu_einstellen:       # Kamera zu (aus, Ruhe) oder anderes Objektiv gewählt
                continue
            if s in self._vorschau_unterwegs:  # langsames Handy: nicht stapeln
                continue
            self._vorschau_unterwegs.add(s)
            aufgabe = _Aufgabe(k.vorschau_jpeg)
            aufgabe.signale.fertig.connect(lambda daten, s=s: self._vorschau_zeigen(s, daten))
            aufgabe.signale.fehler.connect(lambda _t, s=s: self._vorschau_unterwegs.discard(s))
            self._ausfuehren(aufgabe)

    def _vorschau_zeigen(self, s: str, daten: bytes | None) -> None:
        self._vorschau_unterwegs.discard(s)
        if not daten or s not in self.vorschauen or not self._an.get(s):   # aus: kein Bild
            return
        bild = QPixmap()
        if bild.loadFromData(daten):
            ziel = self.vorschauen[s]
            ziel.setPixmap(bild.scaled(ziel.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        gross = self._gross.get(s)
        if gross is not None and gross.isVisible():
            gross.zeigen(daten)

    # ------------------------------------------------------------------ Akku, Wärme, Ruhe

    def _zustand_holen(self) -> None:
        for s, k in self.kameras.items():
            if k.art != "agent" or not self._an.get(s) or s in self._zustand_unterwegs:
                continue
            self._zustand_unterwegs.add(s)
            aufgabe = _Aufgabe(k.zustand)
            aufgabe.signale.fertig.connect(lambda z, s=s: self._zustand_zeigen(s, z))
            aufgabe.signale.fehler.connect(lambda _t, s=s: self._zustand_zeigen(s, None))
            self._ausfuehren(aufgabe)

    def _zustand_zeigen(self, s: str, z: dict | None) -> None:
        self._zustand_unterwegs.discard(s)
        zeile = self._zeile(s)
        if zeile is None:
            return
        if z is None:
            self.tafel.item(zeile, 4).setText("nicht erreichbar")
            return
        k = self.kameras[s]
        teile = [f"{z['akku']:.0%}"] if isinstance(z.get("akku"), (int, float)) else []
        if isinstance(z.get("akku_temperatur_c"), (int, float)):
            teile.append(f"{z['akku_temperatur_c']:.0f} °C")
        waerme = z.get("waerme") or 0
        if waerme >= HITZE:
            teile.append("heiß")
            if s not in self._hitze_gemeldet:
                self._hitze_gemeldet.add(s)
                self.melden(f"{k.name}: Das Handy meldet Hitze (Stufe {waerme}). Es kann die Bildrate "
                            "drosseln; abkühlen lassen, aus der Sonne, Hülle ab.")
        else:
            self._hitze_gemeldet.discard(s)
        self.tafel.item(zeile, 4).setText(", ".join(teile))
        if self.laeuft or self._im_ablauf or not self._an.get(s) or s in self._neu_einstellen:
            return
        if z["zustand"] in ("ruhe", "bereit") and self.tafel.item(zeile, 3).text().startswith("eingestellt"):
            # Das Handy hat seine Kamera geschlossen (Ruhe) oder die App ist neu gestartet
            self._neu_einstellen.add(s)
            self._zustand(s, "Ruhe" if z["zustand"] == "ruhe" else "nicht eingestellt")
            self.melden(f"{k.name}: " + ("in der Ruhe, Kamera geschlossen" if z["zustand"] == "ruhe"
                                         else "nicht mehr eingestellt (App neu gestartet?)")
                        + ": vor dem Start „Einstellen“.", "Kameras")

    # ------------------------------------------------------------------ Ende

    def closeEvent(self, ereignis) -> None:
        if self.laeuft and QMessageBox.question(
                self, "Aufnahme läuft", "Eine Aufnahme läuft. Trotzdem beenden?") != QMessageBox.Yes:
            ereignis.ignore()
            return
        if self._beschaeftigt:
            # Am 18.12.2026 wurde das Fenster während des Zuschnitts geschlossen; die Aufnahme blieb
            # ohne aufnahme.json und ohne Zuschnitt liegen. Darum zu Ende arbeiten, dann schließen.
            was = ", ".join(w for w, _ in self._taetig) or "eine Aufgabe"
            if not self._schliesst:
                self._schliesst = True
                self.melden(f"Es läuft noch: {was}. Das Fenster schließt, sobald das fertig ist.")
                self._stand_zeigen()
                ereignis.ignore()
                return
            # Die Aufgabe läuft auch ohne Fenster zu Ende, das Programm endet erst danach (Probe
            # 18.12.2026 ohne Bildschirm, Aufgabe von 7 s: Ergebnis geschrieben, Ende nach 7,6 s).
            if QMessageBox.question(
                    self, "Noch nicht fertig", f"Es läuft noch: {was}.\n\nDas Fenster jetzt schon "
                    "schließen? Die Arbeit läuft ohne Fenster zu Ende, Meldungen sind dann nicht "
                    "mehr zu sehen. Das Programm endet erst, wenn sie fertig ist.") != QMessageBox.Yes:
                ereignis.ignore()
                return
        self.takt.stop()
        self.uhr.stop()
        self.puls.stop()
        for gross in self._gross.values():
            gross.close()
        if self.suche:
            self.suche.beenden()
        if not self._beschaeftigt:      # sonst arbeitet der Hintergrund noch mit den Kameras
            for k in self.kameras.values():
                k.schliessen()
            self.pool.waitForDone(3000)
        super().closeEvent(ereignis)


def main() -> None:
    app = QApplication(sys.argv)
    fenster = Fenster()
    fenster.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
