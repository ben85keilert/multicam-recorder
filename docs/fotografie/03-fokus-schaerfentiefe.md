# 3 Fokus und Schärfentiefe

[← Brennweite und Sensorgröße](02-brennweite-sensorgroesse.md) · [Übersicht](README.md) · [Zeit →](04-zeit-verschluss-flimmern.md)

**Kurz:**

- Fokus rechnet sich in Dioptrien (1/m) leichter als in Metern: Die Unschärfe wächst linear mit
  dem Abstand in Dioptrien, und der Schärfebereich liegt symmetrisch um den Fokus.
- Unschärfe in Pixeln = Brennweite in Pixeln × Durchmesser der Blendenöffnung in Metern ×
  Fehlfokus in Dioptrien. Für das Pixel 10 im Video 1080p sind das rund 4 Pixel je Dioptrie
  (*eigene Rechnung*).
- Ein Handy ist bei 1080p ab etwa 1 m bis unendlich gleichzeitig scharf. Eine Vollformatkamera
  mit gleichem Bildwinkel und f/2 schafft bei 3 m nur 2,4 bis 3,9 m.
- Ein neuer Fokus verschiebt die Brennweite in Pixeln um knapp ein halbes Prozent je Dioptrie.
  Darum verlangt der Leitstand nach neu gemessenem Fokus eine neue Optik.

## 3.1 Warum Dioptrien

Die Abbildungsgleichung einer dünnen Linse mit Gegenstandsweite $s$, Bildweite $s'$ und
Brennweite $f$:

$$\frac{1}{s} + \frac{1}{s'} = \frac{1}{f}$$

Mit $D = 1/s$ (in 1/m, also Dioptrien) ist $1/s' = 1/f - D$. Für $s \gg f$ folgt

$$s' \approx f + f^2 D$$

Der Weg, den die Linse zum Scharfstellen fahren muss, ist also proportional zu $D$ und nicht zum
Abstand in Metern. Von unendlich auf 1 m ist derselbe Weg wie von 1 m auf 0,5 m. Für das Pixel 10
mit $f \approx 4{,}6\ \mathrm{mm}$ (Herleitung in [Kapitel 2](02-brennweite-sensorgroesse.md))
sind das 21 µm je Dioptrie, bis 10 cm Nahgrenze gut 0,2 mm (*eigene Rechnung*).

Android gibt den Fokus deshalb in Dioptrien an: `LENS_FOCUS_DISTANCE` ist der „Abstand zur Ebene
schärfsten Fokus, gemessen von der vordersten Fläche der Linse“, 0 heißt unendlich, und der Wert
wird auf den Bereich von 0 bis `LENS_INFO_MINIMUM_FOCUS_DISTANCE` begrenzt [1]. Im Vertrag heißt
das Feld `fokus_dioptrien`, die Nahgrenze `fokus_naechster` (`protokoll/vertrag.md`, „Einstellen“).

## 3.2 Unschärfe in Pixeln

Die Kamera ist auf $D_0$ scharfgestellt, der Sensor steht also in der Bildweite $s_0'$. Ein Punkt
bei $D$ wird in der Bildweite $s'$ scharf abgebildet; auf dem Sensor entsteht stattdessen ein
Scheibchen. Sein Durchmesser folgt aus dem Strahlensatz mit dem Durchmesser der Blendenöffnung
$A = f/N$ ($N$ ist die Blendenzahl):

$$b = A\,\frac{\lvert s' - s_0'\rvert}{s'} = A\,s_0'\,\lvert D - D_0\rvert \approx \frac{f^2}{N}\,\lvert D - D_0\rvert$$

Das mittlere Gleichheitszeichen gilt für die dünne Linse exakt (beide Bildweiten aus der
Abbildungsgleichung einsetzen). Teilt man durch den Pixelabstand $p$, steht links die Unschärfe in
Pixeln und rechts die Brennweite in Pixeln $f_\mathrm{px} = f/p$, die das Kalibrieren liefert
([Kapitel 5](05-verzeichnung-kalibrierung.md)):

$$b_\mathrm{px} = f_\mathrm{px}\cdot A\cdot \lvert D - D_0\rvert$$

mit $A$ in Metern und $D$ in Dioptrien. Das ist die Formel dieses Kapitels: Sie braucht nur die
kalibrierte Brennweite und die Öffnung in Millimetern, keine Sensorgröße (*eigene Herleitung aus
der Abbildungsgleichung*; die Lehrbuchformeln in 3.3 sagen dasselbe in anderer Schreibweise).

| Hauptkamera | $f_\mathrm{px}$ (1920 × 1080) | $f$ | $N$ | Öffnung $A$ | Unschärfe je Dioptrie |
|---|---|---|---|---|---|
| Pixel 10 | 1498 px | 4,6 mm | 1,70 | 2,7 mm | 4,1 px |
| Xiaomi 11T | 1754 px | 6,3 mm | 1,75 | 3,6 mm | 6,3 px |

Woher die Werte stammen: $f_\mathrm{px}$ aus der Kalibrierung vom 20.12.2026 (`android/README.md`,
Prüfliste 14; die des Xiaomi mit Fehler 0,88 px und nur 54 % Bildfläche, sie ist zu wiederholen).
$N$ von den Herstellern, $f$ aus der Kleinbild-Brennweite und der Nenngröße des Sensors gerechnet
(Kapitel 2, dort mit Quellen; die wahre Brennweite nennt kein Hersteller, sie kann um einige
Prozent anders sein). Letzte Spalte: *eigene Rechnung*, `bilder/zeichnen.py`.

## 3.3 Schärfentiefe und hyperfokale Entfernung

„Scharf“ heißt: Das Scheibchen bleibt unter einem zulässigen Durchmesser $c$, dem
Zerstreuungskreis. Aus $b \le c$ folgt mit der Formel oben

$$\lvert D - D_0\rvert \le \frac{c\,N}{f^2} = \frac{1}{H}, \qquad H = \frac{f^2}{N\,c}$$

$H$ ist die hyperfokale Entfernung. In Dioptrien ist der Schärfebereich also ein Band fester
Breite um den Fokus, $D_0 \pm 1/H$. Zurück in Metern:

$$s_\mathrm{nah} = \frac{1}{D_0 + 1/H}, \qquad s_\mathrm{fern} = \frac{1}{D_0 - 1/H}$$

Ist $D_0 \le 1/H$ (Fokus bei $H$ oder weiter weg), reicht die Schärfe bis unendlich. Wer genau
auf $H$ scharfstellt, hat von $H/2$ bis unendlich alles im Schärfebereich. Die üblichen Formeln
für Nah- und Fernpunkt, $u_n = u f^2/(f^2 + N c (u - f))$ und
$u_f = u f^2/(f^2 - N c (u - f))$, sowie $H = f^2/(N c) + f$ stehen bei Conrad [2] und sind
dieselben Aussagen ohne die Näherung $s \gg f$.

**Welches $c$?** In der Fotografie richtet es sich nach dem Betrachter. Die übliche Vorgabe ist
1/1500 der Bilddiagonale, bei Kleinbild rund 0,03 mm; Zeiss nennt 1/3000 als strengste sinnvolle
Forderung [3]. Für Messaufnahmen ist der Betrachter ein Programm, und das Maß ist das Pixel des
Videos. Hier wird mit $c = 2$ Pixeln im Video 1080p gerechnet (*Festlegung dieses Tutorials*; für
das Pixel 10 entspricht das ziemlich genau 1/1500 der Diagonale).

| | 1/H bei 2 px | hyperfokal $H$ (2 px) | hyperfokal (1 px) |
|---|---|---|---|
| Pixel 10 | 0,49 dpt | 2,0 m | 4,1 m |
| Xiaomi 11T | 0,32 dpt | 3,2 m | 6,3 m |

*Eigene Rechnung*, `bilder/zeichnen.py`. Android nennt die hyperfokale Entfernung des Objektivs
auch selbst (`LENS_INFO_HYPERFOCAL_DISTANCE`, in Dioptrien, wenn `fokus_kalibrierung`
`APPROXIMATE` oder `CALIBRATED` ist [4]). Die App liest den Wert bisher nicht aus; welcher
Zerstreuungskreis dahintersteht, sagt die Doku nicht.

## 3.4 Was das für die Aufnahmeorte heißt

![Unschärfe über dem Abstand für drei feste Fokuswerte am Pixel 10](bilder/unschaerfe_fokus.svg)

Pixel 10, Durchmesser des Scheibchens in Pixeln des Videos (*eigene Rechnung*; nur Geometrie,
ohne Beugung und Abbildungsfehler):

| Fokus | 0,4 m | 0,6 m | 0,8 m | 1,0 m | 1,5 m | 2 m | 3 m | 4 m | 6 m | ∞ |
|---|---|---|---|---|---|---|---|---|---|---|
| 0,27 dpt (3,8 m, gemessen im Raum) | 9,1 | 5,7 | 4,0 | 3,0 | 1,6 | 1,0 | 0,3 | 0,1 | 0,4 | 1,1 |
| 0,63 dpt (1,6 m) | 7,6 | 4,2 | 2,5 | 1,5 | 0,2 | 0,5 | 1,2 | 1,5 | 1,9 | 2,5 |
| 0,80 dpt (1,25 m, Büro) | 6,9 | 3,5 | 1,8 | 0,8 | 0,5 | 1,2 | 1,9 | 2,2 | 2,6 | 3,3 |

**Ein Fokus für Büro und Raum?** In `docs/plan.md` steht als verworfen und ungeprüft: „ein
mittlerer Fokus für alle Orte“. Die Rechnung dazu: Das Büro (1 bis 1,5 m) liegt bei 1,0 bis
0,67 dpt, der Raum (3 bis 4 m) bei 0,33 bis 0,25 dpt. Beide zusammen überdecken 0,25 bis 1,0 dpt,
Mitte 0,63 dpt, halbe Breite 0,38 dpt. Am Pixel 10 passt das in ±0,49 dpt: Mit Fokus auf 1,6 m
blieben beide Orte unter 2 Pixeln. Am Xiaomi (±0,32 dpt) nicht ganz, dort wären es an den Rändern
gut 2 Pixel. *Eigene Rechnung, an keiner Aufnahme geprüft.* Dagegen spricht weiterhin, dass das
Xiaomi seinen Fokus ohne Einheit meldet (3.6): Ein Wert „1,6 m“ lässt sich dort nicht vorgeben,
nur ein gemessener Wert wiederholen. Der Fokus je Ort bleibt die sichere Lösung.

**Das Optik-Blatt bei festem Fokus.** Beim Kalibrieren wird das Blatt in 0,6 bis 1 m bewegt,
während der Fokus auf dem Platz der Person steht (am 17.12.2026 am Pixel 0,27 dpt). Das Scheibchen
ist dann 3 bis 6 Pixel groß, in 0,4 m schon 9. Das passt zur Angabe in `docs/kalibrieren.md`
(„Näher als 0,6 m wird es bei festem Fokus zu unscharf“) und gibt ihr eine Zahl; ob die Tafel bei
5 Pixeln Unschärfe noch so genau erkannt wird wie scharf, ist damit nicht gesagt
(`android/README.md`, Prüfliste 14, nennt das als ungeprüft). Abhilfe wäre mehr Abstand, was mit
dem kleinen Blatt die Bildecken schlechter füllt.

## 3.5 Ein neuer Fokus ändert die Optik

Beim Scharfstellen fährt die Linse vom Sensor weg; die Bildweite ist $s_0' \approx f\,(1 + f D_0)$.
Die Brennweite in Pixeln, wie das Kalibrieren sie misst, ist genau diese Bildweite geteilt durch
den Pixelabstand. Sie wächst also mit dem Fokus:

$$\frac{\Delta f_\mathrm{px}}{f_\mathrm{px}} \approx f\,\Delta D_0$$

Am Pixel 10 sind das 0,46 % je Dioptrie, rund 7 Pixel. Zwischen dem Fokus im Raum (0,27 dpt) und
einem im Büro (0,80 dpt) liegen 3,7 Pixel in der Brennweite; am Rand des Bildes, 960 Pixel von der
Mitte, verschiebt das einen Punkt um 2,4 Pixel (*eigene Rechnung, dünne Linse*). Die Optik gilt
deshalb je Ort mit dessen Fokus, und nach einem neu gemessenen Fokus markiert der Leitstand Optik,
Lage und Boden als überholt (`docs/kalibrieren.md`, „Wann neu kalibrieren“).

Die Rechnung nimmt an, dass das ganze Objektiv verschoben wird. *Aus dem Gedächtnis, ungeprüft:*
So arbeiten Handykameras in der Regel (Schwingspule, die den Linsenblock bewegt); Objektive
großer Kameras stellen oft mit einer inneren Linsengruppe scharf, dort ändert sich der Bildwinkel
anders.

## 3.6 Wie genau ist der gemeldete Wert?

`LENS_INFO_FOCUS_DISTANCE_CALIBRATION` kennt drei Stufen [5]:

| Stufe | Bedeutung laut Android-Doku | Gerät |
|---|---|---|
| `UNCALIBRATED` | Der Wert hat keine physikalische Einheit. Derselbe Wert kann zu anderer Zeit einen anderen echten Abstand ergeben, je nach Lage des Geräts, Alter der Mechanik und Temperatur | Xiaomi 11T |
| `APPROXIMATE` | Der Wert ist in Dioptrien gemessen, mit derselben Einschränkung bei der Wiederholbarkeit | Pixel 10 |
| `CALIBRATED` | Dioptrien, wiederholbar und dem echten Abstand entsprechend | keines der beiden |

Gemessen am 17.12.2026 (`android/README.md`, Prüfliste 11): Das Pixel meldet am Platz der Person
0,2651 dpt, also etwa 3,8 m. Das Xiaomi meldet 0,8179 ohne Einheit; am 14.12. stand dort für
einen anderen Abstand 5,5. Vorgegeben und nach dem Sperren zurückgemeldet wurde an beiden derselbe
Wert, und die Schärfe (Varianz des Laplace-Filters) war in beiden Aufnahmen gleich.

Die Einschränkung „je nach Lage des Geräts“ ist bei beiden Handys ernst zu nehmen: Der
Linsenblock hängt an Federn, und die Schwerkraft zieht ihn hochkant anders als flach liegend
(*Deutung aus der Doku*; an den Geräten nicht gemessen). Fokus also in der Haltung messen, in der
aufgenommen wird. Der Ablauf im Kalibrierfenster tut das von selbst, weil die Handys schon stehen.

## 3.7 Autofokus in einem Absatz

Der Agent lässt beim Einstellen kurz den Autofokus laufen (`CONTROL_AF_MODE_CONTINUOUS_VIDEO`) und
sperrt dann auf den gemeldeten Abstand, oder er setzt gleich den vorgegebenen Wert
(`Kamera2.kt`, `einstellen`). Google nennt für die Hauptkamera des Pixel 10 „Quad PD“ und einen
Laser-Autofokus für alle Rückkameras [6]; Samsung nennt für den Sensor des Xiaomi 11T „Super PD“
[7]. *Aus dem Gedächtnis, ungeprüft:* „PD“ steht für Phasendetektion. Teilpixel sehen die
Blendenöffnung von links und von rechts; ist das Bild unscharf, sind die beiden Teilbilder
gegeneinander verschoben, und aus der Verschiebung folgt Richtung und Weite des Fehlfokus in einem
Schritt. Der ältere Kontrast-Autofokus sucht dagegen durch Probieren das Maximum der Schärfe und
pumpt dabei sichtbar. Bei wenig Licht wird jede Art unsicher; ein fest vorgegebener Fokus ist
dann die bessere Wahl.

## 3.8 Vergleich mit einer großen Kamera

Derselbe Bildausschnitt wie das Video des Pixel 10 (Diagonale 73°) braucht an einer
Vollformatkamera rund 28 mm Brennweite. Bei f/2 und $c = 0{,}03\ \mathrm{mm}$ ist
$H = 13\ \mathrm{m}$; auf 3 m scharfgestellt reicht die Schärfe von 2,4 bis 3,9 m. Das Pixel 10
mit Fokus auf 3 m und $c$ = 1/1500 seiner Diagonale ist von 1,3 m bis unendlich scharf (*eigene
Rechnungen*). Für eine Bewegungsaufnahme, in der sich die Person durch den Raum bewegt, ist das
ein Vorteil des Handys. Für ein Porträt mit unscharfem Hintergrund ist es der Nachteil, den die
Handys rechnerisch überspielen ([Kapitel 6](06-vom-sensor-zur-datei.md)).

Der Grund ist die Öffnung in Millimetern, nicht die Blendenzahl: 2,7 mm am Pixel gegen 14 mm am
28-mm-Objektiv bei f/2. Mehr dazu in [Kapitel 2](02-brennweite-sensorgroesse.md), „Äquivalenz“.

## 3.9 Für die Praxis

- Messaufnahme: Fokus einmal am Platz der Person messen und merken, in Aufnahmehaltung des
  Handys. Danach nur noch vorgeben.
- Abstand der Person in Dioptrien denken: Zwischen 2 m und unendlich liegt nur eine halbe
  Dioptrie. Kritisch wird es erst unter 1 m.
- Nahaufnahmen (Blatt, Gesicht, Hände) brauchen ihren eigenen Fokus. Unter 0,5 m ist jede
  Dioptrie Fehlfokus sichtbar.
- Foto: Für Landschaft und Gruppen stellt das Handy praktisch immer richtig scharf. Unschärfe im
  Handybild ist viel häufiger Bewegung ([Kapitel 4](04-zeit-verschluss-flimmern.md)) oder
  Rauschminderung ([Kapitel 6](06-vom-sensor-zur-datei.md)) als falscher Fokus.

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial. „Seite“ heißt: die Webseite wurde abgerufen und die
zitierte Stelle darin gefunden; „Volltext“: das Dokument wurde als Text gelesen.

1. Android-Entwicklerdoku, `CaptureRequest.LENS_FOCUS_DISTANCE`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#LENS_FOCUS_DISTANCE
   (Seite, Stand 17.12.2026).
2. J. Conrad, „Depth of Field in Depth“, Large Format Page, 2006:
   https://www.largeformatphotography.info/articles/DoFinDepth.pdf (Volltext; Gleichungen 6, 7,
   11 bis 13; kein begutachteter Aufsatz).
3. H. H. Nasse, „Depth of Field and Bokeh“, Carl Zeiss, Camera Lens Division, März 2010:
   https://lenspire.zeiss.com/photo/app/uploads/2018/02/cln35_en_web_special_bokeh.pdf (Volltext).
4. Android-Entwicklerdoku, `CameraCharacteristics.LENS_INFO_HYPERFOCAL_DISTANCE` und
   `LENS_INFO_MINIMUM_FOCUS_DISTANCE`:
   https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INFO_HYPERFOCAL_DISTANCE
   (Seite).
5. Android-Entwicklerdoku, `CameraCharacteristics.LENS_INFO_FOCUS_DISTANCE_CALIBRATION` und die
   drei Werte in `CameraMetadata`:
   https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INFO_FOCUS_DISTANCE_CALIBRATION
   (Seite).
6. Google Store, technische Daten des Pixel 10:
   https://store.google.com/us/product/pixel_10_specs?hl=en-US (Seite).
7. Samsung Newsroom, 16.09.2020, Vorstellung der ISOCELL-Sensoren mit 0,7 µm (HM2):
   https://news.samsung.com/in/samsung-expands-advanced-0-7%ce%bcm-pixel-isocell-image-sensor-offerings-for-wider-mobile-applications
   (Seite).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 3, 11 und 14. Rechnungen:
`bilder/zeichnen.py`.
