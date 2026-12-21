# 10 Versuche mit den eigenen Geräten

[← Praxis mit dem Handy](09-praxis-handy.md) · [Übersicht](README.md) · [Glossar](glossar.md)

Zu jedem Kapitel ein kleiner Versuch. Jeder nennt, was nach den Rechnungen herauskommen sollte;
weicht das Ergebnis ab, ist das die interessantere Auskunft. **Keiner der Versuche ist bisher
gelaufen**, die erwarteten Werte sind *eigene Rechnungen* aus den Kapiteln.

Für alle gilt: Aufnahmen bleiben in der Ablage außerhalb des Repos (Regel 1 in `CLAUDE.md`); ins
Repo gehören nur Zahlen. Mit dem Leitstand aufnehmen, weil er Belichtung, ISO, Boost und Fokus
sperrt und in `aufnahme.json` festhält. Die Belichtungszeit lässt sich im Leitstand je Kamera
begrenzen („je Kamera …“, Feld `belichtung_max_ns`).

Jeder Versuch hat dieselben Teile: die **Frage**, den **Aufbau**, die **Durchführung** und die
**Erwartung**, also die Zahl, die nach den Formeln der Kapitel herauskommen müsste. Die Erwartung
vorher aufzuschreiben ist der Kern: Nur dann fällt auf, wenn das Gerät etwas anderes tut als das
Modell.

## Versuch 1: Rauschen und Licht (Kapitel 1)

**Frage:** Wächst der Rauschabstand mit der Wurzel der Belichtungszeit?

**Aufbau:** Handy auf dem Stativ, eine gleichmäßige graue oder weiße Fläche formatfüllend, Licht
konstant (Tageslicht ohne Sonne oder geprüfte Lampe, Versuch 4).

**Durchführung:** Je 3 s aufnehmen mit Belichtung höchstens 30, 10, 5 und 2 ms. Der Agent gleicht
mit der ISO aus, die Helligkeit bleibt etwa gleich. Je Aufnahme die Schwankung jedes Pixels über
die Zeit messen:

```python
import sys

import cv2
import numpy as np

cap = cv2.VideoCapture(sys.argv[1])
bilder = []
while len(bilder) < 60:
    ok, bild = cap.read()
    if not ok:
        break
    h, w = bild.shape[:2]
    grau = cv2.cvtColor(bild, cv2.COLOR_BGR2GRAY)
    bilder.append(grau[h // 2 - 50:h // 2 + 50, w // 2 - 50:w // 2 + 50].astype(np.float64))
stapel = np.stack(bilder)
mittel = stapel.mean()
rauschen = stapel.std(axis=0).mean()          # Schwankung je Pixel über die Zeit
print(f"Mittel {mittel:.1f}  Rauschen {rauschen:.2f}  Verhältnis {mittel / rauschen:.1f}")
```

Aufruf: `uv run python rauschen.py <Ablage>/<Aufnahme>/roh/cam01.mp4` (das Skript liegt nicht im
Repo; es lief am 20.12.2026 an einem künstlichen Testvideo).

Was das Skript tut: Es liest 60 Bilder (2 s), nimmt aus jedem das Quadrat von 100 × 100 Pixeln in
der Bildmitte und wandelt es in Grauwerte. Die Szene ändert sich nicht; schwankt der Wert eines
Pixels trotzdem von Bild zu Bild, ist das Rauschen. `std(axis=0)` ist diese Schwankung für jedes
der 10 000 Pixel, gemittelt wird über alle. Ausgegeben werden die mittlere Helligkeit, das
Rauschen und ihr Verhältnis.

**Erwartung:** Die Zahl der Elektronen wächst mit der Belichtungszeit, das Photonenrauschen mit
ihrer Wurzel, ihr Verhältnis also ebenfalls mit der Wurzel ([Kapitel 1](01-licht-sensor-iso.md)).
Von 2 auf 30 ms steigt das Verhältnis um $\sqrt{15} \approx 3{,}9$, solange
Photonenrauschen überwiegt; die Zwischenwerte sind 1,6 bei 5 ms und 2,2 bei 10 ms, jeweils
bezogen auf 2 ms.

![Erwartetes Verhältnis von Mittel zu Rauschen über der Belichtungszeit, dazu zwei mögliche Abweichungen als Schema](bilder/versuch_rauschen.svg)

Beide Achsen im Bild sind logarithmisch; ein Wurzelgesetz ist darin eine Gerade mit der Steigung
ein halb. Die vier Messpunkte gegen diese Gerade zu halten ist die Auswertung. Das Verhältnis im Video ist nicht der Rauschabstand des Lichts: Wegen
der Tonwertkurve ist er etwa um den Faktor 2,2 kleiner als das gemessene Verhältnis
([Kapitel 6](06-vom-sensor-zur-datei.md)), und Rauschminderung und Verdichtung glätten zusätzlich.

**Was Abweichungen sagen:** Steigt das Verhältnis kaum, mittelt das Handy über die Zeit
(Rauschminderung), und die Kurve misst die Verarbeitung statt den Sensor. Knickt sie bei kurzer
Zeit nach unten, ist die ISO über der analogen Grenze oder das Ausleserauschen erreicht. Beide
Fälle sind im Bild gestrichelt eingezeichnet (als Schema, die Form ist nicht gerechnet).

## Versuch 2: Bildwinkel und Brennweite (Kapitel 2)

**Frage:** Stimmt die kalibrierte Brennweite mit dem Maßband überein?

**Aufbau:** Handy im Abstand $d$ senkrecht vor einer Wand (Abstand von der Linse gemessen). An der
Wand ein Maßband entlang der langen Bildseite.

**Durchführung:** Vorschau im Leitstand, ablesen, welche Strecke $W$ von Bildrand zu Bildrand
sichtbar ist.

![Draufsicht: Handy vor einer Wand mit Maßband, der sichtbare Bereich als Dreieck](bilder/versuch_bildwinkel.svg)

**Erwartung:** Die Lochkamera bildet eine Strecke $W$ im Abstand $d$ auf $f_\mathrm{px} W/d$
Pixel ab ([Kapitel 5](05-verzeichnung-kalibrierung.md), 5.1). Füllt die Strecke die lange
Bildseite, sind das 1920 Pixel, also $W = 1920 d / f_\mathrm{px}$. Am Pixel 10 mit 1498 Pixeln
sind das $1920 \cdot 2/1498 = 2{,}56$ m bei $d = 2$ m, am Xiaomi 11T mit 1754 Pixeln 2,19 m.
Umgekehrt gelesen: Aus dem gemessenen $W$ folgt $f_\mathrm{px} = 1920 d/W$; ein Fehler von 1 cm
im Abstand ändert das Ergebnis um 0,5 %, das sind gut 7 Pixel (*eigene Rechnung*). Am Rand verschiebt die Verzeichnung das Ergebnis
um wenige Prozent.

**Dazu:** Wahre Brennweite und Sensormaße nennt Android in `LENS_INFO_AVAILABLE_FOCAL_LENGTHS` und
`SENSOR_INFO_PHYSICAL_SIZE`. *Idee, nicht gebaut:* beide in `diagnose` der Antwort auf „Einstellen“
aufnehmen; dann ließen sich die Nenngrößen aus Kapitel 2 durch Gerätewerte ersetzen.

## Versuch 3: Schärfentiefe (Kapitel 3)

**Frage:** Stimmt die Tabelle der Unschärfe über dem Abstand?

**Aufbau:** Ein Blatt mit feinem Text oder das Optik-Blatt, Handy auf dem Stativ, Fokus „gemerkten
Wert nehmen“ (am Pixel 10 zuletzt 0,27 dpt).

**Durchführung:** Das Blatt in 0,4, 0,6, 1, 2 und 4 m je 2 s ruhig halten. Aus den Videos je ein
Bild ansehen: Ab welchem Abstand sind Linien von 1 mm Breite getrennt, ab welchem die Zellen der
Codes auf dem Optik-Blatt (4,5 mm)?

**Erwartung** (Pixel 10, Fokus 0,27 dpt): Scheibchen von 9, 6, 3, 1 und 0 Pixeln
([Kapitel 3](03-fokus-schaerfentiefe.md)). Ein Pixel entspricht im Abstand $s$ einer Strecke von
$s / f_\mathrm{px}$, bei 0,6 m also 0,4 mm; das Scheibchen ist dort 2,3 mm breit und verschluckt
Linien von 1 mm. Für alle fünf Abstände (*eigene Rechnung*):

| Abstand | ein Pixel auf dem Blatt | Scheibchen in Pixeln | Scheibchen auf dem Blatt |
|---|---|---|---|
| 0,4 m | 0,27 mm | 9 | 2,4 mm |
| 0,6 m | 0,40 mm | 6 | 2,3 mm |
| 1 m | 0,67 mm | 3 | 2,0 mm |
| 2 m | 1,3 mm | 1 | 1,3 mm |
| 4 m | 2,7 mm | 0 | 0,2 mm |

Die letzte Spalte zeigt etwas, das die Pixelzahlen verdecken: Auf dem Blatt gemessen ist das
Scheibchen nie größer als die Öffnung des Objektivs, 2,7 mm, gleich wie nah das Blatt ist. Von
jedem Punkt der Schärfeebene läuft ein Strahlenkegel zur Öffnung, und ein Blatt, das näher
steht, schneidet diesen Kegel bei einem Durchmesser zwischen null und dem der Öffnung
(*eigene Rechnung:* Öffnung mal $1 - s/s_F$, mit dem Abstand $s_F = 3{,}7$ m der Schärfeebene).
Daraus folgt die Erwartung für den Versuch: Linien von 1 mm sind nirgends sauber getrennt, nah
wegen des Scheibchens und ab 2 m, weil ein Pixel dort schon mehr als 1 mm überdeckt. Die Zellen
der Codes mit 4,5 mm sind bei allen fünf Abständen zu unterscheiden; in 4 m bleiben dafür noch
1,7 Pixel je Zelle.

## Versuch 4: Flimmern und Durchlaufzeit (Kapitel 4)

**Frage:** Flimmern die Lampen am Aufnahmeort, und wie lange braucht der Sensor für ein Bild?

**Aufbau:** Raum abgedunkelt, nur die zu prüfende Lampe an. Handy auf eine gleichmäßig beleuchtete
Wand richten.

**Durchführung:** Belichtung höchstens 2 ms einstellen und die Vorschau ansehen, dann 3 s
aufnehmen.

**Erwartung:**

![Vier Streifenbilder einer gleichmäßigen Wand: eine halbe, eine, zwei und drei Perioden aus hell und dunkel über die Bildhöhe](bilder/versuch_streifen.svg)

- Flimmert die Lampe, zeigt das Bild helle und dunkle Streifen, die wandern (mit rund 10 Hz bei
  30 Bildern/s). Bei 2 ms bleiben 94 % der Schwankung der Lampe sichtbar. Ohne Streifen ist die
  Lampe für die Kamera Gleichlicht.
- Die Zahl der Perioden über das ganze Bild, mal 10 ms, ist die Durchlaufzeit; eine Periode ist
  ein heller und ein dunkler Streifen zusammen. Zwei Perioden heißen 20 ms, eine halbe 5 ms
  (im Bild von links nach rechts 5, 10, 20 und 30 ms; *gezeichnet, nicht aufgenommen*). Der
  Grund: Die Lampe braucht 10 ms von einer Helligkeitsspitze zur nächsten, und der Sensor
  schreibt in dieser Zeit so viele Zeilen, wie er eben schafft
  ([Kapitel 4](04-zeit-verschluss-flimmern.md), 4.5). Am besten in einem Standbild der Aufnahme
  zählen, nicht in der laufenden Vorschau.
- Die Richtung der Streifen zeigt die Ausleserichtung: Stehen sie bei hochkant gehaltenem Handy
  senkrecht, liegen die Zeilen des Sensors entlang seiner langen Seite (in Kapitel 4 als „üblich,
  ungeprüft“ geführt).
- Gegenprobe: Belichtung 10 ms. Die Streifen müssen verschwinden.

**Dazu:** Android nennt die Durchlaufzeit in `SENSOR_ROLLING_SHUTTER_SKEW`. *Idee, nicht gebaut:*
in `diagnose` aufnehmen.

## Versuch 5: Bewegungsunschärfe und Scherung (Kapitel 4)

**Frage:** Stimmt die Formel für die Unschärfe, und wie stark schert der Sensor?

**Aufbau:** Ein Stab oder Lineal mit klarer Kante, in 1 m Abstand quer durchs Bild bewegt, etwa
1 m in 1 s (Geschwindigkeit aus dem Video nachmessen: Weg der Kante zwischen zwei Bildern).

**Durchführung:** Mit 30 ms und mit 5 ms aufnehmen, einmal hochkant, einmal quer. In einem
Einzelbild die Breite der verwischten Kante messen und ihre Neigung gegen die Senkrechte.

**Erwartung:** Bei 1 m/s in 1 m Abstand wandert die Kante am Pixel 10 mit
$f_\mathrm{px} v/Z = 1498$ Pixeln je Sekunde durchs Bild, von einem Bild zum nächsten um
50 Pixel; aus diesem Weg folgt umgekehrt die wahre Geschwindigkeit. Unschärfe
$f_\mathrm{px} v t/Z$ ([Kapitel 4](04-zeit-verschluss-flimmern.md), 4.1): 45 Pixel bei 30 ms
und 7,5 Pixel bei 5 ms. Die Kante steht schräg, wenn der Stab quer zur Ausleserichtung läuft:
Über die Bildhöhe in Ausleserichtung verschiebt sie sich um $f_\mathrm{px} v T_r/Z$, bei 10 ms
Durchlaufzeit also um 15 Pixel (Bild und Herleitung in Kapitel 4, 4.4). Umgekehrt gibt die
gemessene Verschiebung die Durchlaufzeit, als zweite Messung neben Versuch 4. Hochkant und quer
vertauschen, welche Bewegungsrichtung schert.

## Versuch 6: ISO-Skalen vergleichen (Kapitel 1)

**Frage:** Bedeuten die ISO-Zahlen an beiden Handys dasselbe?

**Aufbau:** Beide Handys nebeneinander auf dieselbe gleichmäßig beleuchtete Wand, gleiche
Belichtungsgrenze (10 ms).

**Durchführung:** „Einstellen“, aus der Antwort je Handy `belichtung_ns`, `iso`, `boost` notieren;
3 s aufnehmen, mittlere Helligkeit der Videos mit dem Skript aus Versuch 1.

**Erwartung:** Belichtungszeit × ISO × Boost/100, geteilt durch die Lichtmenge des Bildes
(Helligkeit hoch 2,2) und durch das Quadrat der Blendenzahl, sollte an beiden gleich sein, wenn
die Skalen übereinstimmen. Der Gedanke dahinter: Beide Handys sehen dieselbe Wand. Was auf den
Sensor fällt, geht mit $t/N^2$, und die ISO sagt, welcher Zahlenwert daraus wird. Gleiche Wand
und gleiche ISO-Skala müssten bei gleichem $t \cdot S/N^2$ dieselbe Helligkeit im Bild ergeben;
ist ein Bild heller, wird das herausgerechnet, indem durch seine Lichtmenge geteilt wird. Der
Exponent 2,2 macht aus dem Zahlenwert der Datei wieder eine Lichtmenge
([Kapitel 6](06-vom-sensor-zur-datei.md), 6.5). Am 17.12.2026 lagen die beiden etwa eine halbe Blendenstufe auseinander
(Kapitel 1, Abschnitt 1.5), bei ungleichem Bildausschnitt.

## Versuch 7: Fokus ändert die Brennweite (Kapitel 3)

**Frage:** Wächst die Brennweite in Pixeln mit dem Fokus?

**Durchführung:** Die Optik am Pixel 10 zweimal kalibrieren, einmal mit Fokus 0,27 dpt und einmal
mit einem auf etwa 1,25 m gemessenen Fokus (0,8 dpt), sonst alles gleich.

**Erwartung:** 3,7 Pixel mehr Brennweite beim näheren Fokus (0,46 % je Dioptrie, mal
0,53 Dioptrien Unterschied, mal 1498 Pixel; Herleitung in
[Kapitel 3](03-fokus-schaerfentiefe.md)). Das liegt nahe
an der Wiederholgenauigkeit der Kalibrierung; der Versuch lohnt erst, wenn zwei Kalibrierungen mit
gleichem Fokus auf 1 bis 2 Pixel übereinstimmen.

## Versuch 8: Was die Serienverrechnung kann (Kapitel 6)

**Frage:** Wo hört der Vorteil des Handyfotos auf?

**Durchführung:** Mit der Kamera-App bei Zimmerlicht am Abend dasselbe Motiv dreimal
fotografieren: ruhig vom Stativ, aus der Hand, und mit einer Person, die sich bewegt. Die Bilder
in voller Größe vergleichen.

**Erwartung:** Vom Stativ sauber, aus der Hand fast ebenso, mit Bewegung deutlich mehr Rauschen
oder verwischte Stellen an der Person, während der Hintergrund sauber bleibt. Das ist die Grenze
aus Kapitel 6: Verrechnen geht nur, wo die Bilder deckungsgleich sind (dort das Bild zu 6.7,
rechts).

## Versuch 9: Mischlicht (Kapitel 6 und 8)

**Durchführung:** Ein weißes Blatt so legen, dass eine Hälfte Fensterlicht und die andere
Lampenlicht bekommt. Fotografieren, einmal mit Automatik, einmal auf jede Hälfte getippt.

**Erwartung:** Eine Hälfte bleibt immer farbig, bläulich oder orange. Kein Weißabgleich macht
beide Hälften weiß, weil er für das ganze Bild nur einen Satz Faktoren hat
([Kapitel 6](06-vom-sensor-zur-datei.md), 6.4; [Kapitel 8](08-licht-setzen.md), 8.7).

## Ergebnisse festhalten

Messwerte von Geräten gehören mit Gerät, Datum und Vorgehen in die Prüfliste in
`android/README.md` (Regel 4 in `CLAUDE.md`). Ergibt ein Versuch einen Wert, der in diesem
Tutorial als „ungeprüft“ oder „angenommen“ steht (Durchlaufzeit, Ausleserichtung, wahre
Brennweite), wird er dort nachgetragen und in `bilder/zeichnen.py` eingesetzt.
