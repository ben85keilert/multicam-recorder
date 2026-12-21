# Fotografie und Video mit dem Handy: ein Tutorial zum multicam-recorder

Für Leser mit Physikkenntnissen (Abbildungsgleichung, Beugung, Poisson-Statistik), die verstehen
wollen, was die Einstellungen im Leitstand und in der App bewirken, und die mit dem Handy besser
fotografieren und filmen möchten. Jedes Kapitel beginnt dort, wo die Fotografie von der
Lehrbuchoptik abweicht, und endet mit dem, was daraus für die Praxis folgt.

Die Zahlenbeispiele gelten für die beiden Handys des Projekts, Google Pixel 10 und Xiaomi 11T
(Modell 21081111RG). Stand: 20.12.2026; am 21.12.2026 sind alle Kapitel ausführlicher gefasst
worden, mit Herleitungen in Schritten, Zahlenbeispielen, Bildern und einem
[Glossar](glossar.md).

## Kapitel

| # | Kapitel | Frage |
|---|---|---|
| 1 | [Licht, Sensor, Rauschen, ISO](01-licht-sensor-iso.md) | Warum rauscht das Bild, und was ändert die ISO daran? |
| 2 | [Brennweite, Sensorgröße, Äquivalenz](02-brennweite-sensorgroesse.md) | Was bedeutet „25 mm, f/1,7“ an einem Sensor von 6 mm Breite? |
| 3 | [Fokus und Schärfentiefe](03-fokus-schaerfentiefe.md) | Warum Dioptrien, und von wo bis wo ist es scharf? |
| 4 | [Zeit: Verschluss, Bewegung, Bildrate, Flimmern](04-zeit-verschluss-flimmern.md) | Wie kurz muss belichtet werden, und was machen Lampen dabei? |
| 5 | [Verzeichnung, Kalibrierung, Stabilisierung](05-verzeichnung-kalibrierung.md) | Was rechnet das Kalibrieren, und wann gilt es nicht mehr? |
| 6 | [Vom Sensor zur Datei](06-vom-sensor-zur-datei.md) | Was tut das Handy mit den Sensorwerten, bevor sie im Video stehen? |
| 7 | [Handy gegen Kamera](07-handy-gegen-kamera.md) | Wo gewinnt das Handy, wo verliert es? |
| 8 | [Licht setzen](08-licht-setzen.md) | Wie viel Licht braucht der Aufnahmeort, und welches? |
| 9 | [Praxis: bessere Fotos und Videos](09-praxis-handy.md) | Was folgt daraus für die Hand? |
| 10 | [Versuche mit den eigenen Geräten](10-versuche.md) | Wie prüft man das alles selbst nach? |

Begriffe und Formelzeichen aller Kapitel stehen im [Glossar](glossar.md). Jeder Fachbegriff ist
dort erklärt, wo er zum ersten Mal gebraucht wird; das Glossar ist zum Nachschlagen, wenn man
mitten in einem Kapitel einsteigt.

**Lesereihenfolge.** Kapitel 1 bis 4 bauen aufeinander auf. Wer nur kalibrieren will, liest 3, 4
und 5. Wer nur besser fotografieren will, liest 1, 2 und 9 und schlägt den Rest über die
Fehlertabelle in Kapitel 9 nach.

## Spickzettel: welche Einstellung wofür

| | Messaufnahme | Kalibrieren | Erklärvideo | Foto |
|---|---|---|---|---|
| Kamera | Hauptkamera, Zoom 1 | wie in der Aufnahme | Hauptkamera | Hauptkamera, wenn das Licht knapp ist |
| Fokus | je Ort gemessen, dann vorgegeben | derselbe | auf die Person, gesperrt | antippen |
| Belichtungszeit | höchstens 10 ms, bei schneller Bewegung 5 ms | höchstens 5 ms | 1/50 s | Automatik, bei Bewegung kürzer |
| ISO | folgt aus Licht und Zeit; mit genug Licht unter 1000 | ebenso | so niedrig, wie die Zeit zulässt | Automatik |
| Licht | 300 bis 500 lx, weich, geprüft flimmerfrei | ebenso, ohne Spiegelung auf dem Blatt | groß und weich, schräg von vorn | Fenster, kein Mischlicht |
| Bildrate | 30 | 30 | 24, 25 oder 30 | – |
| Stabilisierung | aus | aus | aus der Hand an, auf dem Stativ aus | an |
| Weißabgleich | gesperrt | gesperrt | gesperrt | Automatik |
| Datenrate | 10 Mbit/s | 10 Mbit/s | 20 Mbit/s | – |
| Kapitel | 1, 4, 8 | 3, 4, 5 | 4, 8, 9 | 1, 2, 9 |

## Die Formeln auf einer Seite

Bezeichnungen: $N$ Blendenzahl, $f$ Brennweite, $A = f/N$ Durchmesser der Öffnung, $t$
Belichtungszeit, $S$ ISO, $E$ Beleuchtungsstärke am Motiv, $f_\mathrm{px}$ Brennweite in Pixeln,
$D = 1/s$ Abstand in Dioptrien, $v$ Geschwindigkeit quer zur Blickrichtung, $Z$ Abstand des
Motivs, $T_r$ Durchlaufzeit des Sensors. Alle Zeichen stehen im [Glossar](glossar.md).

| Größe | Formel | Kapitel |
|---|---|---|
| Belichtung auf dem Sensor | $H = 0{,}65 L t/N^2$ | 1 |
| Rauschabstand eines Pixels | $\mu_e/\sqrt{\sigma_d^2 + \mu_e}$ | 1 |
| Belichtungsgleichung | $N^2/t = E S/250$ | 1 |
| Bildwinkel | $\alpha = 2\arctan\bigl(w/(2f)\bigr)$ | 2 |
| Äquivalenz | Brennweite und Blendenzahl mal Formatfaktor | 2 |
| Beugungsscheibchen | $d = 2{,}44 \lambda N$ | 2 |
| Unschärfe durch Fehlfokus, in Pixeln | $f_\mathrm{px}\cdot A\cdot \Delta D$ | 3 |
| hyperfokale Entfernung | $H = f^2/(N c)$ | 3 |
| Bewegungsunschärfe, in Pixeln | $f_\mathrm{px} v t/Z$ | 4 |
| Verschlusswinkel | 360° mal Belichtungszeit durch Bilddauer | 4 |
| Scherung über das ganze Bild, in Pixeln | $f_\mathrm{px} v T_r/Z$ | 4 |
| Rest des Flimmerns | $\sin(\pi f t)/(\pi f t)$, als Betrag | 4 |
| Lochkamera | $u = f_x X/Z + c_x$ | 5 |
| Verschiebung durch radiale Verzeichnung, in Pixeln | $f_\mathrm{px} k_1 r^3$ | 5 |
| Rückprojektionsfehler | Wurzel aus dem Mittel der quadrierten Abstände | 5 |
| Rauschen nach Mitteln von $n$ Bildern oder Pixeln | sinkt mit $\sqrt{n}$ | 6 |
| nötiger Lichtstrom | $\Phi = E A_\mathrm{Raum}/\eta$ | 8 |
| Breite des Halbschattens | $w = D a/d$ (Quelle mal Abstand der Schattenfläche durch Abstand der Quelle) | 8 |
| Licht einer kleinen Quelle | fällt mit $1/d^2$ | 8 |

## Wie die Aussagen gekennzeichnet sind

- Eine Zahl in eckigen Klammern verweist auf die Quellenliste am Ende des Kapitels. Dort steht,
  ob der Volltext, eine Webseite oder nur die Zusammenfassung gelesen wurde.
- *Eigene Rechnung:* aus den genannten Formeln und Eingangswerten gerechnet, nicht gemessen. Die
  Rechnungen stehen in [`bilder/zeichnen.py`](bilder/zeichnen.py) und lassen sich wiederholen:
  `uv run --with matplotlib python docs/fotografie/bilder/zeichnen.py`.
- *Aus dem Gedächtnis, ungeprüft:* nicht nachgeschlagen.
- *Deutung, Annahme, Idee:* als solche benannt.
- Messwerte der eigenen Geräte stammen aus `android/README.md` (Prüfliste) und `docs/plan.md`,
  jeweils mit Datum.

## Was am Gerät noch zu klären wäre

Stellen, an denen das Tutorial mit Nenngrößen oder Annahmen rechnet:

| Offen | Wirkt auf | Wie zu klären |
|---|---|---|
| wahre Brennweite und Sensormaße beider Handys | Kapitel 2, 3 (Öffnung, Schärfentiefe) | `LENS_INFO_AVAILABLE_FOCAL_LENGTHS`, `SENSOR_INFO_PHYSICAL_SIZE` auslesen; Versuch 2 |
| Durchlaufzeit des Sensors und Ausleserichtung | Kapitel 4, 5 (Scherung, Zeit je Zeile) | `SENSOR_ROLLING_SHUTTER_SKEW` auslesen; Versuch 4 |
| ob die Lampen am Aufnahmeort flimmern | Kapitel 4, 8 | Versuch 4 |
| ob das Video 1080p die ganze Sensorfläche verrechnet | Kapitel 1 (Elektronen je Videopixel) | Versuch 1 |
| ob die Handys das Video selbst entzerren | Kapitel 5 | `DISTORTION_CORRECTION_MODE` in der Antwort auf „Einstellen“ ausgeben |
| Kalibrierung des Xiaomi 11T (54 % Bildfläche) | alle Zahlen des Xiaomi mit $f_\mathrm{px}$ | wiederholen, `android/README.md`, Prüfliste 14 |
| niedrigste ISO und analoge Grenze des Xiaomi | Kapitel 1 | `diagnose` in `aufnahme.json` nachsehen |

Dazu drei Ideen, die in den Kapiteln stehen und nicht gebaut sind: Belichtung auf Vielfache von
10 ms runden (Kapitel 4), die oben genannten Werte in `diagnose` aufnehmen (Kapitel 10),
Rauschminderung und Schärfung im Agenten festlegen (Kapitel 6).

## Abgrenzung

Zeitabgleich der Kameras, Anforderungen von Pose2Sim und die Aufstellung im Raum stehen in
simulation-research (`mocap/mehrkamera/anforderungen.md`, `handy-als-kamera.md`). Die Anleitung
zum Kalibrieren steht in [`docs/kalibrieren.md`](../kalibrieren.md), das Protokoll in
[`protokoll/vertrag.md`](../../protokoll/vertrag.md).
