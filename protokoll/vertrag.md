# Vertrag zwischen Leitgerät und Kamera-Agent (Protokoll 2)

Gilt für den Leitstand (Python, `src/leitstand/kern/`), die Android-App (Kotlin, `android/`)
und die Attrappe (`src/leitstand/kern/attrappe.py`). Alle drei prüfen gegen dieselben
Beispiele in `beispiele/` — so wie `gang/kern/datenvertrag.md` in simulation-research Seite und
Rechenkern gleich hält. **Wer hier etwas ändert, ändert die Beispiele mit und erhöht bei
Unverträglichem die Nummer des Protokolls.**

**Protokoll 2 (18.12.2026)** verschlüsselt die Verbindung und verlangt eine Kopplung
(Abschnitt „Sicherheit“); die Wege beginnen mit `/v2/`. Neu sind außerdem `ruhe`, Vorschau
während der Aufnahme, Zoom, Obergrenze der Belichtung und das Fortsetzen abgebrochener
Übertragungen. **Protokoll 1** (App bis `dev-17`): dieselben Befehle unter `/v1/`, HTTP ohne
Verschlüsselung und ohne Kopplung, ohne die neuen Felder und Befehle. Der Leitstand spricht
beide und meldet ein Gerät mit Protokoll 1 als ungesichert; die App spricht nur ihr eigenes.

## Rollen

- **Kamera-Agent:** nimmt auf dem eigenen Gerät auf, kennt nur seine eigene Uhr. Er ist Server
  (HTTP für Befehle und Dateien, UDP für die Uhr) und rechnet nichts um.
- **Leitgerät:** findet die Agenten, misst je Agent den Uhrversatz, gibt Start und Stopp in der
  Uhr des Agenten vor, sammelt Dateien ein und rechnet alle Zeiten auf seine eigene Uhr um.
  Heute der Leitstand am Rechner; später auch ein Handy (M6), dann in Kotlin gegen dieselben
  Beispiele.

Die Umrechnung liegt allein beim Leitgerät (Entscheidung 14.12.2026, *Deutung*): Der Agent
bleibt klein, und die Machbarkeitsanalyse (simulation-research,
`mocap/mehrkamera/machbarkeit-app.md`, Abschnitt 4.2) wird darin abgewandelt, dass nicht der
Agent zum Leitstand misst, sondern der Leitstand zum Agenten. Das Ergebnis ist dasselbe.

## Finden

- mDNS/DNS-SD, Dienst `_multicam._tcp.local.`, Port = HTTP-Port des Agenten.
- TXT-Einträge: `v=2` (Protokoll), `name=<Anzeigename>`, `udp=<Port der Uhr>`,
  `id=<Kennung des Geräts>` (dieselbe wie `geraet.kennung` in `info`; bleibt, wenn sich die
  Adresse ändert).
- Ersatz, wenn mDNS im Netz gesperrt ist: Der Agent zeigt `IP:Port` auf dem Bildschirm, das
  Leitgerät nimmt die Adresse von Hand.

## Sicherheit (ab Protokoll 2)

Ziel: Im selben WLAN kann niemand ohne den Kopplungscode aufnehmen, Dateien holen oder
löschen, und niemand kann mitlesen, was übertragen wird.

- **Verschlüsselung:** Der Agent bedient HTTPS (TLS 1.2 oder neuer) mit einem Zertifikat, das er
  beim ersten Start selbst erzeugt (EC P-256, selbst unterschrieben). Der **Fingerabdruck** ist
  SHA-256 über das Zertifikat in DER, 64 Hex-Zeichen klein. Das Leitgerät prüft keine
  Zertifikatskette und keinen Namen, sondern genau diesen Fingerabdruck.
- **Kopplungscode:** 16 Zeichen aus `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (ohne I, O, 0, 1), vom
  Agenten beim ersten Start gewürfelt und auf seinem Bildschirm gezeigt, in Vierergruppen mit
  Bindestrich. Vor dem Rechnen: Großbuchstaben, alles außer den 32 Zeichen entfernt.
- **Schlüssel des Leitgeräts:** `hex(HMAC-SHA256(Schlüssel = Code, Nachricht =
  "multicam-leitgeraet:" + Fingerabdruck))`. Er geht in jeder Anfrage im Kopf
  `Authorization: Multicam <Schlüssel>` mit. Ohne oder mit falschem Schlüssel antwortet der Agent
  nach einer halben Sekunde mit 401 und `{"ok": false, "fehler": "nicht gekoppelt"}`. Ohne
  Schlüssel geht nur `GET /v2/info`.
- **Beweis des Agenten:** `GET /v2/kopplung` liefert `{"ok": true, "beweis": hex(HMAC-SHA256(Code,
  "multicam-agent:" + Fingerabdruck))}`. Das Leitgerät prüft ihn beim ersten Kontakt und merkt
  sich dann Kennung, Fingerabdruck und Code. Später verlangt es denselben Fingerabdruck; ein
  anderer ist ein Fehler („neu koppeln“), kein stiller Wechsel.
- Weil der Schlüssel am Fingerabdruck hängt, nützt er einer Gegenstelle mit anderem Zertifikat
  nichts. Rechenprobe: `kopplung.json`.
- **Nicht geschützt:** die Uhr (UDP). Sie verrät nur die Zeit des Agenten; eine gefälschte
  Antwort könnte den Versatz einer Aufnahme verderben, aber nichts holen oder löschen. Auch die
  Erreichbarkeit ist nicht geschützt: Wer im WLAN ist, kann den Agenten mit offenen Verbindungen
  bremsen.
- Der Leitstand legt die Kopplungen in `~/.config/multicam-recorder/kopplungen.json` ab (nur für
  den Benutzer lesbar), nie in der Ablage der Aufnahmen und nie im Repo.

## Uhr (UDP)

Zeit des Agenten = `SystemClock.elapsedRealtimeNanos()` (Android), im Leitstand
`time.monotonic_ns()`. Beide laufen gleichmäßig und springen nicht, wenn die Uhrzeit gestellt
wird.

Anfrage, 16 Byte, Big Endian: `"MCU1"` (4 Byte ASCII) · Nummer (uint32) · `t1` des Leitgeräts
(int64, ns; der Agent liest ihn nicht).
Antwort, 16 Byte: `"MCU1"` · dieselbe Nummer · `t2` = Zeit des Agenten beim Empfang (int64, ns).

Das Leitgerät misst `t3` beim Empfang der Antwort und rechnet je Rundlauf
`versatz = t2 − (t1 + t3)/2` (Zeit des Agenten minus Zeit des Leitgeräts), Laufzeit
`t3 − t1`. Es nimmt die schnellsten 20 % von 50 Rundläufen und davon den Median (Verfahren wie
RecSync: „NTP mit Min-Filter“, Paper Akhmetyanov u. a. 2021, und die Genlock-App: „kleinste
Quadrate über die schnellsten“; simulation-research `mocap/mehrkamera/vorhandene-werkzeuge.md`,
Zeilen 106 und 116–117. Begründung, *Deutung*: Bei schnellen Rundläufen sind Hin- und Rückweg
fast gleich lang, dann stimmt die Annahme „Mitte“).
Gemessen wird vor dem Start und nach dem Stopp; aus beiden ergibt sich die Drift, die das
Leitgerät linear herausrechnet.

## Befehle (HTTPS, JSON in UTF-8)

Alle Antworten mit Status 200 tragen JSON (außer Vorschau und Datei). Fehler: Status 4xx/5xx
und `{"ok": false, "fehler": "<Text>"}`.

| Weg | Wozu | Beispiel |
|---|---|---|
| `GET /v2/info` | Gerät, Kennung, Kameras, Fähigkeiten (je Kamera auch `fokus_kalibrierung`, `fokus_naechster`, `zoom_bereich`; der Leitstand verlangt sie nicht) | `info.json` |
| `GET /v2/kopplung` | Beweis, dass der Agent den Code kennt | `kopplung_antwort.json` |
| `GET /v2/zustand` | Zustand, laufende Aufnahme, Bilder, Akku, Wärme | `zustand.json` |
| `POST /v2/einstellen` | Kamera wählen und festlegen; weckt aus der Ruhe | `einstellen.json`, `einstellen_alles.json` → `einstellen_antwort.json` |
| `POST /v2/start` | Aufnahme zur Zeit `start_ns` (Uhr des Agenten) | `start.json` → `ok.json` |
| `POST /v2/stop` | Aufnahme beenden | `stop.json` → `stop_antwort.json` |
| `POST /v2/ruhe` | Kamera jetzt schließen (Körper `{}`) | `ok.json` |
| `GET /v2/vorschau.jpg` | kleines Standbild (JPEG) | — |
| `GET /v2/dateien` | Liste der Dateien mit Größe und SHA-256 | `dateien.json` |
| `GET /v2/dateien/<name>` | Datei holen, auf Wunsch ab einer Stelle | — |
| `DELETE /v2/dateien/<name>` | Datei löschen (erst nach geprüfter Prüfsumme) | `ok.json` |

**Zustände:** `bereit` (Dienst läuft, noch nicht eingestellt, Kamera zu) · `eingestellt` (Kamera
offen und festgelegt, wartet auf Start) · `wartet` (Start angenommen, Zeitpunkt nicht erreicht) ·
`aufnahme` · `ruhe` (war eingestellt, Kamera zum Stromsparen geschlossen) · `fehler`. Nach `stop`
wieder `eingestellt`.

**Einstellen:** `fokus` und `belichtung` sind `"fest"` (mit `fokus_dioptrien` bzw.
`belichtung_ns`/`iso`) oder `"messen_dann_fest"` (kurz automatisch, dann gesperrt).
`fokus_dioptrien` ist eine Zahl ≥ 0 (`einstellen_fokus_fest.json`), 0 = unendlich, in der Einheit,
die `fokus_kalibrierung` in `info` nennt: `APPROXIMATE` und `CALIBRATED` in Dioptrien (1/m),
`UNCALIBRATED` ohne physikalische Einheit (Android-Doku zu
`LENS_INFO_FOCUS_DISTANCE_CALIBRATION`). Der Agent begrenzt den Wert auf `[0, fokus_naechster]`.
Ein fester Fokus dient der Kalibrierung: Der Leitstand misst ihn einmal je Gerät, merkt ihn sich
und gibt ihn danach vor (`src/leitstand/kern/fokus.py`). `belichtung: "fest"` ist noch nicht gebaut.
Stabilisierung ist immer aus, Ton immer aus (MediaRecorder fügt sonst Bilder ein, um den Ton zu
treffen; OpenCamera-Sensors, zitiert in simulation-research `mocap/mehrkamera/klassisch.md`,
Abschnitt 2, Tafel „Klatschen, Ton“). Die Antwort nennt, was tatsächlich gilt. Freiwillig darf sie
mehr nennen: `boost` (Verstärkung nach dem Sensor, ISO-Einheiten/100, Android `CONTROL_POST_RAW_SENSITIVITY_BOOST`)
und `diagnose` (Bereiche des Sensors, Werte der Automatik, Werte nach dem Sperren; Aufbau nicht
festgelegt, nur zum Nachsehen). Der Leitstand legt beides unverändert in `aufnahme.json` ab.

Freiwillige Felder in `einstellen` ab Protokoll 2 (`einstellen_alles.json`); fehlt eines, gilt
die Vorgabe. Die Antwort nennt `zoom`, `vorschau_aufnahme_jedes` und `ruhe_nach_s`, wie sie gelten.
Kann der Agent einen Wert nicht halten, begrenzt er ihn und nennt in der Antwort, was gilt; das
ist kein Fehler. Zahlen dürfen ganz ankommen (`1` statt `1.0`).

| Feld | Bedeutung | Vorgabe |
|---|---|---|
| `zoom` | Zahl aus `zoom_bereich` der Kamera in `info`. Unter 1 schaltet ein Handy mit mehreren Rückkameras auf das Weitwinkel (Android `CONTROL_ZOOM_RATIO`). Fehlt `zoom_bereich`, geht nur 1 | 1 |
| `belichtung_max_ns` | Obergrenze der Belichtung bei `messen_dann_fest`; was fehlt, gleichen ISO und Boost aus, soweit der Sensor reicht. Für Kalibrieraufnahmen (bewegte Tafel) | 0,9 Bilddauer |
| `belichtung_korrektur` | Heller (+) oder dunkler (−) als die Automatik gemessen hat, in Blendenstufen von −4 bis 4: 1 = doppelt so hell. Erst ISO und Boost, dann längere Belichtung bis `belichtung_max_ns` | 0 |
| `iso_max` | Obergrenze der Verstärkung ISO × Boost/100 (ganze Zahl ≥ 1). Was fehlt, bringt längere Belichtung bis `belichtung_max_ns`; danach wird das Bild dunkler | Grenze des Sensors |
| `vorschau_breite` | Mindestbreite des Vorschaubilds in Pixeln (vor dem Drehen); der Agent nimmt die kleinste Größe, die er ab dieser Breite hat. Lehnt die Kamera sie neben dem Video ab, versucht er 640, dann ohne Vorschau | 640 |
| `vorschau_aufnahme_jedes` | Während der Aufnahme geht jedes N-te Bild zusätzlich in die Vorschau; 0 = keine Vorschau während der Aufnahme. Höchstens die Bildrate (mindestens ein Bild je Sekunde); ohne Vorschau gilt 0 | 0 |
| `ruhe_nach_s` | Nach so vielen Sekunden ohne Befehl geht der Agent in die Ruhe; 0 = nie | 900 |

`belichtung_korrektur` und `iso_max` (seit 20.12.2026, ohne neue Nummer des Protokolls: Ein Agent,
der sie nicht kennt, lässt sie liegen) gelten je Kamera; der Leitstand schickt sie nur den
Kameras, für die sie gewählt sind. Legt der Agent Belichtung und ISO selbst fest (Android:
`MANUAL_SENSOR`), nennt die Antwort `belichtung_korrektur`, `iso_max` (wenn verlangt) und
`helligkeit`: den Anteil der Soll-Helligkeit (Belichtung × ISO × Boost der Automatik × 2^Korrektur),
der mit den gesperrten Werten erreicht ist; 1 = erreicht, 0,5 = eine Blendenstufe zu dunkel.
Fehlen die Felder in der Antwort, sind Korrektur und Grenze nicht angewandt; der Leitstand meldet
das. Die Rechnung dazu: `Belichtung.waehlen` in der App, geprüft auf der JVM (`BelichtungTest`),
an keinem Handy.

**Vorschau:** Außerhalb der Aufnahme immer, wenn eingestellt. Während der Aufnahme nur, wenn
`vorschau_aufnahme_jedes` > 0 gilt; sonst 409. In der Ruhe 409 mit `fehler` = `"ruhe"`.

**Ruhe:** Die Kamera wird geschlossen, der Dienst bleibt erreichbar. Gezählt wird ab dem letzten
Befehl (`einstellen`, `start`, `stop`, Datei holen oder löschen); `info`, `zustand`, `vorschau`
und die Dateiliste zählen nicht, sonst hielte ein offener Leitstand die Kamera ewig wach. Nie
während `wartet` oder `aufnahme`. `einstellen` weckt; `start` in der Ruhe antwortet mit Fehler
„erst einstellen“. `zustand` nennt freiwillig `ruhe_in_s` (Sekunden bis dahin, sonst `null`),
`akku_temperatur_c` und `waerme` (0 = keine Drosselung … 6, Android `PowerManager`-Stufen).

**Datei holen ab einer Stelle:** Mit dem Kopf `Range: bytes=<n>-` antwortet der Agent mit 206,
`Content-Range: bytes <n>-<letztes>/<Größe>` und dem Rest der Datei; ist `n` nicht kleiner als die
Größe, mit 416. Andere Formen von `Range` beachtet er nicht (200, ganze Datei). Das Leitgerät
setzt eine abgebrochene Übertragung so fort und prüft am Ende die Prüfsumme über die ganze Datei.

**Start:** `start_ns` liegt mindestens 1 s in der Zukunft (Uhr des Agenten). Liegt er in der
Vergangenheit, antwortet der Agent mit Fehler und nimmt nicht auf.

## Dateien einer Aufnahme

Je Aufnahme und Agent zwei Dateien, Name `<aufnahme_id>.mp4` und `<aufnahme_id>_zeiten.csv`.
`aufnahme_id` besteht nur aus `[A-Za-z0-9_-]`, höchstens 64 Zeichen.

CSV, UTF-8, Komma, eine Zeile je Bild, das in die Datei ging:

```
bild,zeit_ns
0,123456789000
1,123490122000
```

`zeit_ns` ist die Zeit des Bildes in der Uhr des Agenten (Android: `SENSOR_TIMESTAMP`; gilt nur,
wenn `zeitquelle` in `info` `REALTIME` ist, sonst warnt das Leitgerät). Webcams im Leitstand
schreiben dieselbe Datei mit der Zeit des Leitstands.

## Ablage im Leitstand

```
<Ziel>/<aufnahme_id>/
  aufnahme.json            Geräte, Einstellungen, Versatz und Drift, Prüfergebnis
  roh/camNN.mp4            wie vom Gerät, unverändert
  roh/camNN_zeiten.csv     Zeiten in der Uhr des Leitstands umgerechnet
  videos/camNN.mp4         zugeschnitten auf den gemeinsamen Teil, gleiche Bildzahl (Pose2Sim)
  calibration/Calib_multicam.toml   Kalibrierung für Pose2Sim: selbst gerechnet (dann mit
                           kalibrierung.json) oder vom Ort zugeordnet (dann mit herkunft.json)
<Ziel>/orte/<Ort>/         je Aufnahmeort (aufnahme.json: "ort"), nur im Leitstand
  fokus.json               gemerkter Fokus je Handy
  optik.json               Optik je Handy und Auflösung
  lagen/<aufnahme_id>.json gerechnete Lage der Kameras, je Handy abgelegt
```

`videos/` ist der Ordner, den Pose2Sim erwartet (simulation-research
`mocap/mehrkamera/klassisch.md`, Schritt 14); sind die Videos so zugeschnitten, kann dort die
Synchronisierung entfallen oder zur Kontrolle laufen (Versatz 0 erwartet).
