# 9 Praxis: bessere Fotos und Videos mit dem Handy

[← Licht setzen](08-licht-setzen.md) · [Übersicht](README.md) · [Glossar](glossar.md) · [Versuche →](10-versuche.md)

Dieses Kapitel sammelt, was aus den Kapiteln 1 bis 8 für die Hand folgt. Die Begründungen stehen
dort; hier stehen nur Verweise. Regeln zum Bildaufbau sind Konvention und Geschmack, keine Physik,
und entsprechend gekennzeichnet.

**Kurz:**

- Erst Licht und Standort, dann Ausschnitt, dann Fokus und Belichtung. Die Reihenfolge folgt
  daraus, was sich nachträglich noch ändern lässt: nichts davon, außer etwas Helligkeit.
- Die Automatik ist gut, solange das Motiv durchschnittlich ist. Eingreifen lohnt bei Gegenlicht,
  bei Bewegung und im Video.
- Im Video alles sperren, was pumpen kann: Belichtung, Fokus, Weißabgleich.
- Beim Erklärvideo entscheidet der Ton mehr als das Bild.

## 9.1 Vor jeder Aufnahme

- **Linse putzen.** Ein Fingerabdruck auf dem Deckglas streut Licht über das ganze Bild; Lichter
  bekommen Schleier, der Kontrast sinkt (*aus Erfahrung, ohne Quelle*).
- **Hauptkamera**, wenn das Licht knapp ist. Weitwinkel und Tele haben kleinere Sensoren und
  kleinere Öffnungen ([Kapitel 2](02-brennweite-sensorgroesse.md)): Am Pixel 10 hat der Sensor
  der Hauptkamera rund die 2,4-fache Fläche des Weitwinkelsensors und die 2,6-fache des
  Telesensors (*eigene Rechnung* aus den Nenngrößen 1/2″, 1/3,1″ und 1/3,2″ in Kapitel 2).
- **Licht suchen**, bevor die Kamera gezückt wird: Wo kommt es her, ist es weich, ist es eine
  Farbe ([Kapitel 8](08-licht-setzen.md))?

## 9.2 Was die Kamera-App hergibt

Die Kamera-App des Pixel 10 ohne „Pro“ hat laut DPReview (22.08.2025) keine manuellen Regler [1].
Ob das noch gilt, ist *ungeprüft*. Was üblicherweise bleibt (*aus dem Gedächtnis, ungeprüft an den
beiden Geräten*): Tippen setzt Fokus und Belichtungsmessung auf eine Stelle, langes Drücken
sperrt beide, ein Schieber korrigiert die Helligkeit.

Warum es den Schieber braucht: Die Kamera weiß nicht, wie hell das Motiv sein soll. Die
Belichtungsautomatik misst, wie viel Licht aus der Szene kommt, und stellt so ein, dass das Bild
im Mittel einen mittleren Ton bekommt (*aus dem Gedächtnis, ungeprüft:* die Annahme ist ein
Motiv, das im Mittel 18 % des Lichts zurückwirft, das mittlere Grau aus
[Kapitel 6](06-vom-sensor-zur-datei.md)). Für ein durchschnittliches Motiv stimmt das. Schnee wird
damit grau, eine schwarze Katze auch, und eine Person vor einem hellen Fenster wird dunkel, weil
das Fenster das Mittel hebt. Die **Belichtungskorrektur** verschiebt das Ergebnis der Messung von
Hand [6], gezählt in Blendenstufen: +1 ist das doppelte Licht, −1 das halbe. Der Schieber der
App tut das, und `belichtung_korrektur` im Leitstand ebenso.

Wer Belichtungszeit, ISO, Fokus und Weißabgleich selbst setzen will, braucht eine App, die
Camera2 durchreicht. `docs/plan.md` führt dafür Blackmagic Camera als offene Probe (M0); *aus dem
Gedächtnis, ungeprüft:* Open Camera ist eine quelloffene Alternative. Für Video mit festen Werten
ist der eigene Agent schon so eine App: Er sperrt alles und meldet, was gilt.

## 9.3 Foto: die Entscheidungen in Reihenfolge

1. **Standort.** Er bestimmt die Perspektive, die Brennweite nur den Ausschnitt (Kapitel 2,
   „Perspektive ist Standort“). Für Menschen: Abstand halten, 1,5 m und mehr, dann zoomen. Der
   Grund ist die Abbildung aus Kapitel 2: Die Bildgröße geht mit eins durch den Abstand. Liegt
   die Nasenspitze 12 cm vor den Ohren (*Maß angenommen*), ist sie aus 40 cm Abstand um den
   Faktor $40/28 = 1{,}43$ größer abgebildet als die Ohren, aus 1,5 m nur um $150/138 = 1{,}09$
   (*eigene Rechnung*).
2. **Ausschnitt.** Lieber gehen als digital zoomen; jeder Digitalzoom verwirft Sensorfläche und
   damit Licht. Zoom 2 nutzt die halbe Breite und die halbe Höhe des Sensors, also ein Viertel
   der Fläche: ein Viertel des Lichts und der halbe Rauschabstand im fertigen Bild (*eigene
   Rechnung*, [Kapitel 1](01-licht-sensor-iso.md)). Mäßiger Zoom (bis etwa 2) ist an der
   Hauptkamera vertretbar.
3. **Fokus.** Auf das Wichtige tippen. Bei Abständen über 1 m ist am Handy fast alles scharf
   ([Kapitel 3](03-fokus-schaerfentiefe.md)); kritisch ist nur die Nähe.
4. **Belichtung.** Was im Sensor gesättigt ist, ist verloren; was dunkel ist, lässt sich aufhellen,
   um den Preis von Rauschen ([Kapitel 1](01-licht-sensor-iso.md)). Bei hellem Himmel oder Lampen im
   Bild die Helligkeit etwas herunterziehen. Die Serienverrechnung der Handys tut das von selbst
   ([Kapitel 6](06-vom-sensor-zur-datei.md)), aber nicht immer genug.
5. **Stillhalten**, bis das Bild fertig ist. Die Kamera sammelt eine Serie; wer beim Auslösen
   schon wegzieht, bekommt weniger verrechnete Bilder. Abstützen hilft mehr als jede Einstellung.
6. **Bewegte Motive bei wenig Licht:** Hier gibt es keinen Trick. Mehr Licht, näher ans Fenster,
   oder die Unschärfe hinnehmen.

**Rohdaten** lohnen bei Mischlicht, bei großem Kontrast und wenn das Bild nachbearbeitet wird;
sonst ist das fertige Bild des Handys meist besser als ein selbst entwickeltes Einzelbild
(Kapitel 6, „Rohdaten“).

**Verwackeln.** Die alte Faustregel nennt als längste Zeit aus der Hand den Kehrwert der
Kleinbild-Brennweite in Millimetern [4], an der Hauptkamera (25 mm) also etwa 1/25 s. Die Regel
passt zur Rechnung aus [Kapitel 4](04-zeit-verschluss-flimmern.md), 4.7: Dreht sich das Handy mit
1° je Sekunde (*angenommen*), wandert das Bild in 1/25 s um 2 Pixel des 12-MP-Fotos. Die optische
Stabilisierung des Pixel 10 verlängert die Zeit; das Xiaomi 11T hat keine
([Kapitel 2](02-brennweite-sensorgroesse.md)).

## 9.4 Bildaufbau in fünf Sätzen

![Dasselbe Motiv zweimal: links in der Bildmitte mit schiefem Horizont, rechts auf den Drittellinien mit geradem Horizont](bilder/bildaufbau.svg)

*Konvention; der erste Satz nach [5], die übrigen aus dem Gedächtnis, ohne Quelle:*

- Das Wichtige nicht in die Mitte, sondern auf ein Drittel der Bildbreite oder -höhe. Die
  **Drittelregel** ist eine Faustregel: Zwei waagerechte und zwei senkrechte Linien teilen das
  Bild in neun gleiche Teile, und was wichtig ist, liegt auf einer der Linien oder einem ihrer
  Schnittpunkte [5]. Die Gitterlinien der Kamera-App sind diese Linien.
- Horizont und senkrechte Kanten gerade; die Gitterlinien der App helfen.
- Den Hintergrund ansehen, bevor man auslöst: Was dort stört, lässt sich am Handy nicht unscharf
  machen.
- Auf Augenhöhe des Motivs gehen, bei Kindern und Tieren also in die Hocke.
- Näher heran, als es sich richtig anfühlt, aber mit den Füßen, nicht mit dem Weitwinkel am
  Gesicht.

## 9.5 Video

| Einstellung | Wahl | Warum |
|---|---|---|
| Bildrate | 24, 25 oder 30 | 60 nur für schnelle Bewegung oder Zeitlupe; die Kamera-App des Pixel 10 bietet 24, 30 und 60 [2], das Xiaomi 11T 30 und 60 in 1080p [3] |
| Belichtungszeit | 1/50 s, wenn einstellbar | flimmerfrei im 50-Hz-Netz und nahe der halben Bilddauer ([Kapitel 4](04-zeit-verschluss-flimmern.md)) |
| Belichtung, Fokus, Weißabgleich | sperren | sonst ändern sich Helligkeit, Schärfe und Farbe mitten in der Aufnahme |
| Stabilisierung | aus der Hand an, auf dem Stativ aus | an: ruhigeres Bild, kleinerer Ausschnitt ([Kapitel 5](05-verzeichnung-kalibrierung.md)) |
| Auflösung | 1080p genügt; 4K, wenn nachträglich beschnitten wird | 3840 × 2160 statt 1920 × 1080: vierfache Pixelzahl, entsprechend mehr Daten |
| 10 Bit, HDR | nur, wenn Schnitt und Wiedergabe es können | 10 Bit sind 1024 statt 256 Stufen je Farbe ([Kapitel 6](06-vom-sensor-zur-datei.md), 6.5); *aus dem Gedächtnis, ungeprüft:* sonst falsche Helligkeit und Farben beim Abspielen |

„Sperren“ heißt: Die Automatik misst einmal und behält den Wert. Ohne Sperre regelt sie während
der Aufnahme nach, sobald sich das Bild ändert, etwa wenn die Person einen Schritt zur Seite
geht und ein heller Hintergrund frei wird. Im Foto stört das nicht, im Video sieht man das
Nachregeln als Pumpen von Helligkeit, Farbe oder Schärfe.

**Stativ.** Ein Handy auf einem Stativ mit gesperrten Werten liefert ein ruhigeres Bild als jede
Stabilisierung. Für die Messaufnahme ist es Pflicht, weil die Lage der Kameras kalibriert ist.

**Ton.** Zuschauer verzeihen ein mäßiges Bild eher als schlechten Ton (*Erfahrungssatz, ohne
Quelle*). Das Mikrofon gehört nah an den Mund, nicht an die Kamera in 3 m Abstand. Die Agenten
nehmen bewusst keinen Ton auf (`protokoll/vertrag.md`, „Einstellen“); für Erklärvideos ist der
Ton am Leitgerät geplant (M7 in `docs/plan.md`). Bis dahin: Ton getrennt aufnehmen und am Anfang
klatschen, damit sich Bild und Ton im Schnitt zusammenlegen lassen: Das Bild, in dem sich die
Hände treffen, gehört zur Spitze im Ton. Bei 30 Bildern/s geht das auf ein Bild genau, also auf
33 ms.

## 9.6 Ein Erklärvideo mit den Mitteln des Projekts

Der Leitstand nimmt mit mehreren Handys gleichzeitig auf, mit festen Werten und Zeit je Bild. Das
taugt auch für ein Video mit zwei Einstellungen (Totale und nah), die sich später bildgenau
schneiden lassen.

![Draufsicht auf einen Aufbau für ein Erklärvideo: Fenster als Hauptlicht schräg von vorn, helle Fläche gegenüber, Kamera auf Stativ, ruhiger Hintergrund](bilder/erklaervideo_aufbau.svg)

Der Aufbau im Bild setzt [Kapitel 8](08-licht-setzen.md) um. Das Fenster ist eine große, weiche
Quelle und steht rund 45° neben der Blickrichtung der Kamera, wo nach der üblichen Lehre das
Hauptlicht hingehört [7]. Die helle Fläche gegenüber wirft einen Teil des Fensterlichts zurück
und hellt die Schattenseite des Gesichts auf. Hinter der Person ist kein Fenster, damit die
Belichtung nicht am Hintergrund hängt (8.6), und der Hintergrund hat Abstand, damit kein
Schatten der Person darauf fällt.

Was anders einzustellen ist als für die Messung:

- Belichtung nicht auf 5 ms begrenzen. Mit `belichtung_max_ns` = 20 000 000 (20 ms) ist sie
  flimmerfrei und nahe der halben Bilddauer.
- Datenrate 20 Mbit/s, weil das Video noch einmal geschnitten und kodiert wird
  ([Kapitel 6](06-vom-sensor-zur-datei.md)). Das sind 150 MB je Minute und Kamera (*eigene
  Rechnung:* 20 Mbit/s mal 60 s, geteilt durch 8).
- Fokus der nahen Kamera eigens messen; nah zählt jede Dioptrie
  ([Kapitel 3](03-fokus-schaerfentiefe.md)).
- Die Stabilisierung ist im Agenten immer aus, also Stative.

## 9.7 Fehlerbilder und ihre Ursache

| Was man sieht | Ursache | Kapitel |
|---|---|---|
| Bild körnig oder flächig „gemalt“ | zu wenig Licht; Rauschminderung | [1](01-licht-sensor-iso.md), [6](06-vom-sensor-zur-datei.md), [8](08-licht-setzen.md) |
| bewegte Teile verwischt | Belichtungszeit zu lang | [4](04-zeit-verschluss-flimmern.md) |
| ganzes Bild verwischt | verwackelt | [4](04-zeit-verschluss-flimmern.md) |
| helle und dunkle Streifen, die wandern | flimmernde Lampe und kurze Belichtung | [4](04-zeit-verschluss-flimmern.md) |
| schnelle Dinge stehen schräg | zeilenweises Auslesen | [4](04-zeit-verschluss-flimmern.md) |
| Gesicht verzerrt, Nase groß | zu nah mit Weitwinkel | [2](02-brennweite-sensorgroesse.md) |
| Farbstich auf einer Bildseite | Mischlicht | [6](06-vom-sensor-zur-datei.md), [8](08-licht-setzen.md) |
| Himmel oder Lampe rein weiß | Sensor gesättigt | [1](01-licht-sensor-iso.md) |
| Helligkeit oder Farbe pumpt im Video | Automatik nicht gesperrt | [6](06-vom-sensor-zur-datei.md) |
| Schärfe pumpt im Video | Autofokus nicht gesperrt | [3](03-fokus-schaerfentiefe.md) |
| Person vor Fenster ist dunkel | Belichtung am Fenster gemessen | [8](08-licht-setzen.md) |
| Bildrand „schwimmt“ beim Schwenken | elektronische Stabilisierung | [5](05-verzeichnung-kalibrierung.md) |
| Foto bei 48 oder 108 MP nicht schärfer | Beugung und Optik, nicht der Sensor | [2](02-brennweite-sensorgroesse.md) |

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial, die Quellen 4 bis 7 am 21.12.2026.

1. DPReview, Vergleich der Pixel-10-Reihe, 22.08.2025: https://www.dpreview.com/?p=182754 (Seite
   abgerufen).
2. Google Store, technische Daten des Pixel 10:
   https://store.google.com/us/product/pixel_10_specs?hl=en-US (Seite abgerufen).
3. Xiaomi, technische Daten des Xiaomi 11T: https://www.mi.com/global/product/xiaomi-11t/specs/
   (Seite abgerufen).
4. Wikipedia, „Image stabilization“: https://en.wikipedia.org/wiki/Image_stabilization (Seite;
   Abschnitt „Application in still photography“: längste Zeit aus der Hand gleich dem Kehrwert
   der Kleinbild-Brennweite).
5. Wikipedia, „Rule of thirds“: https://en.wikipedia.org/wiki/Rule_of_thirds (Seite; Einleitung).
6. Wikipedia, „Exposure compensation“: https://en.wikipedia.org/wiki/Exposure_compensation
   (Seite; Einleitung: Anpassen der Belichtung, die ein Belichtungsmesser anzeigt. Die Zahl 18 %
   wurde dort nicht nachgelesen).
7. Wikipedia, „Three-point lighting“: https://en.wikipedia.org/wiki/Three-point_lighting (Seite;
   Hauptlicht 30 bis 45° neben der Achse von der Kamera zum Motiv).

Alles Übrige verweist auf die Kapitel 1 bis 8 und deren Quellen. Bilder: `bilder/zeichnen.py`.
