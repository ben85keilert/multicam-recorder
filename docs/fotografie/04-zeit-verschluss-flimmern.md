# 4 Zeit: Verschluss, Bewegung, Bildrate, Flimmern

[← Fokus und Schärfentiefe](03-fokus-schaerfentiefe.md) · [Übersicht](README.md) · [Glossar](glossar.md) · [Verzeichnung und Kalibrierung →](05-verzeichnung-kalibrierung.md)

**Kurz:**

- Bewegungsunschärfe in Pixeln = Brennweite in Pixeln × Geschwindigkeit × Belichtungszeit ÷
  Abstand.
- Ein Film will etwas Bewegungsunschärfe (halbe Bilddauer belichten), eine Messaufnahme möglichst
  keine. Dieselbe Kamera braucht für beides verschiedene Einstellungen.
- Handysensoren belichten zeilenweise nacheinander. Kurze Belichtung behebt die Unschärfe, aber
  nicht die Scherung bewegter Dinge.
- Netzbetriebene Lampen flimmern mit 100 Hz. Belichtungszeiten von 10, 20 oder 30 ms sehen davon
  nichts; bei 5 ms bleiben 64 % der Schwankung übrig.

Vier Zeiten kommen in diesem Kapitel vor, und sie werden leicht verwechselt:

| Begriff | Bedeutung | Größe im Projekt |
|---|---|---|
| Belichtungszeit $t$ (auch Verschlusszeit) | so lange sammelt jedes Pixel Licht für ein Bild | 5 bis 30 ms |
| Bilddauer | Abstand von einem Bild zum nächsten, der Kehrwert der Bildrate | 33,3 ms bei 30 Bildern/s |
| Durchlaufzeit $T_r$ | Abstand zwischen der Belichtung der ersten und der letzten Zeile desselben Bildes (4.4) | nicht bekannt, bei Handys 5 bis 33 ms |
| Flimmerperiode | Abstand zweier Helligkeitsspitzen einer Lampe am Netz | 10 ms im 50-Hz-Netz |

## 4.1 Bewegungsunschärfe

![Ein Punkt bewegt sich während der Belichtung quer zur Blickrichtung; sein Bild wandert auf dem Sensor um einen verkleinerten Weg](bilder/bewegung_geometrie.svg)

Während der Belichtung sammelt jedes Pixel Licht. Bewegt sich das Motiv in dieser Zeit, wandert
sein Bild über den Sensor, und jeder Punkt wird zu einem Strich. Wie lang der Strich ist, folgt
aus zwei Schritten:

1. Ein Punkt, der sich mit der Geschwindigkeit $v$ quer zur Blickrichtung bewegt, legt in der
   Belichtungszeit $t$ den Weg $v t$ zurück.
2. Die Kamera bildet jede Strecke quer zur Blickrichtung im Verhältnis von Bildweite zu Abstand
   verkleinert ab (ähnliche Dreiecke im Bild; es ist die Zentralprojektion aus
   [Kapitel 2](02-brennweite-sensorgroesse.md), „Perspektive ist Standort“). Im Abstand $Z$ wird
   aus dem Weg $v t$ auf dem Sensor der Weg $v t f/Z$. Geteilt durch den Pixelabstand steht dort
   statt $f$ die Brennweite in Pixeln $f_\mathrm{px}$, die das Kalibrieren liefert.

Zusammen:

$$b_\mathrm{px} = \frac{f_\mathrm{px} v t}{Z}$$

Die Formel liest sich auch so: $f_\mathrm{px}/Z$ ist der Maßstab, in Pixeln je Meter, den die
Kamera im Abstand $Z$ hat. Am Pixel 10 im Video 1080p ($f_\mathrm{px} = 1498$, Kalibrierung vom
20.12.2026) sind das in 3 m Abstand rund 500 Pixel je Meter, ein Pixel überdeckt dort 2 mm. Eine
Hand, die sich mit 0,5 m/s bewegt, wandert also mit 250 Pixeln je Sekunde durchs Bild und in
10 ms Belichtung um 2,5 Pixel (*eigene Rechnung*).

Dieselbe Rechnung für vier Bewegungen (*eigene Rechnung*, Geschwindigkeiten *angenommen*):

| Bewegung | 30 ms | 16,7 ms | 10 ms | 5 ms | 2 ms | 1 ms |
|---|---|---|---|---|---|---|
| Kalibrierblatt, 0,3 m/s in 0,8 m | 17 | 9 | 5,6 | 2,8 | 1,1 | 0,6 |
| langsame Hand, 0,5 m/s in 3 m | 7,5 | 4,2 | 2,5 | 1,2 | 0,5 | 0,2 |
| Fuß beim Gehen, 3 m/s in 3 m | 45 | 25 | 15 | 7,5 | 3,0 | 1,5 |
| schneller Arm, 8 m/s in 3 m | 120 | 67 | 40 | 20 | 8 | 4 |

Zwei Dinge fallen auf. Das Kalibrierblatt bewegt sich am langsamsten und verwischt trotzdem
stärker als die Hand, weil es viermal so nah ist. Und nur eine Bewegung quer zur Blickrichtung
zählt; auf die Kamera zu oder von ihr weg verwischt fast nichts.

**Wie viel ist zu viel?** Das hängt daran, wie fein das Muster ist, das erkannt werden soll. Auf
dem Optik-Blatt ist ein Feld 36 mm groß, in 0,8 m Abstand also 67 Pixel; die Codes in den weißen
Feldern bestehen aus 6 × 6 Zellen, jede 8,4 Pixel groß (*eigene Rechnung* aus den Maßen in
`src/leitstand/kern/tafel.py`). Das Bild zeigt so ein Muster bei vier Belichtungszeiten:

![Ausschnitt eines Blatts nach Art der Optik-Tafel, ruhig und mit 2,8, 5,6 und 17 Pixeln Bewegungsunschärfe](bilder/bewegung_muster.svg)

Bei 2,8 und 5,6 Pixeln sind die Zellen der Codes noch zu unterscheiden, bei 17 Pixeln ist der
Strich doppelt so lang wie eine Zelle, und die Codes verschwimmen (*gezeichnet, nicht
aufgenommen;* die Codes im Bild sind ausgewürfelt, keine echten Marken). Das passt zu dem, was
`docs/kalibrieren.md` berichtet: Das Optik-Blatt wurde in gezeichneten Bildern bis 8 Pixel
Verwischung in 81 bis 100 % der Bilder gefunden, ab 15 Pixel in höchstens 17 %. Daher die Grenze
von 5 ms beim Kalibrieren (`belichtung_max_ns`). Wie stark Unschärfe die Posenschätzung am
Menschen stört, ist hier nicht belegt.

Der Preis der kurzen Zeit ist Licht: Von 30 auf 5 ms ist es ein Sechstel der Lichtmenge, das sind
2,6 Blendenstufen ($\log_2 6$), die ISO und Boost ausgleichen müssen
([Kapitel 1](01-licht-sensor-iso.md)).

## 4.2 Die 180°-Regel

Filmkameras hatten als Verschluss eine rotierende Scheibe mit einem offenen Sektor, die sich
einmal je Bild dreht. Solange der offene Sektor vor dem Film steht, wird belichtet. Der Winkel
des offenen Sektors, der **Verschlusswinkel**, geteilt durch 360°, ist deshalb der Anteil der
Bilddauer, in dem belichtet wird [1]:

$$\frac{\text{Verschlusswinkel}}{360^\circ} = \frac{\text{Belichtungszeit}}{\text{Bilddauer}}$$

180° gilt als normal [1]: belichtet wird die halbe Bilddauer, bei 24 Bildern je Sekunde 1/48 s
[1][2].

$$t = \frac{1}{2\cdot\text{Bildrate}}$$

Bei 30 Bildern/s sind das 16,7 ms, bei 25 Bildern/s 20 ms. Die Angabe in Grad hat sich gehalten,
obwohl keine Scheibe mehr rotiert: 5 ms bei 30 Bildern/s sind 54°, 30 ms sind 324° (*eigene
Rechnung*).

![Belichtung als Teil der Bilddauer für vier Belichtungszeiten, links die zugehörige Sektorenblende](bilder/verschlusswinkel.svg)

Das Bild zeigt, was der Winkel für die Bewegung bedeutet. Ein Punkt, der gleichmäßig durchs Bild
wandert, hinterlässt in jedem Einzelbild einen Strich, so lang wie die Belichtung, und zwischen
den Strichen fehlt das Stück, das er während der unbelichteten Zeit zurücklegt. Bei 180° sind
Strich und Lücke gleich lang. Bei kleinem Winkel stehen kurze, scharfe Striche weit auseinander:
Enge Verschlusswinkel ergeben nach [1] ein „stotterndes“ Aussehen wie in einem Trickfilm, das in
Action- und Kriegsfilmen als Stilmittel dient. *Aus dem Gedächtnis, ungeprüft:* Der Grund ist die
Wahrnehmung. Bei 24 bis 30 Bildern je Sekunde verschmilzt Bewegung nur dann flüssig, wenn jedes
Bild die Bewegung etwas verwischt.

Für die Messung gilt das Gegenteil: Dort sieht kein Mensch zu, und jeder Strich ist ein Ort, der
sich schlechter bestimmen lässt.

| Zweck | Belichtung | Warum |
|---|---|---|
| Erklärvideo, Zuschauer | halbe Bilddauer | Bewegung wirkt flüssig |
| Messaufnahme, Kalibrieren | so kurz, wie das Licht erlaubt | scharfe Kanten für die Erkennung |
| Foto aus der Hand | kürzer als das Verwackeln | hier hilft die optische Stabilisierung |

## 4.3 Belichtungszeit, Bilddauer, Bildrate

Die Belichtung kann nicht länger dauern als ein Bild. Android beschreibt `SENSOR_FRAME_DURATION`
als Zeit vom Beginn des Auslesens eines Bildes bis zum Beginn des nächsten und begrenzt sie nach
unten auf „Belichtungszeit plus Überhang“ [3]; der Überhang ist die Zeit, die der Sensor zwischen
zwei Belichtungen für sich braucht. Eine zu lange Belichtung senkt also die Bildrate: Wer bei
30 Bildern/s (Bilddauer 33,3 ms) 40 ms belichten wollte, bekäme höchstens 25 Bilder/s. Der Agent
lässt deshalb höchstens 0,9 Bilddauern zu (`Kamera2.kt`: `bilddauer * 9 / 10`), bei 30 Bildern/s
also 30,0 ms, und verlangt einen festen Bereich der Bildrate (`CONTROL_AE_TARGET_FPS_RANGE` mit
zwei gleichen Werten).

Die Bildrate ist dann fest, aber nicht genau die Nennzahl (`android/README.md`, „Befund
Bildrate“ und Prüfliste 4):

| | Abstand der Bilder | Bildrate |
|---|---|---|
| Pixel 10 | 33,339 ms, in einzelnen Aufnahmen 33,44 ms | 29,995 und 29,904 Bilder/s |
| Xiaomi 11T | 33,316 ms | 30,016 Bilder/s |

Der Unterschied sieht winzig aus und summiert sich: Je Bild sind es 0,023 ms, in einer Minute
(1800 Bilder) 41 ms, also gut eine Bilddauer (*eigene Rechnung* aus der Tabelle). Über eine
Minute laufen die beiden Handys um etwa ein Bild auseinander. Der Leitstand gleicht das mit der
Zeit je Bild aus (`SENSOR_TIMESTAMP`, laut Doku der Beginn der Belichtung der ersten Zeile [4]);
wer Videos zweier Kameras ohne solche Zeiten übereinanderlegt, bekommt den Versatz.

## 4.4 Rolling Shutter

Ein **Global Shutter** nimmt das ganze Bild im selben Augenblick auf. Die meisten CMOS-Sensoren,
auch die der Handys, haben stattdessen einen **Rolling Shutter** (rollender Verschluss): Sie
belichten und lesen Zeile für Zeile, sodass verschiedene Teile des Bildes zu verschiedenen Zeiten
aufgenommen werden [5][16].

![Schema: Zeilen eines Sensors über der Zeit, jede Zeile belichtet später](bilder/rolling_shutter.svg)

Im Schema läuft die Zeit nach rechts, die Zeilen des Sensors stehen untereinander. Jedes blaue
Band ist ein Bild: Jede Zeile wird gleich lang belichtet (die waagerechte Breite des Bandes),
aber um einen festen Schritt später als die Zeile darüber, darum liegt das Band schräg. Die Zeit
von der ersten bis zur letzten Zeile ist die **Durchlaufzeit** $T_r$; Android nennt sie
`SENSOR_ROLLING_SHUTTER_SKEW` [6]. Der Schritt von Zeile zu Zeile, der Zeilenverzug, ist $T_r$
geteilt durch die Zahl der Zeilen. Durchlaufzeit und Belichtungszeit sind voneinander
unabhängig: Die eine ist eine Eigenschaft des Sensors und seiner Betriebsart, die andere eine
Einstellung.

Veröffentlichte Messwerte:

| Gerät | Betrieb | Durchlaufzeit | Quelle |
|---|---|---|---|
| iPhone 4S | 1080p, 30 Bilder/s | rund 26 ms | [7], aus Zeilenverzug × Zeilenzahl gerechnet |
| Galaxy S3 | 1080p, 30 Bilder/s | rund 33 ms | [7], ebenso |
| iPhone 15 Pro, Hauptkamera | 4K | 5,3 ms | [8] |

Für Pixel 10 und Xiaomi 11T ist kein Wert bekannt; die App liest den Schlüssel bisher nicht aus
([Kapitel 10](10-versuche.md), Versuch 4, misst ihn mit einer Lampe).

Was daraus folgt (*eigene Rechnungen*, $T_r$ jeweils angenommen):

**Scherung.** Ein Gegenstand, der sich quer zur Ausleserichtung bewegt, wird schräg (englisch
skew: Das Bild neigt sich diagonal, wenn Kamera oder Motiv sich seitwärts bewegen [16]).

![Ein senkrechter Stab bewegt sich nach rechts; in der Aufnahme sind seine Zeilen gegeneinander versetzt](bilder/scherung.svg)

Die oberste Zeile sieht den Stab zu Beginn, jede weitere Zeile etwas später und damit etwas
weiter rechts. Aus dem senkrechten Stab wird ein schräger. Wie schräg, folgt aus denselben zwei
Schritten wie in 4.1, nur mit der Durchlaufzeit statt der Belichtungszeit: Das Bild des Stabs
wandert mit $f_\mathrm{px} v/Z$ Pixeln je Sekunde, und zwischen der ersten und der letzten Zeile
des Bildes vergeht $T_r$. Reicht der Gegenstand über den Anteil $q$ der Bildhöhe, ist seine
unterste Zeile gegen die oberste um

$$\Delta_\mathrm{px} = \frac{f_\mathrm{px} v}{Z}\cdot q\cdot T_r$$

versetzt. Ein Beispiel: Das Kalibrierblatt, mit 0,3 m/s in 0,8 m bewegt, wandert mit rund
560 Pixeln je Sekunde durchs Bild. Füllt es ein Drittel des Bildes in Ausleserichtung, liegen
zwischen seiner ersten und letzten Zeile $T_r/3$: bei 20 ms Durchlaufzeit knapp 4 Pixel Scherung,
bei 5 ms 1 Pixel. Die kurze Belichtung ändert daran nichts, denn in der Formel kommt die
Belichtungszeit nicht vor. „Langsam bewegen“ bleibt also auch bei 5 ms Belichtung richtig, und
ein Kalibrierfehler von 0,7 Pixeln kann zum Teil daher kommen.

**Zeit je Bildpunkt.** Ein Punkt in der Zeile $y$ von $H$ Zeilen ist $T_r y/H$ nach der Zeit
des Bildes aufgenommen. Zwei Kameras sehen denselben Körperpunkt in verschiedenen Zeilen, also
zu Zeiten, die um bis zu $T_r$ auseinanderliegen. In dieser Zeit bewegt sich der Punkt um
höchstens $v T_r$, und um so viel kann sein gerechneter Ort falsch sein: 5 mm bei 0,5 m/s und
10 ms, 6 cm bei 3 m/s und 20 ms. Das liegt in derselben Größe wie der Rest, den der Zuschnitt
zwischen zwei Handys lässt (bis zu einem halben Bild, 17 ms).

**Hochkant.** *Üblich, an den Geräten ungeprüft:* Die Zeilen liegen entlang der langen Seite des
Sensors. Steht das Handy hochkant, laufen sie in der Szene senkrecht, und der Sensor liest von
einer Seite zur anderen statt von oben nach unten.

Die Literatur behandelt beides: Oth u. a. kalibrieren den Zeilenverzug einer Kamera mit [7]; Vo
u. a. schätzen bei der Rekonstruktion von Menschen aus mehreren Handkameras die
Auslesegeschwindigkeit je Kamera und senken damit den Rückprojektionsfehler bewegter Punkte von
1,52 auf 1,21 Pixel [9]. Pose2Sim und dieser Leitstand tun das nicht.

## 4.5 Flimmern

### Die Lampe

Netzbetriebene Lampen flimmern mit der doppelten Netzfrequenz, in Europa 100 Hz [10][11]. Der
Grund: Die Leistung folgt dem Quadrat der Spannung, und das Quadrat einer Sinusschwingung
schwingt doppelt so schnell, $\sin^2 x = (1 - \cos 2x)/2$. Die Lampe bekommt also 100-mal je
Sekunde volle Leistung und 100-mal keine. Ob man das im Licht sieht, hängt daran, wie gut die
Lampe die Lücken überbrückt: ein Glühfaden durch seine Wärme, eine LED-Lampe durch die
Elektronik im Sockel, das Vorschaltgerät.

Wie stark eine Lampe flimmert, beschreibt die **Schwankung** $m$ (englisch percent flicker oder
modulation depth, mit Werten von 0 bis 100 % [10]): größte minus kleinste Helligkeit, geteilt
durch ihre Summe (*die Formel aus dem Gedächtnis, ungeprüft;* in [10] steht nur der Begriff). Eine
Lampe mit $m$ = 30 % schwankt um ±30 % um ihr Mittel, eine mit 100 % geht in jeder Periode ganz
aus. Eine Untersuchung für das US-Energieministerium fand LED-Lampen mit 0 %, 10 % und 100 %
Schwankung bei voller Helligkeit [10]. In der EU gelten seit 01.09.2021 Grenzwerte für Flimmern
(Pst LM ≤ 1,0) und für den Stroboskopeffekt (SVM ≤ 0,9, seit 01.09.2024 ≤ 0,4) [12]; beide sind
für das Auge gemacht und lassen für eine Kamera sichtbare Schwankungen zu. Ältere und billige
Lampen können weit darüber liegen.

### Die Belichtung mittelt

Die Kamera zählt das Licht, das während der Belichtungszeit eintrifft. Es kommt also auf das
Mittel der Lampenhelligkeit über das Belichtungsfenster an, und das hängt davon ab, wie lang das
Fenster ist und wann es beginnt:

![Helligkeit einer flimmernden Lampe über der Zeit mit Belichtungsfenstern von 5 ms und 10 ms an zwei Stellen](bilder/flimmern_fenster.svg)

Oben dauert die Belichtung 5 ms, eine halbe Flimmerperiode. Liegt das Fenster um eine Spitze der
Lampe, kommt viel Licht zusammen (Mittel 1,32); liegt es um ein Tal, wenig (0,68). Unten dauert
sie 10 ms, genau eine Periode: Jedes Fenster enthält eine ganze Spitze und ein ganzes Tal, gleich
wo es beginnt, und das Mittel ist immer 1.

Als Rechnung, in drei Schritten:

1. Die Lampe schwankt sinusförmig mit der Frequenz $f$ um ihr Mittel $L_0$:
   $L(\tau) = L_0 (1 + m\cos(2\pi f\tau))$.
2. Die Kamera mittelt über ein Fenster der Länge $t$ um den Zeitpunkt $\tau_0$. Das Integral des
   Kosinus über das Fenster ist $\cos(2\pi f\tau_0)\cdot\sin(\pi f t)/(\pi f)$.
3. Geteilt durch die Länge $t$ des Fensters:

$$\bar{L} = L_0 \left(1 + m\cdot\frac{\sin(\pi f t)}{\pi f t}\cdot\cos(2\pi f\tau_0)\right)$$

Das Bild sieht also weiterhin eine Lampe, die mit der Frequenz $f$ schwankt, aber ihre Schwankung
ist um den Faktor

$$\left\lvert\frac{\sin(\pi f t)}{\pi f t}\right\rvert$$

kleiner (*eigene Rechnung*). Für $f t = 1, 2, 3$ ist der Sinus null: Belichtungszeiten, die eine
ganze Zahl von Flimmerperioden überdecken, sehen nichts vom Flimmern. Für das Beispiel im Bild
($m$ = 50 %, $t$ = 5 ms) ist der Faktor $\sin(\pi/2)/(\pi/2) = 0{,}64$, die Schwankung im Bild
also ±32 %; das sind die Mittel 1,32 und 0,68.

![Rest des 100-Hz-Flimmerns über der Belichtungszeit](bilder/flimmern.svg)

| Belichtung | 1 ms | 2 ms | 5 ms | 8 ms | 10 ms | 15 ms | 20 ms | 30 ms |
|---|---|---|---|---|---|---|---|---|
| Rest der Schwankung | 98 % | 94 % | 64 % | 23 % | 0 | 21 % | 0 | 0 |

Ist die Belichtungszeit ein ganzes Vielfaches der Flimmerperiode (10 ms im 50-Hz-Netz), sieht das
Bild aus wie unter Gleichlicht [11]; die Faustregel der Filmleute lautet: Verschlusszeit =
Flimmerfrequenz geteilt durch eine ganze Zahl [13], also 1/100 s, 1/50 s oder 1/33 s. Sehr kurze
Belichtungen sehen dagegen fast die volle Schwankung, weil ein kurzes Fenster nur einen
Augenblick der Lampe erfasst.

### Rolling Shutter macht daraus Streifen

Bei einem Global Shutter wäre das ganze Bild einmal heller und einmal dunkler. Beim Rolling
Shutter beginnt jede Zeile ihre Belichtung zu einer anderen Zeit und trifft damit eine andere
Phase der Lampe: Der Zeitpunkt $\tau_0$ aus der Formel wächst von Zeile zu Zeile. Aus dem
zeitlichen Flimmern wird ein räumliches Wellenmuster [11], helle und dunkle Streifen quer zur
Ausleserichtung.

![Eine gleichmäßige Wand unter einer flimmernden Lampe bei 2, 5, 8 und 10 ms Belichtung](bilder/flimmerstreifen.svg)

Über das Bild passen $T_r \cdot 100\ \mathrm{Hz}$ Perioden aus hell und dunkel, bei 20 ms
Durchlaufzeit also zwei. Wie kräftig die Streifen sind, bestimmt die Belichtungszeit nach der
Tabelle oben: Bei einer Lampe mit ±30 % bleiben bei 2 ms ±28 %, bei 5 ms ±19 %, bei 10 ms nichts
(*gezeichnet aus der Formel, nicht aufgenommen;* Durchlaufzeit angenommen).

Die Streifen wandern von Bild zu Bild, wenn die Bildrate kein Teiler von 100 Hz ist, denn dann
beginnt jedes Bild in einer anderen Phase der Lampe. Bei 29,995 Bildern/s passen in eine
Bilddauer 3,334 Flimmerperioden; der Rest von einem Drittel Periode je Bild lässt das Muster mit
rund 10 Hz durchlaufen (*eigene Rechnung:* 100 Hz minus das nächste Vielfache der Bildrate,
3 × 29,995 = 89,985 Hz). Bei 25 oder 50 Bildern/s stehen die Streifen still.

### Im Projekt

Die Automatik eines Handys vermeidet die Streifen selbst (`CONTROL_AE_ANTIBANDING_MODE`; banding
ist das englische Wort für die Streifen). Aber: „Ist die manuelle Belichtung eingeschaltet, hat
diese Einstellung keine Wirkung, und die Anwendung muss selbst Belichtungszeiten wählen, die
keine Streifen verursachen“ [14]. Der Agent sperrt die Belichtung mit `CONTROL_AE_MODE_OFF`,
trägt die Verantwortung also selbst.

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

Was die Bildrate für die Messung bedeutet, zeigt wieder die Rechnung aus 4.1, diesmal mit der
Bilddauer: Zwischen zwei Bildern bewegt sich eine Hand mit 0,5 m/s um 17 mm, ein Fuß mit 3 m/s
um 10 cm. Für langsame Bewegungen wie Qigong reichen 30 Bilder/s zur Messung (*Einschätzung,
nicht gemessen*).

## 4.7 Für die Praxis

- Messaufnahme: Belichtung auf 10 ms begrenzen, wenn das Licht reicht. Das ist flimmerfrei und
  für langsame Bewegungen scharf genug. Bei schneller Bewegung 5 ms oder kürzer und dafür
  flimmerfreies Licht (Tageslicht oder geprüfte Lampen).
- Kalibrierblatt langsam führen, auch bei kurzer Belichtung.
- Erklärvideo: Belichtung 1/50 s bei 24, 25 oder 30 Bildern/s, sofern die App die Zeit einstellen
  lässt ([Kapitel 9](09-praxis-handy.md)).
- Foto aus der Hand: Verwackeln ist Bewegungsunschärfe mit der Kamera als bewegtem Teil. Dreht
  sich die Kamera um den kleinen Winkel $\omega t$, wandert das ganze Bild um
  $f_\mathrm{px}\cdot\omega t$ Pixel ($\omega$ in Radiant je Sekunde); der Abstand des Motivs
  kommt nicht vor. 1° je Sekunde (*angenommen*) sind am Pixel 10 im Foto rund 50 Pixel je
  Sekunde, also 1 Pixel in 1/50 s (*eigene Rechnung:* $f_\mathrm{px}$ des 12-MP-Fotos rund 2900,
  mal 0,0175 rad/s).

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial, Quelle 16 am 21.12.2026; die Quellen 1 und 10 wurden
am 21.12.2026 für die Abschnitte 4.2 und 4.5 noch einmal gelesen. „Volltext“: als Text gelesen;
„Seite“: Webseite abgerufen und die Stelle darin gefunden.

1. Wikipedia, „Rotary disc shutter“: https://en.wikipedia.org/wiki/Rotary_disc_shutter
   (Quelltext der Seite; Abschnitt „Shutter Angle“: Verhältnis von Winkel zu 360°, 180° als
   normal, enge Winkel).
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
    (Volltext; Abschnitt „Metrics“: Percent Flicker von 0 bis 100 %, auch „modulation depth“
    genannt, Grundfrequenz gleich der doppelten Netzfrequenz; Tabelle der Prüflinge).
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
16. Wikipedia, „Rolling shutter“: https://en.wikipedia.org/wiki/Rolling_shutter (Seite;
    Einleitung zu Rolling und Global Shutter, Abschnitt „Distortion effects“ zu „Skew“).

Messwerte der eigenen Geräte: `android/README.md`, „Befund Bildrate“ und Prüfliste.
Rechnungen und Bilder: `bilder/zeichnen.py`.
