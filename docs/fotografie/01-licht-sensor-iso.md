# 1 Licht, Sensor, Rauschen, ISO

[Übersicht](README.md) · [Brennweite und Sensorgröße →](02-brennweite-sensorgroesse.md)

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

Eine matte Fläche mit Reflexionsgrad $\rho$ unter der Beleuchtungsstärke $E$ (in Lux) hat die
Leuchtdichte $L = \rho E/\pi$. Ein Objektiv mit Blendenzahl $N$ bildet sie ab, und auf dem Sensor
kommt in der Belichtungszeit $t$ die Belichtung

$$H = q\,\frac{L\,t}{N^2}, \qquad q \approx 0{,}65$$

an, in Lux-Sekunden. Der Faktor $q$ fasst Geometrie ($\pi/4$), Durchlässigkeit des Objektivs und
Randabfall zusammen; 0,65 ist der Wert, mit dem die Norm ISO 12232 und die CIPA rechnen [1][2].
$H$ hängt nicht von Brennweite oder Sensorgröße ab, nur von $N$: Gleiche Blendenzahl heißt gleiche
Lichtmenge je Fläche. Was die Sensorgröße ändert, steht in
[Kapitel 2](02-brennweite-sensorgroesse.md).

Wie viele Photonen sind das? Für weißes Licht, gleichmäßig über 400 bis 700 nm, entspricht 1 lx
rund $1{,}1\cdot 10^{16}$ Photonen je Quadratmeter und Sekunde (*eigene Abschätzung:* 683 lm/W mal
dem Mittel der Hellempfindlichkeitskurve über dieses Band ergibt rund 240 lm/W; mittlere
Photonenenergie bei 550 nm $3{,}6\cdot10^{-19}$ J. Das Integral der Kurve, rund 107 nm, ist *aus
dem Gedächtnis, ungeprüft*). Von den Photonen, die auf ein Pixel fallen, wird nur ein Teil zu
Elektronen: Das Farbfilter lässt etwa ein Drittel des Spektrums durch, und die Quantenausbeute
liegt unter 1. Hier wird mit einer Gesamtausbeute von 0,3 gerechnet (*Annahme*; für einen
Industriesensor ohne Farbfilter nennt FLIR 71 % Quantenausbeute bei 525 nm [3]).

Damit ergibt sich für die Hauptkamera des Pixel 10 (f/1,7, Pixel 0,8 µm, Quellen in Kapitel 2) und
eine graue Fläche mit 18 % Reflexion (*eigene Rechnung*, `bilder/zeichnen.py`):

| Licht | Belichtung | Elektronen je Pixel (0,8 µm) | vier zusammengefasst | je Pixel des Videos 1080p | Rauschabstand im Videopixel |
|---|---|---|---|---|---|
| 50 lx | 5 ms | 7 | 28 | 105 | 10 |
| 50 lx | 30 ms | 42 | 169 | 629 | 25 |
| 150 lx | 5 ms | 21 | 85 | 315 | 18 |
| 150 lx | 30 ms | 127 | 508 | 1888 | 44 |
| 500 lx | 5 ms | 71 | 282 | 1049 | 32 |
| 500 lx | 30 ms | 423 | 1692 | 6295 | 79 |

Die Spalte „Videopixel“ nimmt an, dass das Handy die ganze Sensorfläche unter einem Pixel des
Videos nutzt; ob es im Videobetrieb so ausliest, ist an den Geräten *ungeprüft*. Zur Einordnung:
Die Norm nennt einen Rauschabstand von 10 „gerade annehmbar“ und 40 „ausgezeichnet“ [4]. Bei
Wohnzimmerlicht und 5 ms liegt das einzelne Sensorpixel also weit unter „annehmbar“, das fertige
Videopixel knapp darüber.

## 1.2 Rauschen

Das Modell der Norm EMVA 1288 [5] für ein Pixel: Im Mittel entstehen $\mu_e$ Elektronen. Ihre
Zahl ist Poisson-verteilt, die Varianz also gleich dem Mittel, $\sigma_e^2 = \mu_e$
(Photonenrauschen, auch Schrotrauschen). Dazu kommt ein vom Signal unabhängiges Rauschen
$\sigma_d$ der Ausleseschaltung (Ausleserauschen, in Elektronen angegeben) und das
Quantisierungsrauschen des Wandlers. Mit der Verstärkung $K$ in Digitalwerten je Elektron:

$$\sigma_y^2 = K^2\,(\sigma_d^2 + \mu_e) + \sigma_q^2, \qquad \mathrm{SNR} = \frac{\mu_e}{\sqrt{\sigma_d^2 + \sigma_q^2/K^2 + \mu_e}}$$

Zwei Grenzfälle: Bei viel Licht bleibt $\mathrm{SNR} = \sqrt{\mu_e}$, das Rauschen kommt vom Licht
selbst und kein Sensor kann es unterbieten. Bei sehr wenig Licht bestimmt das Ausleserauschen, und
der Rauschabstand wächst linear mit dem Licht. Dunkelstrom (thermisch erzeugte Elektronen, ebenfalls
Poisson-verteilt) wächst mit der Belichtungszeit und der Temperatur [5]; bei Belichtungen von
Millisekunden spielt er keine Rolle (für einen 1,0-µm-Sensor sind 2 Elektronen je Sekunde bei 60 °C
veröffentlicht [6]).

Nach oben begrenzt die Sättigung: Ein Pixel fasst nur eine bestimmte Ladung. Das Verhältnis von
Sättigung zu Ausleserauschen ist der Dynamikumfang, meist in Blendenstufen (Zweierlogarithmus)
angegeben.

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

**Analog oder digital, das ist der Unterschied, der zählt.** Analoge Verstärkung vor dem Wandler
hebt das Signal über das Rauschen der nachfolgenden Schaltung; auf den Eingang bezogen sinkt das
Ausleserauschen. Die Messwerte oben zeigen es: an der α7 III von 6,4 auf 1,3 Elektronen zwischen
ISO 100 und 800, am Pixel 2 von 4,2 auf 2,0 zwischen ISO 50 und 400 [9]. Digitale Verstärkung
multipliziert Zahlen, die schon gewandelt sind, und ändert am Rauschabstand nichts; sie ist
dasselbe wie späteres Aufhellen. Der Sprung an der α7 III (4,9 Elektronen bei ISO 500, 1,4 bei
ISO 640 [9]) ist *vermutlich* das Umschalten der Ladungs-Spannungs-Wandlung im Pixel („dual
conversion gain“): Eine kleine Kapazität gibt viel Spannung je Elektron und wenig Rauschen, eine
zugeschaltete große fasst mehr Ladung [15]. Samsung beschreibt dieselbe Technik für Handysensoren
[16], und Xiaomi nennt sie beim 11T „Dual native ISO“ [17].

Für die Praxis folgt: Bis zur analogen Grenze lohnt es, die ISO so hoch zu wählen, wie die
Lichter es erlauben, wenn die Belichtungszeit ohnehin feststeht. Darüber gewinnt man nichts mehr
außer Helligkeit.

## 1.4 Belichtung als Gleichung

Die Gleichung der Belichtungsmesser verbindet alles [18]:

$$\frac{N^2}{t} = \frac{E\,S}{C}$$

mit der Beleuchtungsstärke $E$ am Motiv in Lux, der ISO $S$ und einer Messkonstante $C$, für die
bei flachem Messfühler 250 üblich ist (nach ISO 2720, hier aus Wikipedia zitiert; die Norm selbst
wurde nicht gelesen). Setzt man die Belichtung aus 1.1 für eine 18-%-Fläche in die SOS-Formel
ein, kommt $C \approx 269$ heraus (*eigene Rechnung*); die beiden Normen passen also zusammen.

Der Logarithmus der linken Seite ist der Lichtwert, $\mathrm{EV} = \log_2(N^2/t)$. Eine
Blendenstufe ist ein Faktor 2 in der Lichtmenge: doppelte Zeit, doppelte ISO oder Blendenzahl
geteilt durch $\sqrt{2}$.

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
  (Exponent rund 2,2), kommen beide auf etwa 7 bis 9 lx. Der Raum war also wirklich dunkel; ein
  Wohnzimmer mit Lampen hat um 50 lx, ein Büroarbeitsplatz 500 lx ([Kapitel 8](08-licht-setzen.md)).
- Die ISO-Skalen der beiden Handys stimmen hier auf etwa eine halbe Blendenstufe überein:
  Faktor 4,5 in der ISO gegen Faktor 3,4 in der Lichtmenge des Bildes. Verlassen kann man sich
  darauf nicht, die Norm lässt den Herstellern die Wahl (1.3).
- Das Pixel legt einen Faktor 2,9 seiner Verstärkung hinter die Rohdaten. Als der Agent den Boost
  beim Sperren noch nicht übernahm, blieb nur ISO 537 und das Bild war schwarz (Prüfliste 10,
  14.12.2026). Die Android-Doku sagt genau das: Wer die ISO der Automatik in eine manuelle Anfrage
  übernimmt, soll auch den Boost setzen [11].

## 1.6 Was das Rauschen wirklich senkt

In der Reihenfolge der Wirkung:

1. **Mehr Licht am Motiv.** Die einzige Maßnahme ohne Preis im Bild. Von 50 auf 500 lx ist ein
   Faktor 3,2 im Rauschabstand ([Kapitel 8](08-licht-setzen.md)).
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

Gelesen am 20.12.2026 für dieses Tutorial. „Volltext“: als Text gelesen; „Seite“: Webseite
abgerufen und die Stelle darin gefunden; „Zusammenfassung“: nur Abstract.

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
   10 und 40 und für $q = 0{,}65$, dort mit Verweis auf ISO 12232:1998).
5. EMVA Standard 1288, Release 4.0 Linear, 16.06.2021, Abschnitte 2.1 bis 3.2:
   https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf (Volltext).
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
    zitierte Norm ISO 2720 wurde nicht gelesen).
19. Android-Entwicklerdoku, `CameraCharacteristics.LENS_INFO_AVAILABLE_APERTURES`:
    https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INFO_AVAILABLE_APERTURES
    (Seite).
20. Android-Entwicklerdoku, `CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION`:
    https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#CONTROL_AE_EXPOSURE_COMPENSATION
    (Seite).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 3, 10, 11 und 14. Rechnungen:
`bilder/zeichnen.py`.
