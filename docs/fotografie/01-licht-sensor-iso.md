# 1 Licht, Sensor, Rauschen, ISO

[Übersicht](README.md) · [Glossar](glossar.md) · [Brennweite und Sensorgröße →](02-brennweite-sensorgroesse.md)

**Kurz:**

- Ein Bild ist eine Zählung von Photonen. Der Rauschabstand ist bestenfalls die Wurzel aus der
  Zahl der gezählten Elektronen; doppelt so sauber braucht viermal so viel Licht.
- ISO bringt kein Licht. Sie verstärkt Signal und Rauschen gemeinsam. Was das Rauschen senkt,
  ist mehr Licht auf dem Sensor: hellere Szene, längere Belichtung, größere Öffnung.
- Am Handy ist die Blende fest. Die Belichtung hat nur zwei Stellgrößen, Zeit und ISO; die Zeit
  ist durch Bewegung und Bildrate begrenzt ([Kapitel 4](04-zeit-verschluss-flimmern.md)).
- Die ISO-Zahlen zweier Handys sind nur ungefähr vergleichbar, weil die Norm den Herstellern
  mehrere Verfahren erlaubt.

## 1.1 Vom Licht zum Elektron

### Vier Größen der Lichtmessung

Die Lichtmessung (Photometrie) zählt Licht so, wie das Auge es bewertet: Strahlungsleistung,
gewichtet mit der Hellempfindlichkeitskurve $V(\lambda)$, die ihr Maximum bei 555 nm hat, im
Grünen. Ein Watt Strahlung bei 555 nm sind 683 Lumen [22]. Vier Größen kommen in diesem Tutorial
immer wieder vor:

| Größe | Zeichen, Einheit | Was sie misst | Beispiel |
|---|---|---|---|
| Lichtstrom | $\Phi$, Lumen (lm) | alles Licht, das eine Lampe abgibt [23] | steht auf der Packung der Lampe ([Kapitel 8](08-licht-setzen.md)) |
| Beleuchtungsstärke | $E$, Lux (lx = lm/m²) | Licht, das auf eine Fläche **fällt**, je Fläche [21] | Wohnzimmerlampen 50 lx, Büro 320 bis 500 lx, bedeckter Himmel 1000 lx, Tageslicht ohne direkte Sonne 10 000 bis 25 000 lx [21] |
| Leuchtdichte | $L$, Candela je Quadratmeter (cd/m²) | Licht, das eine Fläche in eine Richtung **abgibt** [23] | das, was Auge und Kamera als Helligkeit der Fläche sehen |
| Belichtung | $H$, Lux-Sekunde (lx·s) | Beleuchtungsstärke **auf dem Sensor** mal Belichtungszeit [1] | die Lichtmenge je Sensorfläche, aus der das Bild entsteht |

Die Beleuchtungsstärke sagt noch nicht, wie hell etwas im Bild wird. Dazwischen steht der
Reflexionsgrad $\rho$: der Anteil des Lichts, den die Fläche zurückwirft. Weißes Papier wirft fast
alles zurück, schwarzer Stoff wenige Prozent. Als Bezug dient in der Fotografie eine Fläche mit
18 % Reflexion, das „Mittelgrau“ [24]; Belichtungsmesser und Normen rechnen so, als bestünde die
Szene im Mittel daraus.

Eine matte Fläche streut das Licht in alle Richtungen des Halbraums vor ihr und sieht deshalb aus
jeder Richtung gleich hell aus. Für sie gilt

$$L = \frac{\rho E}{\pi}$$

Das $\pi$ kommt aus der Geometrie: Die Fläche gibt je Quadratmeter den Lichtstrom $\rho E$ ab, und
der verteilt sich auf den Halbraum. Schräg gesehen erscheint die Fläche um den Kosinus des Winkels
verkürzt; das Integral dieses Kosinus über den Halbraum ist $\pi$ (Beziehung zwischen abgegebenem
Lichtstrom und Leuchtdichte nach [23], das Integral ist *eigene Rechnung*).

### Vom Motiv auf den Sensor

![Schema: Lampe beleuchtet eine matte Fläche, das Objektiv bündelt deren Licht auf den Sensor, ein Pixel zählt Photonen](bilder/lichtweg.svg)

Ein Objektiv mit Blendenzahl $N$ bildet die Fläche ab, und auf dem Sensor kommt in der
Belichtungszeit $t$ die Belichtung

$$H = q \frac{L t}{N^2}, \qquad q \approx 0{,}65$$

an, in Lux-Sekunden [4]. Zwei Dinge daran brauchen eine Erklärung: die Blendenzahl und der Faktor
$q$.

**Die Blendenzahl** ist das Verhältnis von Brennweite zu Öffnung, $N = f/A$. Dabei ist $A$ der
Durchmesser der Eintrittspupille [25], also der Öffnung, wie man sie von vorn durch das Objektiv
sieht. Geschrieben wird „f/1,7“, gemeint ist: Die Öffnung ist die Brennweite geteilt durch 1,7.

![Lichtkegel hinter dem Objektiv bei f/2, f/4 und f/2 in doppelter Größe](bilder/lichtkegel.svg)

Das Objektiv bündelt das Licht eines Motivpunkts zu einem Kegel, dessen Spitze auf dem Sensor
liegt. Wie stumpf der Kegel ist, hängt nur an $N$: Für ferne Motive steht der Sensor im Abstand
$f$ hinter dem Objektiv, der halbe Öffnungswinkel $\theta$ des Kegels hat also
$\tan\theta = A/(2f) = 1/(2N)$. Aus dem Bild lassen sich drei Regeln ablesen:

- Halbe Öffnung bei gleicher Brennweite (f/4 statt f/2) lässt ein Viertel des Lichts durch, denn
  die Fläche der Öffnung geht mit dem Quadrat des Durchmessers. Daher das $N^2$ im Nenner: Die
  Beleuchtungsstärke im Bild ist $\pi L/(4N^2)$ [25].
- Vergrößert man die ganze Kamera, bleibt der Kegel derselbe. Das Objektiv sammelt dann viermal so
  viel Licht, verteilt es aber auf die vierfache Bildfläche. Je Fläche kommt gleich viel an.
- $H$ hängt deshalb nicht von Brennweite oder Sensorgröße ab, nur von $N$: Gleiche Blendenzahl
  heißt gleiche Lichtmenge je Fläche, am Handy wie an der großen Kamera. Was die Sensorgröße
  trotzdem ändert, steht in [Kapitel 2](02-brennweite-sensorgroesse.md).

**Der Faktor** $q$ fasst zusammen, was zwischen der idealen Formel und einem echten Objektiv
liegt: $q = (\pi/4)\cdot T\cdot v\cdot\cos^4\theta$ mit der Durchlässigkeit des Glases $T$, dem
Randabfall $v$ und dem Winkel $\theta$ zur optischen Achse. Mit $T = 0{,}9$, $v = 0{,}98$ und 10°
ergibt das 0,65; mit diesem Wert rechnen die Norm ISO 12232 und die CIPA [1][2][4].

Im Beispiel des Bildes oben: Von 150 lx am Motiv wirft die graue Fläche 18 % zurück, das ergibt
eine Leuchtdichte von 8,6 cd/m². Hinter dem Objektiv mit f/1,7 bleiben auf dem Sensor 1,9 lx, gut
ein Hundertstel dessen, was auf das Motiv fällt (*eigene Rechnung*).

### Vom Sensor zum Elektron

Wie viele Photonen sind das? Für weißes Licht, gleichmäßig über 400 bis 700 nm, entspricht 1 lx
rund $1{,}1\cdot 10^{16}$ Photonen je Quadratmeter und Sekunde (*eigene Abschätzung:* 683 lm/W mal
dem Mittel der Hellempfindlichkeitskurve über dieses Band ergibt rund 240 lm/W; mittlere
Photonenenergie bei 550 nm $3{,}6\cdot10^{-19}$ J. Das Integral der Kurve, rund 107 nm, ist *aus
dem Gedächtnis, ungeprüft*; zum Vergleich nennt [22] für einen schwarzen Strahler von 5800 K,
beschnitten auf 400 bis 700 nm, 251 lm/W). In handlicher Form: Eine Lux-Sekunde sind rund 11 000
Photonen auf jedem Quadratmikrometer.

Von den Photonen, die auf ein Pixel fallen, wird nur ein Teil zu Elektronen: Das Farbfilter lässt
etwa ein Drittel des Spektrums durch, und die Quantenausbeute (Elektronen je Photon) liegt unter 1. Hier wird mit einer Gesamtausbeute von 0,3 gerechnet (*Annahme*; für einen
Industriesensor ohne Farbfilter nennt FLIR 71 % Quantenausbeute bei 525 nm [3]).

Die ganze Kette für die Hauptkamera des Pixel 10 (f/1,7, Pixel 0,8 µm, Quellen in Kapitel 2),
150 lx und 5 ms (*eigene Rechnung*, `bilder/zeichnen.py`):

| Schritt | Rechnung | Ergebnis |
|---|---|---|
| 1 Licht am Motiv | gegeben | 150 lx |
| 2 Leuchtdichte der grauen Fläche | 0,18 · 150 / π | 8,6 cd/m² |
| 3 Beleuchtungsstärke auf dem Sensor | 0,65 · 8,6 / 1,7² | 1,9 lx |
| 4 Belichtung in 5 ms | 1,9 lx · 0,005 s | 0,0097 lx·s |
| 5 Photonen auf ein Pixel | 0,0097 · 11 400 je µm² · 0,64 µm² | 71 |
| 6 Elektronen | 71 · 0,3 | 21 |

Dieselbe Rechnung für andere Beleuchtungen und Zeiten:

| Licht | Belichtung | Elektronen je Pixel (0,8 µm) | vier zusammengefasst | je Pixel des Videos 1080p | Rauschabstand im Videopixel |
|---|---|---|---|---|---|
| 50 lx | 5 ms | 7 | 28 | 105 | 10 |
| 50 lx | 30 ms | 42 | 169 | 629 | 25 |
| 150 lx | 5 ms | 21 | 85 | 315 | 18 |
| 150 lx | 30 ms | 127 | 508 | 1888 | 44 |
| 500 lx | 5 ms | 71 | 282 | 1049 | 32 |
| 500 lx | 30 ms | 423 | 1692 | 6295 | 79 |

Zu den Spalten: „Vier zusammengefasst“ ist das, was die Hauptkamera im Normalbetrieb ausgibt, je
2 × 2 Pixel werden zu einem verrechnet ([Kapitel 6](06-vom-sensor-zur-datei.md)). Ein Pixel des
Videos 1080p ist noch größer: Auf dem Sensor gemessen hat es 3,1 µm Kantenlänge und überdeckt rund
15 Sensorpixel (*eigene Rechnung* aus der kalibrierten Brennweite, Kapitel 2). Die Spalte nimmt
an, dass das Handy die ganze Sensorfläche unter einem Pixel des Videos nutzt; ob es im
Videobetrieb so ausliest, ist an den Geräten *ungeprüft*. Der Rauschabstand in der letzten Spalte
ist die Wurzel aus der Elektronenzahl; warum, erklärt der nächste Abschnitt. Zur Einordnung: Die
Norm nennt einen Rauschabstand von 10 „gerade annehmbar“ und 40 „ausgezeichnet“ [4]. Bei
Wohnzimmerlicht und 5 ms liegt das einzelne Sensorpixel also weit unter „annehmbar“, das fertige
Videopixel knapp darüber.

## 1.2 Rauschen und Rauschabstand

### Was der Rauschabstand ist

Fotografiert man eine gleichmäßig graue Wand, haben die Pixel trotzdem nicht alle denselben Wert.
Sie streuen um einen Mittelwert. Der **Rauschabstand** (Signal-Rausch-Verhältnis, englisch
signal-to-noise ratio, SNR) ist der Mittelwert geteilt durch diese Streuung:

$$\mathrm{SNR} = \frac{\text{mittleres Signal}}{\text{Standardabweichung des Signals}}$$

So definiert ihn die Norm EMVA 1288 für Kameras (Gleichung 20); das Signal zählt dabei ab dem
Wert, den der Sensor ohne Licht liefert [5]. Ein Rauschabstand von 10 heißt: Die Werte schwanken
um ein Zehntel ihres Mittels. Ob ein Unterschied zwischen zwei Flächen im Bild zu sehen ist, hängt
daran, ob er größer ist als diese Schwankung.

![Dasselbe Testmotiv mit 4, 25, 100 und 1600 Elektronen je Pixel, darunter jeweils vier Pixel zusammengefasst](bilder/rauschen_bilder.svg)

Das Bild zeigt ein gerechnetes Motiv (Kreis, graues Feld, Streifen in drei Breiten), bei dem jedes
Pixel nur die angegebene Zahl von Elektronen gezählt hat (*eigene Simulation*, nur
Photonenrauschen). Bei einem Rauschabstand von 2 ist der Kreis zu ahnen, die feinen Streifen sind
weg. Bei 10 ist alles erkennbar, aber körnig. Bei 40 sieht man das Rauschen nur noch im Vergleich.
Das sind die beiden Schwellen der Norm aus 1.1: 10 „annehmbar“, 40 „ausgezeichnet“, festgelegt
nach Augenschein für ein Bild mit 70 Pixeln je Zentimeter aus 25 cm Abstand [4]. Die untere
Reihe fasst je vier Pixel zu einem zusammen: doppelter Rauschabstand, halbe Auflösung. Die
feinsten Streifen gehen dabei verloren.

Drei Schreibweisen sind üblich:

| Elektronen (nur Photonenrauschen) | Rauschabstand | in Dezibel | Rauschen als Anteil des Signals |
|---|---|---|---|
| 4 | 2 | 6 dB | 50 % |
| 25 | 5 | 14 dB | 20 % |
| 100 | 10 | 20 dB | 10 % |
| 1600 | 40 | 32 dB | 2,5 % |
| 10 000 | 100 | 40 dB | 1 % |
| 90 000 | 300 | 50 dB | 0,3 % |

Dezibel rechnet die Norm als $20\log_{10}(\mathrm{SNR})$ [5]: Faktor 10 im Rauschabstand sind
20 dB, Faktor 2 sind 6 dB. Fotografen zählen lieber in Blendenstufen, also Faktoren von 2
(1.4). *Eigene Rechnung.*

### Warum das Licht selbst rauscht

Licht kommt in Portionen an, und die Photonen treffen unabhängig voneinander ein, wie Regentropfen
auf die Platten eines Gehwegs. Fallen im Mittel 100 Tropfen auf jede Platte, zählt man auf der
einen 93, auf der nächsten 108. Für solche Zählungen gilt die Poisson-Verteilung, und bei ihr ist
die Varianz gleich dem Mittelwert. Für die Elektronen eines Pixels schreibt die Norm
$\sigma_e^2 = \mu_e$ (Gleichung 13 in [5]): Im Mittel entstehen $\mu_e$ Elektronen, und ihre Zahl
schwankt mit der Standardabweichung $\sqrt{\mu_e}$. Das ist das **Photonenrauschen** (auch
Schrotrauschen). Es steckt im Licht, nicht in der Kamera; die Norm nennt es „für alle Kameras
gleich“ [5].

Daraus folgt die wichtigste Zahl des Kapitels. Mit $N$ gezählten Elektronen ist der Rauschabstand
bestenfalls

$$\mathrm{SNR} = \frac{N}{\sqrt{N}} = \sqrt{N}$$

Das Signal wächst mit dem Licht, das Rauschen auch, aber nur mit der Wurzel. Mehr Licht macht das
Bild also sauberer, obwohl das Rauschen in Elektronen zunimmt. Und es wird teuer: Doppelter
Rauschabstand braucht viermal so viele Elektronen, zehnfacher hundertmal so viele.

### Was die Kamera dazutut

Das Modell der Norm [5] kennt zwei weitere Quellen:

- **Ausleserauschen** $\sigma_d$: Die Schaltung, die die Ladung des Pixels ausliest und verstärkt,
  rauscht auch ohne Licht. Der Wert wird in Elektronen angegeben, als wäre er eine Schwankung der
  Ladung im Pixel („auf den Eingang bezogen“). Er hängt nicht von der Lichtmenge ab.
- **Quantisierungsrauschen** $\sigma_q$: Der Wandler rundet auf ganze Zahlen. Der Rundungsfehler
  hat die Varianz 1/12 in Einheiten des Digitalwerts [5].

Unabhängige Schwankungen addieren sich nicht einfach, sondern in den Varianzen, also unter der
Wurzel [5]: Aus 10 Elektronen Photonenrauschen und 4,2 Elektronen Ausleserauschen werden
$\sqrt{10^2 + 4{,}2^2} = 10{,}8$, nicht 14,2. Die größere Quelle bestimmt fast allein. Mit der
Verstärkung $K$ in Digitalwerten je Elektron lautet das Modell (Gleichungen 14 und 21 in [5]):

$$\sigma_y^2 = K^2 (\sigma_d^2 + \mu_e) + \sigma_q^2, \qquad \mathrm{SNR} = \frac{\mu_e}{\sqrt{\sigma_d^2 + \sigma_q^2/K^2 + \mu_e}}$$

Links steht das Rauschen des Digitalwerts $y$, rechts der Rauschabstand. In der rechten Formel
kommt $K$ nur noch im kleinen Quantisierungsanteil vor: Die Verstärkung kürzt sich heraus, weil
sie Signal und Rauschen gleich vergrößert [5]. Das ist der Kern von „ISO bringt kein Licht“ (1.3).

![Signal, Photonenrauschen, Ausleserauschen und gesamtes Rauschen über der Zahl der Elektronen](bilder/signal_rauschen.svg)

Das Bild trägt Signal und Rauschen einzeln auf, beide Achsen logarithmisch. Der Rauschabstand ist
dann der senkrechte Abstand der blauen von der orangefarbenen Kurve. Zwei Bereiche:

- **Viel Licht**, rechts von etwa 18 Elektronen (dort sind Photonen- und Ausleserauschen gleich
  groß, $\mu_e = \sigma_d^2$): Es bleibt $\mathrm{SNR} \approx \sqrt{\mu_e}$. Das Rauschen kommt
  vom Licht selbst, und kein Sensor kann es unterbieten.
- **Sehr wenig Licht**, links davon: Das Ausleserauschen bestimmt, und der Rauschabstand wächst
  linear mit dem Licht, $\mathrm{SNR} \approx \mu_e/\sigma_d$. Hier lohnt ein Sensor mit weniger
  Ausleserauschen.

Die Tabelle in 1.1 zeigt, wo die Handykamera arbeitet: Das einzelne Pixel liegt bei Zimmerlicht
und kurzer Belichtung mit 7 bis 70 Elektronen gerade am Übergang.

Dunkelstrom (thermisch erzeugte Elektronen, ebenfalls Poisson-verteilt) wächst mit der
Belichtungszeit und der Temperatur [5]; bei Belichtungen von Millisekunden spielt er keine Rolle
(für einen 1,0-µm-Sensor sind 2 Elektronen je Sekunde bei 60 °C veröffentlicht [6]). Neben dem
zeitlichen Rauschen gibt es feste Unterschiede von Pixel zu Pixel, im Dunkelwert und in der
Empfindlichkeit [5]; sie bleiben hier außer Betracht.

### Sättigung und Dynamikumfang

Nach oben begrenzt die Sättigung: Ein Pixel fasst nur eine bestimmte Ladung, im Bild die
gestrichelte Linie bei 5638 Elektronen. Was heller ist, wird weiß ohne Zeichnung. Nach unten
begrenzt das Ausleserauschen: Ein Signal, das kleiner ist, geht darin unter. Das Verhältnis der
beiden ist der **Dynamikumfang**, der größte Helligkeitsunterschied, den ein einzelnes Bild fassen
kann. Angegeben wird er meist in Blendenstufen (Zweierlogarithmus): 5638 / 4,2 ≈ 1340, das sind
10,4 Blendenstufen. Die Norm setzt die untere Grenze etwas strenger an, bei dem Signal mit
Rauschabstand 1 (Gleichungen 27 und 28 in [5]); das sind hier 4,7 statt 4,2 Elektronen und
10,2 Blendenstufen (*eigene Rechnung*).

Aus der Sättigung folgt auch der beste Rauschabstand, den ein Pixel überhaupt erreicht:
$\sqrt{5638} = 75$ für das Handypixel, $\sqrt{93703} = 306$ für das große (Gleichung 55 in [5],
Werte aus der Tabelle unten).

### Pixel zusammenfassen

Addiert man vier Pixel, vervierfacht sich das Signal. Das Photonenrauschen der Summe ist
$\sqrt{4N} = 2\sqrt{N}$, der Rauschabstand also doppelt so groß wie beim einzelnen Pixel. Für das
Photonenrauschen ist es gleich, ob das Licht auf ein großes Pixel fällt oder auf vier kleine, die
man danach addiert; es zählt die Fläche. Beim Ausleserauschen kommt es darauf an, ob die Ladung
vor dem Auslesen zusammengeführt wird (dann fällt es einmal an) oder jedes Pixel einzeln
ausgelesen und danach addiert wird (dann viermal, in der Summe also doppelt so groß); welchen Weg
ein Sensor geht, hängt von seiner Bauart ab (*aus dem Gedächtnis, ungeprüft*).

### Kleines Pixel gegen großes

![Rauschabstand über der Zahl der Elektronen für einen Handysensor und einen Vollformatsensor](bilder/rauschabstand.svg)

Die Kurven der beiden Sensoren liegen fast aufeinander: Bei gleicher Elektronenzahl rauscht ein
kleines Pixel nicht mehr als ein großes. Der Unterschied liegt darin, wo die Punkte auf der Kurve
sitzen. Dieselbe Szene bei gleicher Blendenzahl füllt ein 6-µm-Pixel mit 56-mal so vielen
Elektronen wie ein 0,8-µm-Pixel, weil es 56-mal so viel Fläche hat.

Veröffentlichte Zahlen:

| Sensor | Pixel | Sättigung | Ausleserauschen | Quelle |
|---|---|---|---|---|
| OmniVision, 32 MP, für Handys | 0,8 µm | 5000 e⁻ | 1,2 e⁻ bei 16-facher analoger Verstärkung | [7] |
| Sony IMX586, 48 MP, Typ 1/2″ | 0,8 µm | rund 4500 e⁻ | nicht genannt | [8] |
| Google Pixel 2 (Handy, gemessen) | nicht genannt | 5638 e⁻ | 4,2 e⁻ bei ISO 50; 2,0 e⁻ bei ISO 400 | [9] |
| Sony α7 III (Vollformat, 24 MP, gemessen) | rund 6 µm | 93 703 e⁻ | 6,4 e⁻ bei ISO 100; 1,3 e⁻ bei ISO 800 | [9] |
| Nikon D850 (Vollformat, gemessen) | nicht genannt | 59 126 e⁻ | 4,1 e⁻ bei ISO 100; 1,5 e⁻ bei ISO 400 | [9] |

Die 6 µm der α7 III sind *eigene Rechnung* (24 Megapixel auf 36 × 24 mm). Aus der Tabelle:
Dynamikumfang des Pixel 2 bei ISO 50 rund 10,4 Blendenstufen, der α7 III bei ISO 100 rund 13,8
(*eigene Rechnung*). Das passt zur Angabe im Übersichtsartikel von Delbracio u. a.: etwa 10 Bit
bei Handys gegen 12 bis 14 Bit bei Spiegelreflexkameras [10].

## 1.3 Was ISO ist

**Die Norm.** ISO 12232 definiert die Empfindlichkeit einer Digitalkamera über die Belichtung $H$
in Lux-Sekunden auf dem Sensor, die ein bestimmtes Ergebnis liefert, und kennt dafür mehrere
Verfahren:

| Verfahren | Formel | Bezug |
|---|---|---|
| Sättigung (Ausgabe 1998) | $S_\mathrm{sat} = 78 / H_\mathrm{sat}$ | $H_\mathrm{sat}$: Belichtung, bei der das Signal gerade noch nicht abschneidet [1] |
| Rauschen (Ausgabe 1998) | $S_\mathrm{noise} = 10 / H_{S/N}$ | Belichtung, die einen Rauschabstand von 10 oder 40 ergibt [1][4] |
| Standard-Ausgangsempfindlichkeit SOS (seit 2006) | $S = 10 / H_m$ | $H_m$: Belichtung, die im fertigen sRGB-Bild den Wert 118 von 255 ergibt [2] |
| Empfohlener Belichtungsindex REI (seit 2006) | $S = 10 / H_m$ | $H_m$: die Belichtung, die der Hersteller empfiehlt [2] |

Woher die Zahlen 78 und 10 kommen: Beide sind so gewählt, dass eine mittelgraue Szene bei der
genannten ISO richtig belichtet ist. Beim Sättigungsverfahren landet eine Fläche mit 18 % Reflexion
bei 18 %/√2 = 12,7 % der Sättigung; der Faktor √2 lässt eine halbe Blendenstufe Luft für
Glanzlichter [4]. Bei SOS soll dieselbe Fläche im fertigen Bild den Wert 118 von 255 haben. Das
ist wieder das Mittelgrau: 18 % der Sättigung, in sRGB kodiert, ergeben
$255\cdot(1{,}055\cdot 0{,}18^{1/2{,}4} - 0{,}055) = 118$ (Hinweis auf 18 % in [4], Formel der
Kodierung nach [26], *eigene Rechnung*).

SOS und REI stammen aus dem CIPA-Standard DC-004 und kamen mit der Ausgabe 2006 in die Norm
[2][4]. Beide messen am fertigen Bild, nach aller Verarbeitung der Kamera. REI ist ausdrücklich
die Wahl des Herstellers. Die Formeln stehen hier nach der frei lesbaren Vorschau der Norm von
1998 und nach CIPA DC-004 von 2004; die Volltexte der Ausgaben 2006 und 2019 sind kostenpflichtig
und wurden nicht gelesen.

**Die Physik dahinter.** Die Sättigungsformel verbindet ISO mit der Ladung, die ein Pixel je
Fläche fasst. Mit den Zahlen von oben (Ausbeute 0,3) sättigt ein 0,8-µm-Pixel mit 5000 Elektronen
bei rund 2,3 lx·s, das ergibt $S_\mathrm{sat} \approx 34$. Ein 6-µm-Pixel mit 93 703 Elektronen
sättigt bei 0,76 lx·s, $S_\mathrm{sat} \approx 100$ (*eigene Rechnung*). Die niedrigste ISO einer
Kamera ist also kein freier Regler, sondern folgt aus der Ladung je Fläche. Alles darüber ist
Verstärkung eines Sensors, der nicht voll wird.

**In Android.** `SENSOR_SENSITIVITY` ist laut Doku „die Verstärkung, die auf die Sensordaten vor
der Verarbeitung angewandt wird“, angegeben als ISO nach ISO 12232:2006 [11]. Die
Hardware-Beschreibung von Android lässt dafür ausdrücklich das REI-Verfahren zu [12]. Drei Bereiche
sind zu unterscheiden:

| Bereich | Was geschieht | Pixel 10 (gemessen 17.12.2026) | Xiaomi 11T |
|---|---|---|---|
| bis `SENSOR_MAX_ANALOG_SENSITIVITY` | nur analoge Verstärkung vor dem Wandler [13] | bis ISO 1927 | nicht ausgelesen |
| darüber bis zum Ende von `SENSOR_INFO_SENSITIVITY_RANGE` | „eine Mischung aus analog und digital“ [13] | bis ISO 7518 | bis ISO 6400 |
| `CONTROL_POST_RAW_SENSITIVITY_BOOST` | Verstärkung nach den Rohdaten, wirkt nur auf YUV und JPEG; Gesamtempfindlichkeit = ISO × Boost / 100 [14] | 100 bis 1599 | 100 bis 100, also keine |

Gerätewerte: `android/README.md`, Prüfliste 10 und 11.

**Analog oder digital, das ist der Unterschied, der zählt.**

![Signalkette vom Pixel bis zum Zahlenwert mit den Stellen, an denen Rauschen dazukommt](bilder/verstaerkung.svg)

Das Bild zeigt die Kette vereinfacht (*Schema aus dem Gedächtnis; kein Hersteller legt seine
Schaltung offen*). Rauschen kommt an drei Stellen dazu: im Licht selbst, beim Auslesen des Pixels
vor dem Verstärker ($\sigma_1$) und hinter dem Verstärker, vor allem im Wandler ($\sigma_2$). Die
Angabe „Ausleserauschen in Elektronen“ rechnet alles auf den Eingang zurück, also auf die Ladung
im Pixel. Was hinter einem Verstärker mit dem Faktor $g$ entsteht, zählt dabei nur mit einem
$g$-tel:

$$\sigma_d^2 = \sigma_1^2 + \frac{\sigma_2^2}{g^2}$$

Analoge Verstärkung vor dem Wandler hebt also das Signal über das Rauschen der nachfolgenden
Schaltung; auf den Eingang bezogen sinkt das Ausleserauschen. Die Messwerte oben zeigen es: an der
α7 III von 6,4 auf 1,3 Elektronen zwischen ISO 100 und 800, am Pixel 2 von 4,2 auf 2,0 zwischen
ISO 50 und 400 [9]. Legt man das Modell durch die beiden Werte des Pixel 2, kommen
$\sigma_1 \approx 1{,}9$ und $\sigma_2 \approx 3{,}7$ Elektronen heraus (*eigene Rechnung aus zwei
Messpunkten, nur zur Anschauung*): Bei ISO 50 bestimmt die Kette hinter dem Verstärker, bei hoher
ISO bleibt ein Sockel von knapp 2 Elektronen, den keine Verstärkung mehr senkt.

Digitale Verstärkung multipliziert Zahlen, die schon gewandelt sind. Sie vergrößert Signal und
Rauschen im selben Verhältnis und ändert am Rauschabstand nichts; sie ist dasselbe wie späteres
Aufhellen. Der Sprung an der α7 III (4,9 Elektronen bei ISO 500, 1,4 bei
ISO 640 [9]) ist *vermutlich* das Umschalten der Ladungs-Spannungs-Wandlung im Pixel („dual
conversion gain“): Eine kleine Kapazität gibt viel Spannung je Elektron und wenig Rauschen, eine
zugeschaltete große fasst mehr Ladung [15]. Samsung beschreibt dieselbe Technik für Handysensoren
[16], und Xiaomi nennt sie beim 11T „Dual native ISO“ [17].

Für die Praxis folgt: Bis zur analogen Grenze lohnt es, die ISO so hoch zu wählen, wie die
Lichter es erlauben, wenn die Belichtungszeit ohnehin feststeht. Darüber gewinnt man nichts mehr
außer Helligkeit.

## 1.4 Belichtung als Gleichung

Die Gleichung der Belichtungsmesser verbindet alles [18]:

$$\frac{N^2}{t} = \frac{E S}{C}$$

mit der Beleuchtungsstärke $E$ am Motiv in Lux, der ISO $S$ und einer Messkonstante $C$, für die
bei flachem Messfühler 250 üblich ist (nach ISO 2720, hier aus Wikipedia zitiert; die Norm selbst
wurde nicht gelesen). Setzt man die Belichtung aus 1.1 für eine 18-%-Fläche in die SOS-Formel
ein, kommt $C \approx 269$ heraus (*eigene Rechnung*); die beiden Normen passen also zusammen.

Gelesen wird die Gleichung so: Links steht, was die Kamera einstellt, rechts, was Szene und
Sensor vorgeben. Wird es halb so hell, muss links die Hälfte herauskommen (doppelte Zeit oder
größere Öffnung), oder die ISO verdoppelt sich. Ein Beispiel: 150 lx, 5 ms, f/1,7 verlangen
$S = 250\cdot 1{,}7^2/(150\cdot 0{,}005) = 963$ (*eigene Rechnung*).

**Blendenstufen.** Weil alle Größen als Faktoren eingehen, rechnet die Fotografie in Faktoren
von 2 und nennt jeden eine Blendenstufe (auch Lichtwertstufe, englisch stop oder EV). Der
Logarithmus der linken Seite ist der Lichtwert, $\mathrm{EV} = \log_2(N^2/t)$; EV 0 ist eine
Sekunde bei f/1, und jede Stufe mehr halbiert die Belichtung [18]. Eine Stufe mehr Licht auf dem
Sensor ist:

| Stellgröße | eine Blendenstufe mehr Licht |
|---|---|
| Belichtungszeit | doppelt so lang, zum Beispiel 10 statt 5 ms |
| Blendenzahl | geteilt durch $\sqrt{2}$, zum Beispiel f/2 statt f/2,8 |
| Licht am Motiv | doppelt so viele Lux |

Die ISO gehört nicht in diese Liste. Sie doppelt so hoch zu wählen macht das Bild doppelt so hell,
bringt aber kein Licht (1.3).

![Blendenreihe von f/1 bis f/11 als Kreise, jede Stufe mit halber Fläche](bilder/blendenreihe.svg)

Die Zahlen auf einem Objektiv (1,4 · 2 · 2,8 · 4 · 5,6 · 8 · 11) sind gerundete Potenzen von
$\sqrt{2}$ [25]: Von einer zur nächsten sinkt der Durchmesser der Öffnung um den Faktor 1,41, die
Fläche und damit das Licht um den Faktor 2. Die Reihe sieht krumm aus, weil die Blendenzahl im
Quadrat eingeht. Zwei Zahlen aus diesem Tutorial zum Einordnen: Von 30 auf 5 ms sind es
$\log_2 6 = 2{,}6$ Blendenstufen weniger Licht, von 50 auf 500 lx $\log_2 10 = 3{,}3$ mehr.

Am Handy ist $N$ fest (Android meldet in `LENS_INFO_AVAILABLE_APERTURES` dann genau einen Wert
[19]). Übrig bleibt $t \cdot S = C N^2 / E$: Das Produkt aus Zeit und ISO ist durch das Licht
vorgegeben. Nötige ISO am Pixel 10 (*eigene Rechnung*):

![Nötige ISO über der Beleuchtungsstärke für vier Belichtungszeiten](bilder/iso_bedarf.svg)

| Licht | 30 ms | 10 ms | 5 ms | 2 ms |
|---|---|---|---|---|
| 50 lx | 480 | 1450 | 2900 | 7200 |
| 150 lx | 160 | 480 | 960 | 2400 |
| 500 lx | 50 | 145 | 290 | 720 |
| 10 000 lx | 2 | 7 | 14 | 36 |

**Im Code.** Genau dieses Produkt hält `Belichtung.waehlen` fest
(`android/app/src/main/java/io/github/ben85keilert/multicam/Belichtung.kt`):

```
Soll-Helligkeit = Belichtung × ISO × Boost/100 der Automatik × 2^Korrektur
```

Die Automatik misst kurz, der Agent sperrt dann Zeit, ISO und Boost (`CONTROL_AE_MODE_OFF`).
Zieht `belichtung_max_ns` die Zeit herunter, steigt die ISO im selben Verhältnis; reicht der
Sensor nicht, trägt der Boost den Rest; reicht auch der nicht, wird das Bild dunkler, und
`helligkeit` in der Antwort nennt den erreichten Anteil. `belichtung_korrektur` zählt in
Blendenstufen, +1 heißt doppelt so hell; Android definiert seine eigene Korrektur ebenso („One EV
represents a doubling of image brightness“ [20]). `iso_max` deckelt ISO × Boost/100
(`protokoll/vertrag.md`, „Einstellen“).

`iso_max` senkt das Rauschen nicht von selbst. Es wirkt, weil der Agent dann länger belichtet,
also mehr Licht sammelt. Steht die Zeit schon an ihrer Grenze, macht `iso_max` das Bild nur
dunkler, bei gleichem Rauschabstand.

## 1.5 Ein Beispiel mit gemessenen Werten

17.12.2026, „anderer Raum, dunkel“ (`android/README.md`, Prüfliste 10):

| | Belichtung | ISO | Boost | ISO gesamt | mittlere Helligkeit im Video |
|---|---|---|---|---|---|
| Pixel 10 | 20,0 ms | 482 | 288 | 1388 | 72 von 255 |
| Xiaomi 11T | 20,0 ms | 6275 | keiner | 6275 | 126 von 255 |

Was sich daraus lesen lässt (*alles eigene Rechnung und Deutung, grob*):

- Aus der Gleichung in 1.4 folgt für das Pixel $E \approx 26$ lx, für das Xiaomi 6 lx. Die
  Gleichung nimmt an, dass das Bild mittelgrau (118) wird. Das Pixel hat dunkler belichtet (72),
  das Xiaomi etwas heller (126). Rechnet man die Helligkeit über die sRGB-Kurve in Lichtmenge um
  (Exponent rund 2,2 [26]), hat das Pixel nur $(72/118)^{2{,}2} = 0{,}34$ der Lichtmenge für
  Mittelgrau verwendet, das Xiaomi $(126/118)^{2{,}2} = 1{,}16$. Damit kommen beide auf etwa 7 bis
  9 lx (26 · 0,34 und 6 · 1,16). Der Raum war also wirklich dunkel; ein
  Wohnzimmer mit Lampen hat um 50 lx, ein Büroarbeitsplatz 500 lx ([Kapitel 8](08-licht-setzen.md)).
- Die ISO-Skalen der beiden Handys stimmen hier auf etwa eine halbe Blendenstufe überein:
  Faktor 4,5 in der ISO (6275 / 1388) gegen Faktor 3,4 in der Lichtmenge des Bildes
  (1,16 / 0,34); der Unterschied ist $\log_2(4{,}5/3{,}4) = 0{,}4$ Blendenstufen. Verlassen kann man sich
  darauf nicht, die Norm lässt den Herstellern die Wahl (1.3).
- Das Pixel legt einen Faktor 2,9 seiner Verstärkung hinter die Rohdaten. Als der Agent den Boost
  beim Sperren noch nicht übernahm, blieb nur ISO 537 und das Bild war schwarz (Prüfliste 10,
  14.12.2026). Die Android-Doku sagt genau das: Wer die ISO der Automatik in eine manuelle Anfrage
  übernimmt, soll auch den Boost setzen [11].

## 1.6 Was das Rauschen wirklich senkt

In der Reihenfolge der Wirkung:

1. **Mehr Licht am Motiv.** Die einzige Maßnahme ohne Preis im Bild. Von 50 auf 500 lx ist ein
   Faktor 3,2 im Rauschabstand, die Wurzel aus 10 ([Kapitel 8](08-licht-setzen.md)).
2. **Länger belichten**, soweit die Bewegung es erlaubt ([Kapitel 4](04-zeit-verschluss-flimmern.md)).
   Von 5 auf 20 ms verdoppelt den Rauschabstand.
3. **Pixel zusammenfassen.** Vier Pixel zusammen haben den doppelten Rauschabstand eines
   einzelnen. Die Hauptkameras beider Handys tun das von sich aus
   ([Kapitel 6](06-vom-sensor-zur-datei.md)); ein Video in 1080p fasst noch einmal zusammen.
4. **Mehrere Bilder mitteln.** $n$ Bilder gleicher Belichtung senken das Rauschen um $\sqrt{n}$
   [10]. Darauf beruhen Nachtmodus und HDR der Handys; im Video tut es die zeitliche
   Rauschminderung, mit Nebenwirkungen bei Bewegung (Kapitel 6).
5. **ISO senken hilft nicht**, wenn dabei kein zusätzliches Licht gesammelt wird.

## 1.7 Für die Praxis

- Beim Fotografieren mit dem Handy im Pro-Modus: zuerst die Zeit nach dem Motiv wählen, dann die
  ISO so niedrig, wie es die Zeit zulässt. Die Automatik tut dasselbe, kennt aber das Motiv nicht.
- Rauscht das Bild, fehlt Licht. Die Abhilfe ist eine Lampe, ein Stativ für längere Zeit oder ein
  Platz am Fenster, nicht der ISO-Regler.
- Für Messaufnahmen: Rauschen stört die Erkennung weniger als Bewegungsunschärfe. Im Zweifel
  kürzer belichten und die ISO steigen lassen, bis zur analogen Grenze ohne Bedenken.
- Die Felder `diagnose.iso_bereich`, `iso_analog_max` und `boost_bereich` in `aufnahme.json`
  nennen die Grenzen des eigenen Geräts.

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial, die Quellen 21 bis 26 und die Gleichungen aus [5] am
21.12.2026. „Volltext“: als Text gelesen; „Seite“: Webseite abgerufen und die Stelle darin
gefunden; „Zusammenfassung“: nur Abstract.

1. ISO 12232:1998, „Photography — Electronic still-picture cameras — Determination of ISO
   speed“, Abschnitte 6.1 und 6.2, frei lesbare Vorschau:
   https://cdn.standards.iteh.ai/samples/21020/6b1caba260e2462d99b4f5a4cb3efd8d/ISO-12232-1998.pdf
   (Volltext der Vorschau; sie endet in Abschnitt 6.2.1).
2. CIPA DC-004, „Sensitivity of digital cameras“, Übersetzung 2004:
   https://web.archive.org/web/20120417120837/http://www.cipa.jp/english/hyoujunka/kikaku/pdf/DC-004_EN.pdf
   (Volltext). Dazu die Vorschau von ISO 12232:2006 (Titel, Vorwort, Begriffe 3.8 und 3.10):
   https://cdn.standards.iteh.ai/samples/37777/43791bc80c704ace929e907dc69ca267/ISO-12232-2006.pdf
3. FLIR, EMVA-1288-Datenblatt zur Blackfly S BFS-PGE-70S7M (Sony IMX428):
   https://softwareservices.flir.com/BFS-PGE-70S7/latest/EMVA/EMVA.html (Seite).
4. Wikipedia, „Film speed“: https://en.wikipedia.org/wiki/Film_speed (Seite; für die Schwellen
   10 und 40 samt Betrachtungsbedingung, für die Formel der Belichtung mit $q = 0{,}65$ und seinen
   Bestandteilen, für 12,7 % beim Sättigungsverfahren und 18 % bei SOS; dort mit Verweis auf
   ISO 12232).
5. EMVA Standard 1288, Release 4.0 Linear, 16.06.2021, Abschnitte 2.1 bis 3.2 und 6.5:
   https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf (Volltext; Rauschmodell
   in 2.4, Rauschabstand in 2.6, Sättigung und Dynamikumfang in 2.7, Dunkelstrom in 3).
6. Venezia u. a., OmniVision, International Image Sensor Workshop 2017, Beitrag R03, Tabelle 1:
   https://imagesensors.org/Past%20Workshops/2017%20Workshop/2017%20Papers/R03.pdf (Volltext).
7. Hasegawa u. a., OmniVision, International Image Sensor Workshop 2019, Beitrag R02:
   https://imagesensors.org/Past%20Workshops/2019%20Workshop/2019%20Papers/R02.pdf (Volltext).
8. Sony, Pressemitteilung zum IMX586, 23.07.2018, archiviert:
   https://web.archive.org/web/2019/https://www.sony.net/SonyInfo/News/Press/201807/18-060E/index.html
   (Seite).
9. W. J. Claff, PhotonsToPhotos, „Input-referred Read Noise versus ISO Setting“:
   https://www.photonstophotos.net/Charts/RN_e.htm (Daten der Seite gelesen; die Werte in
   Elektronen sind aus den dort gespeicherten Logarithmen umgerechnet).
10. M. Delbracio, D. Kelly, M. S. Brown, P. Milanfar, „Mobile Computational Photography: A Tour“,
    Annual Review of Vision Science 7 (2021), 571–604, DOI 10.1146/annurev-vision-093019-115521;
    gelesen als arXiv:2102.09000 (Volltext, Abschnitte 2 und 3.3).
11. Android-Entwicklerdoku, `CaptureRequest.SENSOR_SENSITIVITY`:
    https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#SENSOR_SENSITIVITY
    (Seite, Stand 17.12.2026).
12. Android Open Source Project, `camera/docs/metadata_definitions.xml`, Hinweis für Hersteller zu
    `android.sensor.sensitivity` („ISO 12232:2006 REI method is acceptable“):
    https://android.googlesource.com/platform/system/media/+/refs/heads/main/camera/docs/metadata_definitions.xml
    (Volltext, Stand `main` vom 20.12.2026).
13. Android-Entwicklerdoku, `CameraCharacteristics.SENSOR_MAX_ANALOG_SENSITIVITY`:
    https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#SENSOR_MAX_ANALOG_SENSITIVITY
    (Seite).
14. Android-Entwicklerdoku, `CaptureRequest.CONTROL_POST_RAW_SENSITIVITY_BOOST`:
    https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#CONTROL_POST_RAW_SENSITIVITY_BOOST
    (Seite).
15. H. E. Rhodes, S. Hong, „Dual conversion gain imagers“, US-Patent 7,075,049 B2, 2006:
    https://patents.google.com/patent/US7075049 (Seite).
16. Samsung Semiconductor, „HDR technology“:
    https://semiconductor.samsung.com/technologies/image-sensor/hdr-technology/ (Seite).
17. Xiaomi, Übersichtsseite zum Xiaomi 11T: https://www.mi.com/global/product/xiaomi-11t/overview
    (Seite).
18. Wikipedia, „Light meter“ und „Exposure value“: https://en.wikipedia.org/wiki/Light_meter,
    https://en.wikipedia.org/wiki/Exposure_value (Quelltext der ersten, Seite der zweiten; die dort
    zitierte Norm ISO 2720 wurde nicht gelesen. Für die Messkonstante 250, die Definition des
    Lichtwerts und EV 0).
19. Android-Entwicklerdoku, `CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES`:
    https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INFO_AVAILABLE_APERTURES
    (Seite).
20. Android-Entwicklerdoku, `CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION`:
    https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#CONTROL_AE_EXPOSURE_COMPENSATION
    (Seite).
21. Wikipedia, „Lux“: https://en.wikipedia.org/wiki/Lux (Seite; Definition und Tabelle der
    Beispiele).
22. Wikipedia, „Luminous efficacy“ und „Luminous efficiency function“:
    https://en.wikipedia.org/wiki/Luminous_efficacy,
    https://en.wikipedia.org/wiki/Luminous_efficiency_function (Seiten; 683 lm/W bei 555 nm,
    Maximum der Kurve, 251 lm/W für den beschnittenen schwarzen Strahler. Das Integral der Kurve
    steht dort nicht).
23. Wikipedia, „Luminance“ und „Lumen (unit)“: https://en.wikipedia.org/wiki/Luminance,
    https://en.wikipedia.org/wiki/Lumen_(unit) (Seiten; Definitionen und die Beziehung zwischen
    Leuchtdichte und abgegebenem Lichtstrom einer matten Fläche. Die fertige Formel mit π war im
    abgerufenen Text nicht eindeutig lesbar und ist hier aus dieser Beziehung gerechnet).
24. Wikipedia, „Middle gray“: https://en.wikipedia.org/wiki/Middle_gray (Seite; 18 % Reflexion.
    Die Seite trägt einen Hinweis, dass sie überarbeitet werden sollte).
25. Wikipedia, „F-number“: https://en.wikipedia.org/wiki/F-number (Seite; Definition über die
    Eintrittspupille, Beleuchtungsstärke im Bild, Blendenreihe).
26. Wikipedia, „sRGB“: https://en.wikipedia.org/wiki/SRGB (Seite; Formel der Kodierung, Nähe zum
    Exponenten 2,2).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 3, 10, 11 und 14. Rechnungen:
`bilder/zeichnen.py`.
