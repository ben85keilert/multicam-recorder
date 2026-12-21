# Glossar

[Übersicht](README.md) · Kapitel [1](01-licht-sensor-iso.md) · [2](02-brennweite-sensorgroesse.md) · [3](03-fokus-schaerfentiefe.md) · [4](04-zeit-verschluss-flimmern.md) · [5](05-verzeichnung-kalibrierung.md) · [6](06-vom-sensor-zur-datei.md) · [7](07-handy-gegen-kamera.md) · [8](08-licht-setzen.md) · [9](09-praxis-handy.md) · [10](10-versuche.md)

Begriffe und Formelzeichen aller Kapitel, kurz erklärt, mit dem Abschnitt, in dem sie hergeleitet
werden. Die Belege stehen dort; hier steht nichts, was nicht auch im Kapitel steht. Englische
Bezeichnungen in Klammern, weil Datenblätter und die Android-Doku sie verwenden.

## Formelzeichen

Einige Buchstaben kommen in mehreren Kapiteln mit verschiedener Bedeutung vor; dann steht das
Kapitel dabei.

| Zeichen | Bedeutung | Einheit | Abschnitt |
|---|---|---|---|
| $a$ | Abstand von der Schatten werfenden Kante zur Schattenfläche | m | [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht) |
| $A$ | Durchmesser der Öffnung, $A = f/N$ | mm | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron), [3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln) |
| $A$ in Abschnitt 8.2 | beleuchtete Fläche | m² | [8.2](08-licht-setzen.md#82-wie-viel-licht-wird-gebraucht) |
| $\alpha$ | Bildwinkel | Grad | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |
| $b$, $b_\mathrm{px}$ | Durchmesser des Unschärfescheibchens | mm, Pixel | [3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln) |
| $b_\mathrm{px}$ in Kapitel 4 | Bewegungsunschärfe, Länge des Strichs | Pixel | [4.1](04-zeit-verschluss-flimmern.md#41-bewegungsunschärfe) |
| $c$ | Zerstreuungskreis, das zulässige Scheibchen | mm oder Pixel | [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung) |
| $c_x$, $c_y$ | Hauptpunkt: wo die optische Achse den Sensor trifft | Pixel | [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera) |
| $C$ | Messkonstante der Lichtmessung, hier 250 | | [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung) |
| $C$, $L$, $V$ in Abschnitt 6.5 | linearer Wert zwischen 0 und 1 ($C$, $L$) und kodierter Wert ($V$) der Tonwertkurve | | [6.5](06-vom-sensor-zur-datei.md#65-tonwertkurve) |
| $d$ in Kapitel 2 | Durchmesser des Beugungsscheibchens | µm | [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel) |
| $d$ in Kapitel 8 und 10 | Abstand der Lichtquelle; Abstand des Handys von der Wand | m | [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht), [8.5](08-licht-setzen.md#85-abstand), [Versuch 2](10-versuche.md#versuch-2-bildwinkel-und-brennweite-kapitel-2) |
| $D$ in Kapitel 8 | Durchmesser der Lichtquelle | m | [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht) |
| $D$, $D_0$ in Kapitel 3 | Abstand in Dioptrien, $D = 1/s$; $D_0$ ist der Fokus | 1/m (dpt) | [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien) |
| $\Delta_\mathrm{px}$ | Scherung: Versatz der letzten gegen die erste Zeile eines bewegten Gegenstands | Pixel | [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter) |
| $e$ | Rückprojektionsfehler | Pixel | [5.4](05-verzeichnung-kalibrierung.md#54-der-rückprojektionsfehler) |
| $E$ | Beleuchtungsstärke am Motiv | lx | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $\eta$ | Anteil des Lichtstroms, der die Fläche erreicht | | [8.2](08-licht-setzen.md#82-wie-viel-licht-wird-gebraucht) |
| $f$ | Brennweite | mm | [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien) |
| $f$ in Abschnitt 4.5 | Frequenz des Flimmerns, 100 Hz im 50-Hz-Netz | Hz | [4.5](04-zeit-verschluss-flimmern.md#45-flimmern) |
| $f_\mathrm{px}$ | Brennweite in Pixeln, $f/p$ | Pixel | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |
| $f_x$, $f_y$ | Brennweite in Pixeln, waagerecht und senkrecht | Pixel | [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera) |
| $H$ in Kapitel 1 | Belichtung auf dem Sensor | lx·s | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $H$ in Kapitel 3 | hyperfokale Entfernung | m | [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung) |
| $k_1$, $k_2$ | Koeffizienten der radialen Verzeichnung | | [5.2](05-verzeichnung-kalibrierung.md#52-verzeichnung) |
| $K$ | Verstärkung der Kamera | Digitalwerte je Elektron | [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand) |
| $L$ | Leuchtdichte des Motivs | cd/m² | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $L(\tau)$, $L_0$, $\bar{L}$ | Helligkeit einer Lampe, ihr Mittel, ihr Mittel über die Belichtung | | [4.5](04-zeit-verschluss-flimmern.md#45-flimmern) |
| $\lambda$ | Wellenlänge des Lichts | nm | [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel) |
| $m$ | Schwankung einer Lampe um ihr Mittel | | [4.5](04-zeit-verschluss-flimmern.md#45-flimmern) |
| $\mu_e$ | mittlere Zahl der Elektronen eines Pixels | e⁻ | [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand) |
| $N$ | Blendenzahl, $N = f/A$ (im Abschnitt zum Rauschen auch die Zahl der Elektronen) | | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $\omega$ | Drehgeschwindigkeit der Kamera | rad/s | [4.7](04-zeit-verschluss-flimmern.md#47-für-die-praxis) |
| $p$ | Pixelabstand | µm | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |
| $p_1$, $p_2$ | Koeffizienten der tangentialen Verzeichnung | | [5.2](05-verzeichnung-kalibrierung.md#52-verzeichnung) |
| $\Phi$ | Lichtstrom | lm | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $q$ in Abschnitt 4.4 | Anteil der Bildhöhe, über den ein Gegenstand reicht | | [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter) |
| $q$ in Kapitel 1 | Verluste im Objektiv, 0,65 | | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $r$ | Abstand eines Punktes von der optischen Achse als Verhältnis (Tangens des Winkels zur Achse) | | [5.2](05-verzeichnung-kalibrierung.md#52-verzeichnung) |
| $R$ in Abschnitt 8.5 | Radius einer leuchtenden Fläche | m | [8.5](08-licht-setzen.md#85-abstand) |
| $R$, $t$ in Kapitel 5 | Drehung und Verschiebung vom Raum in die Kamera (Lage) | –, m | [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera) |
| $R_a$, $R_9$ | Farbwiedergabeindex; Wert für gesättigtes Rot | | [8.7](08-licht-setzen.md#87-lichtfarbe) |
| $\rho$ | Reflexionsgrad des Motivs | | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $s$, $s'$ | Gegenstandsweite, Bildweite; $s_0'$ ist die Bildweite zur Schärfeebene | m, mm | [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien) |
| $S$ | ISO-Empfindlichkeit | | [1.3](01-licht-sensor-iso.md#13-was-iso-ist) |
| $\sigma_d$, $\sigma_q$ | Ausleserauschen, Quantisierungsrauschen | e⁻, Digitalwerte | [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand) |
| $t$ | Belichtungszeit | s | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $T_r$ | Durchlaufzeit des Sensors | ms | [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter) |
| $\tau$, $\tau_0$ | Zeit; Mitte des Belichtungsfensters | s | [4.5](04-zeit-verschluss-flimmern.md#45-flimmern) |
| $\theta$ | Winkel zwischen Lichtrichtung und Senkrechter der Fläche | Grad | [8.6](08-licht-setzen.md#86-richtung-und-belichtung) |
| $u$, $v$ in Kapitel 5 | Ort im Bild, von links oben gezählt | Pixel | [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera) |
| $v$ in Kapitel 4 | Geschwindigkeit quer zur Blickrichtung | m/s | [4.1](04-zeit-verschluss-flimmern.md#41-bewegungsunschärfe) |
| $w$ in Kapitel 2 | Breite des Sensors | mm | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |
| $w$ in Kapitel 8 | Breite des Halbschattens | m | [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht) |
| $W$ | Strecke, die von Bildrand zu Bildrand sichtbar ist | m | [Versuch 2](10-versuche.md#versuch-2-bildwinkel-und-brennweite-kapitel-2) |
| $x'$, $y'$; $x''$, $y''$ | Ort eines Punktes als Verhältnis $X/Z$, $Y/Z$, ohne und mit Verzeichnung | | [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera), [5.2](05-verzeichnung-kalibrierung.md#52-verzeichnung) |
| $X$, $Y$, $Z$ | Punkt im Koordinatensystem der Kamera; $Z$ ist der Abstand längs der Blickrichtung | m | [4.1](04-zeit-verschluss-flimmern.md#41-bewegungsunschärfe), [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera) |

## Begriffe

### A

**Abbildungsgleichung.** Zusammenhang von Gegenstandsweite, Bildweite und Brennweite an der
dünnen Linse: $1/s + 1/s' = 1/f$. Sagt, in welchem Abstand hinter dem Objektiv das Bild scharf
ist. → [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

**Abblenden.** Die Blende schließen, also die Öffnung verkleinern und die Blendenzahl erhöhen.
Bringt Schärfentiefe und kostet Licht. Am Handy nicht möglich. → [7.2](07-handy-gegen-kamera.md#72-wo-das-handy-gewinnt)

**Analoge Verstärkung** (analog gain). Verstärkung der Spannung des Pixels vor dem Wandler. Sie
hebt das Signal über das Rauschen der nachfolgenden Schaltung und senkt damit das Ausleserauschen,
auf den Eingang bezogen. In Android der ISO-Bereich bis `SENSOR_MAX_ANALOG_SENSITIVITY`.
→ [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

**Äquivalenz.** Regel für den Vergleich verschieden großer Kameras: Brennweite **und** Blendenzahl
mit dem Formatfaktor malnehmen. Gleicher Bildwinkel und gleiche Öffnung in Millimetern ergeben
dasselbe Bild, mit gleicher Schärfentiefe und gleich viel Licht im ganzen Bild.
→ [2.3](02-brennweite-sensorgroesse.md#23-äquivalenz)

**Auf den Eingang bezogen** (input-referred). Angabe eines Rauschens in Elektronen, als wäre es
eine Schwankung der Ladung im Pixel, auch wenn es weiter hinten in der Schaltung entsteht. Macht
Sensoren mit verschiedener Verstärkung vergleichbar. → [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

**Aufhellung.** Licht oder helle Fläche auf der dem Hauptlicht abgewandten Seite, die die Schatten
aufhellt. → [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht), [9.6](09-praxis-handy.md#96-ein-erklärvideo-mit-den-mitteln-des-projekts)

**Ausleserauschen** (read noise), $\sigma_d$. Rauschen der Schaltung, die das Pixel ausliest und
verstärkt. Es ist auch ohne Licht da und hängt nicht von der Lichtmenge ab. An Handysensoren 1 bis
4 Elektronen. Es bestimmt das Bild nur bei sehr wenig Licht.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Äußere Parameter** (extrinsics), im Leitstand „Lage“. Drehung $R$ und Verschiebung $t$, die
sagen, wo eine Kamera im Raum steht und wohin sie schaut. Gehören zum Aufbau, nicht zum Gerät.
→ [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera), [5.6](05-verzeichnung-kalibrierung.md#56-lage-der-kameras)

**Autofokus.** Selbsttätiges Scharfstellen, an den Handys über Phasendetektion (siehe dort). Im
Projekt läuft er einmal und wird dann gesperrt. → [3.7](03-fokus-schaerfentiefe.md#37-autofokus-in-einem-absatz)

### B

**Bayer-Muster.** Anordnung der Farbfilter auf dem Sensor: Jedes Pixel sieht nur Rot, Grün oder
Blau, Grün auf der Hälfte der Pixel, Rot und Blau je auf einem Viertel. → [6.2](06-vom-sensor-zur-datei.md#62-farbe-aus-einem-sensor-das-bayer-muster)

**Beleuchtungsstärke**, $E$, in Lux (lx = lm/m²). Licht, das auf eine Fläche fällt, je Fläche.
Die Größe, die ein Luxmeter am Motiv misst. Wohnzimmer 50 lx, Büro 500 lx, bedeckter Himmel
1000 lx. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Belichtung**, $H$, in Lux-Sekunden. Lichtmenge je Fläche auf dem Sensor: Beleuchtungsstärke auf
dem Sensor mal Belichtungszeit. Nicht dasselbe wie die Helligkeit des fertigen Bildes; die hängt
zusätzlich an der ISO. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Belichtungsgleichung.** $N^2/t = E S/C$: Verbindet Blendenzahl und Zeit (was die Kamera
einstellt) mit Licht und ISO (was Szene und Sensor vorgeben).
→ [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung)

**Belichtungskorrektur.** Verschiebt das Ergebnis der Belichtungsmessung von Hand, gezählt in
Blendenstufen: +1 ist das doppelte Licht. Nötig, wo das Motiv nicht durchschnittlich hell ist
(Schnee, Gegenlicht). Im Leitstand `belichtung_korrektur`. → [9.2](09-praxis-handy.md#92-was-die-kamera-app-hergibt)

**Belichtungszeit**, $t$. Dauer, in der jedes Pixel Licht sammelt. Bei Messaufnahmen höchstens
10 ms.
→ [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung), [Kapitel 4](04-zeit-verschluss-flimmern.md)

**Beugungsscheibchen** (Airy disk). Bild eines Punktes hinter einer kreisförmigen Öffnung, auch
bei fehlerfreiem Objektiv. Durchmesser bis zum ersten dunklen Ring $2{,}44 \lambda N$; hängt nur
von der Blendenzahl ab. → [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel)

**Bewegungsunschärfe.** Strich, zu dem ein bewegter Punkt während der Belichtung wird. In Pixeln
$f_\mathrm{px} v t/Z$: Brennweite in Pixeln mal Geschwindigkeit mal Belichtungszeit, geteilt durch
den Abstand. → [4.1](04-zeit-verschluss-flimmern.md#41-bewegungsunschärfe)

**Bilddauer.** Abstand von einem Bild zum nächsten, der Kehrwert der Bildrate: 33,3 ms bei
30 Bildern/s. Die Belichtungszeit kann nicht länger sein. → [4.3](04-zeit-verschluss-flimmern.md#43-belichtungszeit-bilddauer-bildrate)

**Bildprozessor** (ISP, image signal processor). Baustein im Handy, der aus den Sensorwerten das
fertige Bild rechnet: Farben ergänzen, Weißabgleich, Tonwertkurve, Rauschminderung, Schärfung.
→ [6.1](06-vom-sensor-zur-datei.md#61-die-kette)

**Bildrate.** Zahl der Bilder je Sekunde. An den Handys fest, aber nicht genau die Nennzahl:
29,995 statt 30 am Pixel 10. → [4.3](04-zeit-verschluss-flimmern.md#43-belichtungszeit-bilddauer-bildrate), [4.6](04-zeit-verschluss-flimmern.md#46-welche-bildrate)

**Bildweite**, $s'$. Abstand hinter der Linse, in dem das Bild eines Gegenstands scharf entsteht.
Für ferne Gegenstände gleich der Brennweite, für nahe etwas größer.
→ [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

**Bildwinkel**, $\alpha$. Winkel, den die Kamera sieht, $\alpha = 2\arctan(w/(2f))$. Folgt aus
dem Verhältnis von Sensorgröße zu Brennweite; angegeben für die Breite, die Höhe oder die
Diagonale. → [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel)

**Binning.** Siehe Pixel zusammenfassen.

**Blende, Blendenzahl**, $N$. Die Blende ist die Öffnung des Objektivs, die Blendenzahl das
Verhältnis von Brennweite zu Durchmesser der Öffnung, $N = f/A$, geschrieben „f/1,7“. Kleine Zahl
heißt große Öffnung. Die Lichtmenge je Sensorfläche geht mit $1/N^2$. Am Handy ist sie fest.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Blendenstufe** (stop, EV, Lichtwertstufe). Faktor 2 in der Lichtmenge, gleich wodurch: doppelte
Zeit, Blendenzahl durch $\sqrt{2}$ oder doppelt so viel Licht am Motiv. Auch als Maß für
Verhältnisse gebraucht: 10 Blendenstufen sind ein Faktor $2^{10} \approx 1000$.
→ [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung)

**Boost.** In Android `CONTROL_POST_RAW_SENSITIVITY_BOOST`: digitale Verstärkung nach den
Rohdaten. Gesamtempfindlichkeit = ISO × Boost / 100. → [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

**Brennpunkt, Brennweite**, $f$. Eine Sammellinse vereinigt achsparallele Strahlen im Brennpunkt;
sein Abstand von der Linse ist die Brennweite. Die Hauptkamera des Pixel 10 hat etwa 4,6 mm.
→ [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

**Brennweite in Pixeln**, $f_\mathrm{px}$. Brennweite geteilt durch den Pixelabstand; das, was
das Kalibrieren liefert. Als Maßstab gelesen: Ein Gegenstand der Größe $X$ im Abstand $Z$ ist
$f_\mathrm{px}\cdot X/Z$ Pixel groß. Genau genommen ist es die Bildweite in Pixeln, sie ändert
sich mit dem Fokus. → [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel),
[3.5](03-fokus-schaerfentiefe.md#35-ein-neuer-fokus-ändert-die-optik)

### C

**ChArUco-Blatt.** Kalibriermuster: ein Schachbrett mit kleinen Codes in den weißen Feldern. Die
Ecken des Schachbretts lassen sich genau finden, und die Codes sagen, welche Ecke welche ist, auch
wenn das Blatt zum Teil verdeckt ist oder aus dem Bild ragt. → [5.3](05-verzeichnung-kalibrierung.md#53-was-die-kalibrierung-rechnet)

### D

**Datenrate.** Zahl der Bits, die die Videodatei je Sekunde bekommt, im Projekt 10 oder
20 Mbit/s. Sie legt fest, wie stark die Verdichtung runden muss. → [6.9](06-vom-sensor-zur-datei.md#69-videoverdichtung)

**Demosaicing.** Ergänzen der zwei Farbwerte, die jedem Pixel hinter dem Bayer-Muster fehlen, aus
den Nachbarn. Zwei Drittel der Farbwerte eines Bildes sind so gerechnet. → [6.2](06-vom-sensor-zur-datei.md#62-farbe-aus-einem-sensor-das-bayer-muster)

**Dezibel** (dB). Logarithmisches Maß für ein Verhältnis; für den Rauschabstand
$20\log_{10}(\mathrm{SNR})$. 20 dB sind ein Faktor 10, 6 dB ein Faktor 2.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Digitale Verstärkung.** Multiplikation der schon gewandelten Zahlen. Vergrößert Signal und
Rauschen gleich, ändert den Rauschabstand nicht; dasselbe wie späteres Aufhellen.
→ [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

**Dioptrie** (dpt). Kehrwert einer Länge in Metern. Hier für den Abstand des Motivs: 1 m ist
1 dpt, 2 m sind 0,5 dpt, unendlich ist 0. In dieser Einheit gibt Android den Fokus an, und in ihr
sind Linsenweg, Unschärfe und Schärfebereich einfach.
→ [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

**Drittelregel.** Faustregel des Bildaufbaus: Das Wichtige liegt auf einer der Linien, die das
Bild waagerecht und senkrecht in Drittel teilen. Konvention, keine Physik. → [9.4](09-praxis-handy.md#94-bildaufbau-in-fünf-sätzen)

**Dunkelstrom.** Elektronen, die ohne Licht durch Wärme entstehen. Wächst mit Belichtungszeit und
Temperatur; bei Millisekunden ohne Belang. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Durchlaufzeit**, $T_r$ (rolling shutter skew). Zeit zwischen der Belichtung der ersten und der
letzten Zeile desselben Bildes. Eine Eigenschaft des Sensors, unabhängig von der Belichtungszeit;
an Handys 5 bis 33 ms. → [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter), [Versuch 4](10-versuche.md#versuch-4-flimmern-und-durchlaufzeit-kapitel-4)

**Dynamikumfang.** Verhältnis vom hellsten Signal, das ein Pixel fasst (Sättigung), zum
kleinsten, das sich vom Rauschen abhebt (Ausleserauschen). Der größte Helligkeitsunterschied, den
ein einzelnes Bild fassen kann, meist in Blendenstufen: am Handy etwa 10, an Vollformat 12 bis 14.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

### E

**Eintrittspupille.** Die Blendenöffnung, wie man sie von vorn durch das Objektiv sieht. Ihr
Durchmesser ist das $A$ in $N = f/A$. Siehe Öffnung.

**Elektron**, e⁻ (Photoelektron). Ladung, die ein Photon im Pixel freisetzt. Die Zahl der
Elektronen ist das eigentliche Signal des Sensors; alle Rauschangaben beziehen sich darauf.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Entzerrung.** Herausrechnen der Verzeichnung. Das Handy tut es von sich aus
(`DISTORTION_CORRECTION_MODE`); die Kalibrierung misst, was danach übrig ist. → [5.2](05-verzeichnung-kalibrierung.md#52-verzeichnung)

### F

**Farbtemperatur.** Kennzahl für die Farbe einer Lichtquelle, in Kelvin: die Temperatur eines
schwarzen Strahlers mit ähnlicher Farbe. Niedrig (2700 K) ist rötlich, hoch (6500 K) bläulich.
→ [6.4](06-vom-sensor-zur-datei.md#64-weißabgleich-und-farbtemperatur), [8.7](08-licht-setzen.md#87-lichtfarbe)

**Farbunterabtastung, 4:2:0.** Das Video speichert die Helligkeit für jedes Pixel, die Farbe nur
mit halber Auflösung in jeder Richtung. Aus 24 Bit je Pixel werden 12. → [6.9](06-vom-sensor-zur-datei.md#69-videoverdichtung)

**Farbwiedergabeindex**, $R_a$ (CRI). Zahl bis 100 dafür, wie treu eine Lampe Farben wiedergibt;
Mittel über acht Testfarben. Gesättigtes Rot ($R_9$) zählt nicht mit. → [8.7](08-licht-setzen.md#87-lichtfarbe)

**Flimmern.** Periodische Schwankung der Helligkeit einer Lampe, am Netz mit der doppelten
Netzfrequenz, in Europa 100 Hz. Das Auge sieht es nicht, eine kurze Belichtung schon. → [4.5](04-zeit-verschluss-flimmern.md#45-flimmern),
[8.3](08-licht-setzen.md#83-flimmern-prüfen)

**Fokus.** Der Abstand, auf den scharfgestellt ist, im Projekt in Dioptrien ($D_0$,
`fokus_dioptrien`). → [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

**Formatfaktor** (Cropfaktor). Diagonale des Kleinbildformats (43,3 mm) geteilt durch die
Diagonale des Sensors. Pixel 10: 5,4; Xiaomi 11T: 4,1. → [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel)

### G

**Gegenstandsweite**, $s$. Abstand des Motivs vor der Linse.
→ [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

**Global Shutter.** Verschluss, der das ganze Bild im selben Augenblick aufnimmt. Gegenstück zum
Rolling Shutter. → [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter)

**Graufilter** (Neutraldichtefilter, ND). Filter, das alle Farben gleich stark abschwächt. ND16
lässt ein Sechzehntel durch, das sind vier Blendenstufen. Am Handy der Ersatz für die fehlende
Blende, wenn es für lange Belichtung zu hell ist. → [7.3](07-handy-gegen-kamera.md#73-wo-das-handy-verliert)

### H

**H.264, HEVC.** Verfahren der Videoverdichtung. Der Agent schreibt H.264. → [6.9](06-vom-sensor-zur-datei.md#69-videoverdichtung)

**Halbschatten.** Übergang zwischen Licht und Kernschatten, in dem ein Teil der Lichtquelle
verdeckt ist. Seine Breite ist $D a/d$: Durchmesser der Quelle mal Abstand der Schattenfläche,
geteilt durch den Abstand der Quelle. → [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht)

**Hartes und weiches Licht.** Beschreibt die Schattenkante, nicht die Helligkeit. Weich ist das
Licht einer Quelle, die vom Motiv aus groß erscheint (Fenster, angestrahlte Decke, bedeckter
Himmel), hart das einer kleinen oder fernen (nackte Lampe, Sonne). → [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht)

**Hauptlicht.** Die Lichtquelle, die das Motiv vor allem beleuchtet; üblich 30 bis 45° neben der
Achse von der Kamera zum Motiv. → [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht), [9.6](09-praxis-handy.md#96-ein-erklärvideo-mit-den-mitteln-des-projekts)

**Hauptpunkt**, $(c_x, c_y)$. Stelle, an der die optische Achse den Sensor trifft, in Pixeln;
meist nahe der Bildmitte. Die optische Stabilisierung verschiebt ihn. → [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera), [5.5](05-verzeichnung-kalibrierung.md#55-wovon-die-optik-abhängt)

**Homographie.** Abbildung einer Ebene in das Bild, als 3 × 3-Matrix. Erster Schritt der
Kalibrierung: je Bild die Abbildung vom Blatt ins Bild. → [5.3](05-verzeichnung-kalibrierung.md#53-was-die-kalibrierung-rechnet)

**Hyperfokale Entfernung**, $H = f^2/(N c)$. Stellt man auf sie scharf, reicht die Schärfe von
$H/2$ bis unendlich. Ihr Kehrwert ist die halbe Breite des Schärfebereichs in Dioptrien. Trägt
dasselbe Zeichen wie die Belichtung in Kapitel 1.
→ [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung)

### I

**I-Bild, P-Bild, B-Bild.** Arten von Bildern in einem verdichteten Video. Ein I-Bild steht für
sich; P- und B-Bilder speichern nur, worin sie sich von anderen Bildern unterscheiden, und sind
viel kleiner. → [6.9](06-vom-sensor-zur-datei.md#69-videoverdichtung)

**Innere Parameter** (intrinsics), im Leitstand „Optik“. Brennweite in Pixeln ($f_x$, $f_y$) und
Hauptpunkt ($c_x$, $c_y$), dazu die Koeffizienten der Verzeichnung. Gehören zum Gerät und seiner
Einstellung (Objektiv, Auflösung, Fokus). → [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera), [5.5](05-verzeichnung-kalibrierung.md#55-wovon-die-optik-abhängt)

**ISO.** Zahl für die Empfindlichkeit der Kamera: Welche Belichtung auf dem Sensor ergibt ein
richtig helles Bild? Doppelte ISO heißt halbe Belichtung für dieselbe Helligkeit. Über der
niedrigsten ISO ist sie eine Verstärkung; sie bringt kein Licht und senkt das Rauschen nicht. Die
Norm kennt mehrere Messverfahren (Sättigung, SOS, REI), darum sind die Zahlen zweier Geräte nur
ungefähr vergleichbar. → [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

### K

**Kalibrierung.** Bestimmen der Rechenvorschrift zwischen Punkt im Raum und Pixel im Bild: wie
die Kamera abbildet (Optik) und wo sie steht (Lage). → [5.3](05-verzeichnung-kalibrierung.md#53-was-die-kalibrierung-rechnet), [5.6](05-verzeichnung-kalibrierung.md#56-lage-der-kameras)

**Kernschatten.** Teil des Schattens, in dem die Lichtquelle ganz verdeckt ist. → [8.4](08-licht-setzen.md#84-hartes-und-weiches-licht)

**Kleinbild, Vollformat.** Das Filmformat 36 × 24 mm, Diagonale 43,3 mm; Bezug für alle
Umrechnungen von Brennweiten. → [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel)

**Kontrastübertragung** (MTF, modulation transfer function). Anteil des Kontrasts, mit dem ein
Streifenmuster im Bild ankommt, abhängig von seiner Feinheit. Bei einem fehlerfreien Objektiv
fällt sie durch die Beugung bis zur Grenze $1/(\lambda N)$ auf null.
→ [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel)

### L

**Lage.** Siehe Äußere Parameter.

**Leuchtdichte**, $L$, in cd/m². Licht, das eine Fläche in eine Richtung abgibt; das, was Auge
und Kamera als Helligkeit der Fläche sehen. Für eine matte Fläche $L = \rho E/\pi$.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Lichtstrom**, $\Phi$, in Lumen (lm). Gesamtes Licht einer Quelle, mit der Empfindlichkeit des
Auges gewichtet. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron), [Kapitel 8](08-licht-setzen.md)

**Lichtwert** (EV, exposure value). $\log_2(N^2/t)$; fasst Blende und Zeit zu einer Zahl
zusammen. Eine Einheit ist eine Blendenstufe. → [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung)

**Lochkamera.** Rechenmodell der Kamera: Jeder Punkt wird längs der Geraden durch ein Loch auf
die Bildebene abgebildet, $u = f_x X/Z + c_x$. Siehe auch Zentralprojektion. → [5.1](05-verzeichnung-kalibrierung.md#51-die-lochkamera)

**Lux.** Einheit der Beleuchtungsstärke, siehe dort.

### M

**Mischlicht.** Licht aus Quellen verschiedener Farbtemperatur im selben Bild, etwa Fenster und
Glühlampe. Der Weißabgleich hat nur einen Satz Faktoren für das ganze Bild und kann es nicht
beheben. → [8.7](08-licht-setzen.md#87-lichtfarbe), [Versuch 9](10-versuche.md#versuch-9-mischlicht-kapitel-6-und-8)

**Mittelgrau.** Fläche mit 18 % Reflexion; Bezug der Belichtungsmessung und der ISO-Normen. Im
fertigen Bild der Wert 118 von 255. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron),
[1.3](01-licht-sensor-iso.md#13-was-iso-ist)

### O

**Öffnung**, $A$ (Eintrittspupille). Durchmesser, durch den das Objektiv Licht sammelt,
$A = f/N$. Pixel 10: 2,7 mm. Sie bestimmt, wie viel Licht die Kamera aus der Szene holt und wie
schnell die Unschärfe neben der Schärfeebene wächst; darum ist sie beim Vergleich von Kameras die
entscheidende Größe. → [2.3](02-brennweite-sensorgroesse.md#23-äquivalenz),
[3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln)

**Optik.** Im Leitstand: die inneren Parameter und die Verzeichnung einer Kamera. Siehe Innere
Parameter.

### P

**Phasendetektion** (PD). Autofokus, der das Licht aus zwei Hälften der Öffnung vergleicht.
Bei Fehlfokus sind die beiden Teilbilder gegeneinander verschoben; Richtung und Betrag der
Verschiebung sagen, wohin und wie weit zu stellen ist.
→ [3.7](03-fokus-schaerfentiefe.md#37-autofokus-in-einem-absatz)

**Photonenrauschen** (Schrotrauschen, shot noise). Schwankung der Zahl der gezählten Photonen
oder Elektronen, weil Licht in einzelnen Portionen eintrifft. Bei im Mittel $N$ Elektronen ist
sie $\sqrt{N}$. Steckt im Licht, nicht in der Kamera.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Pixel zusammenfassen** (Binning). Mehrere benachbarte Pixel zu einem verrechnen, an den
Hauptkameras 2 × 2 oder 3 × 3. Vier Pixel zusammen haben den doppelten Rauschabstand eines
einzelnen und die halbe Auflösung. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand),
[Kapitel 6](06-vom-sensor-zur-datei.md)

**Pixelabstand**, $p$ (pixel pitch). Abstand der Pixelmitten auf dem Sensor, an den Handys 0,7
bis 0,8 µm. → [2.2](02-brennweite-sensorgroesse.md#22-die-kameras-der-beiden-handys)

**Poisson-Verteilung.** Verteilung der Anzahl unabhängiger Ereignisse in einem festen Zeitraum.
Ihre Varianz ist gleich ihrem Mittelwert; daher $\sqrt{N}$ als Photonenrauschen.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

### Q

**Quad Bayer, Nona.** Sensoren mit 48, 50 oder 108 Megapixeln tragen Gruppen von vier oder neun
Pixeln unter demselben Farbfilter. Zusammengefasst ergibt jede Gruppe ein Pixel eines gewöhnlichen
Bayer-Musters; so entstehen die 12 Megapixel der Hauptkameras. → [6.3](06-vom-sensor-zur-datei.md#63-vier-oder-neun-pixel-für-eines)

**Quantenausbeute** (quantum efficiency). Anteil der Photonen, die im Pixel ein Elektron
freisetzen. Zusammen mit dem Farbfilter hier als 0,3 angenommen.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Quantisierung.** In der Videoverdichtung das Runden der Abweichungen zwischen Vorhersage und
Bild. Die Stelle, an der Information verloren geht. → [6.9](06-vom-sensor-zur-datei.md#69-videoverdichtung)

**Quantisierungsrauschen**, $\sigma_q$. Rundungsfehler des Wandlers beim Übergang auf ganze
Zahlen. Meist der kleinste Anteil. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

### R

**Rauschabstand** (Signal-Rausch-Verhältnis, SNR). Mittleres Signal geteilt durch die
Standardabweichung seiner Schwankung. 10 heißt: Die Werte schwanken um ein Zehntel ihres Mittels.
Bestenfalls die Wurzel aus der Zahl der Elektronen; die Norm nennt 10 „annehmbar“ und 40
„ausgezeichnet“. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Rauschminderung.** Mitteln benachbarter Pixel, im Video auch aufeinanderfolgender Bilder. Senkt
das Rauschen und verwischt feine Zeichnung. → [6.6](06-vom-sensor-zur-datei.md#66-rauschminderung-und-schärfung)

**Rayleigh-Kriterium.** Zwei Punkte gelten als gerade getrennt, wenn das Maximum des einen
Beugungsbilds im ersten Minimum des anderen liegt, also im Abstand $1{,}22 \lambda N$.
→ [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel)

**Rechenfotografie.** Aus mehreren Aufnahmen ein Bild rechnen. Siehe Serienverrechnung.

**Reflexionsgrad**, $\rho$. Anteil des auftreffenden Lichts, den eine Fläche zurückwirft.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**REI** (recommended exposure index). ISO-Angabe nach Wahl des Herstellers; in Android zulässig.
→ [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

**Rohdaten** (RAW, DNG). Sensorwerte vor Weißabgleich, Tonwertkurve, Rauschminderung und
Schärfung. → [6.8](06-vom-sensor-zur-datei.md#68-rohdaten)

**Rolling Shutter** (rollender Verschluss). Der Sensor belichtet und liest Zeile für Zeile
nacheinander; verschiedene Teile des Bildes stammen aus verschiedenen Augenblicken. Folgen:
Scherung bewegter Dinge und Streifen unter flimmerndem Licht. → [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter)

**Rückprojektionsfehler**, $e$. Abstand zwischen der Stelle, an der eine Ecke des Kalibrierblatts
im Bild gefunden wurde, und der Stelle, an die das Modell sie rechnet; als eine Zahl die Wurzel
aus dem Mittel der quadrierten Abstände (RMS), in Pixeln. Misst, wie gut das Modell zu den
Bildern passt, nicht, ob es stimmt. → [5.4](05-verzeichnung-kalibrierung.md#54-der-rückprojektionsfehler)

### S

**Sättigung** (Sättigungskapazität; englisch auch full well capacity). Größte Ladung, die ein
Pixel noch richtig wiedergibt, an Handysensoren um 5000 Elektronen. Darüber wird das Bild weiß
ohne Zeichnung. Die Norm trennt die Sättigungskapazität (begrenzt durch den größten Digitalwert)
von der etwas größeren Ladung, die das Pixel physikalisch fasst.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Schärfeebene.** Die Ebene vor der Kamera, deren Punkte genau auf dem Sensor scharf abgebildet
werden; ihr Abstand ist der Fokus. → [3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln)

**Schärfentiefe.** Bereich vor und hinter der Schärfeebene, in dem das Unschärfescheibchen unter
dem Zerstreuungskreis bleibt. In Dioptrien symmetrisch um den Fokus, $D_0 \pm 1/H$.
→ [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung)

**Schärfung.** Anheben der Unterschiede an Kanten, meist durch Unscharfmaskieren: Bild plus
verstärkter Unterschied zu einer weichgezeichneten Kopie. Macht Kanten steiler, mit hellen und
dunklen Säumen, und hebt das Rauschen wieder an. → [6.6](06-vom-sensor-zur-datei.md#66-rauschminderung-und-schärfung)

**Scherung** (skew). Schrägstellung bewegter Dinge durch den Rolling Shutter: Jede Zeile sieht
den Gegenstand etwas später und damit etwas weiter. Hängt an der Durchlaufzeit, nicht an der
Belichtungszeit. → [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter), [Versuch 5](10-versuche.md#versuch-5-bewegungsunschärfe-und-scherung-kapitel-4)

**Schwankung**, $m$ (percent flicker, modulation depth). Maß für das Flimmern einer Lampe: größte
minus kleinste Helligkeit, geteilt durch ihre Summe. 100 % heißt, die Lampe geht in jeder Periode
ganz aus. → [4.5](04-zeit-verschluss-flimmern.md#45-flimmern)

**Serienverrechnung** (burst, HDR+). Das Handy nimmt mehrere Bilder kurz nacheinander auf und
mittelt sie; das Rauschen sinkt mit der Wurzel aus ihrer Zahl. Geht nur, wo die Bilder
deckungsgleich sind. → [6.7](06-vom-sensor-zur-datei.md#67-rechenfotografie), [Versuch 8](10-versuche.md#versuch-8-was-die-serienverrechnung-kann-kapitel-6)

**SOS** (standard output sensitivity). ISO-Angabe, gemessen am fertigen Bild: die Belichtung, bei
der Mittelgrau den Wert 118 von 255 bekommt. → [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

**Sperren.** Eine Automatik (Belichtung, Fokus, Weißabgleich) misst einmal und behält den Wert.
Im Video nötig, damit Helligkeit, Schärfe und Farbe nicht pumpen; der Agent sperrt alle drei.
→ [9.5](09-praxis-handy.md#95-video)

**sRGB.** Die übliche Kodierung von Bildwerten. Der Zahlenwert wächst nicht proportional zur
Lichtmenge, sondern etwa mit der Potenz 1/2,2; halbe Lichtmenge ist nicht halber Zahlenwert.
→ [1.3](01-licht-sensor-iso.md#13-was-iso-ist), [Kapitel 6](06-vom-sensor-zur-datei.md)

**Stabilisierung.** Ausgleich des Zitterns der Hand. Optisch (OIS): eine Linse oder der Sensor
wird quer zur Achse verschoben. Elektronisch (EIS): ein Ausschnitt des Sensorbilds wandert von
Bild zu Bild. Beide verschieben den Hauptpunkt in jedem Bild und sind bei Messaufnahmen aus.
→ [5.5](05-verzeichnung-kalibrierung.md#55-wovon-die-optik-abhängt)

**Standardabweichung, Varianz.** Maß für die Streuung von Werten um ihren Mittelwert; die Varianz
ist ihr Quadrat. Unabhängige Rauschquellen addieren sich in den Varianzen.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Streifen** (banding). Helle und dunkle Bänder quer zur Ausleserichtung, wenn ein Rolling
Shutter unter flimmerndem Licht kurz belichtet. Sie verschwinden, wenn die Belichtungszeit ein
Vielfaches der Flimmerperiode (10 ms) ist. → [4.5](04-zeit-verschluss-flimmern.md#45-flimmern), [Versuch 4](10-versuche.md#versuch-4-flimmern-und-durchlaufzeit-kapitel-4)

### T

**Tonwertkurve.** Vorschrift, welcher Zahlenwert in der Datei zu welcher Lichtmenge gehört. Sie
ist gekrümmt und gibt den dunklen Tönen mehr Stufen; Mittelgrau (18 %) landet bei 118 von 255.
→ [6.5](06-vom-sensor-zur-datei.md#65-tonwertkurve)

### U

**Unschärfescheibchen**, $b$. Scheibe, als die ein Punkt außerhalb der Schärfeebene auf dem Sensor
erscheint. In Pixeln $f_\mathrm{px}\cdot A\cdot\lvert D - D_0\rvert$.
→ [3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln)

### V

**Verdichtung** (Kompression). Verkleinern der Videodaten: Farbe gröber speichern, Blöcke aus
Nachbarn und aus anderen Bildern vorhersagen, die Abweichung runden. 1080p30 bei 10 Mbit/s ist
rund ein Fünfundsiebzigstel der unverdichteten Menge. → [6.9](06-vom-sensor-zur-datei.md#69-videoverdichtung)

**Verschlusswinkel, 180°-Regel.** Anteil der Bilddauer, in dem belichtet wird, als Winkel:
360° mal Belichtungszeit durch Bilddauer. 180°, die halbe Bilddauer, gilt im Film als normal,
weil Bewegung dann flüssig wirkt. → [4.2](04-zeit-verschluss-flimmern.md#42-die-180-regel)

**Verstärkung**, $K$ (gain). Digitalwerte je Elektron. Sie vergrößert Signal und Rauschen gleich
und kürzt sich aus dem Rauschabstand heraus. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Verzeichnung.** Abbildungsfehler, der gerade Linien zum Bildrand hin biegt; die Punkte sind
scharf, aber an der falschen Stelle. Radial ($k_1$, $k_2$): Verschiebung längs der Linie zur
Bildmitte, tonnen- oder kissenförmig. Tangential ($p_1$, $p_2$): durch versetzte oder verkippte
Linsen. → [5.2](05-verzeichnung-kalibrierung.md#52-verzeichnung)

**Vorschaltgerät.** Elektronik im Sockel oder in der Leuchte, die die Lampe aus dem Netz
versorgt. Von ihr hängt ab, ob und wie stark die Lampe flimmert. → [4.5](04-zeit-verschluss-flimmern.md#45-flimmern), [8.3](08-licht-setzen.md#83-flimmern-prüfen)

### W

**Weißabgleich.** Multiplikation der Farbkanäle mit Faktoren, sodass neutrale Flächen unter dem
vorhandenen Licht neutral erscheinen. → [6.4](06-vom-sensor-zur-datei.md#64-weißabgleich-und-farbtemperatur)

### Z

**Zeilenverzug.** Zeitlicher Abstand zweier benachbarter Zeilen beim Rolling Shutter:
Durchlaufzeit geteilt durch die Zahl der Zeilen. → [4.4](04-zeit-verschluss-flimmern.md#44-rolling-shutter)

**Zentralprojektion** (Lochkamera-Modell). Jeder Punkt der Szene wird längs der Geraden durch die
Mitte des Objektivs auf den Sensor abgebildet; die Bildgröße ist proportional zum Kehrwert des
Abstands. → [2.7](02-brennweite-sensorgroesse.md#27-perspektive-ist-standort),
[Kapitel 5](05-verzeichnung-kalibrierung.md)

**Zerstreuungskreis**, $c$ (circle of confusion). Das größte Unschärfescheibchen, das noch als
scharf gilt. In der Fotografie üblich 1/1500 der Bilddiagonale; hier 2 Pixel im Video 1080p.
→ [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung)

**Zoll-Typ.** Größenangabe von Sensoren wie „Typ 1/2 Zoll“. Kein Maß des Sensors; ein Zoll steht
für etwa 16 mm Diagonale. → [2.2](02-brennweite-sensorgroesse.md#22-die-kameras-der-beiden-handys)

**Zoom.** Am Handy zweierlei: Wechsel auf ein anderes Objektiv (anderer Sensor, andere Optik)
oder Ausschnitt aus dem Sensorbild, der hochgerechnet wird (Digitalzoom).
→ [2.6](02-brennweite-sensorgroesse.md#26-zoom)
