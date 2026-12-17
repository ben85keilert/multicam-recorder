# Vertrag zwischen Leitgerät und Kamera-Agent (Protokoll 1)

Gilt für den Leitstand (Python, `src/leitstand/kern/`), die Android-App (Kotlin, `android/`)
und die Attrappe (`src/leitstand/kern/attrappe.py`). Alle drei prüfen gegen dieselben
Beispiele in `beispiele/` — so wie `gang/kern/datenvertrag.md` in simulation-research Seite und
Rechenkern gleich hält. **Wer hier etwas ändert, ändert die Beispiele mit und erhöht bei
Unverträglichem die Nummer des Protokolls.**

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
- TXT-Einträge: `v=1` (Protokoll), `name=<Anzeigename>`, `udp=<Port der Uhr>`.
- Ersatz, wenn mDNS im Netz gesperrt ist: Der Agent zeigt `IP:Port` auf dem Bildschirm, das
  Leitgerät nimmt die Adresse von Hand.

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

## Befehle (HTTP/1.1, JSON in UTF-8)

Alle Antworten mit Status 200 tragen JSON (außer Vorschau und Datei). Fehler: Status 4xx/5xx
und `{"ok": false, "fehler": "<Text>"}`.

| Weg | Wozu | Beispiel |
|---|---|---|
| `GET /v1/info` | Gerät, Kameras, Fähigkeiten (je Kamera auch `fokus_kalibrierung`, `fokus_naechster`; der Leitstand verlangt sie nicht) | `info.json` |
| `GET /v1/zustand` | Zustand, laufende Aufnahme, Bilder, Akku | `zustand.json` |
| `POST /v1/einstellen` | Kamera wählen und festlegen | `einstellen.json` → `einstellen_antwort.json` |
| `POST /v1/start` | Aufnahme zur Zeit `start_ns` (Uhr des Agenten) | `start.json` → `ok.json` |
| `POST /v1/stop` | Aufnahme beenden | `stop.json` → `stop_antwort.json` |
| `GET /v1/vorschau.jpg` | kleines Standbild (JPEG), nur außerhalb der Aufnahme | — |
| `GET /v1/dateien` | Liste der Dateien mit Größe und SHA-256 | `dateien.json` |
| `GET /v1/dateien/<name>` | Datei holen | — |
| `DELETE /v1/dateien/<name>` | Datei löschen (erst nach geprüfter Prüfsumme) | `ok.json` |

**Zustände:** `bereit` (Kamera offen, Vorschau läuft) · `eingestellt` (Kamera festgelegt,
wartet auf Start) · `wartet` (Start angenommen, Zeitpunkt nicht erreicht) · `aufnahme` ·
`fehler`. Nach `stop` wieder `eingestellt`.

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
