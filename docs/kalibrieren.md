# Kalibrieren mit den drei Blättern

Damit aus mehreren Videos eine Bewegung in 3D wird, muss die Rechnung zwei Dinge kennen: die
Optik jeder Kamera (Brennweite, Verzeichnung) und die Lage der Kameras zueinander und zum Boden.
Beides kommt aus drei Blättern auf A4, die gefilmt werden. Ausgemessen oder angeklickt wird
nichts.

**Stand 20.12.2026:** Die Rechnung ist gebaut und an künstlichen Daten geprüft
(`tests/test_kalibrieren.py`), das Kalibrierfenster mit Attrappen und gezeichneten Videos
(`tests/test_kalibrierfenster.py`); beides an keinem Handy. Abstände und Zeiten unten sind
Vorgaben aus der Simulation (`src/leitstand/kern/tafel.py`), keine Messwerte. Die Prüfung an
echten Aufnahmen steht als Punkt 14 und 15 in der Prüfliste (`android/README.md`).

Kalibriert wird im Fenster „Kalibrieren …“ (Knopf neben dem Ort): ein Knopf je Schritt. Hinter
jedem Knopf macht der Leitstand selbst eine kurze Aufnahme, holt sie, rechnet und löscht das
Video wieder. Aufnahmen anlegen und von der Kommandozeile rechnen muss niemand mehr; es geht
weiterhin (Abschnitt „Von Hand“).

**Ohne Kalibrierung aufnehmen:** Wer nur Videos aus mehreren Perspektiven zur selben Zeit
braucht, zur Dokumentation und ohne Auswertung in 3D, lässt das alles weg: im Hauptfenster
„Einstellen“, dann Start. Die Zeile unter dem Ort nennt den Stand der Kalibrierung; sie sperrt
nichts.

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
2. Im Hauptfenster den **Ort** wählen oder mit „neuer Ort …“ anlegen, dann „Kalibrieren …“.
3. **1 Fokus**, „messen und merken“: vorher ein Ziel an den Platz stellen, an dem später die
   Bewegung ist. Dauert wenige Sekunden. Danach steht das Hauptfenster auf „gemerkten Wert
   nehmen“, und so bleibt es für alle weiteren Aufnahmen an diesem Ort.
4. **2 Optik**, „aufnehmen“ je Kamera (Abschnitt „Optik-Blatt“).
5. **3 Lage**, „aufnehmen“ (Abschnitt „Lage-Blatt“). Ab hier die Kameras nicht mehr berühren.
6. **4 Boden**, „aufnehmen“ (Abschnitt „Boden-Blatt“).
7. Im Hauptfenster „Einstellen“, dann Start. Aufnahmen am selben Ort bekommen die Kalibrierung
   von selbst.

Hinter jedem Schritt steht, ob er erledigt ist: ✓ mit den Zahlen der Rechnung, ○ offen, oder
! mit dem Grund, warum er wiederholt werden sollte (Fehler zu groß, Fokus seither neu gemessen,
Optik nach der Lage neu gerechnet). Der Stand gilt für die gewählten Kameras und die gewählte
Auflösung.

Vor dem ersten Schritt stellt das Fenster die Kameras selbst ein: mit dem gemerkten Fokus und
höchstens 5 ms Belichtung, damit das bewegte Blatt nicht verwischt (Abschnitt „Am Bildschirm
mitsehen“, letzter Absatz). Darum verlangt das Hauptfenster nach dem Kalibrieren einmal
„Einstellen“, bevor es aufnimmt.

**Zu dunkel bei 5 ms:** Kann der Sensor eines Handys die kurze Belichtung nicht ausgleichen,
wird sein Bild dunkel, und das Blatt wird dort nur noch nah vor der Kamera erkannt (Ben,
20.12.2026, Xiaomi 21081111RG im Wohnzimmer; die Lage kam damit falsch heraus). Das
Kalibrierfenster sieht das an der Antwort des Handys (`helligkeit`, App ab dem Release nach
v0.2.0) und lässt dann nur dieses Handy länger belichten, so lang wie nötig, höchstens 20 ms;
es steht im Protokoll. Länger belichtet verwischt das bewegte Blatt mehr: dort langsamer
bewegen. Die 20 ms sind eine Vorgabe, an keinem Handy gemessen. Bleibt ein Bild trotzdem zu
dunkel, hilft mehr Licht oder „je Kamera …“ im Hauptfenster (Abschnitt „Einstellungen je
Kamera“).

**Abbrechen:** „✕ Abbrechen“ im Kalibrierfenster (oder neben dem Fortschritt im Hauptfenster)
bricht den laufenden Schritt ab, während der Aufnahme wie während der Rechnung. Die kurze
Aufnahme wird auf den Handys gelöscht, nichts wird gerechnet oder gemerkt; was vorher für den
Ort gerechnet war, gilt weiter. Eine Rechnung hört an der nächsten Stelle auf, an der sie ihren
Stand meldet (je Bild beim Suchen der Blätter; die Optik selbst rechnet einige Sekunden zu Ende).

Die Zeit zwischen dem Ende eines Schritts und seinem Ergebnis (Video holen, Blätter in jedem
Bild suchen) ist an Handys *ungemessen*; der Fortschritt steht in der Zeile über dem Protokoll
des Hauptfensters. Am Laptop braucht die Suche für Lage und Boden je Kamera etwa so lange,
wie das Video dauert, solange kein Blatt im Bild ist, und knapp halb so lange, solange eines
zu sehen ist (20.12.2026, an einer Aufnahme mit ruhig liegendem Boden-Blatt gemessen;
`docs/plan.md`, „Blätter schneller suchen“). Scheitert ein Schritt, steht der Grund im
Kalibrierfenster und im Protokoll.
Mit dem Haken „Videos der Schritte behalten“ bleibt die kurze Aufnahme zum Nachsehen in der
Ablage liegen (`…_kal_optik`, `…_kal_lage`, `…_kal_boden`); sonst wird sie in jedem Fall
gelöscht.

## Optik-Blatt

Ein Schritt je Kamera; es nimmt nur diese Kamera auf. Das große Vorschaubild mit der
Abdeckung öffnet sich von selbst. Der Schritt endet, wenn dort 80 % der Felder grün sind,
frühestens nach 30 s (das Kippen zählt die Abdeckung nicht mit) und spätestens nach 90 s, oder
mit „Schritt beenden und rechnen“.

Liefert die Kamera während der Aufnahme kein Vorschaubild, sagt das Kalibrierfenster es oben
und im Schritt, öffnet kein großes Bild und nimmt 45 s auf; das Blatt wird dann ohne Bild
geführt. So ist es bei der alten App (Protokoll 1), die auch die kurze Belichtung nicht kennt
(Xiaomi 21081111RG, 20.12.2026: 10 ms statt 5 ms, `aufnahme.json` von
`2026-12-20_095401_kal_optik`). Besser erst die App aktualisieren (`android/README.md`,
„Aktualisieren“).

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
Protokoll 2 und bei Webcams; 18.12.2026 nur an der Attrappe geprüft, an keinem Handy). Im
Schritt „Optik“ öffnet sich das große Bild von selbst und läuft während der Aufnahme weiter,
etwa drei Bilder je Sekunde. Das Fenster so stellen, dass es von der Kamera aus zu sehen ist.
Außerhalb des Kalibrierfensters öffnet ein Klick auf das Vorschaubild dasselbe große Bild.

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

## Lage-Blatt

Schritt „3 Lage“; alle gewählten Kameras nehmen zugleich auf:

- **Dauer:** Der Schritt läuft 60 s und endet von selbst; mit „Schritt beenden und rechnen“
  (oder „Stopp“ im Hauptfenster) früher. Das Blatt etwa 40 s tragen.
- **Weg:** langsam durch den ganzen Raum, in dem später die Bewegung ist. Vom Boden bis über
  Kopf, von links nach rechts, von vorn nach hinten.
- **Richtung:** Die Vorderseite zeigt zu **beiden Kameras zugleich**, also in die Mitte zwischen
  ihnen. Es zählen nur Bilder, in denen zwei Kameras den Code im selben Augenblick sehen.
  Nötig sind mindestens 30 solche Bilder, mehr ist besser.
- **Halten:** oben oder unten, dort ist der weiße Rand 6 cm breit. An den Seiten sind es nur
  2 cm; Finger auf dem Code oder dem Rand direkt daneben verhindern die Erkennung.
- **Entfernung:** in der Simulation bis 4–5 m erkannt (1080 × 1920).

Während der Aufnahme zählt das Kalibrierfenster, in wie vielen Vorschaubildern zwei Kameras das
Blatt zugleich sehen. Das ist eine Hilfe, keine Messung: Bleibt die Zahl bei null, zeigt das
Blatt nicht zu beiden Kameras. Die Rechnung nimmt das Video, nicht die Vorschau.

Zur Kontrolle den Abstand von Linse zu Linse mit dem Maßband messen; das Ergebnis des Schritts
nennt ihn („Abstand cam01–cam02“).

**„Die Lage ist unsicher“:** Der Fehler im Bild allein sagt nicht, ob die Lage stimmt. Sieht
das Kamerapaar das Blatt nur an einem Fleck, passen viele Lagen fast gleich gut zu den Bildern
(Ben, 20.12.2026: 13 cm Abstand gerechnet bei 0,15 px Fehler im Bild; die Kameras standen allein
in der Höhe 38 cm auseinander). Darum prüft die Rechnung dreierlei und warnt, wenn eines nicht
stimmt; der Schritt steht dann auf „wiederholen“:

- Aus jedem zweiten Bild, einmal den geraden und einmal den ungeraden, muss derselbe Abstand
  der Kameras herauskommen (auf 10 %).
- Das Blatt muss überall im Raum gleich groß herauskommen (16. bis 84. Perzentil der Seite
  höchstens 5 % auseinander).
- Das Blatt muss in mindestens zwei Richtungen über 0,5 m getragen sein.

Die Schwellen sind an künstlichen Daten gewählt (`tests/test_kalibrieren.py`), an keiner echten
Aufnahme geprüft. Seit dem 20.12.2026 beginnt die Rechnung außerdem zweimal: einmal aus der
Epipolargeometrie und einmal aus der Lage des Blatts vor jeder Kamera (bekannte Seitenlänge);
es gilt die Lösung, zu der alle Punkte besser passen.

## Boden-Blatt

Schritt „4 Boden“, nach der Lage; die Kameras dazwischen nicht bewegen. Der Schritt läuft 45 s
und endet von selbst oder mit „Schritt beenden und rechnen“.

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
- Der Boden wird der letzten Lage des Orts nachgetragen (Nullpunkt und Senkrechte); die Lage
  der Kameras zueinander bleibt, wie sie ist. Der Schritt lässt sich allein wiederholen.
- Liegt das Boden-Blatt schon während des Schritts „Lage“ im Bild, wird es dort mitgerechnet,
  und der Boden ist danach schon erledigt.

## Einstellungen je Kamera

„je Kamera …“ neben „Belichtung“ im Hauptfenster. Gemeinsam bleiben Auflösung, Bildrate und
Start: Daran hängen der Takt der Bilder und der Zuschnitt. Je Kamera wählbar ist nur, was die
Kopplung nicht stört:

| Feld | Wirkung | Kalibrierung danach |
|---|---|---|
| Belichtung (längste) | kürzer: weniger verwischt, mehr Verstärkung oder dunkler | gilt weiter |
| Helligkeit (−2 bis +2 Blendenstufen) | heller oder dunkler als die Automatik des Handys | gilt weiter |
| Verstärkung (ISO höchstens) | weniger Rauschen; was fehlt, bringt längere Belichtung | gilt weiter |
| Fokus (gemerkter Wert des Orts) | von Hand statt gemessen | **Optik und Lage wiederholen** |

„Übernehmen und einstellen“ merkt die Werte je Handy (Geräteliste, auch über das Ende des
Programms) und stellt alle gewählten Kameras neu ein; die Spalte „zuletzt eingestellt“ zeigt,
was das Handy danach meldet, mit der erreichten Helligkeit. Ein von Hand gesetzter Fokus zählt
wie ein neu gemessener: Die Zeilen von Optik und Lage zeigen danach „Fokus seither neu
gemessen: wiederholen“, und das Hauptfenster steht auf „gemerkten Wert nehmen“. Beim
Kalibrieren gelten Helligkeit und Verstärkung der Kamera mit; die Belichtung geht dort immer
von höchstens 5 ms aus. Helligkeit und Verstärkung brauchen die App ab dem Release nach
v0.2.0; an keinem Handy geprüft (Stand 20.12.2026).

## Ergebnis

Woran man ein gutes Ergebnis erkennt (Zeile des Schritts im Kalibrierfenster, ausführlich im
Protokoll des Hauptfensters):

| Schritt | Ausgabe | Gut |
|---|---|---|
| Optik | „Fehler … px“ | unter 0,5 px (über 1 px: wiederholen) |
| Optik | „Bildfläche … %“ | über 70 % |
| Lage | „Fehler im Bild … px“ | unter 1 px |
| Lage | „Seite des Codes …–… mm“ (Protokoll) | um 168 mm |
| Lage | „Abstand cam01–cam02“ | wie mit dem Maßband gemessen |
| Lage | keine Warnung „Die Lage ist unsicher“ | sonst Blatt durch mehr Raum tragen, mehr Licht |
| Boden | „Ebene durch 3 Stellen“ | drei Stellen, keine Warnung |
| Boden | „… m über dem Boden“ je Kamera (Protokoll) | wie die Höhe der Linse, gemessen |

Wo das Ergebnis liegt:

- Fokus: `<Ablage>/orte/<Ort>/fokus.json`
- Optik: `<Ablage>/orte/<Ort>/optik.json`
- Lage mit Boden: `<Ablage>/orte/<Ort>/lagen/<Aufnahme>.json`
- Jede Aufnahme am selben Ort, die nach der Lage begonnen hat, bekommt beim Einsammeln
  `calibration/Calib_multicam.toml` (Format von Pose2Sim) in ihren Ordner. Das Protokoll meldet
  „Kalibrierung: Lage aus … zugeordnet“. Wird der Boden später nachgetragen, bekommen die
  Aufnahmen, die schon da sind, die Datei neu.

## Von Hand

Die Schritte gehen auch ohne das Kalibrierfenster, aus gewöhnlichen Aufnahmen: Fokus auf
„gemerkten Wert nehmen“, Belichtung „kurz, höchstens 5 ms“, „Einstellen“, aufnehmen, dann

```bash
uv run python -m leitstand.kern.kalibrieren optik <Ablage>/<Aufnahme>   # Optik-Blatt vor jeder Kamera
uv run python -m leitstand.kern.kalibrieren lage  <Ablage>/<Aufnahme>   # Lage-Blatt, auf Wunsch mit Boden-Blatt
uv run python -m leitstand.kern.kalibrieren boden <Ablage>/<Aufnahme>   # Boden-Blatt allein, nach einer Lage
```

In einer Aufnahme für `lage` darf das Boden-Blatt am Anfang an drei Stellen liegen; dann
braucht es keine eigene für `boden`. Die Aufnahme der Lage behält dabei
`calibration/Calib_multicam.toml` und `kalibrierung.json` mit den Fehlern.

## Wann neu kalibrieren

| Was sich geändert hat | Schritte wiederholen | Zeigt das Fenster es an? |
|---|---|---|
| Eine Kamera wurde verschoben, gedreht oder angestoßen | Lage und Boden | nein |
| Anderes Handy, andere Auflösung | Optik, Lage und Boden | ja, Schritte stehen auf „offen“ |
| Hoch statt quer | Optik, Lage und Boden | nein (das Fenster kennt vor der Aufnahme nur die Auflösung) |
| Fokus an diesem Ort neu gemessen, anderer Wert | Optik, Lage und Boden | ja, „!“ mit Grund |
| Optik einer Kamera neu gerechnet | Lage und Boden | ja, „!“ an der Lage |
| Neuer Ort | alles | ja, alles „offen“ |
| Nichts, die Kameras stehen fest | nichts | — |

Ob eine Kamera zwischen zwei Aufnahmen verstellt wurde, kann die Rechnung nicht erkennen. Im
Zweifel Lage und Boden wiederholen; zusammen dauern die Aufnahmen keine zwei Minuten. Einen
Hinweis gibt nur der Schritt „Boden“: Passt das Boden-Blatt nicht zur Lage, warnt er.

Ein Ort, der nicht mehr gebraucht wird, lässt sich im Hauptfenster mit „löschen …“ neben dem
Ort entfernen: Gelöscht werden sein gemerkter Fokus, seine Optik und seine Lagen. Aufnahmen
bleiben, auch die Kalibrierdatei, die ihnen schon zugeordnet ist.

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
| „Bodenblatt in keinem Bild von zwei Kameras zugleich gesehen“ | Boden-Blatt näher an die Kameras, zur Seite treten; steht „passen nicht zur Lage“ dabei: Lage wiederholen |
| „Das Bodenblatt misst … mm statt 168“ | die Lage stimmt nicht (unsicher gerechnet, oder eine Kamera seither bewegt): Abstand der Kameras gegen das Maßband prüfen, Lage wiederholen, dann Boden |
| „Die Lage ist unsicher, der Abstand der Kameras kann falsch sein“ | Lage-Blatt durch den ganzen Raum tragen, nah und fern, hoch und tief; prüfen, ob eine Vorschau dunkel ist (dann mehr Licht oder „je Kamera …“); danach den Abstand gegen das Maßband prüfen |
| „… nur … % der gemessenen Helligkeit“ / Zustand „zu dunkel“ | der Sensor gleicht die kurze Belichtung nicht aus: mehr Licht, oder unter „je Kamera …“ länger belichten oder die Helligkeit anheben |
| „belichtung_korrektur … gilt hier nicht“ | die App auf diesem Handy ist älter als die Einstellung: aktualisieren (`android/README.md`, „Aktualisieren“) |
| Das große Bild bleibt schwarz, oder „kein Vorschaubild während der Aufnahme“ | alte App (Protokoll 1) auf diesem Handy: App aktualisieren; bis dahin das Blatt ohne Bild führen |
| „kein Fokus gemerkt: erst Schritt 1“ | im Kalibrierfenster „1 Fokus“, „messen und merken“ |
| „Erst die Optik von …“ / „Erst die Lage“ | die Schritte der Reihe nach |
| „keine Optik gerechnet“ | im Protokoll steht der Grund je Kamera; meist die erste Zeile dieser Tabelle |
| „Der Ort ist seit dem Einstellen gewechselt“ | erst „Einstellen“, dann Start |
| „Die Kameras sind noch für das Kalibrieren eingestellt“ | erst „Einstellen“ (übliche Belichtung), dann Start |
