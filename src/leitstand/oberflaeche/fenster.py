"""Leitstand-Fenster (PySide6): Kameras wählen, einstellen, Vorschau, Start/Stopp, Einsammeln.

Alles, was warten kann (Netz, Kamera öffnen, Einsammeln), läuft im Hintergrund; das Fenster
bekommt die Ergebnisse über Signale.
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QObject, QRunnable, QStandardPaths, Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..kern import fokus as fokus_ablage
from ..kern import orte, protokoll
from ..kern.ablauf import Sitzung, neue_aufnahme_id
from ..kern.geraete import AgentKamera, Einstellung, Kamera
from ..kern.webcam import WebcamKamera, webcams_finden

AUFLOESUNGEN = [(1920, 1080), (1280, 720), (640, 480)]
BILDRATEN = [30, 60]
NEUER_ORT = "\0neu"     # Eintrag „neuer Ort …“ in der Liste der Orte; kein gültiger Name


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
            self.signale.fehler.emit(f"{f}\n{traceback.format_exc(limit=3)}")
        else:
            self.signale.fertig.emit(ergebnis)


class Fenster(QMainWindow):
    _gefunden = Signal(object)    # aus dem Faden der mDNS-Suche
    _meldung = Signal(str)        # aus Hintergrundaufgaben

    def __init__(self, ziel: Path | None = None, suchen: bool = True):
        super().__init__()
        self.setWindowTitle("Leitstand – multicam-recorder")
        self.pool = QThreadPool.globalInstance()
        self.kameras: dict[str, Kamera] = {}
        self.vorschauen: dict[str, QLabel] = {}
        self._vorschau_unterwegs: set[str] = set()
        self._laufende: set[_Aufgabe] = set()
        self.laeuft = False
        self._beschaeftigt = 0
        self._eingestellt_fuer: str | None | bool = False   # Ort beim letzten Einstellen; False = noch nie
        standard = Path(QStandardPaths.writableLocation(QStandardPaths.MoviesLocation)
                        or Path.home()) / "multicam-recorder"
        self._bauen(ziel or standard)
        self._gefunden.connect(self._fund_aufnehmen)
        self._meldung.connect(self.melden)
        self.suche = None
        if suchen:
            try:
                from ..kern.suche import Suche
                self.suche = Suche(lambda fund: self._gefunden.emit(fund))
                self.melden("Suche nach Handys im Netz läuft (mDNS).")
            except Exception as f:  # noqa: BLE001
                self.melden(f"mDNS-Suche nicht möglich: {f}. Handys über „Adresse …“ hinzufügen.")
        self.takt = QTimer(self)
        self.takt.timeout.connect(self._vorschau_holen)
        self.takt.start(1000)
        self._knoepfe()

    # ------------------------------------------------------------------ Aufbau

    def _bauen(self, ziel: Path) -> None:
        links = QWidget()
        spalte = QVBoxLayout(links)

        self.tafel = QTableWidget(0, 4)
        self.tafel.setHorizontalHeaderLabels(["Kamera", "Art", "Adresse", "Zustand"])
        self.tafel.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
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
        self.loeschen = QCheckBox("nach dem Einsammeln auf den Handys löschen")
        self.loeschen.setChecked(True)
        raster.addWidget(self.loeschen, 6, 0, 1, 2)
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

        self.protokoll = QPlainTextEdit()
        self.protokoll.setReadOnly(True)
        spalte.addWidget(self.protokoll, 1)

        rechts = QWidget()
        self.raster = QGridLayout(rechts)
        self.raster.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        teiler = QSplitter()
        teiler.addWidget(links)
        teiler.addWidget(rechts)
        teiler.setSizes([420, 700])
        self.setCentralWidget(teiler)
        self.resize(1150, 700)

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
            self.melden(str(f))
            self._orte_laden()
            return
        orte.zuletzt_merken(ziel, name)
        self._orte_laden(name)
        self.melden(f"Ort „{name}“ angelegt" + (", Fokus übernommen." if fokus_uebernehmen else
                    ". Fokus hier einmal „messen und merken“, dann Optik und Lage aufnehmen."))

    # ------------------------------------------------------------------ Hilfen

    @Slot(str)
    def melden(self, text: str) -> None:
        self.protokoll.appendPlainText(text)

    def _ausfuehren(self, aufgabe: _Aufgabe) -> None:
        """Startet im Pool und hält die Aufgabe fest, bis sie gemeldet hat: Ohne Verweis räumt
        Python das Signal-Objekt sonst ab, bevor es ankommt (beobachtet 14.12.2026 bei der Vorschau)."""
        self._laufende.add(aufgabe)
        aufgabe.signale.fertig.connect(lambda _e: self._laufende.discard(aufgabe))
        aufgabe.signale.fehler.connect(lambda _t: self._laufende.discard(aufgabe))
        aufgabe.setAutoDelete(False)
        self.pool.start(aufgabe)

    def _hintergrund(self, fn, *args, fertig=None, fehler=None) -> None:
        aufgabe = _Aufgabe(fn, *args)
        self._beschaeftigt += 1

        def ende():
            self._beschaeftigt -= 1
            self._knoepfe()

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
        self._ausfuehren(aufgabe)

    def _knoepfe(self) -> None:
        frei = self._beschaeftigt == 0
        self.k_einstellen.setEnabled(frei and not self.laeuft)
        self.k_start.setEnabled(frei and not self.laeuft)
        self.k_stopp.setEnabled(self.laeuft)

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
        if s in self.kameras:
            return
        self.kameras[s] = k
        zeile = self.tafel.rowCount()
        self.tafel.insertRow(zeile)
        feld = QTableWidgetItem(k.name)
        feld.setData(Qt.UserRole, s)
        feld.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        feld.setCheckState(Qt.Checked)
        self.tafel.setItem(zeile, 0, feld)
        for spalte, text in ((1, "Handy" if k.art == "agent" else "Webcam"), (2, adresse),
                             (3, "gefunden")):
            self.tafel.setItem(zeile, spalte, QTableWidgetItem(text))
        bild = QLabel(k.name)
        bild.setFixedSize(320, 200)
        bild.setAlignment(Qt.AlignCenter)
        bild.setStyleSheet("background:#222;color:#ccc")
        n = len(self.vorschauen)
        self.raster.addWidget(bild, n // 2, n % 2)
        self.vorschauen[s] = bild
        self.melden(f"{k.name} ({adresse}) hinzugefügt.")

    def _zustand(self, s: str, text: str) -> None:
        zeile = self._zeile(s)
        if zeile is not None:
            self.tafel.item(zeile, 3).setText(text)

    # ------------------------------------------------------------------ Kameras finden

    def webcams_suchen(self) -> None:
        arbeit = Path(self.ziel.text()) / ".arbeit"
        for index, name in webcams_finden():
            if f"webcam:{index}" not in self.kameras:
                self.kamera_hinzufuegen(WebcamKamera.opencv(index, name, arbeit), f"/dev/video{index}"
                                        if sys.platform.startswith("linux") else f"Index {index}")

    @Slot(object)
    def _fund_aufnehmen(self, fund) -> None:
        if f"agent:{fund.host}:{fund.port}" in self.kameras:
            return
        if fund.protokoll not in (None, str(protokoll.PROTOKOLL)):
            self.melden(f"{fund.name}: Protokoll {fund.protokoll}, erwartet {protokoll.PROTOKOLL}")
            return
        self._agent_verbinden(fund.host, fund.port, fund.udp_port)

    def adresse_eingeben(self) -> None:
        text, ok = QInputDialog.getText(self, "Handy hinzufügen", "IP:Port (wie in der App angezeigt)",
                                        text=f"192.168.0.10:{protokoll.HTTP_PORT}")
        if not ok or not text.strip():
            return
        host, _, port = text.strip().rpartition(":")
        if not host:
            host, port = port, str(protokoll.HTTP_PORT)
        if not port.isdigit():
            self.melden(f"Ungültige Adresse: {text}")
            return
        self._agent_verbinden(host, int(port), None)

    def _agent_verbinden(self, host: str, port: int, udp_port: int | None) -> None:
        self._hintergrund(lambda: AgentKamera(host, port, udp_port=udp_port),
                          fertig=lambda k: self.kamera_hinzufuegen(k, f"{host}:{port}"),
                          fehler=lambda t: self.melden(f"{host}:{port}: {t.splitlines()[0]}"))

    # ------------------------------------------------------------------ Ablauf

    def _einstellung(self) -> Einstellung:
        b, h = self.aufloesung.currentData()
        return Einstellung(breite=b, hoehe=h, bildrate=self.bildrate.currentData(),
                           fokus=self.fokus.currentData())

    def einstellen(self) -> None:
        kameras = self.gewaehlt()
        if not kameras:
            self.melden("Keine Kamera gewählt.")
            return
        sitzung = Sitzung(Path(self.ziel.text()), kameras, ort=self.gewaehlter_ort())
        e = self._einstellung()
        self.melden(f"Einstellen: {e.breite}×{e.hoehe}, {e.bildrate} Bilder/s"
                    + (f", Ort „{sitzung.ort}“ …" if sitzung.ort else ", ohne Ort …"))

        def fertig(ergebnis):
            self._eingestellt_fuer = sitzung.ort
            for k in kameras:
                r = ergebnis[k.schluessel()]
                if isinstance(r, Exception):
                    self._zustand(k.schluessel(), "Fehler")
                    self.melden(f"{k.name}: {r}")
                else:
                    self._zustand(k.schluessel(), f"eingestellt, {r.get('bildrate')} Bilder/s")
                    self.melden(f"{k.name}: {r}")

        def reste_dann_einstellen(e):
            sitzung.reste_abraeumen(melden=lambda t: self._meldung.emit(t))
            return sitzung.einstellen(e, melden=lambda t: self._meldung.emit(t))

        self._hintergrund(reste_dann_einstellen, e, fertig=fertig)

    def starten(self) -> None:
        kameras = self.gewaehlt()
        if not kameras:
            self.melden("Keine Kamera gewählt.")
            return
        if self._eingestellt_fuer is not False and self._eingestellt_fuer != self.gewaehlter_ort():
            # sonst nähme das Handy mit dem Fokus des vorigen Orts auf
            self.melden("Der Ort ist seit dem Einstellen gewechselt: erst „Einstellen“, dann Start.")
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
            self.melden("Name: nur Buchstaben A–Z, Ziffern, _ und - (keine Umlaute, keine Leerzeichen).")
            return

        def fertig(aufnahme_id):
            self.laeuft = True
            self._knoepfe()
            for k in kameras:
                self._zustand(k.schluessel(), "Aufnahme")
            self.melden(f"Aufnahme {aufnahme_id} läuft (Start in 2 s).")

        self.melden("Uhren abgleichen, Start …")
        self._hintergrund(self.sitzung.starten, aufnahme_id, fertig=fertig)

    def stoppen(self) -> None:
        if not self.laeuft:
            return
        sitzung = self.sitzung
        loeschen = self.loeschen.isChecked()
        self.laeuft = False

        def ablauf():
            ergebnis = sitzung.stoppen()
            for s, r in ergebnis.items():
                if isinstance(r, Exception):
                    self._meldung.emit(f"{s}: Stopp: {r}")
            return sitzung.einsammeln(auf_geraet_loeschen=loeschen,
                                      melden=lambda t: self._meldung.emit(t))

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

        self.melden("Stopp, einsammeln …")
        self._hintergrund(ablauf, fertig=fertig)

    # ------------------------------------------------------------------ Vorschau

    def _vorschau_holen(self) -> None:
        if self.laeuft:
            return
        for s in [k.schluessel() for k in self.gewaehlt()]:
            if s in self._vorschau_unterwegs:  # langsames Handy: nicht stapeln
                continue
            self._vorschau_unterwegs.add(s)
            aufgabe = _Aufgabe(self.kameras[s].vorschau_jpeg)
            aufgabe.signale.fertig.connect(lambda daten, s=s: self._vorschau_zeigen(s, daten))
            aufgabe.signale.fehler.connect(lambda _t, s=s: self._vorschau_unterwegs.discard(s))
            self._ausfuehren(aufgabe)

    def _vorschau_zeigen(self, s: str, daten: bytes | None) -> None:
        self._vorschau_unterwegs.discard(s)
        if not daten or s not in self.vorschauen:
            return
        bild = QPixmap()
        if bild.loadFromData(daten):
            ziel = self.vorschauen[s]
            ziel.setPixmap(bild.scaled(ziel.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    # ------------------------------------------------------------------ Ende

    def closeEvent(self, ereignis) -> None:
        if self.laeuft and QMessageBox.question(
                self, "Aufnahme läuft", "Eine Aufnahme läuft. Trotzdem beenden?") != QMessageBox.Yes:
            ereignis.ignore()
            return
        self.takt.stop()
        if self.suche:
            self.suche.beenden()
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
