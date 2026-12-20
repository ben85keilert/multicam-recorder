"""Großes Vorschaubild einer Kamera, auch während der Aufnahme, mit Hilfe für die Optik-Tafel.

Gedacht für die Kalibrierung: Wer mit der Tafel vor der Kamera steht, sieht am Bildschirm, wo
die Tafel im Bild liegt und welche Teile der Bildfläche noch fehlen.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap, QTransform
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from ..kern import kalibrierhilfe


class Grossbild(QWidget):
    def __init__(self, name: str, rechnen, eltern: QWidget | None = None):
        """`rechnen(fn, wert, fertig)`: lässt `fn(wert)` im Hintergrund laufen und ruft `fertig`
        mit dem Ergebnis im Faden des Fensters."""
        super().__init__(eltern, Qt.Window)
        self.setWindowTitle(f"{name} – Vorschau")
        self._rechnen = rechnen
        self._rechnet = False
        self._daten: bytes | None = None
        self.abdeckung = kalibrierhilfe.Abdeckung()
        self.sicht: kalibrierhilfe.Sicht | None = None

        self.bild = QLabel("noch kein Bild")
        self.bild.setAlignment(Qt.AlignCenter)
        self.bild.setMinimumSize(480, 270)
        self.bild.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.bild.setStyleSheet("background:#111;color:#888")
        self.hilfe = QCheckBox("Optik-Tafel zeigen und Abdeckung zählen")
        self.hilfe.setChecked(True)
        self.spiegeln = QCheckBox("spiegeln")
        self.spiegeln.setToolTip("Wie im Spiegel: Die Tafel wandert im Bild in die Richtung, in die "
                                 "man sie bewegt. Für Kameras, die auf einen selbst gerichtet sind.")
        self.spiegeln.setChecked(True)
        neu = QPushButton("Abdeckung von vorn")
        neu.clicked.connect(self.zuruecksetzen)
        self.text = QLabel()
        schrift = self.text.font()
        schrift.setPointSizeF(schrift.pointSizeF() * 1.6)   # aus zwei, drei Metern lesbar
        self.text.setFont(schrift)
        self.text.setWordWrap(True)

        leiste = QHBoxLayout()
        for w in (self.hilfe, self.spiegeln, neu):
            leiste.addWidget(w)
        leiste.addStretch(1)
        spalte = QVBoxLayout(self)
        spalte.addWidget(self.bild, 1)
        spalte.addWidget(self.text)
        spalte.addLayout(leiste)
        self.resize(1000, 680)
        self.hilfe.toggled.connect(lambda _an: self._malen())
        self.spiegeln.toggled.connect(lambda _an: self._malen())

    def zuruecksetzen(self) -> None:
        self.abdeckung = kalibrierhilfe.Abdeckung()
        self._malen()

    def zeigen(self, jpeg: bytes) -> None:
        """Neues Vorschaubild. Das Erkennen der Tafel läuft im Hintergrund, eines nach dem anderen;
        ein Bild, das währenddessen kommt, fällt aus (Bild und Ecken sollen zusammenpassen)."""
        self._daten = jpeg
        if self.hilfe.isChecked() and not self._rechnet:
            self._rechnet = True
            self._rechnen(kalibrierhilfe.sicht, jpeg, self._erkannt)
        elif not self.hilfe.isChecked():
            self._malen()

    def _erkannt(self, sicht) -> None:
        self._rechnet = False
        self.sicht = sicht              # None: Erkennen gescheitert, dann wenigstens das Bild zeigen
        if sicht is not None:
            self.abdeckung.aufnehmen(sicht)
        self._malen()

    def _malen(self) -> None:
        if self.hilfe.isChecked() and self.sicht is not None:
            feld = kalibrierhilfe.zeichnen(self.sicht, self.abdeckung.raster, self.spiegeln.isChecked())
            h, b = feld.shape[:2]
            bild = QPixmap.fromImage(QImage(feld.data, b, h, 3 * b, QImage.Format_BGR888).copy())
            self.text.setText(self.abdeckung.text(self.sicht))
        else:
            bild = QPixmap()
            if not self._daten or not bild.loadFromData(self._daten):
                return
            if self.spiegeln.isChecked():
                bild = bild.transformed(QTransform().scale(-1, 1))
            self.text.setText("Tafel-Erkennung gescheitert: nur das Bild" if self.hilfe.isChecked() else "")
        self.bild.setPixmap(bild.scaled(self.bild.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, ereignis) -> None:
        super().resizeEvent(ereignis)
        self._malen()
