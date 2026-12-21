# 7 Handy gegen Kamera

[← Vom Sensor zur Datei](06-vom-sensor-zur-datei.md) · [Übersicht](README.md) · [Glossar](glossar.md) · [Licht setzen →](08-licht-setzen.md)

**Kurz:**

- Der Unterschied ist die Öffnung in Millimetern und die Sensorfläche. Daraus folgen Lichtmenge,
  Schärfentiefe und Helligkeitsumfang; alles andere ist Bedienung und Software.
- Das Handy gewinnt, wo viel Schärfentiefe, Rechenleistung, Fernsteuerung und Verfügbarkeit
  zählen. Für dieses Projekt ist es deshalb die richtige Kamera.
- Die große Kamera gewinnt bei bewegten Motiven in wenig Licht, bei unscharfem Hintergrund, bei
  langen Brennweiten und überall, wo man die Blende braucht.
- Eine Webcam ist ein Handy ohne dessen Stärken: kleiner Sensor, kaum Regler, keine Zeit vom
  Sensor.

## 7.1 Die Zahlen nebeneinander

Dieses Kapitel führt keine neue Physik ein; es stellt nebeneinander, was die Kapitel 1 bis 6
einzeln hergeleitet haben. Als große Kamera dient ein Beispiel: Kleinbild (Sensor 36 × 24 mm,
auch Vollformat genannt) mit 24 Megapixeln und ein Objektiv mit 28 mm und f/2, das denselben
Ausschnitt zeigt wie das Video des Pixel 10. Die Sensorwerte der großen Kamera sind die
gemessenen der Sony α7 III aus [Kapitel 1](01-licht-sensor-iso.md).

![Die Öffnungen der Hauptkameras beider Handys, des Tele am Pixel 10 und zweier Kleinbildobjektive als Kreise im selben Maßstab](bilder/oeffnungen.svg)

Das Bild zeigt den Unterschied, aus dem fast alles Weitere folgt: die Öffnung, also den
Durchmesser, durch den das Objektiv Licht sammelt (Brennweite geteilt durch Blendenzahl,
[Kapitel 1](01-licht-sensor-iso.md)). Die Blendenzahlen sind fast gleich, f/1,7 gegen f/2; die
Öffnungen sind es nicht, 2,7 mm gegen 14 mm. Bei gleichem Bildausschnitt bestimmt die Fläche der
Öffnung, wie viel Licht aus der Szene im Bild ankommt, und ihr Durchmesser, wie schnell die
Unschärfe neben der Schärfeebene wächst ([Kapitel 2](02-brennweite-sensorgroesse.md),
„Äquivalenz“; [Kapitel 3](03-fokus-schaerfentiefe.md), 3.2). Die Zahlen unter den Kreisen sind
*eigene Rechnung*, `bilder/zeichnen.py`.

| | Pixel 10, Hauptkamera | Xiaomi 11T, Hauptkamera | Kleinbild, 28 mm f/2 | Kapitel |
|---|---|---|---|---|
| Sensorfläche (Nenngröße) | 31 mm² | 53 mm² | 864 mm² | 2 |
| Öffnung | 2,7 mm | 3,6 mm | 14 mm | 2 |
| Licht je Bild bei gleicher Zeit | 1 | 1,6 | 20 | 2 |
| Sättigung eines Pixels | rund 5000 e⁻ (für 0,8-µm-Pixel veröffentlicht) | nicht bekannt | 93 703 e⁻ | 1 |
| Helligkeitsumfang eines Einzelbilds | etwa 10 Blendenstufen | | etwa 14 | 1 |
| scharf bei Fokus auf 3 m | 1,3 m bis unendlich | | 2,4 bis 3,9 m | 3 |
| Beugungsscheibchen gegen Pixel | 2,3 µm gegen 0,8 µm | 2,3 µm gegen 0,7 µm | 2,7 µm gegen 6 µm | 2 |
| Blende | fest | fest | verstellbar | 1 |
| Durchlaufzeit des Sensors | nicht bekannt | nicht bekannt | je nach Modell; veröffentlicht sind 19 ms für eine Canon 650D in 1080p und 5 ms für ein iPhone 15 Pro | 4 |
| Zeit je Bild in einer bekannten Uhr | ja (`REALTIME`) | ja (`REALTIME`) | *aus dem Gedächtnis:* in der Regel nicht | 4 |
| vom Rechner steuerbar | ja, über die eigene App | ja | je nach Hersteller, meist eingeschränkt | – |

Alle Zahlen der Handys aus den genannten Kapiteln (dort mit Quellen); die Zeile zur
Durchlaufzeit nach [1] und [2]. „Licht je Bild“ ist Sensorfläche geteilt durch das Quadrat der
Blendenzahl, bezogen auf das Pixel 10 (*eigene Rechnung*): Die Lichtmenge je Sensorfläche geht mit
$1/N^2$, mal der Fläche ist das die Lichtmenge im ganzen Bild. Für Kleinbild sind das
$864/2^2 = 216$, für das Pixel 10 $31/1{,}7^2 = 10{,}7$, das Verhältnis ist 20. Die Fläche der
Öffnung im Bild oben ergibt mit 27 etwas mehr, weil das Video nur einen Teil der Sensorfläche des
Pixel 10 nutzt und die Tabelle mit der ganzen rechnet.

Wie die Zeilen zu lesen sind:

- **Sättigung** ist die größte Ladung, die ein Pixel fasst, **Helligkeitsumfang** das Verhältnis
  von dort bis zum Rauschen, in Blendenstufen (Faktoren 2). Vier Stufen Unterschied heißen: Die
  große Kamera fasst im selben Bild einen 16-mal größeren Helligkeitsunterschied (Kapitel 1).
- **Beugungsscheibchen gegen Pixel:** Am Handy ist das kleinste Scheibchen, das die Optik
  liefern kann, dreimal so groß wie ein Pixel; an der großen Kamera ist es kleiner als ein Pixel.
  Dort begrenzt der Sensor die Auflösung, am Handy die Optik (Kapitel 2).
- **Zeit je Bild in einer bekannten Uhr:** Android liefert zu jedem Bild den Beginn der
  Belichtung in der Uhr des Systems (`REALTIME`); damit lassen sich die Bilder mehrerer Geräte
  zeitlich zuordnen (Kapitel 4).

## 7.2 Wo das Handy gewinnt

**Schärfentiefe.** Was beim Porträt stört, hilft bei der Messung: Eine Person, die sich zwischen
1,5 und 5 m bewegt, bleibt ohne Nachführen scharf, und ein fest gesperrter Fokus genügt
([Kapitel 3](03-fokus-schaerfentiefe.md)). Eine große Kamera müsste dafür auf f/8 bis f/11
abblenden (die Blende schließen, also die Öffnung verkleinern) und verlöre damit ihren
Lichtvorteil fast ganz: f/9 an Kleinbild sammelt je Bild so viel Licht wie das Pixel 10 bei f/1,7
([Kapitel 2](02-brennweite-sensorgroesse.md)). Die Rechnung dazu: Die Blendenzahl des Handys mal
dem Formatfaktor, $1{,}7 \cdot 5{,}4 = 9{,}2$; bei dieser Blende ist die Öffnung des
Kleinbildobjektivs so groß wie die des Handys, rund 3 mm, und gleiche Öffnung bei gleichem
Bildwinkel heißt gleiche Schärfentiefe und gleich viel Licht. Bei gleicher
Schärfentiefe und gleichem Bildwinkel sind Handy und große Kamera in der Lichtmenge gleichauf.
Das ist der Kern der Äquivalenz, und er wird oft übersehen.

**Programmierbarkeit.** Android legt die Kamera über Camera2 offen: Belichtung, ISO, Fokus und
Weißabgleich je Bild setzen und sperren, feste Bildrate verlangen, zu jedem Bild die Sensorzeit in
derselben Uhr wie der Rest des Systems. Geräte der Stufe `FULL` garantieren die manuelle
Sensorsteuerung und die Steuerung je Bild [3]; das Xiaomi 11T meldet sogar `LEVEL_3`
(`android/README.md`, Prüfliste 1). Der ganze Agent beruht darauf. Dazu kommen WLAN, Speicher,
Bildschirm und Akku im selben Gerät.

**Rechenfotografie.** Bei ruhigen Motiven holt das Verrechnen vieler Bilder einen Teil des
Lichtnachteils zurück ([Kapitel 6](06-vom-sensor-zur-datei.md)): Nachtaufnahmen aus der Hand,
großer Helligkeitsumfang im Gegenlicht, brauchbarer Digitalzoom. Der Übersichtsartikel von
Delbracio u. a. stellt es als Tausch dar: zwei Größenordnungen weniger Licht, zwei Größenordnungen
mehr Rechenleistung [4].

**Stückzahl.** Mehrere Perspektiven brauchen mehrere Kameras. Zwei Handys und ein Tablet sind
schon da; drei große Kameras mit Fernsteuerung nicht.

**Schnelle Sensoren.** Neue Handysensoren lesen schnell aus (5 ms am iPhone 15 Pro in 4K [2]),
schneller als manche große Kamera im Videobetrieb [1]. Ob das für die beiden eigenen Handys gilt,
ist offen.

## 7.3 Wo das Handy verliert

**Bewegung bei wenig Licht.** Hier hilft kein Rechnen, weil sich bewegte Bilder nicht mitteln
lassen. Die große Kamera kann die Blende öffnen und hat dann den Faktor 20 an Licht. Der
Rauschabstand wächst mit der Wurzel der Lichtmenge, also um den Faktor 4,5: Bei 5 ms in
Zimmerlicht (150 lx) ist das der Unterschied zwischen einem Rauschabstand von 18 und einem von 80
im fertigen Videopixel (*eigene Rechnung:* Wurzel aus 20, mal dem Wert aus Kapitel 1). Zur
Einordnung: Die Norm nennt 10 „annehmbar“ und 40 „ausgezeichnet“ (Kapitel 1).

**Unscharfer Hintergrund.** Optisch nicht zu haben; das gerechnete Porträt scheitert an Haaren,
Brillen und allem, was die Tiefenkarte nicht auflöst (*aus dem Gedächtnis, ungeprüft*).

**Lange Brennweiten.** Das Tele des Pixel 10 hat 4,4 mm Öffnung
([Kapitel 2](02-brennweite-sensorgroesse.md)); ein Kleinbildobjektiv mit 100 mm und f/2,8 hat
36 mm. Im Quadrat ist das ein Faktor 66 an Licht (die beiden rechten Kreise im Bild zu 7.1 gegen
den dritten). Eine lange Brennweite braucht für dieselbe Blendenzahl eine entsprechend große
Öffnung, und für eine Linse von 36 mm Durchmesser ist an einem Handy kein Platz (*eigene
Folgerung*).

**Helles Licht im Video.** Eine große Kamera hat drei Stellgrößen für die Helligkeit: Blende,
Zeit und ISO. Am Handy ist die Blende fest, und ist die ISO am unteren Anschlag, bleibt nur die
Belichtungszeit. Für die halbe Bilddauer ([Kapitel 4](04-zeit-verschluss-flimmern.md)) ist es
draußen zu hell:

![Belichtungszeit des Pixel 10 über der Beleuchtungsstärke bei ISO 50, ohne Filter und mit Graufiltern von 4 und 7 Blendenstufen](bilder/helles_licht.svg)

Die unterste Linie ist die Belichtungsgleichung aus [Kapitel 1](01-licht-sensor-iso.md), nach
der Zeit aufgelöst, $t = 250 N^2/(E S)$. Bei 10 000 lx, f/1,7 und ISO 50 ergibt sie
$250 \cdot 2{,}89/(10\ 000 \cdot 50)$ s = 1,4 ms. Das orangefarbene Band ist die halbe Bilddauer,
17 bis 21 ms. Die Linie erreicht es nur unter 1000 lx. Draußen fehlt ein **Graufilter**
(Neutraldichtefilter, ND): ein Filter, das alle Farben gleich stark abschwächt [7]. Ein Filter
ND16 lässt ein Sechzehntel durch, das sind vier Blendenstufen; ND128 sind sieben [7]. Für 20 ms
braucht es bei 10 000 lx knapp vier Stufen, in der Sonne (100 000 lx) sieben (*eigene Rechnung;
ISO 50 als niedrigste ISO angenommen*). Ohne Filter wirkt Bewegung im Video abgehackt
(Kapitel 4, 4.2). Für die Messung ist die kurze Zeit erwünscht.

**Helligkeitsumfang im Einzelbild.** Etwa vier Blendenstufen weniger (Kapitel 1). Beim Foto
gleicht die Serie es aus, im Video nur zum Teil.

**Undurchsichtige Verarbeitung.** Rauschminderung, Schärfung, Tonwertkurve und Entzerrung laufen
mit, wie der Hersteller sie eingestellt hat (Kapitel 6). Die ISO-Zahl darf nach einem Verfahren
bestimmt sein, das der Hersteller wählt (Kapitel 1). Der Fokuswert des Xiaomi hat keine Einheit
(Kapitel 3).

**Bedienung.** Kein Rad für Zeit und Blende. Die Kamera-App des Pixel 10 ohne „Pro“ hat laut
DPReview keine manuellen Regler [5]; wer Zeit und ISO selbst setzen will, braucht eine andere App
([Kapitel 9](09-praxis-handy.md)).

**Wärme.** Ein Handy führt die Wärme von Sensor und Prozessor nur über das Gehäuse ab. Apple
beschreibt für das iPhone, dass bei Hitze Kamerafunktionen abgeschaltet werden und die Leistung
sinkt [6]. Für die eigenen Geräte meldet der Agent die Wärmestufe von Android (`waerme` in
`zustand`); wie lange die Bildrate bei 1080p hält, ist offen (`android/README.md`, Prüfliste 23).

## 7.4 Die Webcam

Die Kamera des Laptops, wie sie am 14.12.2026 vermessen wurde (`docs/plan.md`, „Webcam-Probe“):

| | Laptop-Kamera | Handy |
|---|---|---|
| Auflösung | höchstens 1280 × 720 | 1920 × 1080 und mehr |
| Fokus | kein Autofokus, fest | messbar und vorgebbar |
| Belichtung | sperrbar (ein Reglerwert des Treibers) | Zeit in Nanosekunden und ISO |
| Weißabgleich | sperrbar, in Kelvin | sperrbar |
| Bildtakt | Median 32,0 ms, größter Abstand 36 ms, Mittel 33,3 ms | jeder Abstand gleich, 33,339 ms am Pixel 10 |
| Zeit je Bild | Zeit des Treibers beim Eintreffen | Beginn der Belichtung am Sensor |

Der unruhige Takt ist der wichtigste Unterschied: Die Webcam liefert Bilder, wann der Treiber sie
hat, das Handy im Takt des Sensors. Bei der Webcam schwankt der Abstand zweier Bilder zwischen
32 und 36 ms, und die Zeit, die an jedem Bild steht, ist die seines Eintreffens im Rechner, nicht
die seiner Belichtung; wie lange es unterwegs war, ist nicht bekannt. Bei einer Hand mit 0,5 m/s
sind 4 ms Unsicherheit 2 mm (*eigene Rechnung*). Als dritte Perspektive taugt sie trotzdem (Prüfliste 8: Hände
treffen sich in beiden Videos im selben Bild); für Sensorgröße und Blende gibt es keine Angaben.

## 7.5 Was daraus für das Projekt folgt

- Für die Messung sind die Handys die passende Wahl. Ihr Nachteil, das Licht, lässt sich am
  Aufnahmeort für wenig Geld beheben ([Kapitel 8](08-licht-setzen.md)); ihr Vorteil, die
  Steuerbarkeit, ist mit einer großen Kamera kaum nachzubauen.
- Für Erklärvideos (Ziel 5 in `docs/plan.md`) zählen andere Dinge: Hauttöne, Helligkeitsumfang,
  ein ruhiger Hintergrund. Dort lohnt zuerst Licht und Bildaufbau
  ([Kapitel 9](09-praxis-handy.md)), eine große Kamera erst danach.
- Eine große Kamera lohnt, wenn regelmäßig bewegte Motive bei wenig Licht, unscharfer Hintergrund
  oder lange Brennweiten gebraucht werden. Welche, ist eine Frage von Preisen und Modellen, die
  hier nicht nachgeschlagen wurden.

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial, Quelle 7 am 21.12.2026. „Volltext“: als Text gelesen;
„Seite“: Webseite abgerufen und die Stelle darin gefunden.

1. L. Masson, F. Cao, C. Viard, F. Guichard (DxO Labs), „Device and algorithms for camera timing
   evaluation“, Proc. SPIE 9016 (2014), 90160G, DOI 10.1117/12.2042161 (Volltext, Fassung der
   Autoren).
2. G. Machu, „iPhone 15 Pro Lab Test“, CineD, 29.11.2023:
   https://www.cined.com/iphone-15-pro-lab-test-rolling-shutter-dynamic-range-and-exposure-latitude/
   (Seite).
3. Android-Entwicklerdoku, `CameraCharacteristics.INFO_SUPPORTED_HARDWARE_LEVEL` und
   `CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_FULL`:
   https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#INFO_SUPPORTED_HARDWARE_LEVEL
   (Seite, Stand 17.12.2026).
4. M. Delbracio, D. Kelly, M. S. Brown, P. Milanfar, „Mobile Computational Photography: A Tour“,
   Annual Review of Vision Science 7 (2021), 571–604, DOI 10.1146/annurev-vision-093019-115521;
   gelesen als arXiv:2102.09000 (Volltext, Abschnitt 2).
5. DPReview, Vergleich der Pixel-10-Reihe, 22.08.2025: https://www.dpreview.com/?p=182754 (Seite).
6. Apple Support, „If your iPhone or iPad gets too hot or too cold“, 14.05.2026:
   https://support.apple.com/en-us/118431 (Seite).
7. Wikipedia, „Neutral-density filter“: https://en.wikipedia.org/wiki/Neutral-density_filter
   (Seite; Einleitung und Tabelle im Abschnitt „Ratings“: ND16 vier, ND128 sieben Blendenstufen).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste; `docs/plan.md`, „Webcam-Probe“.
Rechnungen und Bilder: `bilder/zeichnen.py`.
