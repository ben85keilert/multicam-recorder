# Kamera-Agent für Android

Kotlin, Camera2, ohne Bibliotheken zur Laufzeit. Nimmt auf Befehl des Leitstands auf: feste
Bildrate, Fokus und Belichtung gesperrt, Stabilisierung und Ton aus, je Bild die Sensorzeit.
Die Dateien bleiben im Speicher der App (`filesDir/aufnahmen`), nicht in der Galerie, nicht in
der Sicherung; der Leitstand holt sie ab und löscht sie danach. Protokoll:
[`../protokoll/vertrag.md`](../protokoll/vertrag.md).

**Stand 14.12.2026 abends: läuft am Pixel 10 (Android 37).** Punkte 1–8 (8 mit Laptop-Kamera und mit Handy 2)
der Prüfliste bestanden; 10: Bildrate hält, Bild bei einer Lampe schwarz, Pixel nutzt nur ISO 537 (offen). **Handy 2 (Xiaomi 21081111RG, Android 14):** Punkte 1–8 bestanden (8 mit dem Pixel). Tablet noch nicht.

**Befund Bildrate:** Das Pixel hält die Bildrate in jeder Aufnahme exakt, aber nicht immer genau 30:
33,339 ms (29,995 Bilder/s, Belichtung 30 ms) und 33,44 ms (29,904 Bilder/s, Belichtung 10 ms,
ISO 673; ebenso 33,441 ms bei 11 ms und ISO 185 am 14.12.2026, 22:16; aber wieder 33,339 ms bei 2,7 ms und ISO 250 um 22:38 — an der Länge der Belichtung liegt es also nicht). Warum, ist offen (gelieferte `SENSOR_FRAME_DURATION` noch nicht ausgelesen). Der
Zuschnitt gleicht es aus: 1 doppeltes Bild auf 11 s, Rest ≤ ½ Bild. Das Xiaomi taktet ebenso fest, aber etwas schneller (33,316 ms, 30,016 Bilder/s); dort fällt beim Zuschnitt etwa jede Minute ein Bild weg (*Rechnung*: 0,017 ms × 1800 Bilder ≈ 30 ms ≈ 1 Bild).

## Bauen und installieren

Wie die Sonden in hrv-watch und hrv-research: Android-SDK und JDK 17, Pfade außerhalb des Repos
(`sdk.dir` in der nicht committeten `local.properties`, `org.gradle.java.home` in
`~/.gradle/gradle.properties`).

```bash
cd android
./gradlew assembleDebug testDebugUnitTest
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Ohne adb: die APK aufs Handy bringen und dort öffnen. Beim ersten Start fragt die App nach
Kamera und Benachrichtigungen; danach läuft der Agent als Dienst (Benachrichtigung
„Multicam-Agent bereit“) und zeigt groß `IP:8765` für den Leitstand.

## Aktualisieren

Die App holt neue Versionen selbst aus den Releases dieses Repos auf GitHub (Ben, 16.12.2026).

- **Veröffentlichen (Ben):** `android/veroeffentlichen.sh 0.2.0` — nur von gepushtem `main`;
  prüft auf der JVM, baut, legt Tag `v0.2.0` und das Release mit `multicam-agent.apk` und
  `aktualisierung.json` (`version_code`, `version_name`, `sha256`) an.
- **Suchen:** 30 s nach dem Start des Agenten und dann alle 6 Stunden, dazu der Knopf „Nach Update
  suchen“. Gefragt wird `api.github.com/repos/ben85keilert/multicam-recorder/releases/latest`
  ohne Anmeldung (das Repo ist öffentlich). Neuer ist ein Release, wenn sein `version_code` größer
  ist als der der App.
- **Installieren** nur, wenn keine Aufnahme läuft oder wartet und der Leitstand seit 15 min nichts
  gefragt hat (von Hand: nur keine Aufnahme). Die Prüfsumme muss stimmen; Android selbst nimmt das
  Update nur mit demselben Schlüssel an.
- **Ohne Rückfrage** geht es laut Android-Doku (`PackageInstaller.SessionParams.setRequireUserAction`)
  nur, wenn die App sich selbst aktualisiert, „Unbekannte Apps installieren“ für sie erlaubt ist,
  `UPDATE_PACKAGES_WITHOUT_USER_ACTION` im Manifest steht und `targetSdk` neu genug ist (Android 16:
  ab 34; hier 36). Fragt Android doch nach, kommt eine Benachrichtigung zum Antippen. Einmal je
  Handy: Knopf „Updates erlauben“ in der App.
- **Danach** ist der Agent aus: Den Kamera-Dienst darf nur die sichtbare App starten
  (`AgentDienst.kt`). Eine Benachrichtigung „aktualisiert, antippen“ öffnet die App, die ihn startet.
- **Versionsnummer** = Zahl der Commits (`git rev-list --count HEAD`), `versionName` = `dev-<Zahl>`
  oder die Version des Releases. Ein Bau vom Rechner ist damit nie älter als das Release davor.
- **Schlüssel:** `~/.android/multicam-agent.jks` und `~/.android/multicam-agent.properties`
  (angelegt 16.12.2026, nicht im Repo, Regel 1). Debug- und Release-Bau signieren damit, sonst passen
  Bau vom Rechner und Release nicht zueinander. **Geht der Schlüssel verloren, nimmt kein Handy mehr
  ein Update an**; dann einmal deinstallieren. Darum beide Dateien sichern (außerhalb des Rechners).
- **Stand 16.12.2026:** gebaut und auf der JVM geprüft (`AktualisierungTest`); an keinem Handy
  gelaufen, kein Release angelegt. Prüfliste 13.

## Aufbau

| Datei | Was |
|---|---|
| `Protokoll.kt` | Vertrag: UDP-Pakete, Namen, Befehle lesen, Antworten bauen (JVM-prüfbar) |
| `HttpServer.kt` | kleiner HTTP/1.1-Server, eine Anfrage je Verbindung (JVM-prüfbar) |
| `UhrDienst.kt` | Antwort auf Uhr-Anfragen mit der eigenen Zeit (JVM-prüfbar) |
| `Ablage.kt` | Dateien der Aufnahmen, Prüfsummen (JVM-prüfbar) |
| `Agent.kt` | Zustände und Befehle; Schnittstelle `Kamera` (JVM-prüfbar mit Attrappe) |
| `Kamera2.kt` | Camera2 + MediaRecorder: Einstellen, Sperren, Aufnahme, Zeit je Bild, Vorschau |
| `AgentDienst.kt` | Vordergrunddienst „camera“, Wach- und WLAN-Sperre, mDNS-Ankündigung |
| `MainActivity.kt` | ein Bildschirm: Name, Adresse, Zustand, Vorschau, Stand des Updates |
| `Aktualisierung.kt` | Release lesen, Version vergleichen, Prüfsumme, wann installiert werden darf (JVM-prüfbar) |
| `Selbstaktualisierung.kt` | Suchen, Laden, Installieren über den PackageInstaller; Benachrichtigungen |

Uhr des Agenten: die Uhr der Sensorzeit — `elapsedRealtimeNanos` bei Zeitquelle `REALTIME`,
sonst `System.nanoTime` (*ungeprüft*, ob das bei `UNKNOWN` stimmt; der Leitstand warnt dann).

## Prüfliste am Handy

Erst Pixel 10, dann Handy 2. Jede Zeile mit Datum und Ergebnis eintragen.

| # | Prüfen | Wie | Ergebnis |
|---|---|---|---|
| 1 | App startet, Dienst läuft, Adresse wird gezeigt | installieren, öffnen, Erlaubnisse geben | **Pixel 10, 14.12.2026: ja** (installiert über den Browser, adb ging weder per Kabel noch per WLAN); **Xiaomi 21081111RG (Android 14, API 34), 14.12.2026 abends: ja**, über den Browser; Rückkamera LEVEL_3, Zeitquelle REALTIME, Fokus fest möglich, höchstens 30 Bilder/s. Auffällig: Die App zeigte 192.168.2.105, erreichbar war sie unter 192.168.2.199 (mDNS; das Pixel ebenso unter .31 statt .104 vom Vortag); Grund offen |
| 2 | Leitstand findet das Handy | `uv run leitstand`: erscheint von selbst (mDNS), sonst „Adresse …“ | **Pixel 10: ja**, mDNS findet `Google Pixel 10` trotz Fedora-Firewall (Zone ohne Dienst `mdns`); **Xiaomi: angekündigt** (`avahi-browse -rpt _multicam._tcp` zeigt `Xiaomi 21081111RG` auf 192.168.2.199:8765, `/v1/info` antwortet); im Fenster des Leitstands noch nicht gesehen |
| 3 | Einstellen | 1920 × 1080, 30 Bilder/s, „Einstellen“: Protokoll im Leitstand zeigt `belichtung: fest` und ISO, `fokus: fest`; Vorschau erscheint | **Pixel 10: ja**, in 2,5 s: Belichtung fest 30,0 ms (auf 0,9 Bilddauer begrenzt), ISO 537, Fokus fest 0,33 dpt, Stabilisierung aus; Vorschau 360 × 640. **Xiaomi, 14.12.2026, 22 Uhr (vom Laptop gestartet, Zimmer abends): ja**, Belichtung fest 30,0 ms (auf 0,9 Bilddauer begrenzt), ISO 6400, Fokus fest 5,5 dpt, Stabilisierung aus |
| 4 | Aufnahme 30 s | Start, Stopp: keine Warnung im Leitstand; `aufnahme.json`: Bilder im Video = Zeiten, Bildrate 30,0, keine Lücken, Drift in ppm | **Pixel 10: ja**, 850 Bilder im Video = 850 Zeiten, Abstand 33,339 ms bei jedem Bild (Median = größter), 29,995 Bilder/s, keine Lücke; Uhr: Laufzeit 3,6 ms im WLAN, Streuung 0,34 ms, Drift 6,9 ppm; Zuschnitt Rest ≤ 5,0 ms. **Xiaomi: ja**, 901 Bilder im Video = 901 Zeiten, Abstand 33,316 ms bei jedem Bild (Median = größter), 30,016 Bilder/s, keine Lücke; Uhr: Laufzeit 4,6 ms, Streuung 0,43 ms, Drift −3,1 ppm; nach dem Einsammeln auf dem Handy keine Datei mehr (`/v1/dateien` leer); Zuschnitt 900 Bilder, Rest ≤ 15,8 ms, kein Bild doppelt |
| 5 | feste Bildrate im Video | `ffprobe` auf `roh/cam0N.mp4`: `r_frame_rate` = `avg_frame_rate` | **Pixel 10: ja** im Rahmen: `30/1` gegen `187500/6251` (29,995; der Sensor taktet 33,339 statt 33,333 ms). **Xiaomi: ja** im Rahmen: `30/1` gegen `1689375/56281` (30,016; der Sensor taktet 33,316 ms, also etwas schneller als 30) |
| 6 | Bildschirm aus während der Aufnahme | Handy sperren, 30 s, Stopp | **Pixel 10 + Xiaomi, 14.12.2026, 22:38: ja**, schwerster Fall: beide gesperrt und 2 min liegen gelassen, *dann* vom Laptop eingestellt (2,4 s), 30 s aufgenommen, alle 5 s Zustand abgefragt, eingesammelt. Pixel 869, Xiaomi 870 Bilder, Bilder im Video = Zeiten, keine Lücke; Uhr: Drift 0,9 und −6,7 ppm; Zuschnitt 869 Bilder, Rest ≤ 3,9 und 15,1 ms, kein Bild doppelt. Videos nicht schwarz (Helligkeit je Bild Pixel 25–40, Xiaomi 89–96 von 255; Streuung im Bild 34 und 71), Bild nicht angesehen. Xiaomi ohne Änderung an den Akku-Einstellungen |
| 7 | Hochformat | Handy hochkant: `videos/cam0N.mp4` steht aufrecht | **Pixel 10: ja** — `roh/` 1920 × 1080 mit Drehung −90° in den Metadaten, `videos/` 1080 × 1920 und aufrecht (angesehen in der Klatschaufnahme 14.12.2026, 18:12); **Xiaomi: Drehung −90° in den Metadaten, `videos/` 1080 × 1920** (Bild nicht angesehen) |
| 8 | Zwei Handys + Webcam zugleich | Klatschen oder Arm fallen lassen: in `videos/` im selben Bild (± 1) | **Pixel 10 + Laptop-Kamera, 14.12.2026 (18:12, Ben klatscht mehrmals): ja.** Bilder angesehen: Die Hände treffen sich in beiden Videos in Bild 261, der höchste Punkt der Arme liegt in beiden bei 252–254. Rechnerisch (`python -m leitstand.kern.versatz`, Kreuzkorrelation der Bewegung) +0,8 Bilder, Korrelation 0,65 — die Kurve ist breit (0,64 bei 0, 0,65 bei +1), also nur grob. **Pixel 10 + Xiaomi, 14.12.2026 (22:16, Ben klatscht, Arme über den Kopf, Laptop als Leitgerät): ja.** Beide 366 Bilder ohne Lücke, Zuschnitt 365 Bilder, Rest Pixel ≤ 16,7 ms (1 Bild doppelt), Xiaomi ≤ 6,4 ms. Rechnerisch −0,17 Bilder, Korrelation 0,79; die stärksten Bewegungen liegen in beiden bei Bild 158–164 und 184–190. Bilder 155–165 und 182–192 nebeneinander angesehen (danach gelöscht): Öffnen und Schließen der Hände laufen in beiden Videos Bild für Bild gleich, ein Versatz von einem Bild ist nicht zu erkennen. Beide Videos stehen aufrecht (Punkt 7 am Xiaomi damit auch angesehen). **Vorstufe, 18:05:** Ben aus dem Fenster mit Laptop-Kamera + Pixel 10, ≈ 11 s: beide ohne Lücke (324 und 327 Bilder), Zuschnitt 322 Bilder, Rest Webcam ≤ 8,1 ms, Pixel ≤ 1,8 ms; ob ein Ereignis im selben Bild liegt, nicht angesehen |
| 9 | Aufgeräumt | nach dem Einsammeln: App-Info → Speicher klein; nichts in Google Fotos | **Pixel 10 + Xiaomi, 14.12.2026 abends: ja.** App-Info → Speicher: Pixel 1,10 MB, Xiaomi 3,64 MB (Angabe Ben); in Google Fotos und der Xiaomi-Galerie nichts. **Vorbefund, behoben:** Auf dem Pixel lagen noch `2026-12-14_181143.mp4` (0 Byte) und `…_zeiten.csv` (nur Kopf), Reste einer Aufnahme um 18:11, die nicht eingesammelt wurde; der Leitstand räumte abgebrochene Aufnahmen nicht ab. Seitdem löscht er bei misslungenem Start die Dateien gleich, und vor dem Einstellen und nach dem Einsammeln leere Reste auf allen Handys; Aufnahmen mit Bildern meldet er nur (`Sitzung.reste_abraeumen`, `tests/test_reste.py`). Xiaomi leer |
| 10 | Wenig Licht | Abend, Lampe: Bildrate bleibt 30 (Belichtung höchstens 0,9 Bilddauer, ISO gleicht aus) | **Pixel 10 + Xiaomi, 14.12.2026, spätabends (Raum dunkel, eine Lampe, nicht im Bild): Bildrate ja, Bild nein.** Pixel 848, Xiaomi 850 Bilder ohne Lücke, Abstand fest 33,34 und 33,316 ms; Belichtung bei beiden 30,0 ms (Grenze 0,9 Bilddauer). Aber praktisch schwarz: Helligkeit je Bild Pixel 1,1–1,8, Xiaomi 3,7–4,7 von 255, hellster Bildpunkt 16 und 15. Xiaomi am Anschlag ISO 6400; **das Pixel nur ISO 537** — derselbe Wert wie bei der ersten Probe (30 ms), also nimmt die Automatik des Pixel bei 30 ms offenbar nicht mehr als 537 (*Deutung, ungeprüft*: Rest der Verstärkung über `CONTROL_POST_RAW_SENSITIVITY_BOOST` oder digital, das beim Sperren mit `AE_MODE_OFF` verloren geht; `SENSOR_INFO_SENSITIVITY_RANGE` und `SENSOR_MAX_ANALOG_SENSITIVITY` des Pixel nicht ausgelesen). Folge für Aufnahmen: Licht wie bei Tag oder Lampen nötig. **16.12.2026 gebaut, am Gerät offen:** Beim Sperren übernimmt der Agent jetzt auch die Verstärkung nach dem Sensor (`CONTROL_POST_RAW_SENSITIVITY_BOOST`; wirkt laut Android-Doku nur, wenn AE oder `CONTROL_MODE` aus ist, hier AE aus) und meldet in `diagnose` die Bereiche von ISO und Boost und die Werte vor und nach dem Sperren. Nochmal prüfen: gleicher Raum, Antwort auf „Einstellen“ im Protokoll des Leitstands (`boost`, `diagnose`) und Helligkeit im Video. **17.12.2026, 12:46, anderer Raum, dunkel (Angabe Ben), `dev-17`, Aufnahme `2026-12-17_124611_dunkel`: Boost wird übernommen.** Pixel 10: Automatik 20,0 ms, ISO 482, Boost 288; nach dem Sperren meldet die Kamera (`diagnose.gesperrt`, AE aus) dieselben Werte, Boost 288 also angenommen (Bereich 100–1599, ISO bis 7518, analog bis 1927). Xiaomi: kein Boost möglich (Bereich 100–100), ISO 6275 von 6400, 20,0 ms. Helligkeit je Bild (Mittel des Graubilds, jedes 15. Bild, OpenCV): Pixel 71,6–71,9, Xiaomi 126,4–126,9 von 255; beide 0 Lücken, 852 und 851 Bilder. **Grenzfall offen:** Die Automatik blieb bei 20 ms, unter der Grenze von 30 ms; der Raum war also heller als am 14.12. (damals 30 ms am Anschlag). Ob das Pixel im ganz dunklen Raum jetzt hell genug wird, ist ungeprüft |
| 11 | Fokus fest | Person am Platz, Fokus „messen und merken“, Einstellen: Protokoll zeigt „Fokus … gemerkt“ und `fokus_kalibrierung`. Dann Person weg, Fokus „gemerkten Wert nehmen“, Einstellen: `fokus_dioptrien` gleich, `diagnose.fokus_quelle` = `vorgegeben`, `diagnose.gesperrt.fokus` gleich; Vorschau scharf, wenn die Person zurückkommt. Am Xiaomi zusätzlich ansehen, ob 5,5 (Punkt 3) scharf ist | **Pixel 10 + Xiaomi, 17.12.2026, `dev-17`: ja.** A = `2026-12-17_125459_Test11` (Ben am Platz, messen und merken), B = `…_125716_Test11B` (Ben erst weg, gemerkten Wert nehmen). Vorgegeben und nach dem Sperren gemeldet derselbe Wert wie in A: Pixel 0,2651 dpt (`APPROXIMATE`, ≈ 3,8 m), Xiaomi 0,8179 (`UNCALIBRATED`, ohne Einheit); in B `fokus_quelle` = `vorgegeben`, Autofokus schon beim Messen aus (`af_modus` 0). Schärfe (Varianz des Laplace-Filters, Graubild, jedes 10. Bild, Median) A gegen B: Pixel 35,0 / 35,9, Xiaomi 40,6 / 40,5 — gleich. Ob das Bild an sich scharf ist, sagt das Maß nicht; nicht angesehen. Nebenbefunde: In B war das Bild dunkler (Pixel 76 → 64, Xiaomi 122 → 100 von 255), weil die Belichtung ohne Ben gemessen wurde (Pixel 30,0 → 20,0 ms). Das Xiaomi wollte ISO 6945 und bekam 6400 (Grenze des Bereichs). `aufnahme.json` nannte `fokus_werte` leer; seit 17.12.2026 behoben (`tests/test_oberflaeche.py`) |
| 12 | Beenden bleibt beendet | a) „Agent beenden“: App verschwindet auch aus der Übersicht, Benachrichtigung weg, Leitstand findet das Handy nicht mehr; App übers Symbol öffnen: Agent läuft wieder. b) Benachrichtigung → „Beenden“: Agent aus, App schließt sich, auch wenn sie offen war. c) App in der Übersicht wegwischen, ohne Aufnahme: Agent aus. d) Wegwischen während einer Aufnahme: Agent nimmt weiter auf, Leitstand kann stoppen und einsammeln | offen (gebaut 16.12.2026, nur übersetzt; vorher startete `onResume` den Dienst bei jeder Rückkehr in die App neu) |
| 13 | Update | App mit `dev`-Version installiert; Ben legt ein Release an (`veroeffentlichen.sh`), dessen Nummer höher ist; in der App „Updates erlauben“, dann „Nach Update suchen“: Stand zeigt „installiere …“, App ist danach die neue Version (Zeile unten in der App), Benachrichtigung „aktualisiert“. Fragt Android nach? Am Xiaomi ebenso | offen (gebaut 16.12.2026). **Vorstufe 17.12.2026:** `dev-17` (Paket `io.github.ben85keilert.multicam`, eigener Schlüssel) an Pixel 10 und Xiaomi installiert, über den Browser (Angabe Ben); alte App mit `praxisebert` ersetzt. Für die Probe braucht es ein Release mit Nummer > 17 |
| 14 | Optik kalibrieren | `docs/tafeln/tafel_optik.pdf` in 100 % gedruckt (Strich = 100 mm), auf Karton. Im Fenster den Ort wählen (die Optik gilt je Ort, weil der Fokus je Ort gemerkt ist). Fokus „gemerkten Wert nehmen“, Aufnahme `optik`: Tafel 30–40 s langsam vor jeder Kamera bewegen, 0,6–1 m entfernt, in alle Bildecken, dabei kippen. Dann `uv run python -m leitstand.kern.kalibrieren optik <Aufnahme>`: je Handy Brennweite, Fehler unter 0,5 px, Bildfläche über 70 % | offen (gebaut 17.12.2026, nur an künstlichen Daten geprüft). *Ungeprüft:* ob die Tafel so nah bei festem Fokus scharf genug ist |
| 15 | Lage kalibrieren | `tafel_lage.pdf` und `tafel_boden.pdf` gedruckt, auf Karton. Ort im Fenster gewählt, Kameras stehen wie für die Aufnahme. Aufnahme `lage`: Bodenblatt an drei Stellen im Dreieck je 3 s flach hinlegen (dort, wo beide Kameras es gut sehen, eher 2 m als 4 m entfernt), dann das Lage-Blatt 40 s langsam durch den ganzen Bewegungsraum tragen, Vorderseite zu den Kameras, vom Boden bis über Kopf. Dann `… kalibrieren lage <Aufnahme>`: Fehler im Bild unter 1 px, Bodenblatt an 3 Stellen, Abstand der Kameras gegen das Maßband. Danach eine kurze Aufnahme am selben Ort: Protokoll zeigt „Kalibrierung: Lage aus … zugeordnet“, in ihrem Ordner liegt `calibration/Calib_multicam.toml` | offen (gebaut 17.12.2026, nur an künstlichen Daten geprüft) |

## Bekannte Grenzen

- `belichtung` = `"fest"` mit vorgegebenen Werten ist nicht gebaut. `fokus` = `"fest"` geht seit
  16.12.2026 (Punkt 11); der Leitstand schickt dann den Wert, den er sich je Gerät gemerkt hat.
- Webcams: „gemerkten Wert nehmen“ sperrt nur den Fokus, den die Webcam gerade hat (die
  Laptop-Kamera hat keinen Autofokus).
- Der Leitstand nimmt die erste Kamera aus `info` (meist die hintere, Id `0`); eine Wahl im
  Fenster fehlt.
- Ohne Vorschau-Strom (wenn das Gerät Rekorder + YUV nicht zugleich kann) wird die Belichtung
  nicht gemessen und läuft automatisch im festen Bildratenbereich.
- Rolle Leitgerät (M6) fehlt.
