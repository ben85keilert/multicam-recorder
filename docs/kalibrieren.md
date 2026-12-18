# Kalibrieren mit den drei Blättern

Damit aus mehreren Videos eine Bewegung in 3D wird, muss die Rechnung zwei Dinge kennen: die
Optik jeder Kamera (Brennweite, Verzeichnung) und die Lage der Kameras zueinander und zum Boden.
Beides kommt aus drei Blättern auf A4, die gefilmt werden. Ausgemessen oder angeklickt wird
nichts.

**Stand 18.12.2026:** Die Rechnung ist gebaut und an künstlichen Daten geprüft
(`tests/test_kalibrieren.py`), an keinem Handy. Abstände und Zeiten unten sind Vorgaben aus der
Simulation (`src/leitstand/kern/tafel.py`), keine Messwerte. Die Prüfung an echten Aufnahmen
steht als Punkt 14 und 15 in der Prüfliste (`android/README.md`).

## Die drei Blätter

| Blatt | Datei in `docs/tafeln/` | Wozu | Wie oft |
|---|---|---|---|
| **Optik** (Schachbrett mit kleinen Codes) | `tafel_optik.pdf` | Brennweite und Verzeichnung jeder Kamera | einmal je Handy und Ort |
| **Lage** (ein großer Code, Nummer 40) | `tafel_lage.pdf` | wo die Kameras zueinander stehen, und der Maßstab | bei jedem Aufbau |
| **Boden** (ein großer Code, Nummer 41) | `tafel_boden.pdf` | Boden, Nullpunkt und Senkrechte | zusammen mit der Lage |

## Blätter vorbereiten

1. In **100 %** drucken, nicht „an Seite anpassen“.
2. Den Strich unten auf jedem Blatt nachmessen: Er muss **100 mm** lang sein. Stimmt er nicht,
   sind später alle Längen um denselben Anteil falsch.
3. Matt drucken und glatt auf festen Karton kleben. Den weißen Rand nicht abschneiden.
4. Die Blätter müssen eben bleiben. Ein gewölbtes Blatt verfälscht das Ergebnis.

Laminieren geht nur mit matter Folie; glänzende Folie spiegelt, und im Spiegelbild der Lampe
wird der Code nicht erkannt (*nicht ausprobiert*).

## Reihenfolge

1. Kameras so aufstellen, wie sie später filmen. Ausrichtung (hoch oder quer) und Auflösung
   wählen und dabei bleiben.
2. Im Fenster den **Ort** wählen oder mit „neuer Ort …“ anlegen.
3. Fokus messen: ein Ziel an den Platz stellen, an dem später die Bewegung ist. Fokus „messen
   und merken“, dann „Einstellen“. Das dauert wenige Sekunden und ist fertig, wenn im Protokoll
   je Handy „Fokus … gemerkt“ steht.
4. Fokus auf „gemerkten Wert nehmen“ stellen, „Einstellen“. So bleibt es für alle weiteren
   Aufnahmen an diesem Ort.
5. Aufnahme `optik` (Abschnitt „Optik-Blatt“).
6. Aufnahme `lage` (Abschnitte „Boden-Blatt“ und „Lage-Blatt“). Ab hier die Kameras nicht mehr
   berühren.
7. Rechnen (Abschnitt „Rechnen“).
8. Normale Aufnahmen am selben Ort bekommen die Kalibrierung von selbst.

## Optik-Blatt

Eine Aufnahme für alle Kameras: Start, das Blatt vor der ersten Kamera bewegen, dann vor der
zweiten, Stopp. Was die jeweils andere Kamera dabei sieht, ist gleichgültig.

- **Abstand:** 0,6–1 m vor der Kamera. Das Blatt ist ganz im Bild und füllt etwa ein Drittel
  bis die Hälfte davon.
- **Dauer:** 30–40 s je Kamera.
- **Bewegung:** langsam, sonst verwischt das Bild. Das Blatt in alle vier Bildecken und an alle
  Ränder führen.
- **Kippen:** nach links, rechts, oben und unten, deutlich (30–45°). Das ist das Wichtigste:
  Bei einem immer gerade gehaltenen Blatt lässt sich „große Brennweite, weit weg“ nicht von
  „kleine Brennweite, nah“ unterscheiden. Erst am gekippten Blatt ist eine Kante näher als die
  andere, und daraus ergibt sich die Brennweite.
- **Abstand wechseln:** nur innerhalb von 0,6–1 m, mal näher, mal weiter. Nah reicht das Blatt
  bis an den Bildrand, wo die Verzeichnung am stärksten ist; weiter weg ist es schärfer und
  kommt leichter in die Ecken. Näher als 0,6 m wird es bei festem Fokus zu unscharf
  (*ungeprüft, wo die Grenze an den Handys liegt*).
- **Halten:** am Rand. Ein paar verdeckte Felder stören nicht.
- **Licht:** hell und gleichmäßig, keine Spiegelung auf dem Blatt.

Die Rechnung nimmt fünf Bilder je Sekunde und braucht mindestens 10 Bilder mit erkanntem Blatt,
besser 30.

### Am Bildschirm mitsehen

Wer mit dem Blatt vor der Kamera steht, sieht am Leitstand, wo es im Bild liegt (ab der App mit
Protokoll 2 und bei Webcams; 18.12.2026 nur an der Attrappe geprüft, an keinem Handy):

1. Im Fenster den Haken „Vorschau auch während der Aufnahme“ gesetzt lassen und bei
   „Belichtung“ „kurz, höchstens 5 ms“ wählen, dann „Einstellen“.
2. Auf das Vorschaubild der Kamera klicken: Es öffnet sich groß in einem eigenen Fenster. Das
   Fenster so stellen, dass es von der Kamera aus zu sehen ist.
3. Start. Das große Bild läuft während der Aufnahme weiter, etwa drei Bilder je Sekunde.

Das Bild ist in 4 × 6 Felder geteilt. Gelbe Punkte sind die erkannten Ecken des Blatts; ein Feld
wird grün, sobald dort Ecken lagen. Ziel: alle Felder grün, auch die in den Bildecken. Die Zeile
darunter nennt den Anteil; die Rechnung der Optik warnt unter 70 %. „spiegeln“ zeigt das Bild
wie einen Spiegel: Das Blatt wandert in die Richtung, in die man es bewegt. „Abdeckung von
vorn“ beginnt die Zählung neu, etwa vor der nächsten Kamera.

Die Anzeige ist eine Hilfe, keine Messung: Sie rechnet am kleinen Vorschaubild (960 Pixel
breit) und erkennt das Blatt dort seltener als die Rechnung im Video. Was grün ist, zählt also
ziemlich sicher; was fehlt, kann im Video trotzdem erkannt sein.

Warum kurz belichten: Bewegt sich das Blatt, verwischt es um Geschwindigkeit mal
Belichtungszeit. Probe mit gezeichneten Bildern (18.12.2026, Brennweite 1400 Pixel angenommen,
Skript nicht im Repo): Das Optik-Blatt in 0,6–1 m wird bis 8 Pixel Verwischung in 81–100 % der
Bilder gefunden, ab 15 Pixel in höchstens 17 %; das Lage-Blatt in 3 m bis 10 Pixel in 92–100 %,
bei 14 Pixel in 8 %. *Eigene Rechnung:* Das Optik-Blatt in 0,8 m mit 0,3 m/s bewegt verwischt
bei 20 ms Belichtung um rund 10 Pixel, bei 5 ms um knapp 3. Der Preis ist ein dunkleres oder
stärker rauschendes Bild (höhere ISO); ob die Codes dann an den Handys noch sicher erkannt
werden, ist *ungeprüft*.

## Boden-Blatt

Das Boden-Blatt kommt am Anfang der Aufnahme `lage` dran.

1. Das Blatt flach auf den Boden legen, bedruckte Seite nach oben, und zur Seite treten.
   **Beide Kameras** müssen es gleichzeitig sehen. 3 s liegen lassen.
2. An zwei weiteren Stellen wiederholen. Die drei Stellen bilden ein **Dreieck**, keine Linie,
   und liegen möglichst 1 m auseinander, mindestens 0,5 m.
3. Danach das Blatt zügig aus dem Bild nehmen und mit der Rückseite nach oben ablegen. Wer es
   mit der Vorderseite zu den Kameras ruhig in der Hand hält, erzeugt eine falsche Bodenstelle.

Hinweise:

- Die **erste Stelle ist der Nullpunkt**. Die X-Achse zeigt entlang der oberen Blattkante, von
  links nach rechts gelesen.
- Lieber näher an den Kameras als weit weg: Ein flach liegendes Blatt sieht die Kamera sehr
  schräg. In der Simulation wurde es bei 1 m Kamerahöhe bis 2 m Entfernung sicher erkannt, bei
  3 m unsicher.

## Lage-Blatt

Direkt danach, in derselben Aufnahme:

- **Dauer:** etwa 40 s.
- **Weg:** langsam durch den ganzen Raum, in dem später die Bewegung ist. Vom Boden bis über
  Kopf, von links nach rechts, von vorn nach hinten.
- **Richtung:** Die Vorderseite zeigt zu **beiden Kameras zugleich**, also in die Mitte zwischen
  ihnen. Es zählen nur Bilder, in denen zwei Kameras den Code im selben Augenblick sehen.
  Nötig sind mindestens 30 solche Bilder, mehr ist besser.
- **Halten:** oben oder unten, dort ist der weiße Rand 6 cm breit. An den Seiten sind es nur
  2 cm; Finger auf dem Code oder dem Rand direkt daneben verhindern die Erkennung.
- **Entfernung:** in der Simulation bis 4–5 m erkannt (1080 × 1920).

Stopp, dann zur Kontrolle den Abstand von Linse zu Linse mit dem Maßband messen.

## Rechnen

Noch von der Kommandozeile, im Fenster gibt es dafür keinen Knopf:

```bash
uv run python -m leitstand.kern.kalibrieren optik <Ablage>/<Aufnahme optik>
uv run python -m leitstand.kern.kalibrieren lage  <Ablage>/<Aufnahme lage>
```

Woran man ein gutes Ergebnis erkennt:

| Schritt | Ausgabe | Gut |
|---|---|---|
| Optik | „Fehler … px“ | unter 0,5 px (über 1 px: wiederholen) |
| Optik | „Bildfläche zu … % abgedeckt“ | über 70 % |
| Lage | „Fehler im Bild … px“ | unter 1 px |
| Lage | „Seite des Codes …–… mm“ | um 168 mm |
| Lage | „Boden: {'art': 'ebene', 'stellen': 3, …}“ | Art `ebene`, drei Stellen, keine Warnung |
| Lage | „Abstand cam01–cam02“ | wie mit dem Maßband gemessen |

Wo das Ergebnis liegt:

- Optik: `<Ablage>/orte/<Ort>/optik.json`
- Lage: `<Aufnahme lage>/calibration/Calib_multicam.toml` (Format von Pose2Sim) und
  `kalibrierung.json` mit den Fehlern
- Jede spätere Aufnahme am selben Ort bekommt beim Einsammeln dieselbe Datei in ihren Ordner
  `calibration/`. Das Protokoll meldet „Kalibrierung: Lage aus … zugeordnet“.

## Wann neu kalibrieren

| Was sich geändert hat | Neu aufnehmen |
|---|---|
| Eine Kamera wurde verschoben, gedreht oder angestoßen | nur `lage` |
| Anderes Handy, andere Auflösung, hoch statt quer | `optik` und `lage` |
| Fokus an diesem Ort neu gemessen | `optik` und `lage` |
| Neuer Ort | alles ab Schritt 2 |
| Nichts, die Kameras stehen fest | nichts |

Ob eine Kamera zwischen zwei Aufnahmen verstellt wurde, kann die Rechnung nicht erkennen. Im
Zweifel die Aufnahme `lage` wiederholen; sie dauert eine Minute.

## Wenn es nicht klappt

| Meldung | Abhilfe |
|---|---|
| „Tafel nur in … Bildern mit mindestens 8 Ecken erkannt“ | Optik-Blatt näher, langsamer, mehr Licht, ohne Spiegelung |
| „Die Tafel war nicht überall im Bild“ | Optik-Blatt weiter in die Bildecken führen |
| „keine Optik für …“ | erst `optik` mit diesem Handy, dieser Auflösung und Ausrichtung an diesem Ort rechnen |
| „mit keiner anderen Kamera genug gemeinsame Bilder des Blatts“ | Lage-Blatt so tragen, dass beide Kameras die Vorderseite sehen |
| „keine Lage gefunden (Blatt zu wenig bewegt?)“ | Lage-Blatt durch mehr Raum tragen, auch in der Tiefe und Höhe |
| „Bodenblatt nirgends ruhig von zwei Kameras gesehen“ | Boden-Blatt näher an die Kameras legen, 3 s liegen lassen, zur Seite treten |
| „Bodenblatt nur an … Stelle(n) oder in einer Linie“ | drei Stellen im Dreieck, weiter auseinander |
| „Der Ort ist seit dem Einstellen gewechselt“ | erst „Einstellen“, dann Start |
