# 6 Vom Sensor zur Datei

[← Verzeichnung und Kalibrierung](05-verzeichnung-kalibrierung.md) · [Übersicht](README.md) · [Handy gegen Kamera →](07-handy-gegen-kamera.md)

**Kurz:**

- Jedes Pixel misst nur eine von drei Farben. Zwei Drittel der Farbwerte eines Bildes sind
  gerechnet.
- Die 48 und 108 Megapixel der Handys sind Gruppen von vier oder neun gleichfarbigen Pixeln, die im
  Normalbetrieb zu einem zusammengefasst werden.
- Ein Handyfoto ist ein Stapel aus mehreren Aufnahmen, ausgerichtet und verrechnet. Das gleicht
  einen Teil des Lichtnachteils aus, aber nur bei ruhigen Motiven.
- Im Video läuft eine Kette automatischer Schritte. Der Agent sperrt Belichtung, Fokus und
  Weißabgleich; Rauschminderung, Schärfung und Tonwertkurve bleiben, wie das Handy sie vorgibt.
- H.264 mit 10 Mbit/s verdichtet 1080p30 auf rund ein Fünfundsiebzigstel.

## 6.1 Die Kette

Zwischen Sensor und Datei liegen viele Schritte. *Die Reihenfolge ist aus dem Gedächtnis,
ungeprüft, und von Gerät zu Gerät verschieden*; dass es die Schritte gibt, zeigt Android, das für
jeden einen Schalter hat:

| Schritt | Was er tut | Schlüssel in Android | Im Agenten |
|---|---|---|---|
| Verstärken | analog, dann digital | `SENSOR_SENSITIVITY` | gesperrt nach der Messung |
| Pixel zusammenfassen | vier oder neun zu einem | (im Sensor) | Vorgabe des Geräts |
| Weißabgleich | je Farbkanal ein Faktor | `CONTROL_AWB_MODE`, `COLOR_CORRECTION_GAINS` | Automatik, dann gesperrt |
| Farben ergänzen | fehlende zwei Farben je Pixel schätzen | (fest) | – |
| Rauschen mindern | glätten, wo keine Kanten sind | `NOISE_REDUCTION_MODE` | Vorgabe des Geräts |
| nachträglich aufhellen | Verstärkung nach den Rohdaten | `CONTROL_POST_RAW_SENSITIVITY_BOOST` | gesperrt nach der Messung |
| Tonwertkurve | linear nach Anzeige, Kontrast | `TONEMAP_MODE` | Vorgabe des Geräts |
| Schärfen | Kanten anheben | `EDGE_MODE` | Vorgabe des Geräts |
| Entzerren | Verzeichnung beheben | `DISTORTION_CORRECTION_MODE` | Vorgabe des Geräts |
| Stabilisieren | Bild je Bild verschieben und beschneiden | `CONTROL_VIDEO_STABILIZATION_MODE` | aus |
| Verdichten | H.264 | (`MediaRecorder`) | H.264, Datenrate wählbar |

Bedeutung der Schlüssel: Android-Doku [1]. Spalte „Im Agenten“: `Kamera2.kt`, Funktionen
`grundregeln` und `einstellen`; Schlüssel, die dort nicht vorkommen, behalten den Wert der Vorlage
`TEMPLATE_RECORD`.

## 6.2 Farbe aus einem Sensor: das Bayer-Muster

Ein Pixel zählt Elektronen und kennt keine Farbe. Über jedem Pixel liegt deshalb ein Farbfilter.
Im Muster nach Bayer sitzt auf jedem zweiten Pixel Grün, als Träger der Helligkeit; Rot und Blau
wechseln sich auf den übrigen ab [2]. Das Grünbild liegt also auf einem Schachbrettraster vor,
Rot und Blau je auf einem Viertel der Pixel. Die zwei fehlenden Farbwerte jedes Pixels schätzt die
Kamera aus den Nachbarn; dieser Schritt heißt Demosaicing [3].

Folgen:

- Die Auflösung in der Farbe ist geringer als in der Helligkeit.
- An feinen, kontrastreichen Mustern rät die Schätzung falsch: Farbsäume und Moiré. Die Verfahren
  werden an Kanten mit kräftigen Farben schlechter [4].
- Das Filter schluckt Licht. In [Kapitel 1](01-licht-sensor-iso.md) steckt das in der angenommenen
  Ausbeute von 0,3.

## 6.3 Vier oder neun Pixel für eines

Die Sensoren mit 48, 50 oder 108 Megapixeln tragen kein gewöhnliches Bayer-Muster. Bei Sony heißt
die Anordnung „Quad Bayer“: Je 2 × 2 benachbarte Pixel haben dieselbe Farbe. Bei wenig Licht
werden die vier Signale addiert, was der Empfindlichkeit eines Pixels mit 1,6 µm entspricht und
12 Megapixel ergibt; bei viel Licht rechnet der Sensor die Anordnung in ein gewöhnliches Muster um
und liefert 48 Megapixel [5]. Samsung nennt dasselbe „Tetrapixel“ und beschreibt, dass das
Zusammenfassen von vier Pixeln die Pixelgröße verdoppelt und die Empfindlichkeit vervierfacht [6].
Der Sensor des Xiaomi 11T fasst neun Pixel zusammen (0,7 µm werden 2,1 µm, 108 werden 12 MP)
[7]. Die Hauptkamera des Pixel 10 gibt nur die zusammengefassten 12 MP aus [8].

Warum das sinnvoll ist: Vier Pixel zusammen haben den doppelten Rauschabstand
([Kapitel 1](01-licht-sensor-iso.md)) und fassen mehr Ladung; mit umschaltbarer Wandlung wuchs die
Sättigung eines Vierer-Pixels bei Samsung von 6000 auf 12 000 Elektronen [9]. Und die volle
Auflösung könnte die Optik ohnehin kaum liefern ([Kapitel 2](02-brennweite-sensorgroesse.md),
„Beugung“).

## 6.4 Weißabgleich und Farbtemperatur

Lichtquellen haben verschiedene Spektren. Als Kennzahl dient die Farbtemperatur eines schwarzen
Strahlers mit ähnlicher Farbe [10]:

| Quelle | Farbtemperatur |
|---|---|
| Kerze, Sonnenauf- und -untergang | 1850 K |
| Glühlampe | 2400 bis 2550 K |
| LED „warmweiß“ | 2700 bis 3000 K |
| Studiolampen | 3200 K |
| Tageslicht am Mittag, Blitz | 5500 bis 6000 K |
| bedeckter Himmel | 6500 K |
| Normlichtart D65 | 6504 K [11] |

Die Werte stammen aus einer Tabelle in Wikipedia, die überwiegend ohne Beleg ist.

Der Weißabgleich multipliziert die Farbkanäle mit Faktoren, sodass Weiß weiß wird; in Android
sind es vier Faktoren für Rot, zweimal Grün und Blau [1]. Die Automatik schätzt die Lichtfarbe aus
dem Bild und ändert sie laufend. Der Agent lässt sie beim Einstellen arbeiten und sperrt dann
(`CONTROL_AWB_LOCK`), damit die Farbe über die Aufnahme gleich bleibt. Die Android-Doku empfiehlt
ohnehin, den Weißabgleich zu sperren, bevor man die Belichtungsautomatik ausschaltet [1].

Zwei Folgen für die Praxis: Zwei Handys wählen verschiedene Faktoren, ihre Videos haben also
leicht verschiedene Farben. Und Mischlicht (Fenster und Glühlampe) lässt sich mit einem Satz
Faktoren nicht ausgleichen; eine Seite des Bildes wird blau oder die andere orange.

## 6.5 Tonwertkurve

Der Sensor ist linear: doppeltes Licht, doppelter Wert. Die Datei ist es nicht. Für sRGB lautet
die Kodierung eines linearen Werts $C$ zwischen 0 und 1 [12]:

$$C' = 12{,}92\,C \quad (C \le 0{,}0031308), \qquad C' = 1{,}055\,C^{1/2{,}4} - 0{,}055 \quad \text{sonst}$$

Für Video nach Rec. 709 gilt eine ähnliche Kurve, $V = 1{,}099\,L^{0{,}45} - 0{,}099$ oberhalb
von $L = 0{,}018$ [13]. Die Kurven geben den dunklen Tönen mehr Stufen, weil das Auge dort feiner
unterscheidet (*aus dem Gedächtnis, ungeprüft*). Mittleres Grau (18 % Reflexion) landet bei etwa
118 von 255 [14].

Daraus folgt: Helligkeitswerte im Video sind nicht proportional zum Licht. Wer aus einem Video
auf Lichtmengen schließt, muss die Kurve umkehren; grob ist die Lichtmenge proportional zum Wert
hoch 2,2 (so gerechnet in Kapitel 1, Abschnitt 1.5). Handys legen darüber noch ortsabhängige
Anpassungen, die Schatten heben und Lichter senken (*aus dem Gedächtnis, ungeprüft*); Android
erwähnt 3D-Farbtabellen und selektive Farbverstärkung als Schritte, die erst mit einer eigenen
Kurve der Anwendung abgeschaltet werden [1]. Eine feste Kurve gibt es dann nicht mehr.

Videos mit 10 Bit nutzen andere Kurven für einen größeren Helligkeitsumfang; seit Android 13
müssen Kameras mit 10-Bit-Ausgabe das Format HLG10 können, und alle diese Formate sind HEVC [15].
Der Agent nimmt 8 Bit in H.264 auf.

## 6.6 Rauschminderung und Schärfung

Laut Android-Doku versucht die Rauschminderung, das Bild zu verbessern, indem sie das Rauschen
der Aufnahme entfernt, „besonders im Dunkeln“; die Kantenanhebung verbessert Schärfe und Details
[1]. Beide arbeiten gegeneinander, und beide erfinden nichts: Die Rauschminderung mittelt
Nachbarn (im Video auch aufeinanderfolgende Bilder), die Schärfung hebt Unterschiede an.

*Aus dem Gedächtnis, ungeprüft:* Bei wenig Licht entstehen daraus die typischen Fehler von
Handybildern: Flächen ohne Struktur („wie Aquarell“), helle Säume an Kanten, im Video Schlieren
hinter bewegten Dingen, weil die zeitliche Mittelung Bewegung und Rauschen verwechselt.

Für die Messaufnahme ist offen, ob diese Schritte helfen oder stören. *Idee, nicht gebaut und
nicht geprüft:* `NOISE_REDUCTION_MODE` und `EDGE_MODE` im Agenten festlegen und an der Erkennung
des Kalibrierblatts vergleichen.

## 6.7 Rechenfotografie

Ein Handyfoto ist selten eine einzelne Aufnahme. Der Übersichtsartikel von Delbracio u. a.
beschreibt den Aufbau: mehrere Bilder kurz hintereinander aufnehmen und verrechnen, um mehr
Qualität zu bekommen als aus einem Bild; gleich belichtete Bilder zu mitteln senkt das Rauschen
mit der Wurzel aus ihrer Zahl [16]. Vier Arbeiten von Google, auf denen die Pixel-Kameras
aufbauen:

| Verfahren | Kern | Quelle |
|---|---|---|
| HDR+ | Eine Serie bewusst knapp belichteter Rohbilder wird ausgerichtet und zusammengeführt. Das senkt das Rauschen und erweitert den Helligkeitsumfang ohne Belichtungsreihe. Üblich sind 2 bis 8 Bilder [16] | [17] |
| Nachtmodus | Aus der Hand, ohne Blitz, bis 0,3 lx. Das System misst die Bewegung und wählt danach Zahl und Belichtungszeit der Einzelbilder | [18] |
| Zoom mit Überauflösung | Das Zittern der Hand verschiebt die Einzelbilder um Bruchteile eines Pixels. Daraus entsteht direkt ein volles Farbbild, ohne Demosaicing | [19] |
| Porträt mit unscharfem Hintergrund | Handys bilden optisch fast alles scharf ab. Aus den zwei Halbbildern der Autofokus-Pixel (Basis etwa 1 mm) und einer Erkennung der Person entsteht eine Tiefenkarte, nach der der Hintergrund weichgerechnet wird | [20] |

Einordnung mit den Zahlen aus [Kapitel 2](02-brennweite-sensorgroesse.md): Dem Pixel 10 fehlt
gegenüber einer Kleinbildkamera bei gleicher Blendenzahl ein Faktor 29 an Licht. Acht gemittelte
Bilder holen einen Faktor 8 zurück, ein Nachtmodus mit langer Serie mehr (*eigene Rechnung*).
Das gelingt, solange sich Bild für Bild zur Deckung bringen lässt. Bei bewegten Motiven wird
weniger verrechnet, und das Ergebnis rauscht stärker oder zeigt Fehler.

Im Video bleibt davon wenig, weil je Bild nur 33 ms zur Verfügung stehen. Das Pixel 10 ohne
„Pro“ hat laut DPReview auch den nachträglichen „Video Boost“ der größeren Modelle nicht [8].

## 6.8 Rohdaten

Ein Rohbild (DNG) enthält die Sensorwerte vor Weißabgleich, Tonwertkurve, Rauschminderung und
Schärfung. Weißabgleich und Helligkeit lassen sich dann nachträglich ohne Verlust ändern, und die
Rauschminderung bestimmt man selbst. Die Verstärkung nach den Rohdaten wirkt laut Android nicht
auf Rohformate [1]. *Aus dem Gedächtnis, ungeprüft:* Die Rohbilder der Pixel-Kamera sind selbst
schon das Ergebnis der Serienverrechnung, also rauschärmer als ein einzelnes Sensorbild; die
Rohbilder fremder Apps sind Einzelbilder. Mehr dazu in [Kapitel 9](09-praxis-handy.md).

## 6.9 Videoverdichtung

Der Agent schreibt H.264 in eine MP4-Datei (`Kamera2.kt`: `MediaRecorder.VideoEncoder.H264`), die
Datenrate ist wählbar (10 oder 20 Mbit/s).

**Wie H.264 und HEVC sparen** [21][22]:

- **Farbunterabtastung 4:2:0.** Weil das Auge für Helligkeit empfindlicher ist als für Farbe,
  haben die beiden Farbkanäle je nur ein Viertel der Abtastwerte. Aus 24 Bit je Pixel werden 12.
- **Vorhersage im Bild** (I-Bilder): Ein Block wird aus seinen Nachbarn vorhergesagt, kodiert wird
  nur die Abweichung.
- **Vorhersage aus anderen Bildern** (P- und B-Bilder): Ein Block wird aus einem verschobenen
  Block eines früheren oder späteren Bildes vorhergesagt. Wo sich nichts ändert, kostet das fast
  nichts.
- **Quantisierung:** Die Abweichungen werden gerundet. Hier geht Information verloren, und hier
  stellt die Datenrate ein, wie viel.

Die Liste fasst die beiden Übersichtsartikel zusammen. Im Wortlaut nachgelesen sind die Aussagen
zu 4:2:0 und zu I-, P- und B-Bildern; Vorhersage im Bild und Quantisierung sind *aus dem
Gedächtnis ergänzt, ungeprüft*.

Zahlen (*eigene Rechnung*, `bilder/zeichnen.py`):

| Datenrate | je Minute | Bit je Pixel | Verdichtung gegenüber 12 Bit je Pixel |
|---|---|---|---|
| 10 Mbit/s | 75 MB | 0,16 | 75 : 1 |
| 20 Mbit/s | 150 MB | 0,32 | 37 : 1 |

HEVC (H.265) erreicht nach den Vergleichstests der Entwickler die gleiche wahrgenommene Qualität
mit etwa der halben Datenrate [23][22]. Das Projekt bleibt bei H.264, weil es nur dafür Zahlen
zur Wirkung auf die Posenschätzung gibt (`docs/plan.md`, „Video-Codec“; dort auch die Quelle:
Kompression hatte den kleinsten Einfluss, die Bildrate den größten).

Was die Verdichtung dem Bild antut, hängt vom Inhalt ab. *Aus dem Gedächtnis, ungeprüft:*
Rauschen ist für den Kodierer teuer, weil es sich nicht vorhersagen lässt. Ein verrauschtes Video
aus dunklem Raum verbraucht seine Datenrate für das Rauschen, und für Kanten und Bewegung bleibt
weniger. Auch deshalb lohnt Licht.

## 6.10 Für die Praxis

- Foto: Dem Handy Zeit geben. Ruhig halten, bis die Aufnahme fertig ist; die Kamera sammelt
  währenddessen Bilder.
- Bewegte Motive bei wenig Licht sind der Fall, in dem das Handy am weitesten hinter einer großen
  Kamera liegt. Abhilfe ist Licht, nicht der Nachtmodus.
- Mischlicht vermeiden: entweder Vorhänge zu und Lampen an, oder Lampen aus.
- Messaufnahme: Die gesperrten Werte stehen in `aufnahme.json`. Was nicht gesperrt ist
  (Rauschminderung, Schärfung, Tonwertkurve), kann zwischen zwei Handys und zwischen zwei
  Android-Versionen verschieden sein.
- 10 Mbit/s reichen für die Messung nach heutigem Stand (`docs/plan.md`); für ein Erklärvideo, das
  geschnitten und neu kodiert wird, sind 20 Mbit/s die bessere Ausgangslage.

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial. „Volltext“: als Text gelesen; „Seite“: Webseite
abgerufen und die Stelle darin gefunden; „Zusammenfassung“: nur Abstract.

1. Android-Entwicklerdoku, `CaptureRequest`: `NOISE_REDUCTION_MODE`, `EDGE_MODE`, `TONEMAP_MODE`,
   `CONTROL_AWB_MODE`, `CONTROL_AWB_LOCK`, `COLOR_CORRECTION_GAINS`,
   `CONTROL_POST_RAW_SENSITIVITY_BOOST`, `DISTORTION_CORRECTION_MODE`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureRequest (Seite, Stand
   17.12.2026).
2. B. E. Bayer, „Color imaging array“, US-Patent 3,971,065, 1976:
   https://patents.google.com/patent/US3971065A/en (Seite).
3. B. K. Gunturk, J. Glotzbach, Y. Altunbasak, R. W. Schafer, R. M. Mersereau, „Demosaicking:
   color filter array interpolation“, IEEE Signal Processing Magazine 22(1), 2005, 44–54,
   DOI 10.1109/MSP.2005.1407714 (Volltext, Einleitung).
4. X. Li, B. Gunturk, L. Zhang, „Image demosaicing: a systematic survey“, Proc. SPIE 6822, 2008,
   DOI 10.1117/12.766768 (Zusammenfassung).
5. Sony, Pressemitteilung zum IMX586, 23.07.2018, archiviert:
   https://web.archive.org/web/2019/https://www.sony.net/SonyInfo/News/Press/201807/18-060E/index.html
   (Seite); dazu Sony Semiconductor, „Quad Bayer Coding“:
   https://www.sony-semicon.com/en/technology/mobile/quad-bayer-coding.html (Seite).
6. Samsung Newsroom, Vorstellung des ISOCELL GN1, 19.05.2020:
   https://news.samsung.com/global/samsung-introduces-1-2%ce%bcm-50mp-isocell-gn1-with-faster-auto-focusing-and-brighter-images
   (Seite); Samsung Semiconductor, „Remosaic technology“:
   https://semiconductor.samsung.com/technologies/image-sensor/remosaic-technology/ (Seite).
7. Xiaomi, technische Daten des Xiaomi 11T: https://www.mi.com/global/product/xiaomi-11t/specs/
   (Seite); Samsung Newsroom, 16.09.2020, ISOCELL-Sensoren mit 0,7 µm:
   https://news.samsung.com/in/samsung-expands-advanced-0-7%ce%bcm-pixel-isocell-image-sensor-offerings-for-wider-mobile-applications
   (Seite).
8. DPReview, Vergleich der Pixel-10-Reihe, 22.08.2025: https://www.dpreview.com/?p=182754 (Seite).
9. D. Park u. a., Samsung, IEDM 2019, DOI 10.1109/IEDM19573.2019.8993487 (Zusammenfassung).
10. Wikipedia, „Color temperature“: https://en.wikipedia.org/wiki/Color_temperature (Seite).
11. Wikipedia, „Standard illuminant“: https://en.wikipedia.org/wiki/Standard_illuminant
    (Quelltext der Seite).
12. W3C, „CSS Color Module Level 4“, Entwurf vom 17.12.2026, Beispielcode zur Umrechnung:
    https://www.w3.org/TR/css-color-4/ (Volltext der Stelle; die zugrunde liegende Norm
    IEC 61966-2-1 ist kostenpflichtig und wurde nicht gelesen).
13. Empfehlung ITU-R BT.709-6 (06/2015), Punkt 1.2:
    https://www.itu.int/dms_pubrec/itu-r/rec/bt/R-REC-BT.709-6-201506-I!!PDF-E.pdf (Volltext).
14. CIPA DC-004, „Sensitivity of digital cameras“, Übersetzung 2004:
    https://web.archive.org/web/20120417120837/http://www.cipa.jp/english/hyoujunka/kikaku/pdf/DC-004_EN.pdf
    (Volltext).
15. Android-Entwicklerdoku, „HDR video capture“:
    https://developer.android.com/media/camera/camera2/hdr-video-capture (Seite).
16. M. Delbracio, D. Kelly, M. S. Brown, P. Milanfar, „Mobile Computational Photography: A Tour“,
    Annual Review of Vision Science 7 (2021), 571–604, DOI 10.1146/annurev-vision-093019-115521;
    gelesen als arXiv:2102.09000 (Volltext, Abschnitte 2 und 3.3).
17. S. W. Hasinoff u. a., „Burst photography for high dynamic range and low-light imaging on
    mobile cameras“, ACM Transactions on Graphics 35(6), 2016, DOI 10.1145/2980179.2980254
    (Volltext, Fassung der Autoren).
18. O. Liba u. a., „Handheld mobile photography in very low light“, ACM Transactions on Graphics
    38(6), 2019, DOI 10.1145/3355089.3356508 (Zusammenfassung).
19. B. Wronski u. a., „Handheld multi-frame super-resolution“, ACM Transactions on Graphics
    38(4), 2019, DOI 10.1145/3306346.3323024 (Zusammenfassung).
20. N. Wadhwa u. a., „Synthetic depth-of-field with a single-camera mobile phone“, ACM
    Transactions on Graphics 37(4), 2018, DOI 10.1145/3197517.3201329 (Zusammenfassung).
21. T. Wiegand, G. J. Sullivan, G. Bjøntegaard, A. Luthra, „Overview of the H.264/AVC video
    coding standard“, IEEE TCSVT 13(7), 2003, 560–576, DOI 10.1109/TCSVT.2003.815165 (Volltext).
22. G. J. Sullivan, J.-R. Ohm, W.-J. Han, T. Wiegand, „Overview of the High Efficiency Video
    Coding (HEVC) Standard“, IEEE TCSVT 22(12), 2012, 1649–1668,
    DOI 10.1109/TCSVT.2012.2221191 (Volltext).
23. J.-R. Ohm, G. J. Sullivan, H. Schwarz, T. K. Tan, T. Wiegand, „Comparison of the Coding
    Efficiency of Video Coding Standards—Including High Efficiency Video Coding (HEVC)“, IEEE
    TCSVT 22(12), 2012, 1669–1684, DOI 10.1109/TCSVT.2012.2221192 (Zusammenfassung).

Einstellungen des Agenten: `android/app/src/main/java/io/github/ben85keilert/multicam/Kamera2.kt`.
