# 2 Brennweite, Sensorgröße, Äquivalenz

[← Licht, Sensor, ISO](01-licht-sensor-iso.md) · [Übersicht](README.md) · [Glossar](glossar.md) · [Fokus und Schärfentiefe →](03-fokus-schaerfentiefe.md)

**Kurz:**

- Die Brennweite allein sagt nichts über den Bildausschnitt; erst mit der Sensorgröße wird ein
  Bildwinkel daraus. Darum die Angabe „auf Kleinbild umgerechnet“.
- Wer Kameras verschiedener Größe vergleicht, multipliziert Brennweite **und** Blendenzahl mit dem
  Formatfaktor. Die Hauptkamera des Pixel 10 (f/1,7) verhält sich in Schärfentiefe und gesamter
  Lichtmenge wie ein Kleinbildobjektiv mit 25 mm und f/9.
- Was zählt, ist der Durchmesser der Öffnung in Millimetern: 2,7 mm am Pixel 10 gegen 15 mm an
  einem Kleinbildobjektiv mit 25 mm und f/1,7.
- Die Pixel der Handys sind kleiner als das Beugungsscheibchen. Mehr Megapixel bringen dort nur
  noch wenig Detail, und das mit schwachem Kontrast.
- Das Video nutzt einen kleineren Bildwinkel als das Foto: 73° statt 82° am Pixel 10.

## 2.1 Bildwinkel

![Bildwinkel aus Sensorbreite und Brennweite: großer Sensor, halber Sensor, halber Sensor mit halber Brennweite](bilder/bildwinkel.svg)

Was die Kamera sieht, legen zwei Strahlen fest: die von den beiden Rändern des Sensors durch die
Mitte des Objektivs. Ein Strahl durch die Mitte einer Linse geht gerade weiter
([Kapitel 3](03-fokus-schaerfentiefe.md)), also setzt sich der Winkel, unter dem der Sensor vom
Objektiv aus erscheint, nach vorn in die Szene fort. Für ferne Motive steht der Sensor im Abstand
der Brennweite $f$ hinter dem Objektiv. Mit der Sensorbreite $w$ ist dann
$\tan(\alpha/2) = (w/2)/f$, also

$$\alpha = 2\arctan\frac{w}{2f}$$

[19]. Das Bild zeigt die drei Fälle, auf die es ankommt. Links: ein Sensor, eine Brennweite, ein
Winkel. Mitte: Derselbe Aufbau mit halb so breitem Sensor sieht nur noch einen Ausschnitt; so
wirkt ein kleinerer Sensor hinter demselben Objektiv, und so wirkt Digitalzoom (2.6). Rechts:
Halbiert man mit dem Sensor auch die Brennweite, ist der Winkel wieder der alte. Auf das
Verhältnis $w/f$ kommt es an, nicht auf die Brennweite allein. Ein Handy mit 4,6 mm Brennweite
ist deshalb ein Weitwinkel, während 4,6 mm an einer Kleinbildkamera ein extremes Fischauge wären.

**Brennweite in Pixeln.** Teilt man Zähler und Nenner durch den Pixelabstand $p$, steht dort die
Breite in Pixeln und die Brennweite in Pixeln, $f_\mathrm{px} = f/p$. Das ist die Größe, die das
Kalibrieren liefert ([Kapitel 5](05-verzeichnung-kalibrierung.md)); ein Punkt, der um den Winkel
$\theta$ neben der Achse liegt, landet $f_\mathrm{px}\tan\theta$ Pixel neben der Bildmitte. Am
einfachsten liest man sie als Maßstab: Ein Gegenstand der Größe $X$ im Abstand $Z$ ist im Bild
$f_\mathrm{px}\cdot X/Z$ Pixel groß. Am Pixel 10 im Video 1080p ($f_\mathrm{px}$ = 1498, siehe 2.5)
sind das 15 Pixel je Zentimeter in 1 m Abstand und 5 Pixel je Zentimeter in 3 m (*eigene
Rechnung*).

**Formatfaktor.** Weil Sensoren verschieden groß sind, rechnet man Brennweiten auf das
Kleinbildformat um (36 × 24 mm, Diagonale 43,3 mm): Der **Formatfaktor** (Cropfaktor) ist das
Verhältnis der Diagonalen, die äquivalente Brennweite das Produkt aus Faktor und wahrer Brennweite
[1][2]. Für das Pixel 10: 43,3 mm / 8,0 mm = 5,4, und 4,6 mm · 5,4 = 25 mm. „25 mm“ im Datenblatt
heißt also: derselbe Bildwinkel wie ein 25-mm-Objektiv an einer Kleinbildkamera.

## 2.2 Die Kameras der beiden Handys

**Sensorgrößen in Zoll.** Die Angabe „Typ 1/2 Zoll“ ist kein Maß des Sensors. Sie stammt von
Bildaufnahmeröhren und meint den Außendurchmesser des Glaskolbens; die nutzbare Diagonale war etwa
zwei Drittel davon. Für einen Sensor vom Typ 1 Zoll gelten 16 mm Diagonale [3][4]. Die
Tabellenwerte sind Nenngrößen: Typ 1/2″ steht für 8,0 mm Diagonale (6,4 × 4,8 mm), Typ 1/3,2″
aber für 5,68 mm, dort wird mit rund 18 mm je Zoll gerechnet [3]. Echte Maße der hier verbauten
Sensoren hat keine Quelle genannt; alle Millimeter unten sind Nenngrößen.

![Sensorformate im selben Maßstab](bilder/sensorgroessen.svg)

**Google Pixel 10** (Basismodell, 2025):

| Kamera | Sensor | Auflösung | Blende | Kleinbild-Brennweite, Bildwinkel | Stabilisierung | Autofokus |
|---|---|---|---|---|---|---|
| Hauptkamera | Typ 1/2″; Pixel 0,8 µm | 48 MP, ausgegeben werden 12 MP | f/1,70 | 25 mm, 82° | optisch und elektronisch | Quad PD, dazu Laser |
| Weitwinkel | Typ 1/3,1″; Pixel 1,12 µm | 13 MP | f/2,2 | 13 mm, 120° | keine optische | Quad PD |
| Tele 5× | Typ 1/3,2″; Pixel 1,22 µm | 10,8 MP | f/3,1 | 104 mm, 23° | optisch | Dual PD |
| vorn | Typ 1/3,1″; Pixel 1,22 µm | 10,5 MP | f/2,2 | 20 mm, 95° | keine | Dual PD |

Format, Auflösung, Blende, Bildwinkel, Stabilisierung und Autofokus von Google [5][6].
Pixelabstand und Kleinbild-Brennweite nur aus dem Test von Notebookcheck [7], Google nennt sie
nicht. Dass die Hauptkamera nur zusammengefasste 12 MP ausgibt: DPReview [8]. Welche Sensoren
verbaut sind, hat Google nicht gesagt; vor dem Verkaufsstart wurde für die Hauptkamera der Samsung
ISOCELL GN8 genannt (50 MP, Typ 1/1,95″), was zu Googles Angaben nicht genau passt [9].

**Xiaomi 11T** (Modellnummer 21081111RG; die Zuordnung steht in Googles Liste der unterstützten
Geräte [10]):

| Kamera | Sensor | Auflösung | Blende | Kleinbild-Brennweite, Bildwinkel | Stabilisierung | Autofokus |
|---|---|---|---|---|---|---|
| Hauptkamera | Samsung ISOCELL HM2, Typ 1/1,52″; Pixel 0,7 µm | 108 MP, neun zu einem: 12 MP mit 2,1 µm | f/1,75 | 26 mm | keine optische | Phasendetektion |
| Weitwinkel | Sony IMX355; Typ 1/4″ oder 1/2,8″ (Quellen widersprechen sich) | 8 MP | f/2,2 | 16 mm, 120° | keine | Fixfokus |
| Telemakro | Samsung S5K5E9, Typ 1/5″ | 5 MP | f/2,4 | 50 mm | keine | 3 bis 7 cm |
| vorn | OmniVision OV16A1, Typ 1/3,06″ | 16 MP | f/2,45 | 24 mm | keine | Fixfokus |

Auflösung, Blende, zusammengefasste Pixelgröße und Bildwinkel von Xiaomi [11]. Sensornamen,
Formate, Pixelabstand und die Kleinbild-Brennweiten aus Wikipedia [12], dort ohne Beleg für die
Brennweiten; Format der Hauptkamera auch bei DXOMARK [13].

**Was sich daraus rechnen lässt** (*eigene Rechnung* aus Nenngröße und Kleinbild-Brennweite,
`bilder/zeichnen.py`; die wahre Brennweite nennt kein Hersteller):

| Hauptkamera | Diagonale | Formatfaktor | wahre Brennweite | Öffnung $f/N$ |
|---|---|---|---|---|
| Pixel 10 | 8,0 mm | 5,4 | 4,6 mm | 2,7 mm |
| Xiaomi 11T | 10,5 mm | 4,1 | 6,3 mm | 3,6 mm |

Android könnte die wahren Werte liefern: `LENS_INFO_AVAILABLE_FOCAL_LENGTHS` nennt die Brennweite
in Millimetern und `SENSOR_INFO_PHYSICAL_SIZE` die Maße der Pixelfläche [14]. Die App liest beide
bisher nicht aus ([Kapitel 10](10-versuche.md), Versuch 2).

## 2.3 Äquivalenz

Zwei Kameras verschiedener Größe machen dasselbe Bild (gleicher Standort, gleicher Ausschnitt,
gleiche Schärfentiefe, gleiche Belichtungszeit), wenn Bildwinkel und **Durchmesser der Öffnung**
gleich sind [2]. Daraus folgt die Rechenregel [1]:

- äquivalente Brennweite = Formatfaktor × Brennweite,
- äquivalente Blendenzahl = Formatfaktor × Blendenzahl.

![Pixel 10, Kleinbild mit 25 mm und f/9,2 und Kleinbild mit 25 mm und f/1,7 im selben Maßstab](bilder/aequivalenz.svg)

Das Bild zeigt drei Kameras mit demselben Bildwinkel im selben Maßstab. Die grauen Linien vom
Objektiv zu den Sensorrändern haben überall dieselbe Neigung, das ist der gleiche Bildwinkel. Blau
ist der Lichtkegel, der von der Öffnung auf einen Bildpunkt zuläuft.

**Warum die Öffnung zählt.** Jeder Punkt der Szene strahlt in alle Richtungen. Die Kamera fängt
davon den Teil, der ihre Öffnung trifft, und der hängt bei gleichem Standort nur an der Fläche der
Öffnung. Bei gleichem Bildwinkel sind es dieselben Punkte der Szene. Zwei Kameras mit gleicher
Öffnung sammeln in derselben Zeit also gleich viel Licht aus derselben Szene, wie groß der Sensor
dahinter auch ist (*eigene Herleitung*; die Aussage steht bei [2]). Links und in der Mitte ist die
Öffnung dieselbe, 2,7 mm. Die mittlere Kamera verteilt dieses Licht nur auf eine 29-mal so große
Fläche, deshalb ist ihr Kegel so schlank und ihre Blendenzahl so groß.

**Woher die zweite Zeile der Regel kommt.** Bei gleichem Bildwinkel ist die Brennweite der
großen Kamera um den Formatfaktor länger. Soll die Öffnung $A = f/N$ gleich bleiben, muss $N$ um
denselben Faktor wachsen: 1,7 · 5,4 = 9,2.

Die zweite Zeile wird oft unterschlagen. Sie gilt für die Schärfentiefe
([Kapitel 3](03-fokus-schaerfentiefe.md): Die Unschärfe wächst mit der Öffnung) und für die
**gesamte** Lichtmenge auf dem Sensor. Die Lichtmenge **je Fläche**, also die Belichtung im Sinn
von [Kapitel 1](01-licht-sensor-iso.md), hängt weiter an der wahren Blendenzahl: f/1,7 belichtet
am Handy so hell wie f/1,7 an der großen Kamera, bei gleicher ISO und Zeit. Das ist der Vergleich
zwischen links und rechts im Bild: gleicher Kegel, gleiche Helligkeit je Fläche. Nur ist die
Fläche des Handysensors kleiner, und damit die Zahl der Photonen im ganzen Bild. Der Faktor ist
das Quadrat des Formatfaktors, 5,4² = 29, in Blendenstufen $\log_2 29 = 4{,}9$.

| Hauptkamera | wie Kleinbild mit | Lichtmenge gegenüber Kleinbild bei gleicher Blendenzahl |
|---|---|---|
| Pixel 10, f/1,70 | 25 mm, f/9,2 | 1/29, das sind 4,9 Blendenstufen weniger |
| Xiaomi 11T, f/1,75 | 26 mm, f/7,2 | 1/17, das sind 4,1 Blendenstufen weniger |

*Eigene Rechnung.* Gleiches Rauschen bei gleich guten Sensoren hat, wer gleich viel Licht im
ganzen Bild sammelt, unabhängig von der Pixelgröße [2]. Der Grund steht in Kapitel 1: Der
Rauschabstand ist die Wurzel aus der Zahl der Elektronen, und betrachtet man zwei Bilder gleich
groß, zählt die Zahl der Elektronen je Bildausschnitt, nicht je Pixel. Als Faustregel folgt
daraus eine „äquivalente ISO“: ISO 100 am Pixel 10 rauscht im ganzen Bild etwa wie ISO 2900 an
einer Kleinbildkamera, beide mit f/1,7 und gleicher Zeit (*eigene Rechnung* aus der Regel, 100
mal 29). Das Pixel 10 bräuchte für gleiches Rauschen die 29-fache Belichtungszeit einer
Kleinbildkamera mit f/1,7 oder ebenso viele gemittelte Bilder. Der zweite
Weg ist der, den die Handys gehen ([Kapitel 6](06-vom-sensor-zur-datei.md)). Delbracio u. a. fassen
es so: Die kleine Öffnung begrenze das gesammelte Licht um zwei Größenordnungen gegenüber einer
typischen Spiegelreflexkamera, dafür habe das Handy etwa zwei Größenordnungen mehr Rechenleistung
[15].

Die anderen Kameras des Pixel 10 liegen noch tiefer (*eigene Rechnung* mit den Nenngrößen 5,8 und
5,7 mm): Das Weitwinkel entspricht 13 mm bei f/16 mit 0,8 mm Öffnung, das Tele 104 mm bei f/24.
Deshalb werden Bilder mit Weitwinkel und Tele bei wenig Licht deutlich schlechter als mit der
Hauptkamera, und manche Handys schalten im Dunkeln von selbst auf einen Ausschnitt der Hauptkamera
um (*aus dem Gedächtnis, ungeprüft*; `android/README.md`, Prüfliste 19, führt das für das
Weitwinkel als offene Frage).

## 2.4 Beugung: die Grenze der kleinen Pixel

Eine kreisförmige Öffnung bildet einen Punkt als Beugungsscheibchen ab. Sein Durchmesser bis zum
ersten dunklen Ring ist [16]

$$d = 2{,}44 \lambda N$$

Er hängt nur von der Blendenzahl ab, nicht von der Sensorgröße. Zwei Punkte gelten als gerade
getrennt, wenn das Maximum des einen im ersten Minimum des anderen liegt (Rayleigh-Kriterium),
also im Abstand $1{,}22 \lambda N$ [17]. Bei 550 nm (*eigene Rechnung*):

| | Blendenzahl | Beugungsscheibchen | Pixel des Sensors | Pixel zusammengefasst | Pixel des Videos 1080p |
|---|---|---|---|---|---|
| Pixel 10 | 1,70 | 2,3 µm | 0,8 µm | 1,6 µm | 3,1 µm |
| Xiaomi 11T | 1,75 | 2,3 µm | 0,7 µm | 2,1 µm | 3,6 µm |
| Kleinbild, 24 MP | 4 | 5,4 µm | 6 µm | | |
| Kleinbild, 24 MP | 8 | 10,7 µm | 6 µm | | |
| Kleinbild, 24 MP | 16 | 21,5 µm | 6 µm | | |

![Helligkeit im Beugungsbild eines Punktes mit den Pixelrastern darunter, daneben der übertragene Kontrast über der Feinheit des Musters](bilder/beugung_pixel.svg)

Links im Bild das Beugungsbild eines Punktes am Pixel 10 und darunter die drei Raster, in denen
es abgetastet wird: die Sensorpixel, die zusammengefassten Pixel und die Pixel des Videos. Am
Handy ist das Scheibchen schon bei offener Blende knapp drei Sensorpixel breit; es enthält 84 %
des Lichts, der Rest liegt in den Ringen [20].

Wie viel feine Zeichnung übrig bleibt, sagt die rechte Kurve. Sie gibt an, mit welchem Anteil
seines Kontrasts ein Streifenmuster im Bild ankommt, je nachdem wie fein es ist
(Kontrastübertragung, englisch MTF). Ein fehlerfreies Objektiv überträgt grobe Muster fast
vollständig und immer feinere immer schwächer, bis zur Grenze von $1/(\lambda N)$ Perioden je
Länge [21]; am Pixel 10 liegt sie bei einer Periode von 0,94 µm. Die Kurve dazwischen ist die
Fläche, mit der sich zwei gleich große Kreisscheiben überdecken, wenn man sie gegeneinander
verschiebt [22] (*Kurve und Zahlen: eigene Rechnung* daraus). Das feinste Muster, das ein Raster
darstellen kann, hat eine Periode von zwei Pixeln, ein Pixel hell, eines dunkel (*aus dem
Gedächtnis, ungeprüft*: Abtasttheorem). Dort bleibt:

| | Raster | Kontrast am feinsten Muster |
|---|---|---|
| Pixel 10 | Sensor, 0,8 µm | 30 % |
| Pixel 10 | zusammengefasst, 1,6 µm | 63 % |
| Pixel 10 | Video 1080p, 3,1 µm | 81 % |
| Xiaomi 11T | Sensor, 0,7 µm | 20 % |
| Xiaomi 11T | zusammengefasst, 2,1 µm | 71 % |
| Kleinbild, 24 MP | 6 µm bei f/4 | 77 % |
| Kleinbild, 24 MP | 6 µm bei f/8 | 54 % |
| Kleinbild, 24 MP | 6 µm bei f/16 | 16 % |

Die 48 und 108 Megapixel sind also nicht leer, aber teuer erkauft: Selbst ein fehlerfreies
Objektiv liefert an ihrer Auflösungsgrenze nur noch ein Fünftel bis ein Drittel des Kontrasts. Ein
echtes Objektiv liefert weniger, die Farbe wird ohnehin nur im gröberen Raster erfasst
([Kapitel 6](06-vom-sensor-zur-datei.md)), und das einzelne kleine Pixel rauscht stark
([Kapitel 1](01-licht-sensor-iso.md)). Die zusammengefassten 12 Megapixel liegen nahe an dem, was
die Optik mit gutem Kontrast hergibt. Im Video 1080p spielt die Beugung kaum eine Rolle.

An der großen Kamera ist es umgekehrt: Bei f/4 ist das Objektiv die Grenze, nicht die Beugung, und
erst ab etwa f/11 wird das Bild durch Abblenden sichtbar weicher; bei f/16 bleibt am feinsten
Muster noch ein Sechstel. Das ist der Grund, warum Landschaftsfotografen selten über f/11
hinausgehen.

## 2.5 Kalibrierte Brennweite gegen Datenblatt

Die Kalibrierung vom 20.12.2026 (`android/README.md`, Prüfliste 14) ergab im Video 1920 × 1080:

| | $f_\mathrm{px}$ | Bildwinkel lange Seite | kurze Seite | Diagonale | Diagonale laut Hersteller (Foto) |
|---|---|---|---|---|---|
| Pixel 10 | 1498 px | 65,3° | 39,6° | 72,7° | 82° [5] |
| Xiaomi 11T | 1754 px | 57,4° | 34,2° | 64,3° | 79,5° (aus 26 mm gerechnet) |

*Eigene Rechnung* mit der Formel aus 2.1. Die Kalibrierung des Xiaomi war unvollständig (Fehler
0,88 px, 54 % der Bildfläche) und ist zu wiederholen.

![Sensor des Pixel 10 mit den Flächen für Foto, Video und zweifachen Zoom](bilder/sensorausschnitt.svg)

Das Video sieht weniger als das Foto. Ein Teil erklärt sich aus dem Seitenverhältnis: Der Sensor
hat 4:3, das Video 16:9. Schneidet man 16:9 bei voller Breite aus, fallen oben und unten Streifen
weg (gestrichelt im Bild), und die Diagonale schrumpft auf das 0,92-Fache; aus 82° werden etwa
77°. Gemessen sind 73°. Das Video nutzt also auch in der Breite nur rund 93 % des Sensors (blaue
Fläche; *eigene Rechnung* mit den Nenngrößen aus 2.2). Warum,
ist offen; *Vermutung, ungeprüft:* ein Auslesemodus für Video oder ein Rand, den die
elektronische Stabilisierung braucht, auch wenn sie aus ist.

Für die Praxis heißt das: Den Bildausschnitt immer in der Videovorschau prüfen, nicht im
Fotomodus, und Brennweiten aus dem Datenblatt nicht für Rechnungen im Video verwenden.

## 2.6 Zoom

Das Feld `zoom` im Vertrag geht an `CONTROL_ZOOM_RATIO` [18]. Zwei verschiedene Dinge stecken
dahinter:

- **Objektivwechsel.** Ein Handy mit mehreren Rückkameras tritt als eine „logische“ Kamera auf.
  Unter 1 schaltet es auf das Weitwinkel (Beispiel der Doku: 0,5 ergibt das vierfache Bildfeld),
  bei großen Werten auf das Tele. Das ist dann ein anderer Sensor mit anderer Optik, anderer
  Blende und anderer Verzeichnung. Die Optik muss je Objektiv kalibriert werden; der Leitstand
  führt dafür einen eigenen Schlüssel je Objektiv (`docs/plan.md`, Prüfungen ohne Gerät).
- **Ausschnitt.** Zwischen den Objektiven ist Zoom ein Beschnitt des Sensorbilds, der auf die
  Ausgabegröße hochgerechnet wird. Die Doku nennt beides gleichwertig: Zoom 2,0 oder Zoom 1,0 mit
  einem Ausschnitt halber Breite [18]. Zweifacher Digitalzoom nutzt ein Viertel der Sensorfläche
  und sammelt ein Viertel des Lichts (orange im Bild zu 2.5). Das ist der mittlere Fall im Bild zu
  2.1: kleinerer Sensor hinter demselben Objektiv.

Im Video 1080p ist ein mäßiger Ausschnitt verlustarm, weil der Sensor mehr Pixel hat als das
Video: Die Hauptkamera des Pixel 10 gibt 12 MP aus, etwa 4000 Pixel in der Breite; bis knapp
Zoom 2 bleiben 1920 echte Pixel übrig (*eigene Rechnung*; ob das Handy im Video so ausliest,
ist ungeprüft). Beim Foto kostet jeder Digitalzoom Auflösung.

Die Brennweite in Pixeln wächst mit dem Zoom proportional. Eine Optik, die bei Zoom 1 kalibriert
ist, gilt bei Zoom 1,5 nicht mehr.

## 2.7 Perspektive ist Standort

Die Größenverhältnisse von Vorder- und Hintergrund hängen nur vom Standort ab, nicht von der
Brennweite. Das folgt aus der Zentralprojektion (2.1): Ein Gegenstand der Größe $X$ im Abstand $Z$
wird $f_\mathrm{px}\cdot X/Z$ Pixel groß. Für zwei gleich große Gegenstände in den Abständen $Z_1$
und $Z_2$ ist das Verhältnis der Bildgrößen $Z_1/Z_2$; die Brennweite kürzt sich heraus, sie
skaliert alles gemeinsam.

![Zwei gleich große Gegenstände hintereinander, aus 0,3 m und aus 1,5 m aufgenommen, mit den Größen im Bild](bilder/perspektive.svg)

Im Bild stehen zwei gleich große Gegenstände 10 cm hintereinander. Aus 0,3 m erscheint der
hintere nur 75 % so groß wie der vordere, aus 1,5 m sind es 94 %; die fünffache Brennweite sorgt
unten nur dafür, dass der vordere wieder gleich groß im Bild ist (*eigene Rechnung*). Die
„Verzerrung“ von Gesichtern im Weitwinkel entsteht genau so, weil man mit Weitwinkel nah
herangeht: Bei 30 cm Abstand zur Nasenspitze sind die Ohren rund 40 cm entfernt (*Annahme:* 10 cm
Kopftiefe), die Nase wird also um ein Drittel größer abgebildet als auf Höhe der Ohren. Zwei
Schritte zurück und dafür den zweifachen Zoom oder das Tele nehmen behebt es.

Die Hauptkameras der Handys sind mit 24 bis 26 mm ausgesprochene Weitwinkel. Das klassische
„Normalobjektiv“ hat 50 mm, Porträts werden meist mit 85 mm und mehr gemacht (*aus dem Gedächtnis,
ungeprüft*; Konvention, keine Physik).

## 2.8 Für die Praxis

- Bei wenig Licht immer die Hauptkamera nehmen. Weitwinkel und Tele haben kleinere Sensoren und
  kleinere Blenden.
- Für die Messaufnahme mehr Abstand statt Weitwinkel, wenn der Raum es hergibt: weniger
  Verzeichnung, die bessere Kamera, eine Kalibrierung weniger.
- Die volle Auflösung (48 oder 108 MP) lohnt nur bei viel Licht und ruhiger Hand, und auch dann
  wenig.
- Für Porträts Abstand halten (1,5 m und mehr) und zoomen.
- Angaben wie „f/1,7“ sind zwischen Handys vergleichbar, zwischen Handy und großer Kamera nur
  nach Multiplikation mit dem Formatfaktor.

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial, die Quellen 19 bis 22 am 21.12.2026. „Seite“:
Webseite abgerufen und die Stelle darin gefunden; „Volltext“: als Text gelesen.

1. R. Butler, „What is equivalence and why should I care?“, DPReview, 07.07.2014:
   https://www.dpreview.com/articles/2666934640/what-is-equivalence-and-why-should-i-care (Seite).
2. J. James, „Equivalence“: http://www.josephjamesphotography.com/equivalence/ (Seite; Aufsatz
   eines Fotografen, kein begutachteter Text).
3. Wikipedia, „Image sensor format“: https://en.wikipedia.org/wiki/Image_sensor_format (Seite;
   Tabelle der Nenngrößen, Herkunft der Zollangabe).
4. DPReview, „Making (some) sense out of sensor sizes“, 07.10.2002:
   https://www.dpreview.com/articles/8095816568/sensorsizes (Seite).
5. Google Store, technische Daten des Pixel 10:
   https://store.google.com/us/product/pixel_10_specs?hl=en-US (Seite).
6. Google-Hilfe, technische Daten der Pixel-Telefone:
   https://support.google.com/pixelphone/answer/7158570?hl=en (Seite).
7. Notebookcheck, Test des Google Pixel 10, 09.04.2026:
   https://www.notebookcheck.com/Google-Pixel-10-Smartphone-im-Test-Immer-noch-empfehlenswert.1269674.0.html
   (Seite).
8. DPReview, Vergleich der Pixel-10-Reihe, 22.08.2025: https://www.dpreview.com/?p=182754 (Seite).
9. Digital Camera World, Bericht über die vorab bekannt gewordenen Kameradaten, 08.04.2025:
   https://www.digitalcameraworld.com/au/tech/android-phones/google-pixel-10-leak-new-telephoto-module-but-downgraded-main-and-ultrawide-sensors
   (Seite; Bericht aus zweiter Hand, die ursprüngliche Meldung ließ sich nicht abrufen).
10. Google Play, Liste der unterstützten Geräte:
    https://storage.googleapis.com/play_public/supported_devices.csv (Zeile
    `"Xiaomi","Xiaomi 11T","amber","21081111RG"`).
11. Xiaomi, technische Daten des Xiaomi 11T:
    https://www.mi.com/global/product/xiaomi-11t/specs/ (Seite).
12. Wikipedia, „Xiaomi 11T“: https://en.wikipedia.org/wiki/Xiaomi_11T (Seite).
13. DXOMARK, Kameratest des Xiaomi 11T:
    https://www.dxomark.com/xiaomi-11t-camera-review-decent-detail-low-noise/ (Seite).
14. Android-Entwicklerdoku, `CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS` und
    `SENSOR_INFO_PHYSICAL_SIZE`:
    https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INFO_AVAILABLE_FOCAL_LENGTHS
    (Seite, Stand 17.12.2026).
15. M. Delbracio, D. Kelly, M. S. Brown, P. Milanfar, „Mobile Computational Photography: A Tour“,
    Annual Review of Vision Science 7 (2021), 571–604, DOI 10.1146/annurev-vision-093019-115521;
    gelesen als arXiv:2102.09000 (Volltext, Abschnitt 2).
16. Edmund Optics, „The Airy Disk and Diffraction Limit“:
    https://www.edmundoptics.com/knowledge-center/application-notes/imaging/limitations-on-resolution-and-contrast-the-airy-disk/
    (Seite).
17. S. J. Ling, J. Sanny, W. Moebs, „University Physics Volume 3“, OpenStax, Abschnitt 4.5:
    https://openstax.org/books/university-physics-volume-3/pages/4-5-circular-apertures-and-resolution
    (Seite).
18. Android-Entwicklerdoku, `CaptureRequest.CONTROL_ZOOM_RATIO` und
    `CameraCharacteristics.CONTROL_ZOOM_RATIO_RANGE`:
    https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#CONTROL_ZOOM_RATIO
    (Seite).
19. Wikipedia, „Angle of view (photography)“:
    https://en.wikipedia.org/wiki/Angle_of_view_(photography) (Seite; Formel, gültig für Fokus auf
    unendlich).
20. Wikipedia, „Airy disk“: https://en.wikipedia.org/wiki/Airy_disk (Seite; Helligkeitsverlauf
    $(2J_1(x)/x)^2$, erste Nullstelle, 83,8 % der Leistung im Scheibchen).
21. Wikipedia, „Spatial cutoff frequency“: https://en.wikipedia.org/wiki/Spatial_cutoff_frequency
    (Seite; Grenze $1/(\lambda N)$ für ein fehlerfreies Objektiv).
22. Wikipedia, „Optical transfer function“: https://en.wikipedia.org/wiki/Optical_transfer_function
    (Seite, Abschnitt zum idealen Objektiv mit Kreisöffnung; die Übertragung als Überdeckungsfläche
    zweier Kreisscheiben. Die ausgeschriebene Formel war im abgerufenen Teil nicht zu lesen und ist
    in `bilder/zeichnen.py` aus der Geometrie gerechnet).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 14. Rechnungen: `bilder/zeichnen.py`.
