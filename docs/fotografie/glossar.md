# Glossar zu den Kapiteln 1 bis 3

[Übersicht](README.md) · [1 Licht, Sensor, ISO](01-licht-sensor-iso.md) · [2 Brennweite und Sensorgröße](02-brennweite-sensorgroesse.md) · [3 Fokus und Schärfentiefe](03-fokus-schaerfentiefe.md)

Begriffe und Formelzeichen der ersten drei Kapitel, kurz erklärt, mit dem Abschnitt, in dem sie
hergeleitet werden. Die Belege stehen dort; hier steht nichts, was nicht auch im Kapitel steht.
Englische Bezeichnungen in Klammern, weil Datenblätter und die Android-Doku sie verwenden.

## Formelzeichen

| Zeichen | Bedeutung | Einheit | Abschnitt |
|---|---|---|---|
| $A$ | Durchmesser der Öffnung, $A = f/N$ | mm | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron), [3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln) |
| $\alpha$ | Bildwinkel | Grad | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |
| $b$, $b_\mathrm{px}$ | Durchmesser des Unschärfescheibchens | mm, Pixel | [3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln) |
| $c$ | Zerstreuungskreis, das zulässige Scheibchen | mm oder Pixel | [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung) |
| $C$ | Messkonstante der Lichtmessung, hier 250 | | [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung) |
| $d$ | Durchmesser des Beugungsscheibchens | µm | [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel) |
| $D$, $D_0$ | Abstand in Dioptrien, $D = 1/s$; $D_0$ ist der Fokus | 1/m (dpt) | [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien) |
| $E$ | Beleuchtungsstärke am Motiv | lx | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $f$ | Brennweite | mm | [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien) |
| $f_\mathrm{px}$ | Brennweite in Pixeln, $f/p$ | Pixel | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |
| $H$ in Kapitel 1 | Belichtung auf dem Sensor | lx·s | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $H$ in Kapitel 3 | hyperfokale Entfernung | m | [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung) |
| $K$ | Verstärkung der Kamera | Digitalwerte je Elektron | [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand) |
| $L$ | Leuchtdichte des Motivs | cd/m² | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $\lambda$ | Wellenlänge des Lichts | nm | [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel) |
| $\mu_e$ | mittlere Zahl der Elektronen eines Pixels | e⁻ | [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand) |
| $N$ | Blendenzahl, $N = f/A$ (im Abschnitt zum Rauschen auch die Zahl der Elektronen) | | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $p$ | Pixelabstand | µm | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |
| $\Phi$ | Lichtstrom | lm | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $q$ | Verluste im Objektiv, 0,65 | | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $\rho$ | Reflexionsgrad des Motivs | | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $s$, $s'$ | Gegenstandsweite, Bildweite; $s_0'$ ist die Bildweite zur Schärfeebene | m, mm | [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien) |
| $S$ | ISO-Empfindlichkeit | | [1.3](01-licht-sensor-iso.md#13-was-iso-ist) |
| $\sigma_d$, $\sigma_q$ | Ausleserauschen, Quantisierungsrauschen | e⁻, Digitalwerte | [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand) |
| $t$ | Belichtungszeit | s | [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron) |
| $w$ | Breite des Sensors | mm | [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel) |

## Begriffe

### A

**Abbildungsgleichung.** Zusammenhang von Gegenstandsweite, Bildweite und Brennweite an der
dünnen Linse: $1/s + 1/s' = 1/f$. Sagt, in welchem Abstand hinter dem Objektiv das Bild scharf
ist. → [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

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

**Ausleserauschen** (read noise), $\sigma_d$. Rauschen der Schaltung, die das Pixel ausliest und
verstärkt. Es ist auch ohne Licht da und hängt nicht von der Lichtmenge ab. An Handysensoren 1 bis
4 Elektronen. Es bestimmt das Bild nur bei sehr wenig Licht.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Autofokus.** Selbsttätiges Scharfstellen, an den Handys über Phasendetektion (siehe dort). Im
Projekt läuft er einmal und wird dann gesperrt. → [3.7](03-fokus-schaerfentiefe.md#37-autofokus-in-einem-absatz)

### B

**Beleuchtungsstärke**, $E$, in Lux (lx = lm/m²). Licht, das auf eine Fläche fällt, je Fläche.
Die Größe, die ein Luxmeter am Motiv misst. Wohnzimmer 50 lx, Büro 500 lx, bedeckter Himmel
1000 lx. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Belichtung**, $H$, in Lux-Sekunden. Lichtmenge je Fläche auf dem Sensor: Beleuchtungsstärke auf
dem Sensor mal Belichtungszeit. Nicht dasselbe wie die Helligkeit des fertigen Bildes; die hängt
zusätzlich an der ISO. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Belichtungsgleichung.** $N^2/t = E S/C$: Verbindet Blendenzahl und Zeit (was die Kamera
einstellt) mit Licht und ISO (was Szene und Sensor vorgeben).
→ [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung)

**Belichtungszeit**, $t$. Dauer, in der jedes Pixel Licht sammelt. Bei Messaufnahmen höchstens
10 ms.
→ [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung), [Kapitel 4](04-zeit-verschluss-flimmern.md)

**Beugungsscheibchen** (Airy disk). Bild eines Punktes hinter einer kreisförmigen Öffnung, auch
bei fehlerfreiem Objektiv. Durchmesser bis zum ersten dunklen Ring $2{,}44 \lambda N$; hängt nur
von der Blendenzahl ab. → [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel)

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

### D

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

**Dunkelstrom.** Elektronen, die ohne Licht durch Wärme entstehen. Wächst mit Belichtungszeit und
Temperatur; bei Millisekunden ohne Belang. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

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

### F

**Fokus.** Der Abstand, auf den scharfgestellt ist, im Projekt in Dioptrien ($D_0$,
`fokus_dioptrien`). → [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

**Formatfaktor** (Cropfaktor). Diagonale des Kleinbildformats (43,3 mm) geteilt durch die
Diagonale des Sensors. Pixel 10: 5,4; Xiaomi 11T: 4,1. → [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel)

### G

**Gegenstandsweite**, $s$. Abstand des Motivs vor der Linse.
→ [3.1](03-fokus-schaerfentiefe.md#31-abbildung-durch-eine-linse-und-warum-dioptrien)

### H

**Hyperfokale Entfernung**, $H = f^2/(N c)$. Stellt man auf sie scharf, reicht die Schärfe von
$H/2$ bis unendlich. Ihr Kehrwert ist die halbe Breite des Schärfebereichs in Dioptrien. Trägt
dasselbe Zeichen wie die Belichtung in Kapitel 1.
→ [3.3](03-fokus-schaerfentiefe.md#33-schärfentiefe-und-hyperfokale-entfernung)

### I

**ISO.** Zahl für die Empfindlichkeit der Kamera: Welche Belichtung auf dem Sensor ergibt ein
richtig helles Bild? Doppelte ISO heißt halbe Belichtung für dieselbe Helligkeit. Über der
niedrigsten ISO ist sie eine Verstärkung; sie bringt kein Licht und senkt das Rauschen nicht. Die
Norm kennt mehrere Messverfahren (Sättigung, SOS, REI), darum sind die Zahlen zweier Geräte nur
ungefähr vergleichbar. → [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

### K

**Kleinbild, Vollformat.** Das Filmformat 36 × 24 mm, Diagonale 43,3 mm; Bezug für alle
Umrechnungen von Brennweiten. → [2.1](02-brennweite-sensorgroesse.md#21-bildwinkel)

**Kontrastübertragung** (MTF, modulation transfer function). Anteil des Kontrasts, mit dem ein
Streifenmuster im Bild ankommt, abhängig von seiner Feinheit. Bei einem fehlerfreien Objektiv
fällt sie durch die Beugung bis zur Grenze $1/(\lambda N)$ auf null.
→ [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel)

### L

**Leuchtdichte**, $L$, in cd/m². Licht, das eine Fläche in eine Richtung abgibt; das, was Auge
und Kamera als Helligkeit der Fläche sehen. Für eine matte Fläche $L = \rho E/\pi$.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Lichtstrom**, $\Phi$, in Lumen (lm). Gesamtes Licht einer Quelle, mit der Empfindlichkeit des
Auges gewichtet. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron), [Kapitel 8](08-licht-setzen.md)

**Lichtwert** (EV, exposure value). $\log_2(N^2/t)$; fasst Blende und Zeit zu einer Zahl
zusammen. Eine Einheit ist eine Blendenstufe. → [1.4](01-licht-sensor-iso.md#14-belichtung-als-gleichung)

**Lux.** Einheit der Beleuchtungsstärke, siehe dort.

### M

**Mittelgrau.** Fläche mit 18 % Reflexion; Bezug der Belichtungsmessung und der ISO-Normen. Im
fertigen Bild der Wert 118 von 255. → [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron),
[1.3](01-licht-sensor-iso.md#13-was-iso-ist)

### O

**Öffnung**, $A$ (Eintrittspupille). Durchmesser, durch den das Objektiv Licht sammelt,
$A = f/N$. Pixel 10: 2,7 mm. Sie bestimmt, wie viel Licht die Kamera aus der Szene holt und wie
schnell die Unschärfe neben der Schärfeebene wächst; darum ist sie beim Vergleich von Kameras die
entscheidende Größe. → [2.3](02-brennweite-sensorgroesse.md#23-äquivalenz),
[3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln)

### P

**Phasendetektion** (PD). Autofokus, der das Licht aus zwei Hälften der Öffnung vergleicht.
Bei Fehlfokus sind die beiden Teilbilder gegeneinander verschoben; Richtung und Betrag der
Verschiebung sagen, wohin und wie weit zu stellen ist.
→ [3.7](03-fokus-schaerfentiefe.md#37-autofokus-in-einem-absatz)

**Photonenrauschen** (Schrotrauschen, shot noise). Schwankung der Zahl der gezählten Photonen
oder Elektronen, weil Licht in einzelnen Portionen eintrifft. Bei im Mittel $N$ Elektronen ist
sie $\sqrt{N}$. Steckt im Licht, nicht in der Kamera.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Pixelabstand**, $p$ (pixel pitch). Abstand der Pixelmitten auf dem Sensor, an den Handys 0,7
bis 0,8 µm. → [2.2](02-brennweite-sensorgroesse.md#22-die-kameras-der-beiden-handys)

**Pixel zusammenfassen** (Binning). Mehrere benachbarte Pixel zu einem verrechnen, an den
Hauptkameras 2 × 2 oder 3 × 3. Vier Pixel zusammen haben den doppelten Rauschabstand eines
einzelnen und die halbe Auflösung. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand),
[Kapitel 6](06-vom-sensor-zur-datei.md)

**Poisson-Verteilung.** Verteilung der Anzahl unabhängiger Ereignisse in einem festen Zeitraum.
Ihre Varianz ist gleich ihrem Mittelwert; daher $\sqrt{N}$ als Photonenrauschen.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

### Q

**Quantenausbeute** (quantum efficiency). Anteil der Photonen, die im Pixel ein Elektron
freisetzen. Zusammen mit dem Farbfilter hier als 0,3 angenommen.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**Quantisierungsrauschen**, $\sigma_q$. Rundungsfehler des Wandlers beim Übergang auf ganze
Zahlen. Meist der kleinste Anteil. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

### R

**Rauschabstand** (Signal-Rausch-Verhältnis, SNR). Mittleres Signal geteilt durch die
Standardabweichung seiner Schwankung. 10 heißt: Die Werte schwanken um ein Zehntel ihres Mittels.
Bestenfalls die Wurzel aus der Zahl der Elektronen; die Norm nennt 10 „annehmbar“ und 40
„ausgezeichnet“. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

**Rayleigh-Kriterium.** Zwei Punkte gelten als gerade getrennt, wenn das Maximum des einen
Beugungsbilds im ersten Minimum des anderen liegt, also im Abstand $1{,}22 \lambda N$.
→ [2.4](02-brennweite-sensorgroesse.md#24-beugung-die-grenze-der-kleinen-pixel)

**Reflexionsgrad**, $\rho$. Anteil des auftreffenden Lichts, den eine Fläche zurückwirft.
→ [1.1](01-licht-sensor-iso.md#11-vom-licht-zum-elektron)

**REI** (recommended exposure index). ISO-Angabe nach Wahl des Herstellers; in Android zulässig.
→ [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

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

**SOS** (standard output sensitivity). ISO-Angabe, gemessen am fertigen Bild: die Belichtung, bei
der Mittelgrau den Wert 118 von 255 bekommt. → [1.3](01-licht-sensor-iso.md#13-was-iso-ist)

**sRGB.** Die übliche Kodierung von Bildwerten. Der Zahlenwert wächst nicht proportional zur
Lichtmenge, sondern etwa mit der Potenz 1/2,2; halbe Lichtmenge ist nicht halber Zahlenwert.
→ [1.3](01-licht-sensor-iso.md#13-was-iso-ist), [Kapitel 6](06-vom-sensor-zur-datei.md)

**Standardabweichung, Varianz.** Maß für die Streuung von Werten um ihren Mittelwert; die Varianz
ist ihr Quadrat. Unabhängige Rauschquellen addieren sich in den Varianzen.
→ [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

### U

**Unschärfescheibchen**, $b$. Scheibe, als die ein Punkt außerhalb der Schärfeebene auf dem Sensor
erscheint. In Pixeln $f_\mathrm{px}\cdot A\cdot\lvert D - D_0\rvert$.
→ [3.2](03-fokus-schaerfentiefe.md#32-unschärfe-in-pixeln)

### V

**Verstärkung**, $K$ (gain). Digitalwerte je Elektron. Sie vergrößert Signal und Rauschen gleich
und kürzt sich aus dem Rauschabstand heraus. → [1.2](01-licht-sensor-iso.md#12-rauschen-und-rauschabstand)

### Z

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
