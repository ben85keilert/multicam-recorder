# 8 Licht setzen

[← Handy gegen Kamera](07-handy-gegen-kamera.md) · [Übersicht](README.md) · [Glossar](glossar.md) · [Praxis mit dem Handy →](09-praxis-handy.md)

**Kurz:**

- Licht ist die billigste Verbesserung jeder Aufnahme mit dem Handy. Zehnmal so viel Licht ist
  gut dreimal so viel Rauschabstand oder ein Zehntel der Belichtungszeit.
- Für 5 ms Belichtung bei mäßiger ISO braucht es rund 200 bis 400 lx am Motiv. Wohnzimmerlampen
  liefern um 50 lx, ein Büroarbeitsplatz 500 lx, ein bedeckter Tag draußen 1000 lx und mehr.
- Weiches Licht kommt von einer großen Fläche. Eine weiße Decke, angestrahlt, ist die größte
  Lichtquelle im Raum.
- Lampen vor der Aufnahme auf Flimmern prüfen.

## 8.1 Wie viel Licht ist da

Das Maß ist die **Beleuchtungsstärke** $E$ in Lux: das Licht, das auf eine Fläche fällt, je
Quadratmeter ([Kapitel 1](01-licht-sensor-iso.md), 1.1). Sie beschreibt den Ort, nicht die Lampe:
Dieselbe Lampe ergibt nah viel Lux und fern wenig (8.5).

![Beleuchtungsstärken von Wohnzimmerlampen bis direkter Sonne auf einer logarithmischen Achse, mit dem Ziel von 300 bis 500 Lux für den Aufnahmeort](bilder/lichtskala.svg)

Die Achse im Bild ist logarithmisch: Jeder Teilstrich ist das Zehnfache, und gleiche Abstände
bedeuten gleiche Verhältnisse. Das passt zur Fotografie, die in Blendenstufen rechnet, also in
Faktoren von 2; zehnmal so viel Licht sind 3,3 Stufen ($\log_2 10$). Beleuchtungsstärken zur
Einordnung:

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
schlechter Belichtungsmesser: Ein Wohnzimmer am Abend wirkt hell, hat aber ein Zwanzigstel des
Lichts eines trüben Tages, das sind gut vier Blendenstufen.

**Den eigenen Raum schätzen.** Die Antwort auf „Einstellen“ nennt Belichtungszeit, ISO und Boost.
Daraus folgt mit der Gleichung aus [Kapitel 1](01-licht-sensor-iso.md)

$$E \approx \frac{250 N^2}{S t}$$

mit der Blendenzahl $N$, $S$ = ISO × Boost/100 und $t$ in Sekunden. Beispiel vom 20.12.2026 am
Pixel 10: 5,0 ms, ISO 1654, Boost 145. Die gesamte Empfindlichkeit ist
$S = 1654 \cdot 1{,}45 = 2398$, und damit $E = 250 \cdot 1{,}7^2/(2398 \cdot 0{,}005)$, rund
60 lx (*eigene Rechnung, grob;* das Pixel belichtet eher dunkler
als die Norm, die wahre Beleuchtungsstärke lag vermutlich darunter). Ein Luxmeter für wenig Geld
oder eine Belichtungsmesser-App ist genauer; *ungeprüft*, wie genau solche Apps an den beiden
Handys sind.

## 8.2 Wie viel Licht wird gebraucht

Dieselbe Gleichung, diesmal mit vorgegebener Belichtungszeit und ISO, nennt das Licht, das dafür
nötig ist. Für die Hauptkamera des Pixel 10 (f/1,7; das Xiaomi 11T braucht 6 % mehr). *Eigene
Rechnung*, `bilder/zeichnen.py`:

| ISO gesamt | 30 ms | 10 ms | 5 ms | 2 ms |
|---|---|---|---|---|
| 100 | 240 lx | 720 lx | 1450 lx | 3600 lx |
| 400 | 60 lx | 180 lx | 360 lx | 900 lx |
| 800 | 30 lx | 90 lx | 180 lx | 450 lx |
| 1600 | 15 lx | 45 lx | 90 lx | 230 lx |
| 3200 | 8 lx | 23 lx | 45 lx | 110 lx |

Die Tabelle hat eine einfache Regel: Halbe Belichtungszeit oder halbe ISO verlangt doppeltes
Licht. Lesebeispiel: Für das Kalibrieren mit 5 ms bei ISO 800 braucht das Blatt
$250 \cdot 2{,}89/(800 \cdot 0{,}005)$, also 180 lx. Unter Wohnzimmerlampen (50 lx) landet man
bei ISO 2900, jenseits der analogen Verstärkung des Pixel 10
(bis 1927) und am Xiaomi nahe am Anschlag (6400). Genau das zeigen die Messungen: 5 ms, ISO 1654
mit Boost 145 am Pixel, und am Xiaomi ein „sehr dunkles“ Vorschaubild (`android/README.md`,
Prüfliste 14 und 15).

Ziel für den Aufnahmeort (*Empfehlung aus den Rechnungen, nicht erprobt*): **300 bis 500 lx**
dort, wo sich die Person bewegt und wo das Blatt geführt wird. Dann reichen 5 ms bei ISO 300 bis
500, das Rauschen ist gering und beide Handys haben Luft. Dieselbe Rechnung als Bild, von der
anderen Seite gelesen (aus [Kapitel 1](01-licht-sensor-iso.md)): Bei gegebenem Licht zeigt jede
Linie, welche ISO eine Belichtungszeit verlangt.

![Nötige ISO über der Beleuchtungsstärke für vier Belichtungszeiten](bilder/iso_bedarf.svg)

**Wie viele Lampen.** Was eine Lampe abgibt, misst der **Lichtstrom** $\Phi$ in Lumen; er steht
auf der Packung. Lux sind Lumen je Quadratmeter: Fällt der Lichtstrom $\Phi$ gleichmäßig auf
die Fläche $A$, ist die Beleuchtungsstärke dort $\Phi/A$. Es kommt aber nicht alles an, ein
Teil trifft Wände, Decke und Möbel und wird verschluckt. Mit dem Anteil $\eta$, der die Fläche
erreicht, ist der nötige Lichtstrom:

$$\Phi = \frac{E A}{\eta}$$

Für 500 lx auf 12 m² sind das $500 \cdot 12 = 6000$ lm bei $\eta = 1$ und 12 000 lm, wenn die
Hälfte ankommt (*Annahme;* bei indirektem Licht über eine weiße Decke eher weniger). *Aus dem
Gedächtnis, ungeprüft:* Eine LED-Lampe als Ersatz für eine 60-W-Glühlampe hat rund 800 lm; für
den Raum braucht es also Strahler oder Flächenleuchten mit mehreren tausend Lumen, keine
Wohnraumlampen. Als Anhalt für die Leistung: LED-Lampen mit Schraubsockel geben 75 bis 217 lm je
Watt ab [13]; 12 000 lm sind danach zwischen 55 und 160 W (*eigene Rechnung*).

## 8.3 Flimmern prüfen

Ob und wie stark eine LED-Lampe mit 100 Hz flimmert, hängt an ihrem Vorschaltgerät und steht
selten auf der Packung ([Kapitel 4](04-zeit-verschluss-flimmern.md), dort die Quellen und die
Grenzwerte der EU). Dimmen kann das Flimmern verstärken: In einer Untersuchung für das
US-Energieministerium schwankte eine LED-Leuchte, auf halbe Helligkeit gedimmt, um 100 %, ging
also in jeder Periode ganz aus; eine andere flimmerte voll wie gedimmt kaum [9]. Die
Arbeitsstättenregel verlangt, dass Flimmern nicht zu Unfallgefahren oder Ermüdung führt, und
nennt elektronische Vorschaltgeräte als Abhilfe [2]; das ist für das Auge gedacht, eine Kamera
mit kurzer Belichtung sieht mehr. Die Probe dauert eine Minute: Versuch 4 in
[Kapitel 10](10-versuche.md). Tageslicht flimmert nicht.

Flimmert die Lampe, bleiben drei Wege: Belichtung auf 10 ms oder ein Vielfaches stellen (dann
mittelt jede Belichtung über ganze Flimmerperioden, Kapitel 4, 4.5), die Lampe tauschen, oder mit
Tageslicht aufnehmen.

## 8.4 Hartes und weiches Licht

Die Lichtqualität bestimmt sich aus der Größe der Lichtquelle im Verhältnis zu ihrem Abstand vom
Motiv: Je näher und größer, desto weicher; hartes Licht macht einen scharfen Übergang von Licht zu
Schatten [4]. „Hart“ und „weich“ beschreiben also die Schattenkante, nicht die Helligkeit.

![Eine kleine und eine große Lichtquelle beleuchten eine Kante; dahinter an der Wand Licht, Halbschatten und Kernschatten](bilder/halbschatten.svg)

Hinter einer Kante gibt es drei Bereiche. Im **Kernschatten** ist die Lichtquelle ganz verdeckt,
im Licht ist sie ganz zu sehen, und dazwischen liegt der **Halbschatten**, in dem ein Teil der
Quelle über die Kante schaut [10]. Wer vom Kernschatten ins Licht wandert, sieht die Quelle
Stück für Stück auftauchen; entsprechend wird es allmählich heller. Die Breite dieses Übergangs
ist die Schattenkante.

Die Breite folgt aus dem Bild. Die Strahlen vom oberen und vom unteren Rand der Quelle kreuzen
sich an der Kante. Vor der Kante spannen sie ein Dreieck mit der Quelle als Grundseite auf
(Breite $D$, Höhe $d$), hinter der Kante eines mit dem Halbschatten als Grundseite (Breite $w$,
Höhe $a$). Beide Dreiecke haben an der Kante denselben Winkel und sind ähnlich, also
$w/a = D/d$:

$$w \approx D \frac{a}{d}$$

mit dem Durchmesser $D$ der Quelle, ihrem Abstand $d$ zur Kante und dem Abstand $a$ von der Kante
zur Schattenfläche (*eigene Herleitung über den Strahlensatz*). Es zählt nur das Verhältnis
$D/d$, also wie groß die Quelle vom Motiv aus erscheint. Beispiele (*eigene Rechnung*):

| Lichtquelle | $D$ | $d$ | Schatten fällt auf | $a$ | Halbschatten $w$ |
|---|---|---|---|---|---|
| Lampe ohne Schirm | 6 cm | 2 m | Wand hinter der Person | 0,5 m | 1,5 cm |
| angestrahlte Decke | 2 m | 2 m | Wand hinter der Person | 0,5 m | 50 cm |
| Sonne | | $D/d$ = 1/107 | Boden unter der Hand | 1 m | 0,9 cm |
| Fenster | 1,2 m | 1,5 m | Wange neben der Nase | 3 cm | 2,4 cm |

Die Sonne ist riesig, aber weit weg ($D/d$ rund 1/107, *aus dem Gedächtnis:* Winkeldurchmesser
0,53°) und damit eine harte Quelle; der bedeckte Himmel ist die größte weiche Quelle, die es
gibt. Die Zeile zum Fenster zeigt, warum Fensterlicht Gesichtern schmeichelt: Der Schatten der
Nase hat einen Übergang von gut 2 cm und damit keine Kante mehr. Und die Zeile zur Decke zeigt
den Weg für den Aufnahmeraum:

![Seitenansicht eines Raums: links eine Lampe direkt auf die Person mit hartem Schatten an der Wand, rechts ein Strahler an die Decke mit weichem Schatten](bilder/licht_aufbau.svg)

Ein Strahler, der die Person direkt anleuchtet, ist eine kleine Quelle; der Schatten an der Wand
ist scharf und so groß wie die Person. Derselbe Strahler, an die weiße Decke gerichtet, macht aus
zwei Metern Decke die Lichtquelle. Das kostet Licht (ein Teil wird verschluckt, der Rest verteilt
sich im Raum), dafür verschwinden die harten Schatten. Die Arbeitsstättenregel nennt dasselbe
Mittel gegen störende Schatten: mehrere Leuchten, die aus verschiedenen Richtungen Licht
abgeben [2].

Für die Aufnahme heißt das:

- **Messung:** weich und gleichmäßig. Tiefe Schatten am Körper kosten Kontrast, wo die Erkennung
  ihn braucht, und ein harter Schlagschatten an der Wand kann wie eine zweite Figur aussehen
  (*Einschätzung, nicht gemessen*). Strahler gegen die weiße Decke oder Wand richten: Die
  angestrahlte Fläche wird zur Lichtquelle von mehreren Quadratmetern.
- **Erklärvideo:** ein weiches **Hauptlicht** schräg von vorn, üblich sind 30 bis 45° neben der
  Achse von der Kamera zur Person, damit das Gesicht Form bekommt, und eine **Aufhellung** von
  der anderen Seite, die die Schattenseite aufhellt [11]. Ein drittes Licht von hinten trennt die
  Person vom Hintergrund [11]; für ein Erklärvideo genügt meist ein Hintergrund, der heller oder
  dunkler ist als die Person (*eigene Einschätzung*). Ein Aufbau steht in
  [Kapitel 9](09-praxis-handy.md), Abschnitt 9.6.
- **Kalibrierblatt:** gleichmäßig und ohne Spiegelung (`docs/kalibrieren.md`). Mattes Papier, und
  keine Lampe so, dass sie sich im Blatt zur Kamera spiegelt.

## 8.5 Abstand

Die Beleuchtungsstärke einer kleinen Quelle fällt mit dem Quadrat des Abstands [4][12]. Der
Grund ist Geometrie: Das Licht einer kleinen Lampe verteilt sich nach allen Seiten, im Abstand
$d$ auf eine Kugelfläche von $4\pi d^2$. Doppelter Abstand heißt vierfache Fläche und ein
Viertel des Lichts je Quadratmeter [12]. Von 2 m auf 4 m Abstand zur Lampe sind es zwei
Blendenstufen. Steht die Lampe nah an der Person, wird jede Bewegung im Raum zur
Helligkeitsänderung, und die gesperrte Belichtung passt nur an einer Stelle.

![Beleuchtungsstärke über dem Abstand für eine kleine Lampe und für leuchtende Flächen von 2 und 4 Metern Durchmesser, bezogen auf den Wert in 2 Metern](bilder/abstand_licht.svg)

Für eine große leuchtende Fläche gilt das Gesetz erst in großem Abstand. Nah davor fällt die
Helligkeit langsamer: Wer einen Schritt zurücktritt, ist zwar von jedem Stück der Fläche weiter
weg, sieht aber die Randstücke unter einem günstigeren Winkel. Für eine gleichmäßig leuchtende
Kreisscheibe mit Radius $R$ ist die Beleuchtungsstärke auf der Achse im Abstand $d$ proportional
zu $R^2/(R^2 + d^2)$ (*aus dem Gedächtnis, ungeprüft;* für großen Abstand geht das in $1/d^2$
über). Das Bild und die Tabelle rechnen damit, bezogen auf den Wert in 2 m (*eigene Rechnung*):

| Quelle | 1 m | 1,5 m | 2 m | 3 m | 4 m | von 1,5 auf 3 m |
|---|---|---|---|---|---|---|
| kleine Lampe | 4,00 | 1,78 | 1,00 | 0,44 | 0,25 | 2,0 Blendenstufen |
| leuchtende Fläche, 2 m Durchmesser | 2,50 | 1,54 | 1,00 | 0,50 | 0,29 | 1,6 Blendenstufen |
| leuchtende Fläche, 4 m Durchmesser | 1,60 | 1,28 | 1,00 | 0,62 | 0,40 | 1,1 Blendenstufen |

Geht die Person zwischen 1,5 und 3 m Abstand zur Lichtquelle hin und her, ändert sich ihre
Helligkeit bei der kleinen Lampe um den Faktor 4, bei der großen Fläche um gut 2. Je weiter die
Quelle weg ist und je größer sie ist (Decke), desto gleichmäßiger wird der Raum. Das Modell ist
grob: Im Zimmer kommt das Licht, das Wände und Decke zurückwerfen, dazu und gleicht weiter aus.
Die Arbeitsstättenregel verlangt für Arbeitsplätze, dass keine Stelle unter dem 0,6-Fachen der
mittleren Beleuchtungsstärke liegt [2]; als Ziel für die Fläche, auf der sich die Person bewegt,
taugt das auch hier (*eigene Einschätzung*).

## 8.6 Richtung und Belichtung

**Richtung.** Wie viel Licht eine Fläche bekommt, hängt auch davon ab, wie sie zum Licht steht.
Fällt es schräg ein, verteilt sich dasselbe Bündel auf eine größere Fläche: Unter dem Winkel
$\theta$ zwischen Lichtrichtung und Senkrechter der Fläche bleibt der Anteil $\cos\theta$, bei
60° die Hälfte (*Geometrie, eigene Rechnung*). Licht steil von oben beleuchtet deshalb Schultern
und Kopf gut und die senkrechten Flächen des Körpers schlecht; die Augen liegen im Schatten der
Stirn. Licht von der Seite der Kameras trifft die Flächen, die die Kameras sehen.

**Belichtung.** Die Automatik misst das ganze Bild. Ein Fenster oder eine Lampe im Bild zieht die
Belichtung nach unten, die Person davor wird dunkel. Der Agent misst einmal beim Einstellen und sperrt dann; es
zählt also, was in diesem Moment im Bild ist. Am 17.12.2026 wurde ohne Person gemessen, und das
Bild war danach dunkler als mit ihr (Pixel 30,0 statt 20,0 ms; `android/README.md`, Prüfliste 11).

- Lampen und Fenster nicht im Bild, Licht von der Kameraseite.
- Beim Einstellen steht die Person am Platz, oder die Helligkeit wird danach je Kamera
  nachgestellt (`belichtung_korrektur`, im Leitstand „je Kamera …“).

## 8.7 Lichtfarbe

Alle Lampen im Raum sollten dieselbe Farbtemperatur haben; Mischlicht kann kein Weißabgleich
beheben ([Kapitel 6](06-vom-sensor-zur-datei.md), 6.4). Der Weißabgleich hat einen Satz Faktoren
für das ganze Bild. Ist er auf Tageslicht vom Fenster eingestellt, wird alles, was eine
Glühlampe oder eine warmweiße LED mit 2700 K beleuchtet, orange: Ihr Licht enthält im Verhältnis
zu Blau fast fünfmal so viel Rot wie Tageslicht mit 5500 K (*eigene Rechnung* aus dem
Strahlungsgesetz, Kapitel 6). Auf der Packung steht die Farbtemperatur in Kelvin; 2700 K heißt
dort „warmweiß“, 4000 K „neutralweiß“, 6500 K „tageslichtweiß“ (*Bezeichnungen aus dem
Gedächtnis, ungeprüft*).

Die Farbtemperatur sagt, welche Farbe das Licht hat. Wie treu eine Lampe die Farben der Dinge
wiedergibt, ist eine zweite Frage; zwei Lampen gleicher Farbtemperatur können sich darin
unterscheiden, weil ihr Spektrum Lücken hat. Das sagt der **Farbwiedergabeindex**: $R_a$ ist das Mittel über acht Testfarben; gesättigtes Rot ($R_9$) zählt
nicht mit [5]. In der EU müssen Lampen mindestens 80 erreichen [6], die Arbeitsstättenregel
verlangt denselben Wert für Büros [2]. Für Video verweist die Europäische Rundfunkunion auf ein
eigenes Maß (TLCI), weil der Index für das Auge gemacht ist und nicht für Kameras [7]; ein
Fachartikel empfiehlt Lampen mit 95 und mehr [8]. Eine Norm, die 90 für Foto und Video
vorschreibt, wurde nicht gefunden.

Für die Messung ist die Farbwiedergabe unwichtig. Für Erklärvideos mit Hauttönen lohnen Lampen
mit hohem Index, und hier ist $R_9$ die Zahl, auf die es ankommt (*aus dem Gedächtnis,
ungeprüft*).

## 8.8 Draußen

Licht ist draußen reichlich da: Schon ein bedeckter Tag (1000 lx) liefert so viel, dass 5 ms bei
ISO 150 genügen ($250 \cdot 2{,}89/(150 \cdot 0{,}005)$ sind 960 lx, *eigene Rechnung*). In der Sonne sind die Schatten hart (8.4) und der Kontrast größer als der Helligkeitsumfang
des Sensors ([Kapitel 1](01-licht-sensor-iso.md)): Entweder die besonnten Flächen laufen ins
Weiß, oder die Schatten versinken im Rauschen; offener Schatten oder Bewölkung ist für Messung und Gesicht besser. Für Video mit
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

Gelesen am 20.12.2026 für dieses Tutorial, die Quellen 9 bis 13 am 21.12.2026; Quelle 2 wurde am
21.12.2026 für die Abschnitte 8.3 bis 8.5 noch einmal gelesen. „Volltext“: als Text gelesen;
„Seite“: Webseite abgerufen und die Stelle darin gefunden.

1. Wikipedia, „Lux“: https://en.wikipedia.org/wiki/Lux (Seite; Tabelle mit Beispielwerten, die
   Zeile zur Sonne ohne Beleg).
2. Technische Regeln für Arbeitsstätten ASR A3.4 „Beleuchtung und Sichtverbindung“, Ausgabe Mai
   2023, Anhang 3:
   https://www.baua.de/DE/Angebote/Regelwerk/ASR/pdf/ASR-A3-4.pdf?__blob=publicationFile
   (Volltext; Abschnitt 5 zur Gleichmäßigkeit, 6.5 zum Flimmern, 6.6 zu Schatten). Die Norm
   DIN EN 12464-1 selbst wurde nicht gelesen.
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
9. Pacific Northwest National Laboratory für das US-Energieministerium, „Characterizing
   Photometric Flicker“, Februar 2016:
   https://www.energy.gov/sites/prod/files/2016/03/f30/characterizing-photometric-flicker.pdf
   (Volltext; Tabelle der Prüflinge: eine LED-Leuchte mit dimmbarem Treiber mit 100 % Flimmern
   bei 240 Hz, auf 50 % gedimmt, im 60-Hz-Netz; eine zweite mit kaum Flimmern, voll und gedimmt).
10. Wikipedia, „Umbra, penumbra and antumbra“:
    https://en.wikipedia.org/wiki/Umbra,_penumbra_and_antumbra (Seite; Abschnitte „Umbra“ und
    „Penumbra“).
11. Wikipedia, „Three-point lighting“: https://en.wikipedia.org/wiki/Three-point_lighting (Seite;
    Hauptlicht 30 bis 45° neben der Achse, Aufhellung, Licht von hinten).
12. Wikipedia, „Inverse-square law“: https://en.wikipedia.org/wiki/Inverse-square_law (Seite;
    Einleitung und Abschnitt „Light and other electromagnetic radiation“).
13. Wikipedia, „Luminous efficacy“: https://en.wikipedia.org/wiki/Luminous_efficacy (Seite;
    Tabelle „Lighting efficiency“, Zeile für LED-Lampen mit Schraubsockel, 230 V).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 10, 11, 14 und 15. Rechnungen und
Bilder: `bilder/zeichnen.py`.
