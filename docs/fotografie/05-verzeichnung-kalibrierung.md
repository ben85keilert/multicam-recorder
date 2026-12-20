# 5 Verzeichnung, Kalibrierung, Stabilisierung

[← Zeit](04-zeit-verschluss-flimmern.md) · [Übersicht](README.md) · [Vom Sensor zur Datei →](06-vom-sensor-zur-datei.md)

Die Anleitung zum Kalibrieren steht in [`docs/kalibrieren.md`](../kalibrieren.md). Dieses Kapitel
erklärt, was dabei gerechnet wird und warum die Anleitung verlangt, was sie verlangt.

**Kurz:**

- Das Modell ist eine Lochkamera mit vier Zahlen (Brennweite und Bildmitte, in Pixeln) plus eine
  Korrektur der Verzeichnung mit vier weiteren.
- Das Blatt muss gekippt werden. Lagen, die zueinander parallel sind, geben über die Brennweite
  keine Auskunft.
- Der Rückprojektionsfehler misst, wie gut das Modell zu den Bildern passt. Ein kleiner Fehler
  beweist nicht, dass das Ergebnis stimmt; das Maßband bleibt nötig.
- Eine Optik gilt für ein Objektiv, eine Auflösung, einen Fokus, einen Zoom und ausgeschaltete
  Stabilisierung. Ändert sich eines davon, gilt sie nicht mehr.

## 5.1 Die Lochkamera

Ein Punkt $(X, Y, Z)$ im Koordinatensystem der Kamera ($Z$ in Blickrichtung) wird auf

$$x' = X/Z, \qquad y' = Y/Z, \qquad u = f_x\,x' + c_x, \qquad v = f_y\,y' + c_y$$

abgebildet [1]. $f_x$ und $f_y$ sind die Brennweite in Pixeln (bei quadratischen Pixeln fast
gleich), $(c_x, c_y)$ ist der Punkt, an dem die optische Achse den Sensor trifft, meist nahe der
Bildmitte. Diese vier Zahlen heißen innere Parameter, im Leitstand „Optik“. Wo die Kamera im Raum
steht und wohin sie schaut (Drehung $R$, Verschiebung $t$), sind die äußeren Parameter, im
Leitstand „Lage“.

Die Brennweite in Pixeln skaliert mit der Auflösung; die Koeffizienten der Verzeichnung tun es
nicht [1]. Eine Optik aus 1920 × 1080 lässt sich also auf 1280 × 720 umrechnen, wenn das Handy für
beide denselben Sensorausschnitt nutzt. Ob es das tut, ist *ungeprüft*; der Leitstand führt die
Optik deshalb je Auflösung (`optik_schluessel` in `src/leitstand/kern/kalibrieren.py`).

Android kennt dieselben Größen (`LENS_INTRINSIC_CALIBRATION`: $f_x, f_y, c_x, c_y$ und eine
Scherung, in Pixeln der vollen Sensorfläche [2]). Die App liest sie nicht aus; ob die beiden Handys
sie liefern, ist ungeprüft.

## 5.2 Verzeichnung

Ein echtes Objektiv bildet gerade Linien am Bildrand gebogen ab. Das Modell von OpenCV, auf die
im Leitstand genutzten Glieder gekürzt (`cv2.calibrateCamera` mit `CALIB_FIX_K3`, also
$k_1, k_2, p_1, p_2$), mit $r^2 = x'^2 + y'^2$ [1]:

$$x'' = x'\,(1 + k_1 r^2 + k_2 r^4) + 2 p_1 x' y' + p_2\,(r^2 + 2x'^2)$$

$$y'' = y'\,(1 + k_1 r^2 + k_2 r^4) + p_1\,(r^2 + 2y'^2) + 2 p_2 x' y'$$

und dann $u = f_x x'' + c_x$, $v = f_y y'' + c_y$.

![Gitter mit tonnenförmiger, ohne und mit kissenförmiger Verzeichnung](bilder/verzeichnung.svg)

- **Radial** ($k_1, k_2$): rotationssymmetrisch um die Achse, wächst zum Rand. Negatives $k_1$
  zieht den Rand nach innen (Tonne, typisch für Weitwinkel), positives drückt ihn nach außen
  (Kissen).
- **Tangential** ($p_1, p_2$): entsteht, wenn Linsen gegeneinander versetzt oder verkippt sind.
  Das Modell geht auf Brown zurück [3]; Android nennt es „Brown-Conrady“ [2].

Eine Größenordnung als Beispiel (*eigene Rechnung, Koeffizient angenommen*): In der Bildecke des
Pixel-10-Videos ist $r = 0{,}74$. Mit $k_1 = -0{,}05$ rückt die Ecke um
$\lvert k_1\rvert\, r^2 = 2{,}7\ \%$ ihres Abstands zur Mitte nach innen, das sind 30 Pixel. Die Werte der eigenen Handys
stehen in `<Ablage>/orte/<Ort>/optik.json`.

OpenCV gibt eine Probe mit: Die radiale Verzeichnung echter Objektive ist immer monoton; liefert
die Rechnung etwas anderes, ist die Kalibrierung misslungen [1]. Das passiert, wenn die Bildränder
nicht abgedeckt waren und das Polynom dort frei schwingen kann. Darum zählt die Anleitung die
abgedeckte Bildfläche.

**Das Handy entzerrt selbst.** Android hat dafür `DISTORTION_CORRECTION_MODE`: Der Block versucht,
radiale, tangentiale und andere geometrische Fehler der Optik zu beheben, ist eingeschaltet, wo es
ihn gibt, und wirkt auf verarbeitete Bilder, nicht auf Rohdaten [4]. Der Agent setzt den Schlüssel
nicht (in `Kamera2.kt` kommt er nicht vor); es gilt also die Vorgabe des Geräts. Die Kalibrierung
misst dann, was nach der Korrektur des Handys übrig ist. Das ist in Ordnung, solange sich der
Modus zwischen Kalibrierung und Aufnahme nicht ändert. Was die beiden Handys tatsächlich tun, ist
*ungeprüft*.

**Weitwinkel.** Bei 120° Bildwinkel liegt die Ecke bei $r = \tan 60^\circ = 1{,}7$; ein Polynom mit
zwei Gliedern trägt dort schlecht. OpenCV hat dafür ein eigenes Fischaugenmodell, Android nennt
das Modell von Kannala und Brandt [2]. Die Datei für Pose2Sim, die der Leitstand schreibt, trägt
`fisheye = false`. Wer das Weitwinkel für Messungen nutzen will (`zoom` unter 1), sollte zuerst
ansehen, wie groß der Kalibrierfehler dort wird (`android/README.md`, Prüfliste 19, ist offen).

## 5.3 Was die Kalibrierung rechnet

Das Verfahren stammt von Zhang [5]: Die Kamera sieht ein ebenes Muster bekannter Maße in mehreren
Lagen. Aus jeder Lage folgt eine Abbildung von der Ebene ins Bild; aus mehreren solchen Abbildungen
lassen sich die inneren Parameter in geschlossener Form bestimmen. Danach werden alle Parameter
gemeinsam verfeinert, indem die Abweichung zwischen gefundenen und gerechneten Bildpunkten
minimiert wird.

**Warum kippen.** Zhang zeigt: Liegt die Ebene in der zweiten Lage parallel zur ersten, liefert
sie keine zusätzliche Bedingung; eine reine Verschiebung hilft nicht. In seinen Versuchen
scheiterten bei 5° Kippung zwischen den Lagen 40 % der Durchläufe, am besten war es um 45° [5].
Anschaulich, wie in `docs/kalibrieren.md`: Bei gerade gehaltenem Blatt lässt sich „große
Brennweite, weit weg“ nicht von „kleine Brennweite, nah“ unterscheiden. Erst wenn eine Kante näher
ist als die andere, verrät die perspektivische Verkürzung die Brennweite.

**Warum dieses Blatt.** Die Ecken eines Schachbretts lassen sich genauer finden als die Ecken
einzelner Codes; ein reines Schachbrett muss aber ganz im Bild sein. Das ChArUco-Blatt setzt
kleine Codes in die weißen Felder: Sie sagen, welche Ecke welche ist, und so zählt das Blatt auch,
wenn es zum Teil aus dem Bild ragt oder die Hand es verdeckt [6]. Nur so kommen die Ecken des
Blatts bis in die Ecken des Bildes. Die Codes sind ArUco-Marken [7].

**Im Leitstand** (`optik_rechnen` in `src/leitstand/kern/kalibrieren.py`): Aus dem Video werden
fünf Bilder je Sekunde durchsucht. Bilder mit zu wenigen Ecken fallen weg; aus dem Rest werden
höchstens 60 gewählt, in denen das Blatt möglichst verschieden liegt. Nach der ersten Rechnung
fliegen Bilder hinaus, deren Fehler mehr als das Dreifache des Medians beträgt, dann wird noch
einmal gerechnet.

## 5.4 Der Rückprojektionsfehler

Mit den gefundenen Parametern wird jede Ecke des Blatts zurück ins Bild gerechnet und mit der
gefundenen Stelle verglichen. Der Fehler ist die Wurzel aus dem Mittel der quadrierten Abstände,
in Pixeln. Die Anleitung nennt als Ziel unter 0,5 Pixel; über 1 Pixel wiederholen.

Stand 20.12.2026 (`android/README.md`, Prüfliste 14): Pixel 10 0,72 px aus 59 Bildern mit 100 %
Bildfläche; Xiaomi 11T 0,88 px aus 33 Bildern mit 54 %.

Was den Fehler treibt, mit den Kapiteln, in denen die Größe gerechnet ist:

| Ursache | Größe | Abhilfe |
|---|---|---|
| Bewegungsunschärfe | 2,8 px bei 5 ms und 0,3 m/s in 0,8 m ([Kapitel 4](04-zeit-verschluss-flimmern.md)) | langsamer, kürzer belichten, mehr Licht |
| Scherung durch Rolling Shutter | bis einige Pixel, je nach Durchlaufzeit (Kapitel 4) | langsamer |
| Fehlfokus | 3 bis 6 px Scheibchen in 0,6 bis 1 m bei Fokus auf 3,8 m ([Kapitel 3](03-fokus-schaerfentiefe.md)) | nicht näher als 0,6 m |
| Blatt nicht eben | *nicht gemessen* | auf steifen Karton, nicht gewellt |
| Rauschen | bei 5 ms in Zimmerlicht hoch ([Kapitel 1](01-licht-sensor-iso.md)) | mehr Licht |

Unschärfe und Fehlfokus verbreitern die Kanten gleichmäßig und verschieben eine Ecke im Mittel
wenig; die Scherung verschiebt sie gerichtet. *Deutung, nicht gemessen:* Sie ist deshalb der
wahrscheinlichere Grund für einen Fehler, der trotz scharfem Bild über 0,5 Pixel bleibt.

**Ein kleiner Fehler ist kein Beweis.** Am 20.12.2026 ergab der Schritt „Lage“ 0,15 Pixel Fehler
und einen Abstand der Kameras von 0,13 m, wo sie allein in der Höhe 38 cm auseinanderstanden
(Prüfliste 15). Das Modell kann zu wenigen, einseitigen Daten sehr gut passen und trotzdem falsch
sein. Deshalb gehören zu jedem Ergebnis die Gegenproben der Anleitung: Abstand von Linse zu Linse
und Höhe über dem Boden gegen das Maßband.

## 5.5 Wovon die Optik abhängt

| Änderung | Wirkung | Beleg |
|---|---|---|
| anderer Fokus | Brennweite in Pixeln ändert sich um rund 0,5 % je Dioptrie (Pixel 10) | Kapitel 3, *eigene Rechnung* |
| Zoom, anderes Objektiv | andere Brennweite, bei Objektivwechsel auch andere Verzeichnung und Bildmitte | [Kapitel 2](02-brennweite-sensorgroesse.md); Android-Doku zu `CONTROL_ZOOM_RATIO` |
| andere Auflösung oder Bildrate | Skalierung; möglicherweise anderer Sensorausschnitt | *ungeprüft* |
| optische Stabilisierung an | Die Bildmitte wandert von Bild zu Bild: Android gibt die Verschiebung in Pixeln an, Beispiel der Doku: Verschiebung (3, 0) setzt die optische Mitte von (1000, 500) auf (1003, 500) | [8] |
| elektronische Stabilisierung an | Das Bild wird je Bild verzerrt und beschnitten; die Vorschau-Stabilisierung darf bis zu 20 % des Bildfelds kosten | [9] |
| Entzerrung des Handys anders | andere Rest-Verzeichnung | [4] |
| Temperatur, Lage des Handys | Fokus wandert bei nicht kalibrierten Objektiven | [Kapitel 3](03-fokus-schaerfentiefe.md), 3.6 |

Zur optischen Stabilisierung gibt es eine Arbeit, die das Problem benennt: Sie ändere die
inneren Parameter fortlaufend und behindere damit Lageschätzung und 3D-Rekonstruktion [10]. Der
Agent schaltet beide Arten aus, bei jeder Anfrage (`grundregeln` in `Kamera2.kt`:
`CONTROL_VIDEO_STABILIZATION_MODE_OFF` und, wo das Gerät es anbietet,
`LENS_OPTICAL_STABILIZATION_MODE_OFF`), und die Antwort auf „Einstellen“ nennt, ob es gelang
(`stabilisierung`). Das Pixel 10 hat an der Hauptkamera eine optische Stabilisierung, das Xiaomi
11T keine ([Kapitel 2](02-brennweite-sensorgroesse.md)).

Für Erklärvideos aus der Hand gilt das Gegenteil: Dort ist Stabilisierung erwünscht
([Kapitel 9](09-praxis-handy.md)).

## 5.6 Lage der Kameras

Für die Rekonstruktion in 3D braucht jede Kamera ihre Lage im selben Koordinatensystem. Der
Leitstand gewinnt sie aus einem Blatt bekannter Größe, das alle Kameras gleichzeitig filmen
(`docs/kalibrieren.md`, „Lage-Blatt“ und „Boden-Blatt“): Aus den vier Ecken des Codes und der
Optik folgt je Bild die Lage des Blatts vor jeder Kamera; aus vielen Bildern die Lage der Kameras
zueinander. Der Maßstab kommt allein aus der gedruckten Kantenlänge des Codes; ein Blatt, das der
Drucker auf „Seite anpassen“ verkleinert hat, verkleinert den ganzen Raum.

Drei Dinge müssen dafür stimmen, und jedes hat sein Kapitel: die Optik (dieses), die
Gleichzeitigkeit (Zeit je Bild, [Kapitel 4](04-zeit-verschluss-flimmern.md)) und scharfe Bilder des
bewegten Blatts (Kapitel 3 und 4). Zur Aufstellung der Kameras (Winkel zueinander, Abstände)
steht mehr in simulation-research, `mocap/mehrkamera/anforderungen.md`, Abschnitt 5.

## 5.7 Für die Praxis

- Vor dem Kalibrieren festlegen und danach nicht mehr ändern: Objektiv, Auflösung, Hoch- oder
  Querformat, Fokus.
- Blatt in alle Bildecken führen und dabei kippen, bis etwa 45°.
- Langsam bewegen. Kurze Belichtung allein genügt nicht.
- Ergebnis gegen das Maßband prüfen, nicht nur gegen den Fehler in Pixeln.
- Beim Fotografieren mit dem Handy ist von alledem nichts zu sehen, weil das Handy seine eigene
  Optik kennt und das Bild entzerrt. Sichtbar wird Verzeichnung bei Vorsatzlinsen und bei Apps,
  die die Korrektur abschalten.

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial. „Volltext“: als Text gelesen; „Seite“: Webseite
abgerufen und die Stelle darin gefunden; „Zusammenfassung“: nur Abstract.

1. OpenCV 4.13.0, Dokumentation des Moduls calib3d, „Camera Calibration and 3D Reconstruction“:
   https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html (Quelltext der Seite).
2. Android-Entwicklerdoku, `CameraCharacteristics.LENS_INTRINSIC_CALIBRATION` und
   `LENS_DISTORTION`:
   https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INTRINSIC_CALIBRATION
   (Seite, Stand 17.12.2026).
3. D. C. Brown, „Decentering distortion of lenses“, Photogrammetric Engineering 32(3), 1966,
   444–462, und „Close-range camera calibration“, Photogrammetric Engineering 37(8), 1971,
   855–866 (nur die bibliografischen Angaben geprüft, beide Aufsätze nicht gelesen).
4. Android-Entwicklerdoku, `CaptureRequest.DISTORTION_CORRECTION_MODE`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#DISTORTION_CORRECTION_MODE
   (Seite).
5. Z. Zhang, „A flexible new technique for camera calibration“, IEEE TPAMI 22(11), 2000,
   1330–1334, DOI 10.1109/34.888718; gelesen als Technischer Bericht MSR-TR-98-71:
   https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr98-71.pdf (Volltext,
   Abschnitte 4 und 5.1).
6. OpenCV, „Detection of ChArUco Boards“:
   https://docs.opencv.org/4.x/df/d4a/tutorial_charuco_detection.html (Quelltext der Seite).
7. S. Garrido-Jurado, R. Muñoz-Salinas, F. J. Madrid-Cuevas, M. J. Marín-Jiménez, „Automatic
   generation and detection of highly reliable fiducial markers under occlusion“, Pattern
   Recognition 47(6), 2014, 2280–2292, DOI 10.1016/j.patcog.2014.01.005 (nur die Angaben geprüft,
   nicht gelesen; OpenCV nennt die Arbeit als Grundlage).
8. Android-Entwicklerdoku, `OisSample`:
   https://developer.android.com/reference/android/hardware/camera2/params/OisSample (Seite).
9. Android-Entwicklerdoku, `CaptureRequest.CONTROL_VIDEO_STABILIZATION_MODE` und der Wert
   `PREVIEW_STABILIZATION` in `CameraMetadata`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#CONTROL_VIDEO_STABILIZATION_MODE
   (Seite).
10. S.-Y. Yeh u. a., „DIME-Net: Neural Network-Based Dynamic Intrinsic Parameter Rectification
    for Cameras with Optical Image Stabilization System“, arXiv:2303.11307, 2023,
    DOI 10.48550/arXiv.2303.11307 (Zusammenfassung).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 14 und 15. Rechnung im Leitstand:
`src/leitstand/kern/kalibrieren.py`.
