# 4 Zeit: Verschluss, Bewegung, Bildrate, Flimmern

[← Fokus und Schärfentiefe](03-fokus-schaerfentiefe.md) · [Übersicht](README.md) · [Verzeichnung und Kalibrierung →](05-verzeichnung-kalibrierung.md)

**Kurz:**

- Bewegungsunschärfe in Pixeln = Brennweite in Pixeln × Geschwindigkeit × Belichtungszeit ÷
  Abstand.
- Ein Film will etwas Bewegungsunschärfe (halbe Bilddauer belichten), eine Messaufnahme möglichst
  keine. Dieselbe Kamera braucht für beides verschiedene Einstellungen.
- Handysensoren belichten zeilenweise nacheinander. Kurze Belichtung behebt die Unschärfe, aber
  nicht die Scherung bewegter Dinge.
- Netzbetriebene Lampen flimmern mit 100 Hz. Belichtungszeiten von 10, 20 oder 30 ms sehen davon
  nichts; bei 5 ms bleiben 64 % der Schwankung übrig.

## 4.1 Bewegungsunschärfe

Ein Punkt im Abstand $Z$, der sich mit der Geschwindigkeit $v$ quer zur Blickrichtung bewegt,
wandert im Bild mit $f_\mathrm{px}\,v/Z$ Pixeln je Sekunde. Während der Belichtungszeit $t$
verwischt er über

$$b_\mathrm{px} = \frac{f_\mathrm{px}\,v\,t}{Z}$$

Für das Pixel 10 im Video 1080p ($f_\mathrm{px} = 1498$, Kalibrierung vom 20.12.2026;
*eigene Rechnung*, Geschwindigkeiten *angenommen*):

| Bewegung | 30 ms | 16,7 ms | 10 ms | 5 ms | 2 ms | 1 ms |
|---|---|---|---|---|---|---|
| Kalibrierblatt, 0,3 m/s in 0,8 m | 17 | 9 | 5,6 | 2,8 | 1,1 | 0,6 |
| langsame Hand, 0,5 m/s in 3 m | 7,5 | 4,2 | 2,5 | 1,2 | 0,5 | 0,2 |
| Fuß beim Gehen, 3 m/s in 3 m | 45 | 25 | 15 | 7,5 | 3,0 | 1,5 |
| schneller Arm, 8 m/s in 3 m | 120 | 67 | 40 | 20 | 8 | 4 |

Zum Vergleich aus `docs/kalibrieren.md`: Das Optik-Blatt wurde in gezeichneten Bildern bis
8 Pixel Verwischung in 81 bis 100 % der Bilder gefunden, ab 15 Pixel in höchstens 17 %. Daher die
Grenze von 5 ms beim Kalibrieren (`belichtung_max_ns`). Wie stark Unschärfe die Posenschätzung am
Menschen stört, ist hier nicht belegt.

Der Preis der kurzen Zeit ist Licht: Von 30 auf 5 ms sind es 2,6 Blendenstufen, die ISO und Boost
ausgleichen müssen ([Kapitel 1](01-licht-sensor-iso.md)).

## 4.2 Die 180°-Regel

Filmkameras hatten eine rotierende Sektorenblende. Ihr Öffnungswinkel, geteilt durch 360°, ist der
Anteil der Bilddauer, in dem belichtet wird [1]. 180° gilt als normal: belichtet wird die halbe
Bilddauer, bei 24 Bildern je Sekunde 1/48 s [1][2].

$$t = \frac{1}{2\cdot\text{Bildrate}}$$

Bei 30 Bildern/s sind das 16,7 ms, bei 25 Bildern/s 20 ms. *Aus dem Gedächtnis, ungeprüft:* Der
Grund ist die Wahrnehmung. Bei 24 bis 30 Bildern je Sekunde verschmilzt Bewegung nur dann
flüssig, wenn jedes Bild die Bewegung etwas verwischt; sehr kurz belichtete Bilder wirken
abgehackt.

| Zweck | Belichtung | Warum |
|---|---|---|
| Erklärvideo, Zuschauer | halbe Bilddauer | Bewegung wirkt flüssig |
| Messaufnahme, Kalibrieren | so kurz, wie das Licht erlaubt | scharfe Kanten für die Erkennung |
| Foto aus der Hand | kürzer als das Verwackeln | hier hilft die optische Stabilisierung |

## 4.3 Belichtungszeit, Bilddauer, Bildrate

Die Belichtung kann nicht länger dauern als ein Bild. Android beschreibt `SENSOR_FRAME_DURATION`
als Zeit vom Beginn des Auslesens eines Bildes bis zum Beginn des nächsten und begrenzt sie nach
unten auf „Belichtungszeit plus Überhang“ [3]. Eine zu lange Belichtung senkt also die Bildrate.
Der Agent lässt deshalb höchstens 0,9 Bilddauern zu (`Kamera2.kt`: `bilddauer * 9 / 10`) und
verlangt einen festen Bereich der Bildrate (`CONTROL_AE_TARGET_FPS_RANGE` mit zwei gleichen
Werten).

Die Bildrate ist dann fest, aber nicht genau die Nennzahl (`android/README.md`, „Befund
Bildrate“ und Prüfliste 4):

| | Abstand der Bilder | Bildrate |
|---|---|---|
| Pixel 10 | 33,339 ms, in einzelnen Aufnahmen 33,44 ms | 29,995 und 29,904 Bilder/s |
| Xiaomi 11T | 33,316 ms | 30,016 Bilder/s |

Über eine Minute laufen die beiden Handys um etwa ein Bild auseinander. Der Leitstand gleicht das
mit der Zeit je Bild aus (`SENSOR_TIMESTAMP`, laut Doku der Beginn der Belichtung der ersten
Zeile [4]); wer Videos zweier Kameras ohne solche Zeiten übereinanderlegt, bekommt den Versatz.

## 4.4 Rolling Shutter

![Schema: Zeilen eines Sensors über der Zeit, jede Zeile belichtet später](bilder/rolling_shutter.svg)

Die meisten CMOS-Sensoren haben keinen gemeinsamen Verschluss für alle Pixel. Sie belichten und
lesen Zeile für Zeile; verschiedene Teile des Bildes werden zu verschiedenen Zeiten aufgenommen
[5]. Jede Zeile wird gleich lang belichtet, aber um einen festen Schritt später als die
vorherige. Die Zeit von der ersten bis zur letzten Zeile ist die **Durchlaufzeit** $T_r$; Android
nennt sie `SENSOR_ROLLING_SHUTTER_SKEW` [6].

Veröffentlichte Messwerte:

| Gerät | Betrieb | Durchlaufzeit | Quelle |
|---|---|---|---|
| iPhone 4S | 1080p, 30 Bilder/s | rund 26 ms | [7], aus Zeilenverzug × Zeilenzahl gerechnet |
| Galaxy S3 | 1080p, 30 Bilder/s | rund 33 ms | [7], ebenso |
| iPhone 15 Pro, Hauptkamera | 4K | 5,3 ms | [8] |

Für Pixel 10 und Xiaomi 11T ist kein Wert bekannt; die App liest den Schlüssel bisher nicht aus
([Kapitel 10](10-versuche.md), Versuch 4, misst ihn mit einer Lampe).

Was daraus folgt (*eigene Rechnungen*, $T_r$ jeweils angenommen):

- **Scherung.** Ein Gegenstand, der sich quer zur Ausleserichtung bewegt, wird schräg. Das
  Kalibrierblatt, mit 0,3 m/s in 0,8 m bewegt, wandert mit rund 560 Pixeln je Sekunde durchs Bild.
  Füllt es ein Drittel des Bildes in Ausleserichtung, liegen zwischen seiner ersten und letzten
  Zeile $T_r/3$: bei 20 ms Durchlaufzeit knapp 4 Pixel Scherung, bei 5 ms 1 Pixel. Die kurze
  Belichtung ändert daran nichts. „Langsam bewegen“ bleibt also auch bei 5 ms Belichtung richtig,
  und ein Kalibrierfehler von 0,7 Pixeln kann zum Teil daher kommen.
- **Zeit je Bildpunkt.** Ein Punkt in der Zeile $y$ von $H$ Zeilen ist $T_r\,y/H$ nach der Zeit
  des Bildes aufgenommen. Zwei Kameras sehen denselben Körperpunkt in verschiedenen Zeilen, also
  zu Zeiten, die um bis zu $T_r$ auseinanderliegen. Der Ortsfehler ist höchstens $v\,T_r$: 5 mm
  bei 0,5 m/s und 10 ms, 6 cm bei 3 m/s und 20 ms. Das liegt in derselben Größe wie der Rest, den
  der Zuschnitt zwischen zwei Handys lässt (bis zu einem halben Bild, 17 ms).
- **Hochkant.** *Üblich, an den Geräten ungeprüft:* Die Zeilen liegen entlang der langen Seite des
  Sensors. Steht das Handy hochkant, laufen sie in der Szene senkrecht, und der Sensor liest von
  einer Seite zur anderen statt von oben nach unten.

Die Literatur behandelt beides: Oth u. a. kalibrieren den Zeilenverzug einer Kamera mit [7]; Vo
u. a. schätzen bei der Rekonstruktion von Menschen aus mehreren Handkameras die
Auslesegeschwindigkeit je Kamera und senken damit den Rückprojektionsfehler bewegter Punkte von
1,52 auf 1,21 Pixel [9]. Pose2Sim und dieser Leitstand tun das nicht.

## 4.5 Flimmern

**Die Lampe.** Netzbetriebene Lampen flimmern mit der doppelten Netzfrequenz, in Europa 100 Hz,
weil die Leistung dem Quadrat der Spannung folgt [10][11]. Wie stark, hängt bei LED-Lampen am
Vorschaltgerät: Eine Untersuchung für das US-Energieministerium fand LED-Lampen mit 0 %, 10 % und
100 % Schwankung bei voller Helligkeit [10]. In der EU gelten seit 01.09.2021 Grenzwerte für
Flimmern (Pst LM ≤ 1,0) und für den Stroboskopeffekt (SVM ≤ 0,9, seit 01.09.2024 ≤ 0,4) [12];
beide sind für das Auge gemacht und lassen für eine Kamera sichtbare Schwankungen zu. Ältere und
billige Lampen können weit darüber liegen.

**Die Belichtung.** Die Kamera mittelt das Licht über die Belichtungszeit $t$. Von einer
sinusförmigen Schwankung mit der Frequenz $f$ bleibt der Anteil

$$\left\lvert\frac{\sin(\pi f t)}{\pi f t}\right\rvert$$

übrig (*eigene Rechnung:* Mittelung eines Sinus über ein Fenster der Länge $t$).

![Rest des 100-Hz-Flimmerns über der Belichtungszeit](bilder/flimmern.svg)

| Belichtung | 1 ms | 2 ms | 5 ms | 8 ms | 10 ms | 15 ms | 20 ms | 30 ms |
|---|---|---|---|---|---|---|---|---|
| Rest der Schwankung | 98 % | 94 % | 64 % | 23 % | 0 | 21 % | 0 | 0 |

Ist die Belichtungszeit ein ganzes Vielfaches der Flimmerperiode (10 ms im 50-Hz-Netz), sieht das
Bild aus wie unter Gleichlicht [11]; die Faustregel der Filmleute lautet: Verschlusszeit =
Flimmerfrequenz geteilt durch eine ganze Zahl [13].

**Rolling Shutter macht daraus Streifen.** Weil jede Zeile zu einer anderen Zeit belichtet,
trifft sie eine andere Phase der Lampe; aus dem zeitlichen Flimmern wird ein räumliches
Wellenmuster [11]. Über das Bild passen $T_r \cdot 100\ \mathrm{Hz}$ Streifen. Sie wandern, wenn
die Bildrate kein Teiler von 100 Hz ist: Bei 29,995 Bildern/s mit rund 10 Hz, bei 25 oder
50 Bildern/s stehen sie still (*eigene Rechnung*).

**Im Projekt.** Die Automatik eines Handys vermeidet die Streifen selbst
(`CONTROL_AE_ANTIBANDING_MODE`). Aber: „Ist die manuelle Belichtung eingeschaltet, hat diese
Einstellung keine Wirkung, und die Anwendung muss selbst Belichtungszeiten wählen, die keine
Streifen verursachen“ [14]. Der Agent sperrt die Belichtung mit `CONTROL_AE_MODE_OFF`, trägt die
Verantwortung also selbst.

- Die übliche Grenze, 0,9 Bilddauern bei 30 Bildern/s, ist 30,0 ms und damit genau drei
  Flimmerperioden. Im 50-Hz-Netz ist das ein glücklicher Zufall; im 60-Hz-Netz (Periode 8,3 ms)
  wäre es keiner.
- Auffällig in den Messungen: Die Automatik lieferte mehrfach genau 10,0 und 20,0 ms
  (`android/README.md`, „Befund Bildrate“, Prüfliste 10 und 14), an anderen Tagen aber auch 2,7
  und 11 ms. Das könnte eine Automatik sein, die bei wenig Licht Vielfache von 10 ms bevorzugt;
  *Deutung, nicht belegt*.
- Beim Kalibrieren mit 5 ms bleiben 64 % der Schwankung der Lampe im Bild. Bei einer Lampe mit
  10 % Schwankung sind das 6 % Helligkeitsunterschied zwischen Streifen, bei einer mit 100 %
  wechseln helle und fast dunkle Streifen. Ob die Lampen am Aufnahmeort flimmern, zeigt Versuch 4
  in [Kapitel 10](10-versuche.md).
- *Idee, nicht gebaut:* Der Agent könnte eine gemessene Belichtung ab 10 ms auf das nächste
  kleinere Vielfache von 10 ms runden (im 60-Hz-Netz 8,33 ms), und der Leitstand könnte beim
  Kalibrieren 10 statt 5 ms anbieten, wenn die Lampen flimmern.

## 4.6 Welche Bildrate

| Bildrate | wofür | zu bedenken |
|---|---|---|
| 25 | Erklärvideos in Europa | mit 1/50 s zugleich 180° und flimmerfrei; die Kamera-App des Pixel 10 bietet laut Google nur 24, 30 und 60 [15], dann 24 oder 30 mit 1/50 s |
| 30 | Messaufnahme mit beiden Handys | das Xiaomi 11T bietet fest höchstens 30 (`android/README.md`, Prüfliste 1); 1/60 s liegt neben dem Flimmerraster, 1/50 s oder 1/100 s nehmen |
| 50 oder 60 | schnelle Bewegung, Zeitlupe auf die Hälfte | längste Belichtung 18 und 15 ms; doppelte Datenmenge |
| 120 und mehr | Zeitlupe | sehr kurze Belichtung, braucht viel Licht; unter Kunstlicht flimmert es sichtbar |

Für langsame Bewegungen wie Qigong reichen 30 Bilder/s zur Messung (*Einschätzung, nicht
gemessen*): Zwischen zwei Bildern bewegt sich eine Hand mit 0,5 m/s um 17 mm.

## 4.7 Für die Praxis

- Messaufnahme: Belichtung auf 10 ms begrenzen, wenn das Licht reicht. Das ist flimmerfrei und
  für langsame Bewegungen scharf genug. Bei schneller Bewegung 5 ms oder kürzer und dafür
  flimmerfreies Licht (Tageslicht oder geprüfte Lampen).
- Kalibrierblatt langsam führen, auch bei kurzer Belichtung.
- Erklärvideo: Belichtung 1/50 s bei 24, 25 oder 30 Bildern/s, sofern die App die Zeit einstellen
  lässt ([Kapitel 9](09-praxis-handy.md)).
- Foto aus der Hand: Verwackeln ist Bewegungsunschärfe mit der Kamera als bewegtem Teil. Die
  Formel gilt mit der Drehgeschwindigkeit der Hand: 1° je Sekunde (*angenommen*) sind am Pixel 10
  im Foto rund 50 Pixel je Sekunde, also 1 Pixel in 1/50 s (*eigene Rechnung:* $f_\mathrm{px}$
  des 12-MP-Fotos rund 2900, mal 0,0175 rad/s).

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial. „Volltext“: als Text gelesen; „Seite“: Webseite
abgerufen und die Stelle darin gefunden.

1. Wikipedia, „Rotary disc shutter“: https://en.wikipedia.org/wiki/Rotary_disc_shutter
   (Quelltext der Seite).
2. RED Digital Cinema, „Shutter Angles & Creative Control“:
   https://www.reddigitalcinema.com/red-101/shutter-angle-tutorial (Seite).
3. Android-Entwicklerdoku, `CaptureRequest.SENSOR_FRAME_DURATION` und `SENSOR_EXPOSURE_TIME`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#SENSOR_FRAME_DURATION
   (Seite, Stand 17.12.2026).
4. Android-Entwicklerdoku, `CaptureResult.SENSOR_TIMESTAMP`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureResult#SENSOR_TIMESTAMP
   (Seite).
5. L. Masson, F. Cao, C. Viard, F. Guichard (DxO Labs), „Device and algorithms for camera timing
   evaluation“, Proc. SPIE 9016 (2014), 90160G, DOI 10.1117/12.2042161 (Volltext, Fassung der
   Autoren).
6. Android-Entwicklerdoku, `CaptureResult.SENSOR_ROLLING_SHUTTER_SKEW`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureResult#SENSOR_ROLLING_SHUTTER_SKEW
   (Seite).
7. L. Oth, P. Furgale, L. Kneip, R. Siegwart, „Rolling Shutter Camera Calibration“, CVPR 2013,
   1360–1367, DOI 10.1109/CVPR.2013.179 (Volltext, Tabelle 3).
8. G. Machu, „iPhone 15 Pro Lab Test“, CineD, 29.11.2023:
   https://www.cined.com/iphone-15-pro-lab-test-rolling-shutter-dynamic-range-and-exposure-latitude/
   (Seite).
9. M. Vo, Y. Sheikh, S. G. Narasimhan, „Spatiotemporal Bundle Adjustment for Dynamic 3D Human
   Reconstruction in the Wild“, IEEE TPAMI 44(2), 2022, 1066–1080,
   DOI 10.1109/TPAMI.2020.3012429; gelesen als arXiv:2007.12806 (Seite mit dem Volltext,
   Tabelle 3).
10. Pacific Northwest National Laboratory für das US-Energieministerium, „Characterizing
    Photometric Flicker“, Februar 2016:
    https://www.energy.gov/sites/prod/files/2016/03/f30/characterizing-photometric-flicker.pdf
    (Volltext).
11. M. Sheinin, Y. Y. Schechner, K. N. Kutulakos, „Rolling Shutter Imaging on the Electric Grid“,
    IEEE ICCP 2018, DOI 10.1109/ICCPHOT.2018.8368472 (Volltext, Fassung der Autoren).
12. Verordnung (EU) 2019/2020, Anhang II, Tabelle 4, konsolidierte Fassung vom 01.09.2021:
    https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02019R2020-20210901 (Seite).
13. RED Digital Cinema, „Flicker-Free Video Tutorial“:
    https://www.reddigitalcinema.com/red-101/flicker-free-video-tutorial (Seite).
14. Android-Entwicklerdoku, `CaptureRequest.CONTROL_AE_ANTIBANDING_MODE`:
    https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#CONTROL_AE_ANTIBANDING_MODE
    (Seite). Die Doku schreibt dort, Lampen flimmerten „mit der Netzfrequenz“; nach [10] und [11]
    ist es das Doppelte.

15. Google Store, technische Daten des Pixel 10:
    https://store.google.com/us/product/pixel_10_specs?hl=en-US (Seite).

Messwerte der eigenen Geräte: `android/README.md`, „Befund Bildrate“ und Prüfliste.
Rechnungen: `bilder/zeichnen.py`.
