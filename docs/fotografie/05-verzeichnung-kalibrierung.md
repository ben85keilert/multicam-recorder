# 5 Verzeichnung, Kalibrierung, Stabilisierung

[← Zeit](04-zeit-verschluss-flimmern.md) · [Übersicht](README.md) · [Glossar](glossar.md) · [Vom Sensor zur Datei →](06-vom-sensor-zur-datei.md)

Die Anleitung zum Kalibrieren steht in [`docs/kalibrieren.md`](../kalibrieren.md). Dieses Kapitel
erklärt, was dabei gerechnet wird und warum die Anleitung verlangt, was sie verlangt.

**Kurz:**

- Das Modell ist eine Lochkamera mit vier Zahlen (Brennweite und Bildmitte, in Pixeln) plus eine
  Korrektur der Verzeichnung mit vier weiteren.
- Das Blatt muss gekippt werden. Lagen, die zueinander parallel sind, geben über die Brennweite
  keine Auskunft.
- Der Rückprojektionsfehler misst, wie gut das Modell zu den Bildern passt. Ein kleiner Fehler
  beweist nicht, dass das Ergebnis stimmt; das Maßband bleibt nötig.
- Eine Optik gilt für ein Objektiv, eine Auflösung, einen Fokus, einen Zoom und ausgeschaltete
  Stabilisierung. Ändert sich eines davon, gilt sie nicht mehr.

**Wozu das Ganze.** Die Rekonstruktion in 3D geht von Bildpunkten aus: Ein Gelenk liegt in
Kamera 1 beim Pixel (1210, 390). Daraus soll eine Richtung im Raum werden, ein Strahl, auf dem das
Gelenk liegt; der Schnitt der Strahlen zweier Kameras ist sein Ort. Kalibrieren heißt, für jede
Kamera die Rechenvorschrift zu bestimmen, die zwischen Punkt im Raum und Pixel im Bild vermittelt.
Sie hat zwei Teile: wie die Kamera abbildet (die **Optik**, Abschnitte 5.1 bis 5.5) und wo sie
steht (die **Lage**, 5.6).

## 5.1 Die Lochkamera

Das einfachste Modell einer Kamera ist eine Lochkamera: Jeder Punkt der Szene wird längs der
Geraden durch ein Loch auf die Bildebene abgebildet. Ein Objektiv tut im Schärfebereich
dasselbe, mit dem Loch in der Mitte der Linse; es sammelt nur mehr Licht
([Kapitel 3](03-fokus-schaerfentiefe.md), Strahl 2 der Bildkonstruktion).

![Links der Strahl von einem Punkt durch das Loch auf die Bildebene, rechts derselbe Punkt in den Pixelkoordinaten des Videos](bilder/lochkamera.svg)

Links die Geometrie von oben gesehen. Der Punkt liegt um $X$ neben der optischen Achse und $Z$
vor der Kamera. Die Bildebene ist vor das Loch gezeichnet statt dahinter; das ändert nichts an den
Maßen und erspart das auf dem Kopf stehende Bild. Die beiden gefärbten Dreiecke sind ähnlich,
also trifft der Strahl die Bildebene im Abstand $f X/Z$ von der Achse. Für die Höhe $Y$ gilt
dasselbe. Die Rechnung läuft in zwei Schritten [1]:

**Schritt 1, durch den Abstand teilen.** Aus dem Punkt $(X, Y, Z)$ im Koordinatensystem der
Kamera werden

$$x' = X/Z, \qquad y' = Y/Z$$

Das sind reine Verhältnisse ohne Einheit, der Tangens des Winkels zwischen Strahl und Achse. Ein
Punkt mit $x' = 0{,}17$ liegt 9,5° neben der Achse, gleich wie weit er weg ist. An dieser Stelle
geht die Entfernung verloren: Alle Punkte auf demselben Strahl bekommen dieselben $x', y'$.

**Schritt 2, in Pixel umrechnen.**

$$u = f_x x' + c_x, \qquad v = f_y y' + c_y$$

$f_x$ und $f_y$ sind die Brennweite in Pixeln (Brennweite geteilt durch den Pixelabstand,
[Kapitel 2](02-brennweite-sensorgroesse.md); bei quadratischen Pixeln sind beide fast gleich).
$(c_x, c_y)$ ist der Punkt, an dem die optische Achse den Sensor trifft, der **Hauptpunkt**, meist
nahe der Bildmitte. Er wird gebraucht, weil Pixel von der linken oberen Ecke des Bildes aus
gezählt werden, $u$ nach rechts und $v$ nach unten, die Geometrie aber von der Achse aus rechnet.

Das Beispiel im Bild rechts: Ein Punkt 0,5 m rechts der Achse, 0,3 m darüber und 3 m entfernt
liegt am Pixel 10 ($f_x = f_y = 1498$, Hauptpunkt in der Bildmitte *angenommen*) bei
$u = 960 + 1498\cdot 0{,}5/3 = 1210$ und $v = 540 - 1498\cdot 0{,}3/3 = 390$ (*eigene Rechnung*).
Das Minuszeichen kommt daher, dass $v$ nach unten zählt (*aus dem Gedächtnis:* In OpenCV zeigt
$X$ nach rechts, $Y$ nach unten und $Z$ in Blickrichtung).

Diese vier Zahlen, $f_x, f_y, c_x, c_y$, heißen **innere Parameter**, im Leitstand „Optik“. Wo die
Kamera im Raum steht und wohin sie schaut, sind die **äußeren Parameter**, im Leitstand „Lage“:
eine Drehung $R$ und eine Verschiebung $t$, die einen Punkt aus dem gemeinsamen Koordinatensystem
des Raums in das der Kamera umrechnen, $P_\mathrm{Kamera} = R P_\mathrm{Raum} + t$ [1]. Die
inneren Parameter gehören zum Gerät und seiner Einstellung, die äußeren zum Aufbau.

Die Brennweite in Pixeln skaliert mit der Auflösung; die Koeffizienten der Verzeichnung tun es
nicht [1]. Eine Optik aus 1920 × 1080 lässt sich also auf 1280 × 720 umrechnen (alle vier Zahlen
mal 2/3), wenn das Handy für beide denselben Sensorausschnitt nutzt. Ob es das tut, ist
*ungeprüft*; der Leitstand führt die Optik deshalb je Auflösung (`optik_schluessel` in
`src/leitstand/kern/kalibrieren.py`).

Android kennt dieselben Größen (`LENS_INTRINSIC_CALIBRATION`: $f_x, f_y, c_x, c_y$ und eine
Scherung, in Pixeln der vollen Sensorfläche [2]). Die App liest sie nicht aus; ob die beiden Handys
sie liefern, ist ungeprüft.

## 5.2 Verzeichnung

Die Lochkamera bildet jede Gerade als Gerade ab. Ein echtes Objektiv tut das nicht ganz: Gerade
Linien werden zum Bildrand hin gebogen. Dieser Fehler heißt **Verzeichnung**. Er ist keine
Unschärfe; jeder Punkt wird scharf abgebildet, nur an der falschen Stelle.

![Gitter mit tonnenförmiger, ohne und mit kissenförmiger Verzeichnung](bilder/verzeichnung.svg)

Das Modell von OpenCV setzt zwischen die beiden Schritte aus 5.1 eine Korrektur: Aus den
unverzerrten $x', y'$ werden verzerrte $x'', y''$, und erst die werden in Pixel umgerechnet. Auf
die im Leitstand genutzten Glieder gekürzt (`cv2.calibrateCamera` mit `CALIB_FIX_K3`, also
$k_1, k_2, p_1, p_2$), mit $r^2 = x'^2 + y'^2$ [1]:

$$x'' = x' (1 + k_1 r^2 + k_2 r^4) + 2 p_1 x' y' + p_2 (r^2 + 2x'^2)$$

$$y'' = y' (1 + k_1 r^2 + k_2 r^4) + p_1 (r^2 + 2y'^2) + 2 p_2 x' y'$$

und dann $u = f_x x'' + c_x$, $v = f_y y'' + c_y$.

$r$ ist der Abstand des Punktes von der Achse in den Verhältnissen aus Schritt 1, also der
Tangens des Winkels zur Achse. Im Video des Pixel 10 liegt der seitliche Bildrand bei
$r = 960/1498 = 0{,}64$ und die Bildecke bei $r = 0{,}74$ (*eigene Rechnung*).

- **Radial** ($k_1, k_2$): Der Punkt wird längs der Linie zur Bildmitte verschoben, um den
  Faktor in der Klammer. Die Verschiebung ist rotationssymmetrisch um die Achse und wächst zum
  Rand. Negatives $k_1$ zieht den Rand nach innen (Tonne, typisch für Weitwinkel), positives
  drückt ihn nach außen (Kissen).
- **Tangential** ($p_1, p_2$): entsteht, wenn Linsen gegeneinander versetzt oder verkippt sind;
  das Bild ist dann auf einer Seite etwas anders verzerrt als auf der anderen. Das Modell geht
  auf Brown zurück [3]; Android nennt es „Brown-Conrady“ [2].

![Links die Verschiebung in Pixeln über dem Abstand von der Bildmitte für drei Werte von k1, rechts der Abstand mit Verzeichnung über dem ohne](bilder/verzeichnung_kurve.svg)

**Wie groß ist das in Pixeln?** Mit nur $k_1$ wird ein Punkt im Abstand $r$ um den Anteil
$k_1 r^2$ seines Abstands verschoben, in Pixeln um $f_\mathrm{px} k_1 r^3$. Die Verschiebung
wächst also mit der dritten Potenz des Abstands von der Mitte (linkes Bild). Mit
$k_1 = -0{,}05$ (*Koeffizient angenommen*) sind es im Video des Pixel 10 am oberen Rand 3,5 Pixel,
am seitlichen Rand 20 Pixel und in der Ecke 30 Pixel, das sind dort 2,7 % des Abstands zur Mitte
(*eigene Rechnung*). Die Bildmitte merkt von der Verzeichnung fast nichts, die Ecken alles. Die
Werte der eigenen Handys stehen in `<Ablage>/orte/<Ort>/optik.json`.

**Die Probe.** OpenCV gibt ein Kriterium mit: Die radiale Verzeichnung echter Objektive ist
immer monoton; liefert die Rechnung etwas anderes, ist die Kalibrierung misslungen [1]. Monoton
heißt: Ein Punkt, der weiter von der Achse entfernt ist, liegt auch im Bild weiter außen. Das
rechte Bild zeigt beide Fälle. Die blaue Kurve ($k_1 = -0{,}05$) steigt überall. Die
orangefarbene ($k_1 = -0{,}9$) kehrt bei $r = 0{,}61$ um, noch innerhalb des Bildes: Zwei
verschiedene Richtungen im Raum fielen auf dasselbe Pixel, was kein Objektiv tut (*eigene
Rechnung:* Die Kurve $r (1 + k_1 r^2)$ hat ihr Maximum bei $r = 1/\sqrt{-3 k_1}$). So etwas
passiert, wenn die Bildränder nicht abgedeckt waren: Das Polynom ist dann nur in der Bildmitte an
Messpunkte gebunden und kann am Rand frei schwingen. Darum zählt die Anleitung die abgedeckte
Bildfläche.

**Das Handy entzerrt selbst.** Android hat dafür `DISTORTION_CORRECTION_MODE`: Der Block versucht,
radiale, tangentiale und andere geometrische Fehler der Optik zu beheben, ist eingeschaltet, wo es
ihn gibt, und wirkt auf verarbeitete Bilder, nicht auf Rohdaten [4]. Der Agent setzt den Schlüssel
nicht (in `Kamera2.kt` kommt er nicht vor); es gilt also die Vorgabe des Geräts. Die Kalibrierung
misst dann, was nach der Korrektur des Handys übrig ist. Das ist in Ordnung, solange sich der
Modus zwischen Kalibrierung und Aufnahme nicht ändert. Was die beiden Handys tatsächlich tun, ist
*ungeprüft*.

**Weitwinkel.** Bei 120° Bildwinkel liegt die Ecke bei $r = \tan 60^\circ = 1{,}7$; ein Polynom mit
zwei Gliedern trägt dort schlecht. OpenCV hat dafür ein eigenes Fischaugenmodell, Android nennt
das Modell von Kannala und Brandt [2]. Die Datei für Pose2Sim, die der Leitstand schreibt, trägt
`fisheye = false`. Wer das Weitwinkel für Messungen nutzen will (`zoom` unter 1), sollte zuerst
ansehen, wie groß der Kalibrierfehler dort wird (`android/README.md`, Prüfliste 19, ist offen).

## 5.3 Was die Kalibrierung rechnet

Gesucht sind acht Zahlen: $f_x, f_y, c_x, c_y$ und $k_1, k_2, p_1, p_2$. Gegeben ist ein Video,
in dem ein Blatt mit bekanntem Muster in vielen Lagen vor der Kamera bewegt wird. Unbekannt ist
dabei auch, wo das Blatt in jedem Bild war. Das Verfahren stammt von Zhang [5] und geht in drei
Schritten vor:

1. **Je Bild:** Die Ecken des Musters werden im Bild gesucht. Ihre Orte auf dem Blatt sind
   bekannt (das Blatt ist eben, die Felder sind 36 mm groß). Aus den Paaren „Ort auf dem Blatt,
   Ort im Bild“ folgt die Abbildung von der Ebene des Blatts ins Bild, eine **Homographie**:
   eine 3 × 3-Matrix, die jeden Punkt der Ebene auf seinen Bildpunkt abbildet (*Begriff aus dem
   Gedächtnis;* [5] nennt sie so).
2. **Aus mehreren Bildern:** Jede Homographie enthält die inneren Parameter und die Lage des
   Blatts in diesem Bild, miteinander vermischt. Die inneren Parameter sind in allen Bildern
   dieselben, die Lage jedes Mal eine andere. Aus mehreren Homographien lassen sich die inneren
   Parameter deshalb in geschlossener Form herauslösen [5] (*aus dem Gedächtnis, ungeprüft:* jede
   Lage liefert zwei Bedingungen).
3. **Verfeinern:** Mit diesen Startwerten werden alle Parameter gemeinsam verbessert, die acht der
   Optik und die Lage des Blatts in jedem Bild, indem die Abweichung zwischen gefundenen und
   gerechneten Bildpunkten minimiert wird [5]. Erst hier kommt die Verzeichnung dazu.

**Warum kippen.** Zhang zeigt: Liegt die Ebene in der zweiten Lage parallel zur ersten, liefert
sie keine zusätzliche Bedingung; eine reine Verschiebung hilft nicht. In seinen Versuchen
scheiterten bei 5° Kippung zwischen den Lagen 40 % der Durchläufe, am besten war es um 45° [5].

![Das Blatt gerade gehalten und um 45° gekippt, jeweils gesehen von einer Kamera mit 1500 Pixeln Brennweite in 0,5 m und einer mit 3000 Pixeln in 1,0 m](bilder/kippen.svg)

Das Bild zeigt den Grund. Blau ist das Optik-Blatt, wie eine Kamera mit 1500 Pixeln Brennweite es
in 0,5 m Abstand sieht; orange gestrichelt, wie eine mit 3000 Pixeln es in 1,0 m sieht. Gerade
gehalten (links) sind beide Bilder deckungsgleich: Die Bildgröße ist $f_\mathrm{px}$ mal Größe
durch Abstand (5.1), und doppelte Brennweite bei doppeltem Abstand ergibt dasselbe. Aus solchen
Bildern lässt sich „große Brennweite, weit weg“ nicht von „kleine Brennweite, nah“ unterscheiden,
gleich wie viele es sind. Gekippt (rechts) liegt eine Kante des Blatts 6 cm näher als die Mitte,
die andere 6 cm ferner. Für die nahe Kamera ist das ein großer Teil des Abstands, für die ferne
ein kleiner: Die nahe Kante ist bei der ersten 1,29-mal so hoch wie die ferne, bei der zweiten
nur 1,14-mal (*eigene Rechnung*, `bilder/zeichnen.py`). Die perspektivische Verkürzung verrät den
Abstand, und mit dem Abstand liegt die Brennweite fest.

**Warum dieses Blatt.** Die Ecken eines Schachbretts lassen sich genauer finden als die Ecken
einzelner Codes; ein reines Schachbrett muss aber ganz im Bild sein. Das ChArUco-Blatt setzt
kleine Codes in die weißen Felder: Sie sagen, welche Ecke welche ist, und so zählt das Blatt auch,
wenn es zum Teil aus dem Bild ragt oder die Hand es verdeckt [6]. Nur so kommen die Ecken des
Blatts bis in die Ecken des Bildes, wo die Verzeichnung am größten ist (5.2). Die Codes sind
ArUco-Marken [7]. Ein Ausschnitt eines solchen Musters steht im Bild zu
[Kapitel 4](04-zeit-verschluss-flimmern.md), Abschnitt 4.1.

**Im Leitstand** (`optik_rechnen` in `src/leitstand/kern/kalibrieren.py`): Aus dem Video werden
fünf Bilder je Sekunde durchsucht. Bilder mit zu wenigen Ecken fallen weg; aus dem Rest werden
höchstens 60 gewählt, in denen das Blatt möglichst verschieden liegt. Nach der ersten Rechnung
fliegen Bilder hinaus, deren Fehler mehr als das Dreifache des Medians beträgt, dann wird noch
einmal gerechnet.

## 5.4 Der Rückprojektionsfehler

Mit den gefundenen Parametern lässt sich die Probe machen: Jede Ecke des Blatts wird mit dem
Modell zurück ins Bild gerechnet (daher der Name) und mit der Stelle verglichen, an der sie im
Bild gefunden wurde. Der Abstand der beiden Stellen ist der Fehler dieser Ecke [11].

![Links gefundene und gerechnete Ecken eines Bildes mit vergrößert gezeichneter Abweichung, rechts eine Ecke im Pixelraster](bilder/rueckprojektion.svg)

Als eine Zahl für die ganze Kalibrierung dient die Wurzel aus dem Mittel der quadrierten
Abstände über alle $n$ Ecken aller Bilder, in Pixeln (englisch RMS, root mean square):

$$e = \sqrt{\frac{1}{n}\sum_i d_i^2}$$

mit dem Abstand $d_i$ zwischen gefundener und gerechneter Stelle der Ecke $i$. So rechnet OpenCV
den Rückgabewert von `calibrateCamera`: An gewürfelten Daten stimmte er mit dieser Formel auf fünf
Stellen überein (OpenCV 5.1.0, Probe mit `uv run python` am 21.12.2026: 0,67607 gegen 0,67607).
Zwei Folgerungen aus der Formel: Der Abstand zählt in beiden Richtungen zusammen; ein Fehler von
0,72 Pixeln heißt rund 0,5 Pixel je Richtung ($0{,}72/\sqrt{2}$). Und weil quadriert wird, wiegen
wenige große Abweichungen schwer; deshalb sortiert der Leitstand Bilder mit auffällig großem
Fehler einmal aus (5.3).

Die Anleitung nennt als Ziel unter 0,5 Pixel; über 1 Pixel wiederholen. Stand 20.12.2026
(`android/README.md`, Prüfliste 14): Pixel 10 0,72 px aus 59 Bildern mit 100 % Bildfläche; Xiaomi
11T 0,88 px aus 33 Bildern mit 54 %.

Was den Fehler treibt, mit den Kapiteln, in denen die Größe gerechnet ist:

| Ursache | Größe | Abhilfe |
|---|---|---|
| Bewegungsunschärfe | 2,8 px bei 5 ms und 0,3 m/s in 0,8 m ([Kapitel 4](04-zeit-verschluss-flimmern.md)) | langsamer, kürzer belichten, mehr Licht |
| Scherung durch Rolling Shutter | bis einige Pixel, je nach Durchlaufzeit (Kapitel 4) | langsamer |
| Fehlfokus | 3 bis 6 px Scheibchen in 0,6 bis 1 m bei Fokus auf 3,8 m ([Kapitel 3](03-fokus-schaerfentiefe.md)) | nicht näher als 0,6 m |
| Blatt nicht eben | *nicht gemessen* | auf steifen Karton, nicht gewellt |
| Rauschen | bei 5 ms in Zimmerlicht hoch ([Kapitel 1](01-licht-sensor-iso.md)) | mehr Licht |

Unschärfe und Fehlfokus verbreitern die Kanten gleichmäßig und verschieben eine Ecke im Mittel
wenig; die Scherung verschiebt sie gerichtet. *Deutung, nicht gemessen:* Sie ist deshalb der
wahrscheinlichere Grund für einen Fehler, der trotz scharfem Bild über 0,5 Pixel bleibt.

**Ein kleiner Fehler ist kein Beweis.** Der Fehler sagt, wie gut das Modell die Bilder
wiedergibt, aus denen es gerechnet wurde. Er sagt nicht, ob es für andere Stellen des Bildes
oder des Raums stimmt. Am 20.12.2026 ergab der Schritt „Lage“ 0,15 Pixel Fehler und einen Abstand
der Kameras von 0,13 m, wo sie allein in der Höhe 38 cm auseinanderstanden (Prüfliste 15). Das
Modell kann zu wenigen, einseitigen Daten sehr gut passen und trotzdem falsch sein; das Bild zu
5.3 links ist so ein Fall, dort passen zwei ganz verschiedene Kameras gleich gut. Deshalb gehören
zu jedem Ergebnis die Gegenproben der Anleitung: Abstand von Linse zu Linse und Höhe über dem
Boden gegen das Maßband.

## 5.5 Wovon die Optik abhängt

| Änderung | Wirkung | Beleg |
|---|---|---|
| anderer Fokus | Brennweite in Pixeln ändert sich um rund 0,5 % je Dioptrie (Pixel 10) | Kapitel 3, *eigene Rechnung* |
| Zoom, anderes Objektiv | andere Brennweite, bei Objektivwechsel auch andere Verzeichnung und Bildmitte | [Kapitel 2](02-brennweite-sensorgroesse.md); Android-Doku zu `CONTROL_ZOOM_RATIO` |
| andere Auflösung oder Bildrate | Skalierung; möglicherweise anderer Sensorausschnitt | *ungeprüft* |
| optische Stabilisierung an | Die Bildmitte wandert von Bild zu Bild: Android gibt die Verschiebung in Pixeln an, Beispiel der Doku: Verschiebung (3, 0) setzt die optische Mitte von (1000, 500) auf (1003, 500) | [8] |
| elektronische Stabilisierung an | Das Bild wird je Bild verzerrt und beschnitten; die Vorschau-Stabilisierung darf bis zu 20 % des Bildfelds kosten | [9] |
| Entzerrung des Handys anders | andere Rest-Verzeichnung | [4] |
| Temperatur, Lage des Handys | Fokus wandert bei nicht kalibrierten Objektiven | [Kapitel 3](03-fokus-schaerfentiefe.md), 3.6 |

**Stabilisierung** soll das Zittern der Hand ausgleichen, und sie tut das auf zwei Arten, die
beide die Optik verändern:

![Links eine seitlich verschobene Linse, die den Bildpunkt auf dem Sensor mitnimmt; rechts ein Ausschnitt, der von Bild zu Bild über das Sensorbild wandert](bilder/stabilisierung.svg)

- **Optisch** (OIS, optical image stabilization): Die Stabilisierung verändert den Lichtweg zum
  Sensor. Eine beweglich gelagerte Linse wird quer zur optischen Achse verschoben, oder der
  Sensor selbst; Drehratensensoren messen dazu das Wackeln [12]. Im Bild links: Wandert die
  Linse nach oben, wandert der Punkt mit, an dem die optische Achse den Sensor trifft. Das ist
  der Hauptpunkt $(c_x, c_y)$ aus 5.1, und er ändert sich damit von Bild zu Bild.
- **Elektronisch** (EIS): Ausgegeben wird nur ein Ausschnitt des Sensorbilds, und der Ausschnitt
  wird von Bild zu Bild so verschoben, dass das Motiv stehen bleibt (Beschreibung nach [12],
  dort nur als Zusammenfassung gelesen). Der Rand des Sensors dient als Reserve, deshalb kostet
  diese Art Bildfeld [9]. Für das Modell heißt das wieder: ein anderer Hauptpunkt in jedem Bild,
  dazu je nach Verfahren eine Verzerrung.

Zur optischen Stabilisierung gibt es eine Arbeit, die das Problem benennt: Sie ändere die
inneren Parameter fortlaufend und behindere damit Lageschätzung und 3D-Rekonstruktion [10]. Der
Agent schaltet beide Arten aus, bei jeder Anfrage (`grundregeln` in `Kamera2.kt`:
`CONTROL_VIDEO_STABILIZATION_MODE_OFF` und, wo das Gerät es anbietet,
`LENS_OPTICAL_STABILIZATION_MODE_OFF`), und die Antwort auf „Einstellen“ nennt, ob es gelang
(`stabilisierung`). Das Pixel 10 hat an der Hauptkamera eine optische Stabilisierung, das Xiaomi
11T keine ([Kapitel 2](02-brennweite-sensorgroesse.md)).

Für Erklärvideos aus der Hand gilt das Gegenteil: Dort ist Stabilisierung erwünscht
([Kapitel 9](09-praxis-handy.md)).

## 5.6 Lage der Kameras

Für die Rekonstruktion in 3D braucht jede Kamera ihre Lage im selben Koordinatensystem, also
ihr $R$ und $t$ aus 5.1. Der Leitstand gewinnt sie aus einem Blatt bekannter Größe, das alle
Kameras gleichzeitig filmen (`docs/kalibrieren.md`, „Lage-Blatt“ und „Boden-Blatt“).

![Draufsicht: zwei Kameras sehen dasselbe Blatt; aus der Lage des Blatts vor jeder Kamera folgt die Lage der Kameras zueinander](bilder/lage.svg)

Der Gedanke in zwei Schritten:

1. **Lage des Blatts vor einer Kamera.** Die vier Ecken des Codes liegen auf dem Blatt an
   bekannten Stellen. Mit der Optik der Kamera wird jeder Bildpunkt zu einem Strahl (5.1). Es
   gibt nur eine Lage des Blatts, bei der seine vier Ecken auf den vier Strahlen liegen: Wie groß
   der Code im Bild ist, sagt den Abstand, und wie er verzerrt ist, sagt die Neigung.
2. **Lage der Kameras zueinander.** Sehen zwei Kameras dasselbe Blatt im selben Augenblick, kennt
   jede die Lage des Blatts in ihrem eigenen Koordinatensystem. Das Blatt ist dasselbe, also
   lässt sich von der einen Kamera über das Blatt zur anderen rechnen. Aus vielen Bildern wird
   gemittelt und verfeinert.

Der Maßstab kommt allein aus der gedruckten Kantenlänge des Codes. Die Rechnung nimmt 168 mm an.
Hat der Drucker das Blatt mit „Seite anpassen“ auf 97 % verkleinert, ist der Code nur 163 mm
groß und erscheint im Bild kleiner; die Rechnung hält ihn für weiter entfernt, und alle Abstände
kommen um 3 % zu groß heraus, aus 3,00 m werden 3,09 m (*eigene Rechnung:* Der gerechnete Abstand
ist proportional zur angenommenen Kantenlänge geteilt durch die Größe im Bild). Der Strich von
100 mm auf jedem Blatt ist dafür da, das vor der Aufnahme zu bemerken.

Drei Dinge müssen für die Lage stimmen, und jedes hat sein Kapitel: die Optik (dieses), die
Gleichzeitigkeit (Zeit je Bild, [Kapitel 4](04-zeit-verschluss-flimmern.md)) und scharfe Bilder des
bewegten Blatts (Kapitel 3 und 4). Zur Aufstellung der Kameras (Winkel zueinander, Abstände)
steht mehr in simulation-research, `mocap/mehrkamera/anforderungen.md`, Abschnitt 5.

## 5.7 Für die Praxis

- Vor dem Kalibrieren festlegen und danach nicht mehr ändern: Objektiv, Auflösung, Hoch- oder
  Querformat, Fokus.
- Blatt in alle Bildecken führen und dabei kippen, bis etwa 45°.
- Langsam bewegen. Kurze Belichtung allein genügt nicht.
- Ergebnis gegen das Maßband prüfen, nicht nur gegen den Fehler in Pixeln.
- Beim Fotografieren mit dem Handy ist von alledem nichts zu sehen, weil das Handy seine eigene
  Optik kennt und das Bild entzerrt. Sichtbar wird Verzeichnung bei Vorsatzlinsen und bei Apps,
  die die Korrektur abschalten.

## Quellen

Gelesen am 20.12.2026 für dieses Tutorial, die Quellen 11 und 12 am 21.12.2026. „Volltext“: als
Text gelesen; „Seite“: Webseite abgerufen und die Stelle darin gefunden; „Zusammenfassung“: nur
Abstract.

1. OpenCV 4.13.0, Dokumentation des Moduls calib3d, „Camera Calibration and 3D Reconstruction“:
   https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html (Quelltext der Seite, gelesen am
   20.12.2026; am 21.12.2026 ließ sich die Seite nicht erneut abrufen, Fehler 403).
2. Android-Entwicklerdoku, `CameraCharacteristics.LENS_INTRINSIC_CALIBRATION` und
   `LENS_DISTORTION`:
   https://developer.android.com/reference/android/hardware/camera2/CameraCharacteristics#LENS_INTRINSIC_CALIBRATION
   (Seite, Stand 17.12.2026).
3. D. C. Brown, „Decentering distortion of lenses“, Photogrammetric Engineering 32(3), 1966,
   444–462, und „Close-range camera calibration“, Photogrammetric Engineering 37(8), 1971,
   855–866 (nur die bibliografischen Angaben geprüft, beide Aufsätze nicht gelesen).
4. Android-Entwicklerdoku, `CaptureRequest.DISTORTION_CORRECTION_MODE`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#DISTORTION_CORRECTION_MODE
   (Seite).
5. Z. Zhang, „A flexible new technique for camera calibration“, IEEE TPAMI 22(11), 2000,
   1330–1334, DOI 10.1109/34.888718; gelesen als Technischer Bericht MSR-TR-98-71:
   https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/tr98-71.pdf (Volltext,
   Abschnitte 4 und 5.1).
6. OpenCV, „Detection of ChArUco Boards“:
   https://docs.opencv.org/4.x/df/d4a/tutorial_charuco_detection.html (Quelltext der Seite).
7. S. Garrido-Jurado, R. Muñoz-Salinas, F. J. Madrid-Cuevas, M. J. Marín-Jiménez, „Automatic
   generation and detection of highly reliable fiducial markers under occlusion“, Pattern
   Recognition 47(6), 2014, 2280–2292, DOI 10.1016/j.patcog.2014.01.005 (nur die Angaben geprüft,
   nicht gelesen; OpenCV nennt die Arbeit als Grundlage).
8. Android-Entwicklerdoku, `OisSample`:
   https://developer.android.com/reference/android/hardware/camera2/params/OisSample (Seite).
9. Android-Entwicklerdoku, `CaptureRequest.CONTROL_VIDEO_STABILIZATION_MODE` und der Wert
   `PREVIEW_STABILIZATION` in `CameraMetadata`:
   https://developer.android.com/reference/android/hardware/camera2/CaptureRequest#CONTROL_VIDEO_STABILIZATION_MODE
   (Seite).
10. S.-Y. Yeh u. a., „DIME-Net: Neural Network-Based Dynamic Intrinsic Parameter Rectification
    for Cameras with Optical Image Stabilization System“, arXiv:2303.11307, 2023,
    DOI 10.48550/arXiv.2303.11307 (Zusammenfassung).
11. Wikipedia, „Reprojection error“: https://en.wikipedia.org/wiki/Reprojection_error (Seite;
    Einleitung: Abstand im Bild zwischen projiziertem und gemessenem Punkt).
12. Wikipedia, „Image stabilization“: https://en.wikipedia.org/wiki/Image_stabilization (Seite;
    Abschnitte „Optical image stabilization“, „Lens-based“ und „Sensor-shift“ im Wortlaut
    gefunden; „Digital image stabilization“ nur als Zusammenfassung).

Messwerte der eigenen Geräte: `android/README.md`, Prüfliste 14 und 15. Rechnung im Leitstand:
`src/leitstand/kern/kalibrieren.py`. Rechnungen und Bilder dieses Kapitels: `bilder/zeichnen.py`.
