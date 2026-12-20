# 8 Licht setzen

[← Handy gegen Kamera](07-handy-gegen-kamera.md) · [Übersicht](README.md) · [Praxis mit dem Handy →](09-praxis-handy.md)

**Kurz:**

- Licht ist die billigste Verbesserung jeder Aufnahme mit dem Handy. Zehnmal so viel Licht ist
  gut dreimal so viel Rauschabstand oder ein Zehntel der Belichtungszeit.
- Für 5 ms Belichtung bei mäßiger ISO braucht es rund 200 bis 400 lx am Motiv. Wohnzimmerlampen
  liefern um 50 lx, ein Büroarbeitsplatz 500 lx, ein bedeckter Tag draußen 1000 lx und mehr.
- Weiches Licht kommt von einer großen Fläche. Eine weiße Decke, angestrahlt, ist die größte
  Lichtquelle im Raum.
- Lampen vor der Aufnahme auf Flimmern prüfen.

## 8.1 Wie viel Licht ist da

Beleuchtungsstärken zur Einordnung:

| Ort | Beleuchtungsstärke | Quelle |
|---|---|---|
| Wohnzimmerlampen | 50 lx | [1] |
| Flur (Mindestwert für Arbeitsstätten) | 50 lx | [2] |
| Pausenraum | 200 lx | [2] |
| Sport- und Fitnessräume | 300 lx | [2] |
| Sporthalle, Training und Schulsport | 200 lx | [3] |
| Sporthalle, Wettkampf mittlerer und hoher Klasse | 500 und 750 lx | [3] |
| Schreiben, Lesen, Datenverarbeitung | 500 lx | [2] |
| technisches Zeichnen | 750 lx | [2] |
| bedeckter Tag | 1000 lx | [1] |
| Tageslicht ohne direkte Sonne | 10 000 bis 25 000 lx | [1] |
| direkte Sonne | 32 000 bis 100 000 lx | [1] |

Die Werte aus [2] sind Mindestwerte der deutschen Arbeitsstättenregel, die aus [1] Beispielwerte
aus Wikipedia (zum Teil ohne Beleg). Zwischen Wohnzimmer und bedecktem Himmel liegt ein Faktor 20,
zwischen Wohnzimmer und Sonne drei Größenordnungen. Das Auge gleicht das aus und ist deshalb ein
schlechter Belichtungsmesser.

**Den eigenen Raum schätzen.** Die Antwort auf „Einstellen“ nennt Belichtungszeit, ISO und Boost.
Daraus folgt mit der Gleichung aus [Kapitel 1](01-licht-sensor-iso.md)

$$E \approx \frac{250\,N^2}{S\,t}$$

mit $S$ = ISO × Boost/100 und $t$ in Sekunden. Beispiel vom 20.12.2026 am Pixel 10: 5,0 ms,
ISO 1654, Boost 145 ergibt rund 60 lx (*eigene Rechnung, grob;* das Pixel belichtet eher dunkler
als die Norm, die wahre Beleuchtungsstärke lag vermutlich darunter). Ein Luxmeter für wenig Geld
oder eine Belichtungsmesser-App ist genauer; *ungeprüft*, wie genau solche Apps an den beiden
Handys sind.

## 8.2 Wie viel Licht wird gebraucht

Umgestellt nach dem Licht, für die Hauptkamera des Pixel 10 (f/1,7; das Xiaomi 11T braucht 6 %
mehr). *Eigene Rechnung*, `bilder/zeichnen.py`:

| ISO gesamt | 30 ms | 10 ms | 5 ms | 2 ms |
|---|---|---|---|---|
| 100 | 240 lx | 720 lx | 1450 lx | 3600 lx |
| 400 | 60 lx | 180 lx | 360 lx | 900 lx |
| 800 | 30 lx | 90 lx | 180 lx | 450 lx |
| 1600 | 15 lx | 45 lx | 90 lx | 230 lx |
| 3200 | 8 lx | 23 lx | 45 lx | 110 lx |

Lesebeispiel: Für das Kalibrieren mit 5 ms bei ISO 800 braucht das Blatt 180 lx. Unter
Wohnzimmerlampen (50 lx) landet man bei ISO 2900, jenseits der analogen Verstärkung des Pixel 10
(bis 1927) und am Xiaomi nahe am Anschlag (6400). Genau das zeigen die Messungen: 5 ms, ISO 1654
mit Boost 145 am Pixel, und am Xiaomi ein „sehr dunkles“ Vorschaubild (`android/README.md`,
Prüfliste 14 und 15).

Ziel für den Aufnahmeort (*Empfehlung aus den Rechnungen, nicht erprobt*): **300 bis 500 lx**
dort, wo sich die Person bewegt und wo das Blatt geführt wird. Dann reichen 5 ms bei ISO 300 bis
500, das Rauschen ist gering und beide Handys haben Luft.

**Wie viele Lampen.** Der nötige Lichtstrom ist Beleuchtungsstärke mal Fläche, geteilt durch den
Anteil, der ankommt:

$$\Phi = \frac{E\,A}{\eta}$$

Für 500 lx auf 12 m² sind das 6000 lm bei $\eta = 1$ und 12 000 lm, wenn die Hälfte ankommt
(*Annahme;* bei indirektem Licht über eine weiße Decke eher weniger). Den Lichtstrom einer Lampe
nennt die Packung in Lumen. *Aus dem Gedächtnis, ungeprüft:* Eine LED-Lampe als Ersatz für eine
60-W-Glühlampe hat rund 800 lm; für den Raum braucht es also Strahler oder Flächenleuchten mit
mehreren tausend Lumen, keine Wohnraumlampen.

## 8.3 Flimmern prüfen

Ob und wie stark eine LED-Lampe mit 100 Hz flimmert, hängt an ihrem Vorschaltgerät und steht
selten auf der Packung ([Kapitel 4](04-zeit-verschluss-flimmern.md), dort die Quellen und die
Grenzwerte der EU). Gedimmte Lampen flimmern oft stärker als ungedimmte (*aus dem Gedächtnis,
ungeprüft*). Die Probe dauert eine Minute: Versuch 4 in [Kapitel 10](10-versuche.md). Tageslicht
flimmert nicht.

Flimmert die Lampe, bleiben drei Wege: Belichtung auf 10 ms oder ein Vielfaches stellen, die Lampe
tauschen, oder mit Tageslicht aufnehmen.

## 8.4 Hartes und weiches Licht

Die Lichtqualität bestimmt sich aus der Größe der Lichtquelle im Verhältnis zu ihrem Abstand vom
Motiv: Je näher und größer, desto weicher; hartes Licht macht einen scharfen Übergang von Licht zu
Schatten [4]. Geometrisch ist der Halbschatten hinter einer Kante so breit wie

$$w \approx D\,\frac{a}{d}$$

mit dem Durchmesser $D$ der Quelle, ihrem Abstand $d$ zur Kante und dem Abstand $a$ von der Kante
zur Schattenfläche (*eigene Herleitung über den Strahlensatz*). Die Sonne ist riesig, aber weit
weg ($D/d$ rund 1/107, *aus dem Gedächtnis:* Winkeldurchmesser 0,53°) und damit eine harte Quelle;
der bedeckte Himmel ist die größte weiche Quelle, die es gibt.

Für die Aufnahme heißt das:

- **Messung:** weich und gleichmäßig. Tiefe Schatten am Körper kosten Kontrast, wo die Erkennung
  ihn braucht, und ein harter Schlagschatten an der Wand kann wie eine zweite Figur aussehen
  (*Einschätzung, nicht gemessen*). Strahler gegen die weiße Decke oder Wand richten: Die
  angestrahlte Fläche wird zur Lichtquelle von mehreren Quadratmetern.
- **Erklärvideo:** ein weiches Hauptlicht schräg von vorn oben, damit das Gesicht Form bekommt,
  und Aufhellung von der anderen Seite (*aus dem Gedächtnis, ungeprüft;* übliche Praxis).
- **Kalibrierblatt:** gleichmäßig und ohne Spiegelung (`docs/kalibrieren.md`). Mattes Papier, und
  keine Lampe so, dass sie sich im Blatt zur Kamera spiegelt.

## 8.5 Abstand

Die Beleuchtungsstärke einer kleinen Quelle fällt mit dem Quadrat des Abstands [4]. Von 2 m auf
4 m Abstand zur Lampe sind es zwei Blendenstufen. Steht die Lampe nah an der Person, wird jede
Bewegung im Raum zur Helligkeitsänderung, und die gesperrte Belichtung passt nur an einer Stelle.
Je weiter die Quelle weg ist und je größer sie ist (Decke), desto gleichmäßiger wird der Raum;
für eine sehr große, nahe Fläche fällt die Helligkeit langsamer als mit dem Quadrat (*Physik der
ausgedehnten Quelle, ohne Quelle*).

## 8.6 Richtung und Belichtung

Die Automatik misst das ganze Bild. Ein Fenster oder eine Lampe im Bild zieht die Belichtung nach
unten, die Person davor wird dunkel. Der Agent misst einmal beim Einstellen und sperrt dann; es
zählt also, was in diesem Moment im Bild ist. Am 17.12.2026 wurde ohne Person gemessen, und das
Bild war danach dunkler als mit ihr (Pixel 30,0 statt 20,0 ms; `android/README.md`, Prüfliste 11).

- Lampen und Fenster nicht im Bild, Licht von der Kameraseite.
- Beim Einstellen steht die Person am Platz, oder die Helligkeit wird danach je Kamera
  nachgestellt (`belichtung_korrektur`, im Leitstand „je Kamera …“).

## 8.7 Lichtfarbe

Alle Lampen im Raum sollten dieselbe Farbtemperatur haben; Mischlicht kann kein Weißabgleich
beheben ([Kapitel 6](06-vom-sensor-zur-datei.md)). Wie treu eine Lampe Farben wiedergibt, sagt der
Farbwiedergabeindex: $R_a$ ist das Mittel über acht Testfarben; gesättigtes Rot ($R_9$) zählt
nicht mit [5]. In der EU müssen Lampen mindestens 80 erreichen [6], die Arbeitsstättenregel
verlangt denselben Wert für Büros [2]. Für Video verweist die Europäische Rundfunkunion auf ein
eigenes Maß (TLCI), weil der Index für das Auge gemacht ist und nicht für Kameras [7]; ein
Fachartikel empfiehlt Lampen mit 95 und mehr [8]. Eine Norm, die 90 für Foto und Video
vorschreibt, wurde nicht gefunden.

Für die Messung ist die Farbwiedergabe unwichtig. Für Erklärvideos mit Hauttönen lohnen Lampen
mit hohem Index, und hier ist $R_9$ die Zahl, auf die es ankommt (*aus dem Gedächtnis,
ungeprüft*).

## 8.8 Draußen

Licht ist draußen reichlich da: Schon ein bedeckter Tag liefert so viel, dass 5 ms bei ISO 150
genügen. In der Sonne sind die Schatten hart und der Kontrast größer als der Helligkeitsumfang
des Sensors; offener Schatten oder Bewölkung ist für Messung und Gesicht besser. Für Video mit
halber Bilddauer ist es draußen zu hell ([Kapitel 7](07-handy-gegen-kamera.md), „Helles Licht“).

## 8.9 Zwei Rezepte

**Messaufnahme im Raum**

1. Vorhänge zu oder auf, aber nicht halb: eine Lichtfarbe.
2. Strahler mit zusammen mehreren tausend Lumen gegen Decke oder helle Wand hinter den Kameras.
3. Flimmerprobe (Kapitel 10, Versuch 4).
4. Person an den Platz, „Einstellen“. In der Antwort nachsehen: ISO × Boost/100 unter etwa 1000
   bei der gewünschten Belichtungszeit? Sonst mehr Licht.
5. Fenster, Lampen und spiegelnde Flächen aus dem Bild nehmen.

**Erklärvideo**

1. Ein großes, weiches Licht schräg von vorn: ein Fenster ohne direkte Sonne ist das beste, das
   es gibt.
2. Gegenüber eine helle Fläche zum Aufhellen (weiße Wand, Karton).
3. Kein Fenster hinter der Person.
4. Belichtung 1/50 s, wenn die App sie einstellen lässt ([Kapitel 4](04-zeit-verschluss-flimmern.md)).

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial. „Volltext“: als Text gelesen; „Seite“: Webseite
abgerufen und die Stelle darin gefunden.

1. Wikipedia, „Lux“: https://en.wikipedia.org/wiki/Lux (Seite; Tabelle mit Beispielwerten, die
   Zeile zur Sonne ohne Beleg).
2. Technische Regeln für Arbeitsstätten ASR A3.4 „Beleuchtung und Sichtverbindung“, Ausgabe Mai
   2023, Anhang 3:
   https://www.baua.de/DE/Angebote/Regelwerk/ASR/pdf/ASR-A3-4.pdf?__blob=publicationFile
   (Volltext). Die Norm DIN EN 12464-1 selbst wurde nicht gelesen.
3. licht.de, „licht.wissen 08: Sport und Freizeit“ (fasst DIN EN 12193 zusammen; die Norm selbst
   wurde nicht gelesen):
   https://www.licht.de/fileadmin/Publikationen_Downloads/lichtwissen08_SportFreizeit.pdf
   (Volltext).
4. J. Holben, „Shot Craft: Light Quality 101“, American Cinematographer, 19.11.2020:
   https://theasc.com/articles/shot-craft-light-quality-101 (Seite).
5. Wikipedia, „Color rendering index“: https://en.wikipedia.org/wiki/Color_rendering_index
   (Seite). Die zugrunde liegende Veröffentlichung CIE 13.3-1995 wurde nicht gelesen.
6. Verordnung (EU) 2019/2020, Anhang II, Tabelle 4, konsolidierte Fassung vom 01.09.2021:
   https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02019R2020-20210901 (Seite).
7. Europäische Rundfunkunion, Empfehlung EBU R 137 zum Television Lighting Consistency Index,
   Fassung 2.0, August 2016: https://tech.ebu.ch/docs/r/r137.pdf (Volltext).
8. P. Tomkies, „Understanding CRI & TLCI“, Videomaker:
   https://www.videomaker.com/how-to/lighting/understanding-cri-tlci-the-importance-of-color-rendition/
   (Seite; Fachartikel, keine Norm).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 10, 11, 14 und 15. Rechnungen:
`bilder/zeichnen.py`.
